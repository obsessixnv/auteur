"""Rehearse an upgrade with earned, disposable saves and recorded controls."""
from pathlib import Path
import subprocess
import tempfile

from . import evidence
from .delivery import divergence, suffix
from .index import lines
from .project import ENGINE, Project, copy_source, digest, inventory, require, version
from .trace import fingerprint


def run_slot(game, folder, kind, ticks, inputs, slot):
    path = folder / (kind+".hashes")
    game.run("run", ["--inputs",inputs,"--ticks",str(ticks),"--hashes",path,"--progress",slot],
             capture_output=True, text=True, timeout=300)
    records = [row.split() for row in path.read_text().splitlines()]
    require(len(records)==ticks+1, "Incomplete progress replay")
    return [(int(t), h) for t,h in records]


def prepare(root, game, files, case, at):
    copy_source(game.root, root/"game")
    candidate = Project(root/"game")
    require(inventory(candidate.root)==files, "Source changed during copy")
    spec = candidate.cases[case]
    report, hashes, _ = evidence.replay(candidate, case, root)
    carries = sorted(fields[1] for _,fields in lines(candidate.local("game.levels")) if fields[0]=="carry")
    prefix = []
    rest = root/"rest.log"
    with (root/"trace").open() as stream:
        for row in evidence.frames(stream, {}):
            prefix.append(row["raw"])
            if row["tick"]==at:
                break
        rest.write_text("".join(suffix(stream,at)))
    summary = dict(source=fingerprint(files), inputs=files[spec["inputs"]],
                   stage=row["level"], local=row["local"], event=row["event"], hash=row["hash"],
                   carried={k:row["values"].get(k) for k in carries},
                   result=report["result"], score=report["score"], passed=report["passed"])
    return candidate, list(enumerate(hashes)), prefix, summary


def earn(game, expected, folder, case, at):
    slot = folder/"earned.save"
    log = game.local(game.cases[case]["inputs"])
    got = run_slot(game,folder,"prefix",at,log,slot)
    require(slot.is_file() and not divergence(expected[:at+1],got), "Could not reproduce the save point")
    return slot


def resume(game, expected, folder, at, slot, kind):
    test = folder/(kind+".save")
    test.write_bytes(slot.read_bytes())
    got = run_slot(game,folder,kind,len(expected)-at-1,folder/"rest.log",test)
    first = divergence(expected[at:],got)
    return dict(passed=first is None, states=len(got), first=first)


def checkpoint(project, baseline, case, at):
    old, locked = version(project.root, baseline)
    for game in [old,project]:
        spec = game.cases[case]
        require(not spec.get("stage") and 0 < at < spec["ticks"],
                "Choose a checkpoint or exit before the end of both campaign recordings")
    active, binary = inventory(project.root), digest(ENGINE)
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp)/"prior", Path(tmp)/"current"
        previous, left, raw, before = prepare(a,old,locked,case,at)
        require(before["event"].startswith(("exit ","checkpoint ")),
                f"Picture {at} is not a checkpoint or exit in {baseline}")
        current, right, incoming, after = prepare(b,project,active,case,at)
        mismatch = next((i-1 for i,(l,r) in enumerate(zip(raw,incoming,strict=True)) if l!=r),None)
        require(mismatch is None, f"Input changed at tick {mismatch} before the save. Use the same approach.")
        original = earn(previous,left,a,case,at)
        control = resume(previous,left,a,at,original,"control")
        require(control["passed"], "Original save failed its own replay")
        try:
            direct = resume(current,right,b,at,original,"direct")
        except subprocess.CalledProcessError as e:
            reason = e.stderr.strip().removeprefix("eng: ")
            if reason not in ("progress belongs to a different game or revision",
                              "progress does not replay to the recorded checkpoint") and not reason.startswith(
                                  "progress replay differs at tick "):
                raise
            direct = dict(passed=False, rejected=reason)
        changes = [k for k in ("stage","local","event","carried") if before[k]!=after[k]]
        rebuilt = None
        if not changes:
            fresh = earn(current,right,b,case,at)
            rebuilt = dict(sha256=digest(fresh), **resume(current,right,b,at,fresh,"replayed"))
        require(inventory(old.root)==inventory(previous.root)==locked and
                inventory(project.root)==inventory(current.root)==active and digest(ENGINE)==binary,
                "Source or engine changed during checkpoint test")
        return dict(case=case,baseline=baseline,at=at,engine=binary,before=before,after=after,
                    original=dict(sha256=digest(original), **control),direct=direct,replayed=rebuilt,
                    changed=changes, first=divergence(left[:at+1],right[:at+1]),
                    passed=bool(before["passed"] and after["passed"] and direct["passed"]
                                and rebuilt and rebuilt["passed"]))
