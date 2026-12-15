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
from .project import ENGINE, Project, copy_source, destination, digest, inventory, require, write_json
from .trace import fingerprint


def sweep(game, case, control, start=None, end=None, step=1, duration=1, value=1,
          goal=None, jobs=2, out=None, then_value=None, then_duration=None):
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
            matched = result["result"]==goal if goal is not None else result["passed"]
            record = dict(start=tick,changed_samples=len(edits),changed_by_control=counts,first=first,matched=matched,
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
        if then_value is not None:
            result.update(then_value=then_value,then_duration=then_duration)
        if exported:
            write_json(exported/"report.json",result)
        return result
