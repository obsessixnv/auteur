"""Rehearse one player's action at different times on an unchanged game."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
import re
import shutil
import tempfile

from . import evidence
from .index import lines
from .probe import observed
from .project import ENGINE, Project, copy_source, destination, digest, inventory, require, write_json
from .trace import fingerprint


def sweep(game, case, control, start=None, end=None, step=1, duration=1, value=1,
          goal=None, jobs=2, out=None):
    spec = game.cases[case]
    require(re.fullmatch(r"[1-4]:[a-z0-9_]+",control), "Use PLAYER:ACTION, for example 2:brace")
    seat, action = control.split(":")
    bindings = {(row[2] if len(row)>2 else "1",row[1]) for _,row in lines(game.local("play.keys"))
                if len(row)>=2}
    require((seat,action) in bindings,"Choose a control bound in play.keys")
    require(start is not None and end is not None and 0<=start<=end and
            duration>=1 and end+duration<=spec["ticks"],"Choose a start, end and duration inside the take")
    require(step>=1 and 1<=jobs<=4 and -(2**31)<=value<2**31,"Invalid step, jobs or control value")
    times = range(start,end+1,step)
    require(len(times)<=32,"At most 32 trials. Shorten the range or increase step.")
    require(goal is None or re.fullmatch(r"[a-z0-9_]+",goal),"Choose a result name")
    if out is not None:
        require(not out.resolve().is_relative_to(game.root),"Export outside this game")
    binary, files = digest(ENGINE), inventory(game.root)
    with (destination(out) if out is not None else nullcontext()) as exported, tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        copy_source(game.root,tmp/"game")
        require(inventory(tmp/"game")==files,"Source changed before sweep")
        reference = Project(tmp/"game")
        original, states, _ = evidence.replay(reference,case,tmp)
        rows = observed(tmp/"trace")
        def run(tick):
            folder = tmp/str(tick)
            folder.mkdir()
            take = folder/"trial.log"
            def substitute():
                for index, (_,_,raw) in enumerate(rows[1:]):
                    if tick<=index<tick+duration:
                        raw = raw.copy()
                        if value:
                            raw[control] = value
                        else:
                            raw.pop(control,None)
                    yield raw
            take.write_text("".join(evidence.input_changes(substitute())))
            result, trial, _ = evidence.replay(reference,case,folder,inputs=take)
            captured = observed(folder/"trace")
            require(all(sample==row[2] for sample,row in zip(substitute(),captured[1:],strict=True)),
                    "Recorded actions differ outside the substitution")
            first = next((i for i,(l,r) in enumerate(zip(states,trial,strict=True)) if l!=r),None)
            edits = [i for i in range(tick,tick+duration) if rows[i+1][2].get(control,0)!=value]
            require(first is None or (edits and first>edits[0]),"State changed before the first changed sample")
            matched = result["result"]==goal if goal is not None else result["passed"]
            record = dict(start=tick,changed_samples=len(edits),first=first,matched=matched,
                          first_input=edits[0] if edits else None,
                          input_sha256=digest(take),result=result)
            if exported:
                record["file"]=f"tick-{tick}.log"
                shutil.copyfile(take,exported/record["file"])
            return record
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            trials=list(pool.map(run,times))
        require(inventory(game.root)==inventory(reference.root)==files and digest(ENGINE)==binary,
                "Source or engine changed during sweep")
        result=dict(case=case,source=fingerprint(files),engine=binary,input_sha256=files[spec["inputs"]],
                    control=control,original=original,goal=goal,start=start,end=end,step=step,
                    duration=duration,value=value,jobs=jobs,trials=trials,
                    matches=[t["start"] for t in trials if t["matched"]],
                    original_matched=original["result"]==goal if goal is not None else original["passed"])
        if exported:
            write_json(exported/"report.json",result)
        return result
