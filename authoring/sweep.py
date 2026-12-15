"""Rehearse a synchronized change to recorded controls at different times on an unchanged game."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
import re
import shutil
import tempfile

from . import evidence
from .index import lines
from .probe import observed
from .project import Project, copy_source, destination, digest, inventory, require, write_json
from .trace import fingerprint


def sweep(game, case, control, start=None, end=None, step=1, duration=1, value=1,
          goal=None, jobs=2, out=None, then_value=None, then_duration=None, min_score=None):
    spec = game.cases[case]
    controls=control.split(",")
    require(1<=len(controls)<=8 and len(set(controls))==len(controls)
            and all(re.fullmatch(r"[1-4]:[a-z0-9_]+",c) for c in controls),
            "Use 1–8 distinct PLAYER:ACTION controls, for example 1:forward,2:forward")
    bindings = {(row[2] if len(row)>2 else "1",row[1]) for _,row in lines(game.local("play.keys"))
                if len(row)>=2}
    require(all(tuple(c.split(":")) in bindings for c in controls),"Choose controls bound in play.keys")
    require((then_value is None and then_duration is None) or
            (then_value is not None and then_duration is not None and
             -(2**31)<=then_value<2**31 and then_duration>0),
            "Use then-value and then-duration together with a positive duration")
    span=duration+(then_duration or 0)
    require(start is not None and end is not None and 0<=start<=end and
            duration>=1 and end+span<=spec["ticks"],"Choose a start, end and duration inside the take")
    require(step>=1 and 1<=jobs<=4 and -(2**31)<=value<2**31,"Invalid step, jobs or control value")
    require(min_score is None or type(min_score) is int,"Use an integer score threshold")

    def meets(result):
        ok = result["result"]==goal if goal is not None else result["passed"]
        return ok and (min_score is None or result["score"] is not None and result["score"]>=min_score)

    times = range(start,end+1,step)
    require(len(times)<=32,"At most 32 trials. Shorten the range or increase step.")
    require(goal is None or re.fullmatch(r"[a-z0-9_]+",goal),"Choose a result name")
    if out is not None:
        require(not out.resolve().is_relative_to(game.root),"Export outside this game")
    binary, files = digest(game.engine), inventory(game.root)
    with (destination(out) if out is not None else nullcontext()) as exported, tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        copy_source(game.root,tmp/"game")
        require(inventory(tmp/"game")==files,"Source changed before sweep")
        reference = Project(tmp/"game",engine=game.engine)
        original, states, _ = evidence.replay(reference,case,tmp)
        rows = observed(tmp/"trace")
        def run(tick):
            folder = tmp/str(tick)
            folder.mkdir()
            take = folder/"trial.log"
            def target(index):
                return value if index<tick+duration else then_value
            def substitute():
                for index, (_,_,raw) in enumerate(rows[1:]):
                    if tick<=index<tick+span:
                        setting=target(index)
                        raw = raw.copy()
                        for name in controls:
                            if setting:
                                raw[name] = setting
                            else:
                                raw.pop(name,None)
                    yield raw
            take.write_text("".join(evidence.input_changes(substitute())))
            result, trial, _ = evidence.replay(reference,case,folder,inputs=take)
            captured = observed(folder/"trace")
            require(all(sample==row[2] for sample,row in zip(substitute(),captured[1:],strict=True)),
                    "Recorded actions differ outside the substitution")
            first = next((i for i,(l,r) in enumerate(zip(states,trial,strict=True)) if l!=r),None)
            # Count changed input ticks once even when both seats change.
            counts = dict.fromkeys(controls,0)
            edits = []
            for i in range(tick,tick+span):
                changed = [c for c in controls if rows[i+1][2].get(c,0)!=target(i)]
                if changed:
                    edits.append(i)
                    for name in changed:
                        counts[name]+=1
            require(first is None or (edits and first>edits[0]),"State changed before the first changed sample")
            matched = meets(result)
            record = dict(start=tick,changed_samples=len(edits),changed_by_control=counts,first=first,matched=matched,
                          first_input=edits[0] if edits else None,
                          input_sha256=digest(take),states_sha256=digest(folder/"states"),result=result)
            if exported:
                record["file"]=f"tick-{tick}.log"
                shutil.copyfile(take,exported/record["file"])
            return record
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            trials=list(pool.map(run,times))
        require(inventory(game.root)==inventory(reference.root)==files and digest(game.engine)==binary,
                "Source or engine changed during sweep")
        result=dict(case=case,source=fingerprint(files),engine=binary,input_sha256=files[spec["inputs"]],
                    control=control,original=original,goal=goal,start=start,end=end,step=step,
                    duration=duration,value=value,jobs=jobs,trials=trials,
                    matches=[t["start"] for t in trials if t["matched"]],
                    original_matched=meets(original))
        if min_score is not None:
            result["min_score"]=min_score
        if then_value is not None:
            result.update(then_value=then_value,then_duration=then_duration)
        if exported:
            write_json(exported/"report.json",result)
        return result


def import_trial(game, recording, out, case, at, *, keep_checks=False):
    """Reconstruct one exported substitution, then verify it under its own name."""
    from .project import name, read, save
    name(case)
    require(case not in game.cases,"Choose a new case name")
    require(not out.resolve().is_relative_to(game.root) and not out.resolve().is_relative_to(recording.resolve()),
            "Export outside the project and sweep")
    files=inventory(game.root)
    engine=digest(game.engine)
    metadata=recording/"report.json"
    require(metadata.is_file() and not metadata.is_symlink(),"Missing local sweep report")
    report=read(metadata)
    require(report["source"]==fingerprint(files) and report["engine"]==engine,
            "Sweep belongs to another project revision or engine")
    parent=report["case"]
    spec=game.cases[parent]
    require(report["input_sha256"]==files[spec["inputs"]],"Parent inputs changed")
    guards={key:spec[key] for key in ("expect","require","checks") if key in spec}
    if keep_checks:
        require(report.get("goal") in (None,spec["expect"]),
                "--keep-checks requires a sweep goal matching the parent expectation")
    matches=[r for r in report["trials"] if r["start"]==at]
    require(len(matches)==1 and at in range(report["start"],report["end"]+1,report["step"]),
            "Choose a tested start tick")
    row=matches[0]
    take=recording/f"tick-{at}.log"
    require(take.is_file() and not take.is_symlink() and row["file"]==take.name and
            digest(take)==row["input_sha256"],"Trial inputs changed")
    require(row["changed_samples"]>0,"This trial did not change any inputs")
    with destination(out) as dest, tempfile.TemporaryDirectory() as work:
        # Regenerate an isolated trial to check the substitution even when
        # an unrelated action has no effect on the simulation hash.
        tmp=Path(work)
        options={k:report[k] for k in ("duration","value","goal","then_value","then_duration","min_score") if k in report}
        proof=sweep(game,parent,report["control"],start=at,end=at,jobs=1,out=tmp/"proof",**options)
        fresh=proof["trials"][0]
        require(proof["source"]==report["source"] and fresh["input_sha256"]==row["input_sha256"]
                and fresh["result"]["result"]==row["result"]["result"] and
                fresh["result"]["score"]==row["result"]["score"] and fresh["matched"]==row["matched"] and
                fresh["result"]["hash"]==row["result"]["hash"],"Trial failed to reproduce")
        states=fresh["states_sha256"]
        require(row.get("states_sha256",states)==states,"Trial state hashes changed")
        if keep_checks:
            # A goal match alone can ignore every assertion on the parent case.
            verdict=fresh["result"]
            require(verdict["result"]==spec["expect"],"--keep-checks requires the parent outcome")
            failed=[r["tool"] for r in verdict.get("required",[]) if not r["passed"]]
            require(verdict["passed"],f"Parent checks failed: {verdict['missing'] + failed}")
            require(fresh["matched"],"--keep-checks requires a trial matching the search goal and score")
        copy_source(game.root,dest)
        require(inventory(dest)==files,"Source changed while copying")
        relative=f"takes/{case}.log"
        target=dest/relative
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as f:
            f.write((tmp/"proof"/take.name).read_bytes())
        data=read(dest/"auteur.json")
        # Retain simulation scope. Player observations belong to the old take.
        added={k:spec[k] for k in ("ticks","stage","measure","outcomes") if k in spec}
        added.update(inputs=relative,expect=fresh["result"]["result"])
        if keep_checks:
            added.update(guards)
        data["cases"][case]=added
        write_json(dest/"auteur.json",data)
        candidate=Project(dest,engine=game.engine)
        result,hashes,_=evidence.replay(candidate,case,tmp)
        require(result["passed"] and digest(tmp/"states")==states and
                result["score"]==fresh["result"]["score"],"New case failed to reproduce the trial")
        require(inventory(game.root)==files and digest(game.engine)==engine and read(metadata)==report and
                digest(take)==digest(target)==row["input_sha256"],"Source, engine or trial changed during import")
        save(candidate,"base")
        receipt=dict(case=case,parent=parent,start=at,engine=engine,source=report["source"],
                     inputs=row["input_sha256"],states=len(hashes),states_sha256=states,
                     matched=fresh["matched"],goal=report.get("goal"),result=result,passed=True)
        receipt["retained"]={k:v for k,v in guards.items() if k in added and added[k]==v}
        receipt["omitted"]={k:v for k,v in guards.items() if k not in receipt["retained"]}
        receipt["search_only"]={}
        if "min_score" in proof:
            receipt["min_score"]=proof["min_score"]
            receipt["search_only"]["min_score"]=proof["min_score"]
        write_json(dest/".auteur"/"trial.json",receipt)
    return dict(**receipt,project=str(out.absolute()))
