"""Stop and resume the same ascent after 3..17 steps, for 1..5 full periods.

Run at repository root after building eng and the summit example. Run
the observer and the CLI independently, matching the full trace and final state.
"""
import argparse
from itertools import groupby
import math
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path("docs/milestones/night-5/summit").resolve()))
import courses
from courses import Trial, demand, geometry, observe, repeat
from measure import stopped, support
from plant import rest_motion


def stage(where, step, periods):
    key = 10*step + periods
    folder = where / str(key)
    folder.mkdir()
    for name in ("game.world", "game.director"):
        (folder/name).write_bytes((courses.ROOT/"ascent"/name).read_bytes())
    off = 35 + 48*step
    on = off + 48*periods
    release = 938 + 48*periods
    (folder/"play.log").write_text(
        f"0 1 +forward\n{off} 1 -forward\n{on} 1 +forward\n{release} 1 -forward\n")
    trial = Trial("ascent", key, folder, release+190, 0, release, [], (0.,0.,0.))
    return trial, off, on


def grade(case, off, on, rows, stats, boards):
    demand(len(rows)==case.ticks==int(stats['ticks']), "incomplete run")
    demand(all(r["t"]==i and all(map(math.isfinite,r.values()))
               for i,r in enumerate(rows,1)), "nonfinite or missing data")
    demand(rows[-1]["goals"]>0 and not int(stats["bad"]) and not int(stats["judges"]),
           "missing motor goals, fall or judge failure")
    demand(float(stats["height"])>1.0 and float(stats["up"])>.8, "upright torso")
    demand(float(stats["torque"])<=1. and float(stats["anchor"])<.01, "motor or joint")
    demand(int(stats['air'])==0 and all(r['left'] or r['right'] for r in rows),
           "lost all support")
    demand(rows[-1]['pz']-rows[on-1]['pz']>.1, "did not resume")
    facts = []
    for side in ('left','right'):
        support(rows, side, 4)
        contacts = [r for r in rows if r[side]]
        demand([k for k,_ in groupby(r[side] for r in contacts)]==[1,2,3,4],
               f"out of order {side}")
        low = next(r for r in reversed(contacts) if r[side]==1)
        high = next(r for r in contacts if r[side]==2)
        sole, z = side[0]+'sole', side[0]+'z'
        step = high[sole] - low[sole]
        demand(high['t']-low['t']>2 and .28<=step<=.32, f"{side} step {step}")
        ramp = [r[z] for r in contacts if r[side]==3]
        distance = ramp[-1]-ramp[0]
        demand(distance>=1, f"{side} ramp {distance}")
        for i,b in enumerate(boards,1):
            count = sum(r[side]==i and b.start+.07<r[z]<b.end-.07 for r in contacts)
            demand(count>=8, f"{side} brief contact {i} {count}")
        demand(all(abs(r[sole]-boards[-1].low)<.02 for r in rows[-60:]), "missed crest")
        facts.append(f"{side} step {step:.5f} ramp {distance:.5f}")
    if on-off>=180:
        pause = rows[off+119:on]
        demand(all(r['left'] and r['right'] for r in pause), "unsupported pause")
        peak, drift = rest_motion(pause)
        facts.append(f"pause speed {peak:.5f} drift {drift:.5f}")
    return " ".join(facts + [stopped(rows, case.release+120, 4)])


def check(scratch, jobs):
    cases = [stage(scratch,step,p) for step in range(3,18) for p in range(1,6)]
    assert len({(c.path/"play.log").read_bytes() for c,_,_ in cases})==75
    boards = geometry("ascent")
    failed, states = [], 0
    for i in range(0,len(cases),jobs):
        batch = cases[i:i+jobs]
        trials = [case for case,_,_ in batch]
        data = observe(trials,jobs=jobs)
        replay = repeat(trials,jobs)
        for case, off, on in batch:
            rows, stats = data[case.seed]
            try:
                demand(replay[case.seed]==(stats["hash"],stats["trace"]), "replay")
                states += case.ticks+1
                result = grade(case, off, on, rows, stats, boards)
                print(case.seed, off, on, stats["hash"], stats["trace"], result, "pass",flush=True)
            except ValueError as err:
                failed.append(case.seed)
                print(case.seed, off, on, "FAIL", err,flush=True)
    print("grid",len(cases)-len(failed),"of",len(cases),"misses",failed,
          "states in matching traces",states)
    return bool(failed)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",default=3,type=int,choices=range(1,4))
    cli.add_argument("--scratch",type=Path,default=Path("target"))
    args=cli.parse_args()
    courses.ROOT = courses.ROOT.resolve()
    courses.BODY = courses.BODY.resolve()
    courses.ENG = courses.ENG.resolve()
    courses.PROBE = courses.PROBE.resolve()
    with tempfile.TemporaryDirectory(dir=args.scratch.resolve()) as folder:
        os.chdir(folder)
        Path("target").mkdir()
        sys.exit(check(Path(folder),args.jobs))
