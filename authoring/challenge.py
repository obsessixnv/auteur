"""Look for a recorded choice that exposes a difference between two revisions."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
import shutil
import tempfile

from . import evidence
from .probe import observed
from .project import Project, copy_source, destination, digest, inventory, read, require, save, version, write_json
from .rehearse import replace, validated_edits
from .trace import fingerprint


def choices(samples, controls, start, end):
    """Only replace complete, isolated digital presses of one of the specified actions."""
    active = None
    for tick, raw in enumerate(samples):
        selected = [k for k in controls if k in raw]
        if not selected:
            if active and start<=begin and tick-1<=end:
                for other in controls:
                    if other!=active:
                        yield dict(start=begin, duration=tick-begin, original=active, replacement=other)
            active = None
        elif active is None:
            begin = tick
            active = selected[0] if len(selected)==1 and raw[selected[0]]==1 else False
        elif active and (selected!=[active] or raw[active]!=1):
            active = False


def change(samples, edit):
    for tick, raw in enumerate(samples):
        if edit["start"]<=tick<edit["start"]+edit["duration"]:
            raw = raw.copy()
            raw[edit["replacement"]] = raw.pop(edit["original"])
        yield raw


def summary(pair):
    def result(row):
        return {key:row[key] for key in ("result","score","passed","hash")}
    return dict(first=pair["first"], different_states=pair["different_states"],
                presentation={k:v["picture"] for k,v in pair["first_presentation"].items()},
                layout_checked=pair["layout_checked"], before=result(pair["before"]), after=result(pair["after"]))


def keep_choice(old, new, case, trial, folder):
    """Make two reviewable revisions without changing the original take or its expectations."""
    key = f"choice-{trial['trial']}"
    baseline = "earlier"
    log = folder/trial["file"]
    relative = f"takes/{key}.log"
    def prepare(game, path):
        require(key not in game.cases,f"Case {key} already exists")
        copy_source(game.root,path)
        data = read(path/"auteur.json")
        # A changed press no longer corresponds to the participant's screenshots.
        spec = dict(data["cases"][case],inputs=relative)
        spec.pop("observations",None)
        data["cases"][key] = spec
        write_json(path/"auteur.json",data)
        target = path/relative
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as f:
            f.write(log.read_bytes())
        require(digest(target)==trial["input_sha256"],"Choice inputs changed")
        return Project(path,engine=game.engine)

    with tempfile.TemporaryDirectory() as work:
        prior = prepare(old,Path(work)/"old")
        proposed = prepare(new,folder/"game")
        save(prior,baseline)
        history = ".auteur/versions/"+baseline
        shutil.copytree(prior.root/history,proposed.root/history)
    original, files = version(proposed.root,baseline,engine=proposed.engine)
    evidence.shared_case(original,files,proposed,key,baseline)
    recorded = proposed.local(relative)
    replayed = evidence.pair(original,proposed,key,inputs=recorded)
    require(replayed["states_sha256"]==trial["states_sha256"] and
            all(trial[k]==v for k,v in summary(replayed).items()),"Saved choice failed to reproduce")
    return dict(project="game",case=key,baseline=baseline,parent=case,
                previous=fingerprint(files),source=fingerprint(inventory(proposed.root)),
                compare=f"./game compare {baseline} --case {key}")


def challenge(game, case, control, baseline=None, proposal=None, start=0, end=None, budget=8, jobs=2,
              out=None, keep=None):
    """Verify the original pair first, then compare identical altered inputs on private copies."""
    controls = control.split(",")
    require(2<=len(controls)<=8 and len(set(controls))==len(controls),
            "Choose 2–8 distinct PLAYER:ACTION alternatives")
    require(len({c.split(":")[0] for c in controls})==1,"Choose alternatives for a single player")
    require(1<=budget<=32 and 1<=jobs<=4, "Choose budget 1–32 and jobs 1–4")
    require((baseline is None)!=(proposal is None), "Choose either a saved baseline or a proposal")
    current = inventory(game.root)
    binary = digest(game.engine)
    if proposal is None:
        prior, previous = version(game.root,baseline,engine=game.engine)
    else:
        prior, previous = game, current
    spec = evidence.shared_case(prior,previous,game,case,baseline)
    end = spec["ticks"]-1 if end is None else end
    require(0<=start<=end<spec["ticks"],"Choose a range inside the recorded input ticks")
    if keep is not None:
        require(out is not None and 1<=keep<=budget, "Use --keep with --out and a trial number within the budget")
    if out is not None:
        require(not out.resolve().is_relative_to(game.root),"Export outside this game")
    with tempfile.TemporaryDirectory() as work, (destination(out) if out is not None else nullcontext()) as export:
        tmp = Path(work)
        def private(src, files, name):
            folder = tmp/name
            copy_source(src.root,folder)
            require(inventory(folder)==files,"Source changed while copying")
            copy = Project(folder,engine=game.engine)
            evidence.bound_controls(copy,controls)
            return copy
        old, new = private(prior,previous,"old"), private(game,current,"new")

        if proposal is not None:
            replace(new,validated_edits(proposal,current))
            new = Project(new.root,engine=game.engine)
        candidate = inventory(new.root)

        def verify(left, right, expected=None):
            def raw(table):
                return [r[2] for r in observed(table)[1:]]
            before = raw(left)
            require(before==raw(right) and (expected is None or before==expected),
                    "Replayed controls differ from the requested inputs")
            return before
        control_pair = evidence.pair(old,new,case,observe=verify)
        samples = control_pair.pop("observations")
        original = summary(control_pair)
        require(original["first"] is None and not original["presentation"] and original["before"]==original["after"],
                "The original recording already distinguishes these revisions. Use compare or rehearse first.")
        edits = []
        total = 0
        for edit in choices(samples,controls,start,end):
            total += 1
            if total<=budget:
                edits.append(edit)

        require(keep is None or keep<=len(edits),f"Only {len(edits)} substitutions selected")

        def run(item):
            number,edit = item
            expected = list(change(samples,edit))
            take = tmp/f"trial-{number}.log"
            take.write_text("".join(evidence.input_changes(expected)))
            pair = evidence.pair(old,new,case,inputs=take,observe=lambda a,b:verify(a,b,expected))
            pair.pop("observations")
            result = summary(pair)
            differences = list(result["presentation"].values())
            if result["first"] is not None:
                differences.append(result["first"])
            require(not differences or min(differences)>edit["start"],"Difference precedes the changed input")
            result.update(change=edit, trial=number, input_sha256=digest(take),states_sha256=pair["states_sha256"],
                          different=bool(differences or result["before"]!=result["after"]))
            if export:
                result["file"] = take.name
                take.rename(export/take.name)
                write_json(export/f"trial-{number}.json",pair)
            return result
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            trials = list(pool.map(run,enumerate(edits,1)))
        kept = keep_choice(old,new,case,trials[keep-1],export) if keep else None
        require(inventory(old.root)==inventory(prior.root)==previous and
                inventory(new.root)==candidate and inventory(game.root)==current and digest(game.engine)==binary,
                "Source or engine changed during challenge")
        report = dict(case=case,baseline=baseline,source=fingerprint(current),previous=fingerprint(previous),
                      candidate=fingerprint(candidate), changed_files=evidence.differences(previous,candidate),
                      engine=binary, input_sha256=current[spec["inputs"]], original=original,
                      controls=controls,start=start,end=end,budget=budget,jobs=jobs,
                      candidates=total,untested=total-len(trials),trials=trials,
                      differences=[r["trial"] for r in trials if r["different"]])
        if kept:
            report["kept"] = kept
        if export:
            if proposal is not None:
                write_json(export/"proposal.json",proposal)
            write_json(export/"report.json",report)
    return report


def substitute(game, case, control, replacement, at, out=None):
    """Ask what changing one complete digital press does on the current revision."""
    controls = [control,replacement]
    evidence.bound_controls(game,controls)
    require(control.split(":")[0]==replacement.split(":")[0],"Choose actions for the same player")
    ticks = game.cases[case]["ticks"]
    require(0<=at<ticks,"Choose an input tick within the recording")

    def replace_one(samples):
        edit = next((e for e in choices(samples,controls,0,ticks-1)
                     if e["original"]==control and e["start"]<=at<e["start"]+e["duration"]),None)
        require(edit is not None,"Choose a tick inside an isolated digital press with a recorded release")
        return f"instead-{edit['start']}",edit,list(change(samples,edit))

    return variation(game,case,replace_one,out)


def variation(game, case, alter, out, *, inspect_pair=None):
    """Replay two matched cases on the same source, then verify both input streams."""
    from .trace import actions, recorded
    ticks = game.cases[case]["ticks"]
    if out is not None:
        require(not out.resolve().is_relative_to(game.root),"Export outside this game")
    files,engine = inventory(game.root),digest(game.engine)
    with recorded(game,case) as (_,stream,info):
        require(info["stamp"]["source"]==fingerprint(files) and info["stamp"]["engine"]==engine,
                "Recording source or engine changed")
        samples = [actions(row["raw"]) for row in evidence.frames(stream,{}) if row["tick"]]
        require(len(samples)==ticks,"Incomplete recorded controls")
    key,edit,changed = alter(samples)
    require(key not in game.cases,f"Case {key} already exists. Start from the original project.")
    with tempfile.TemporaryDirectory() as work, (destination(out) if out is not None else nullcontext()) as export:
        folder = export or Path(work)/"game"
        copy_source(game.root,folder)
        require(inventory(folder)==files,"Source changed while copying")
        relative = f"takes/{key}.log"
        target = folder/relative
        target.parent.mkdir(exist_ok=True)
        with target.open("x") as log:
            log.writelines(evidence.input_changes(changed))
        manifest = read(folder/"auteur.json")
        spec = dict(manifest["cases"][case],inputs=relative)
        spec.pop("observations",None)
        manifest["cases"][key] = spec
        write_json(folder/"auteur.json",manifest)
        candidate = Project(folder,engine=game.engine)

        def verify(first, second):
            for trace,expected in [(first,samples),(second,changed)]:
                require([r[2] for r in observed(trace)[1:]]==expected,
                        "Replayed controls differ from the requested inputs")
            if inspect_pair is not None:
                inspect_pair(first,second)
            return ticks
        pair = evidence.pair(candidate,candidate,case,other_case=key,observe=verify)
        require(inventory(game.root)==files and digest(game.engine)==engine,"Source or engine changed")
        report = dict(case=case,other_case=key,edit=edit,verified_ticks=pair.pop("observations"),
                      source=fingerprint(files),engine=engine,original_inputs=files[game.cases[case]["inputs"]],
                      alternate_inputs=digest(target),comparison=pair)
        if export:
            save(candidate,"base")
            if report["original_inputs"] != report["alternate_inputs"]:
                changed_at = edit.get("first_changed_input")
                picture = pair["first"]
                if picture is None:
                    picture = (changed_at if changed_at is not None else edit["start"])+1
                report["review"] = f"./game review-takes {case} {key} ../review --at {picture} --radius 100"
            write_json(folder/".auteur/substitution.json",report)
    return report
