"""Find brief interruptions in recorded holds and test one change at a time."""
from pathlib import Path
import tempfile

from . import evidence
from .project import ENGINE, Project, copy_source, digest, inventory, require, version
from .trace import actions, fingerprint


def interruptions(rows, action, max_gap, start, end):
    pending, previous, found = {}, {}, []
    for picture, (level,local,raw) in enumerate(rows):
        if not local:
            pending.clear()
        if not picture:
            continue
        tick = picture-1
        for key in evidence.differences(previous,raw):
            player, control = key.split(":")
            if action and action not in (control,key):
                continue
            if key not in raw:
                if local:
                    pending[key] = (tick,previous[key])
            elif key in pending:
                begin, value = pending.pop(key)
                if start<=begin<tick<=end and value==raw[key] and tick-begin<=max_gap:
                    found.append(dict(level=level,player=int(player),action=control,value=value,
                                      start=begin,restored=tick,duration=tick-begin))
        previous=raw
    return sorted(found,key=lambda r:(r["duration"],r["start"],r["player"],r["action"]))


def inputs(rows, gap):
    """Emit the same raw actions except for the indicated missing samples."""
    key = f'{gap["player"]}:{gap["action"]}'
    for tick, (_,_,raw) in enumerate(rows[1:]):
        if gap["start"]<=tick<gap["restored"]:
            yield {**raw,key:gap["value"]}
        else:
            yield raw


def observed(table):
    with table.open() as stream:
        return [(d["level"],d["local"],actions(d["raw"])) for d in evidence.frames(stream,{})]


def probe(project, case, baseline=None, control=None, max_gap=3, budget=4, start=0, end=None):
    """Search observed gaps only. Never edit a recording or mark a result approved."""
    require(1<=budget<=8 and 1<=max_gap<=30,"Use budget 1–8 and max_gap 1–30")
    game, files = version(project.root,baseline) if baseline else (project,inventory(project.root))
    spec = game.cases[case]
    end = spec["ticks"]-1 if end is None else end
    require(0<=start<=end<spec["ticks"],"Choose a range inside the recorded input ticks")
    binary = digest(ENGINE)
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        copy_source(game.root,tmp/"game")
        require(inventory(tmp/"game")==files,"Source changed before replay")
        reference = Project(tmp/"game")
        take = reference.local(spec["inputs"])
        original = digest(take)
        original_report, states, _ = evidence.replay(reference,case,tmp)
        rows = observed(tmp/"trace")
        candidates = interruptions(rows,control,max_gap,start,end)
        trials = []
        for i,gap in enumerate(candidates[:budget]):
            path = tmp/str(i)
            path.mkdir()
            take.write_text("".join(evidence.input_changes(inputs(rows,gap))))
            result, hashes, _ = evidence.replay(reference,case,path)
            after = observed(path/"trace")
            require(all(raw==r[2] for raw,r in zip(inputs(rows,gap),after[1:],strict=True)),
                    "Trial controls differed outside the requested substitution")
            delta = [i for i,(a,b) in enumerate(zip(states,hashes,strict=True)) if a!=b]
            first = delta[0] if delta else None
            require(first is None or first>gap["start"],"Replay diverged before the trial input")
            trials.append(dict(change=gap,input_sha256=digest(take),first=first,different_states=len(delta),
                               result=result,restored_expectation=not original_report["passed"] and result["passed"]))
        require(inventory(game.root)==files and digest(ENGINE)==binary,"Source or engine changed during probe")
    return dict(case=case,baseline=baseline,source=fingerprint(files),engine=binary,input_sha256=original,
                control=original_report,search=dict(control=control,max_gap=max_gap,start=start,end=end,budget=budget),
                candidates=len(candidates),untested=max(0,len(candidates)-budget),trials=trials)
