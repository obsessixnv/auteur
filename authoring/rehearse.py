"""Rehearse narrowly scoped source replacements against unmodified recordings."""
from functools import cache
from pathlib import Path
import shutil
import subprocess
import tempfile

from . import evidence, story, toolkit, trials
from .project import (Project, copy_source, destination, digest, inventory, require,
                      save, version, write_json)
from .trace import fingerprint


MAX_EDITS = 8
MAX_LENGTH = 4096
FIELDS = ("file", "before", "after")
SCHEMA = dict(type="object", required=["source", "edits"], additionalProperties=False,
              properties=dict(source=dict(type="string", description="Current source digest from source"),
                              edits=dict(type="array", minItems=1, maxItems=MAX_EDITS,
                                         items=dict(type="object", required=list(FIELDS),
                                                    additionalProperties=False, properties={
                                                        k:dict(type="string", maxLength=MAX_LENGTH) for k in FIELDS}))))


def replace(game, edits):
    """Match every edit against the same original, before writing any file."""
    allowed = {p.relative_to(game.root).as_posix() for p in game.sources}
    allowed.update(story.script(game,stage)["bank"] for stage in story.stories(game))
    allowed.difference_update(spec["inputs"] for spec in game.cases.values())
    originals, spans = {}, {}
    for edit in edits:
        require(isinstance(edit,dict) and set(edit)==set(FIELDS) and
                all(isinstance(s,str) and len(s)<=MAX_LENGTH for s in edit.values()),
                f"Use file, before and after strings of at most {MAX_LENGTH} characters")
        file, old, new = (edit[k] for k in FIELDS)
        require(file in allowed and game.local(file).relative_to(game.root).as_posix()==file,
                "Edit only enabled TypeScript sources or dialogue string banks")
        require(old and old!=new, "Supply a nonempty original and a different replacement")
        if file not in originals:
            originals[file] = game.local(file).read_bytes().decode("utf-8")
        text = originals[file]
        first = text.find(old)
        require(first>=0 and text.find(old,first+1)<0, f"Expected exactly one match in {file}")
        spans.setdefault(file,[]).append((first,first+len(old),new))
    changed = {}
    for file, group in spans.items():
        text = originals[file]
        boundary = len(text)
        for start,end,new in sorted(group,reverse=True):
            require(end<=boundary, f"Overlapping edits in {file}")
            text = text[:start]+new+text[end:]
            boundary = start
        require(text!=originals[file], f"Edits cancel out in {file}")
        changed[file] = text
    for file,text in changed.items():
        game.local(file).write_bytes(text.encode("utf-8"))


def verdict(before, after):
    if before["passed"]:
        return "stable" if after["passed"] else "regressed"
    return "repaired" if after["passed"] else "still_failing"


def case_summary(row):
    if "error" in row:
        return dict(case=row["case"], verdict="error", error=row["error"])
    def brief(side):
        return {k:row[side][k] for k in ("passed","result","score","missing","required") if k in row[side]}
    report = dict(case=row["case"], verdict=verdict(row["before"],row["after"]),
                  before=brief("before"),after=brief("after"),input_sha256=row["input_sha256"],
                  first=row["first"], different_states=row["different_states"],
                  presentation={k:v["picture"] for k,v in row["first_presentation"].items()})
    sound = row["first_presentation"].get("sounds")
    if sound:
        # The ordered first change also catches a reorder of identical
        # multisets. Examples separately expose later, retimed onsets.
        def sequence(side):
            items = list(evidence.cues(sound[side]))
            return dict(cues=items[:8], truncated=len(items)>8)
        report["first_sound_change"] = dict(picture=sound["picture"],
            before=sequence("before"), after=sequence("after"),
            removed_examples=row["cues_before"][:4], added_examples=row["cues_after"][:4])
    return report


def check_result(key, case, before, after):
    def brief(report):
        return dict(passed=report["passed"], observations=[
            dict(passed=c["passed"], observed=c["observed"], pictures=c["pictures"]) for c in report["checks"]])
    return dict(check=key,case=case,verdict=verdict(before,after),before=brief(before),after=brief(after))


def check_summary(previous, candidate, key, paths=None):
    def measure(game):
        if paths is None:
            return toolkit.run_tool(game,key)
        index,path = paths[game]
        data = toolkit.prepare(index,key,spec)
        with path.open() as stream:
            return toolkit.measure(game,case,spec,data,stream)
    spec = toolkit.catalog(candidate)[key]
    case = spec["case"]
    try:
        return check_result(key,case,measure(previous),measure(candidate))
    except subprocess.CalledProcessError as e:
        error = (e.stderr or str(e))[-1200:]
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired) as e:
        error = str(e)[:1200]
    return dict(check=key,case=case,verdict="error",error=error)


