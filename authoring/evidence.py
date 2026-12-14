"""Small reports over deterministic replays, with no rendering or model calls."""
from pathlib import Path
import tempfile
import time

from .project import Project, copy_source, digest, inventory, require, version


def events(text):
    return [s for s in text.splitlines() if s.startswith(("exit ","checkpoint ","won ","lost "))]


def values(line):
    return dict(pair.split("=", 1) for pair in line.split("\t")[9].split())


def replay(game, key, work):
    spec = game.cases[key]
    ticks = spec["ticks"]
    stage = spec.get("stage")
    hashes = work/"states"
    trace = work/"trace"
    started = time.monotonic()
    args = ["--inputs",game.local(spec["inputs"]), "--ticks",str(ticks), "--hashes",hashes, "--trace",trace]
    if stage:
        args += ["--levels", game.local(stage+".levels")]
    log = game.run("run", args, stage, capture_output=True, text=True, timeout=300).stdout
    states = [line.split()[1] for line in hashes.read_text().splitlines()]
    require(len(states)==ticks+1, "Incomplete replay")
    with trace.open() as f:
        header = next(f).split("\t")
        require(header[9]=="values", "Unexpected trace format")
        peak = {}
        for row in f:
            fields = values(row)
            for field in spec.get("measure", []):
                if field in fields:
                    peak[field] = max(float(fields[field]),peak.get(field,float("-inf")))
    terminal = next((s.split()[1:] for s in log.splitlines() if s.startswith("outcome ")), [])
    expect = spec["expect"]
    verdict = terminal[0] if terminal else "unfinished"
    if not terminal:
        verdict = next((k for k in spec.get("outcomes",[]) if fields.get(k) == "1"), verdict)
    missing = [s for s in spec.get("require",[]) if not any(s in line for line in log.splitlines())]
    sounds = [s.split() for s in log.splitlines() if s.startswith("sound ")]
    result = dict(case=key, passed=verdict==expect and not missing, result=verdict,
                  score=int(terminal[1]) if terminal else None, missing=missing,
                  ticks=ticks, hash=states[-1], events=events(log), peaks=peak,
                  seconds=round(time.monotonic()-started,2))
    cues = [dict(picture=int(t), decision_tick=int(t)-1 if int(t)>0 else None, cue=cue)
            for _,t,cue,*_ in sounds]
    return result, states, cues


def check(project, key):
    with tempfile.TemporaryDirectory() as temp:
        return replay(project, key, Path(temp))[0]


def differences(old, new):
    return sorted(k for k in set(old)|set(new) if old.get(k)!=new.get(k))


def compare(game, baseline, key):
    old, files = version(game.root, baseline)
    now = inventory(game.root)
    spec = old.cases[key]
    require(spec == game.cases[key] and digest(game.local(spec["inputs"])) == files[spec["inputs"]],
            f"Case or input changed since {baseline}. Restore the take or choose a shared case.")
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        copy_source(game.root, tmp/"candidate")
        require(inventory(tmp/"candidate")==now, "Candidate changed while copying")
        candidate = Project(tmp/"candidate")
        a, ha, ca = replay(old, key, tmp)
        # Keep each side's trace long enough to show the first changed values.
        (tmp/"trace").rename(tmp/"before")
        (tmp/"states").unlink()
        b, hb, cb = replay(candidate, key, tmp)
        changed = [i for i,(l,r) in enumerate(zip(ha,hb,strict=True)) if l!=r]
        delta = {}
        preceding = None
        if changed:
            tick = changed[0]
            def sample(path):
                with path.open() as f:
                    return values(next(row for row in f if row.startswith(f"{tick}\t")))
            l,r = sample(tmp/"before"), sample(tmp/"trace")
            delta = {k:[l.get(k),r.get(k)] for k in differences(l,r)[:12]}
            for row in game.local(spec["inputs"]).read_text().splitlines():
                if row and row.split()[0].isdigit() and int(row.split()[0]) < tick:
                    preceding = row
        require(inventory(game.root)==now and inventory(old.root)==files, "Files changed during comparison")
        return dict(case=key, baseline=baseline, changed_files=differences(files,now),
                    input_sha256=files[spec["inputs"]], first=changed[0] if changed else None,
                    last=changed[-1] if changed else None, different_states=len(changed),
                    preceding_input=preceding, first_values=delta, before=a, after=b,
                    cues_before=[c for c in ca if c not in cb][:32],
                    cues_after=[c for c in cb if c not in ca][:32])
