"""Re-time controls at one observed change of level, then replay the proposal."""
from contextlib import nullcontext
from pathlib import Path
import tempfile

from . import evidence
from .project import ENGINE, Project, copy_source, destination, digest, inventory, require, version, write_json
from .trace import actions, fingerprint, recorded


def route(stream):
    inputs, exits = [], []
    for row in evidence.frames(stream,{}):
        if row["tick"]:
            inputs.append(actions(row["raw"]))
        if row["event"].startswith("exit "):
            exits.append(dict(picture=row["tick"],event=row["event"],stage=row["level"]))
    return inputs, exits


def retime(game, baseline, case, at, out=None):
    if out is not None:
        require(not out.resolve().is_relative_to(game.root),"Export outside this game")
    old, locked = version(game.root,baseline)
    spec = evidence.shared_case(old,locked,game,case,baseline)
    require(0 < at < spec["ticks"], "Choose a level exit before the end of the recording")
    files, engine = inventory(game.root), digest(ENGINE)
    with recorded(game,case,baseline) as (_,stream,source):
        original, path = route(stream)
    index = next((i for i,e in enumerate(path) if e["picture"]==at),None)
    require(index is not None, f"No exit at picture {at} in {baseline}")
    with recorded(game,case) as (_,stream,control):
        raw, observed = route(stream)
    require(original==raw and len(raw)==spec["ticks"],"Baseline and current raw inputs differ")
    require(source["stamp"]["source"]==fingerprint(locked) and control["stamp"]["source"]==fingerprint(files)
            and engine==control["stamp"]["engine"]==source["stamp"]["engine"],"Recording changed. Retry.")
    require([e["event"] for e in path[:index+1]]==[e["event"] for e in observed[:index+1]],
            "The route changed before the selected exit. Inspect the first different exit.")
    to = observed[index]["picture"]
    shift = to-at
    require(shift!=0,"The selected exit already occurs at the same picture")
    require(to<len(raw) and len(raw)+shift<=36000,"Shift would exceed the recording budget")
    if shift < 0:
        require(all(keys==raw[to-1] for keys in raw[to:at]),
                "An earlier exit would discard an input change. Record a new approach.")
    requested = raw[:min(at,to)]+[raw[at-1]]*max(0,shift)+raw[at:]
    with (destination(out) if out is not None else nullcontext()) as exported, tempfile.TemporaryDirectory() as work:
        root=Path(work)
        copy_source(game.root,root/"source")
        copy=Project(root/"source")
        require(inventory(copy.root)==files,"Game changed while preparing trial")
        # Only the temporary replay budget changes. The proposed log stays
        # separate so no original take or player progress can be overwritten.
        copy.cases[case]["ticks"]=len(requested)
        take = root/"take.log"
        take.write_text("".join(evidence.input_changes(requested)))
        result, _, _ = evidence.replay(copy,case,root,details=True,inputs=take)
        with (root/"trace").open() as stream:
            actual, trial = route(stream)
        require(requested==actual,"The proposed log did not reproduce its inputs")
        require(trial[:index+1]==observed[:index+1],"Changing the input timing disturbed the approach")
        same = [e["event"] for e in path]==[e["event"] for e in trial]
        def summary(r):
            return {k:r[k] for k in ("result","score","hash","passed","missing")}
        data=dict(case=case,baseline=baseline,source=fingerprint(files),previous=fingerprint(locked),
                  engine=engine,input_sha256=files[spec["inputs"]],proposed_sha256=digest(take),
                  anchor=path[index],destination=to,shift=shift,ticks=len(requested),
                  original=summary(source["result"]),unchanged=summary(control["result"]),
                  proposed=summary(result),exits=trial,same_route=same,
                  passed=source["result"]["passed"] and result["passed"] and same)
        require(inventory(game.root)==files and inventory(old.root)==locked and digest(ENGINE)==engine,
                "Source or engine changed during rehearsal")
        if exported:
            (exported/"take.log").write_bytes(take.read_bytes())
            write_json(exported/"report.json",data)
        return data