def checked_batch(candidate, cases, jobs, tools, history=None):
    """Observe checks on the batch's verified copies. Keep no traces across proposals."""
    if not tools and history is None:
        return trials.batch(candidate,cases,jobs,baseline="base")
    catalog = toolkit.catalog(candidate)
    by_case = {}
    for key in tools:
        by_case.setdefault(catalog[key]["case"],[]).append(key)
    index = cache(toolkit.Index)

    def compare(before,after,case):
        if case not in by_case:
            return evidence.pair(before,after,case,history=history)
        # A requirement can follow many takes. An explicit tool uses only its default case.
        required = after.required.get(case,{})
        pending = [key for key in by_case[case] if key not in required]
        def observe(left,right):
            paths = {before:(index(before),left),after:(index(after),right)}
            return [check_summary(before,after,key,paths) for key in pending]
        try:
            row = evidence.pair(before,after,case,observe=observe if pending else None,history=history)
        except (OSError,ValueError,KeyError,subprocess.SubprocessError):
            # A failed detailed trace must not fail the ordinary comparison.
            # Unobserved tools, including checks on unselected cases, run separately.
            if not pending:
                raise
            row = evidence.pair(before,after,case,history=history)
        if required:
            earlier = {r["tool"]:r for r in row["before"]["required"]}
            for report in row["after"]["required"]:
                key = report["tool"]
                if key in by_case[case]:
                    row.setdefault("observations",[]).append(check_result(key,case,earlier[key],report))
        return row

    return trials._batch(candidate,cases,jobs,"base",compare)


def validated_edits(proposal, files):
    require(isinstance(proposal,dict) and set(proposal)=={"source","edits"} and
            isinstance(proposal["edits"],list) and 1<=len(proposal["edits"])<=MAX_EDITS,
            f"Supply a source digest and 1–{MAX_EDITS} edits")
    require(fingerprint(files)==proposal["source"], "Stale proposal. Read the current source and retry.")
    return proposal["edits"]


def rehearse(game, proposal, cases="*", checks=None, jobs=2, out=None, history=None, view="full"):
    require(view in ("brief","full"),"Use view brief or full")
    engine = digest(game.engine)
    files = inventory(game.root)
    edits = validated_edits(proposal,files)
    if out is not None:
        require(not out.exists() and not out.resolve().is_relative_to(game.root),
                "Choose a new directory outside the project")
    tools = [] if checks is None else [k.strip() for k in checks.split(",")]
    require(len(tools)<=8 and len(set(tools))==len(tools) and set(tools)<=toolkit.catalog(game).keys(),
            "Choose up to eight distinct checks from tools, e.g. tides.warning")
    if history is not None:
        require(isinstance(history,str) and 0<len(history)<=128 and not any(c.isspace() for c in history),
                "Use one value name for --history")
    selected=trials.select(game,cases)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)/"candidate"
        copy_source(game.root,path)
        require(inventory(path)==files, "Source changed while copying")
        candidate = Project(path)
        save(candidate,"base")
        replace(candidate,edits)
        candidate = Project(path)
        batch = checked_batch(candidate,cases,jobs,tools,history)
        original, _ = version(path,"base")
        routes = [case_summary(row) for row in batch["reports"]]
        reports = {r["check"]:r for row in batch["reports"] for r in row.get("observations",[])}
        tests = [reports[k] if k in reports else check_summary(original,candidate,k) for k in tools]
        failures = [r.get("check",r["case"]) for r in routes+tests if r["verdict"] not in ("stable","repaired")]
        result = dict(passed=not failures, failed=failures, engine=engine, source=batch["previous"],
                      untested=batch["untested"],candidate=batch["source"], changed_files=batch["changed_files"])
        if history is not None:
            results=[]
            for row in batch["reports"]:
                if "error" in row:
                    results.append(dict(case=row["case"],error=row["error"]))
                else:
                    results.append(dict(case=row["case"],before=row["before"]["history"],after=row["after"]["history"]))
            result["history"]=dict(key=history,cases=results,
                scope="Before is the current project. After is the proposal. Latest eight changes per side. "
                      "Null means absent. Pictures refer to each recording.")
        omitted=[k for k in game.cases if k not in selected]
        result["unselected_cases"]=dict(count=len(omitted),names=omitted[:64],truncated=len(omitted)>64)
        result.update(cases=routes,checks=tests)
        if all(r.get("different_states")==0 and not r["presentation"] and r["before"]==r["after"]
               for r in routes) and all("before" in t and t["before"]==t["after"] for t in tests):
            result["next_test"] = dict(
                reason="No change observed on the selected recordings. They may miss the edited behavior.",
                suggestion="Try challenge with the same proposal, one case and 2–8 alternative actions "
                           "for one player. It compares both versions with the same single press changed.")
            if "play.keys" in files:
                bindings = sorted(evidence.bound_actions(candidate))
                result["next_test"].update(controls=bindings[:32],truncated=len(bindings)>32)
        require(inventory(game.root)==files==inventory(original.root) and
                fingerprint(inventory(path))==batch["source"] and digest(game.engine)==engine==batch["engine"],
                "Source or engine changed during rehearsal")
        if out is not None and not any(r["verdict"]=="error" for r in routes+tests):
            with destination(out) as dest:
                copy_source(path,dest)
                copy_source(original.root,dest/".auteur/versions/base/game")
                shutil.copyfile(original.root.parent/"lock.json",dest/".auteur/versions/base/lock.json")
                require(version(dest,"base")[1]==files and fingerprint(inventory(dest))==batch["source"],
                        "Source changed while exporting the rehearsal")
                write_json(dest/".auteur"/"proposal.json",proposal)
                write_json(dest/".auteur"/"rehearsal.json",result)
            result["project"] = str(out.absolute())
        if view=="brief":
            from .rehearsal_view import brief_report
            return brief_report(result)
        return result
