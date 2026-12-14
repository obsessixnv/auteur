"""Replay the critic's 80 new control streams with the physical judges."""
from argparse import ArgumentParser
import math
from pathlib import Path
from random import Random
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2] / "summit"))
from courses import Trial, demand, geometry, observe, repeat, ROOT
from measure import stopped, support, turn

GROUPS = ("hold", "pad", "pause", "ascent")


def actions(group, seed):
    r = Random(seed)
    start = r.randint(0,30)
    if group == "ascent":
        stop = r.randint(876,928)
        on = r.randint(120,700)
        gap = r.randint(45,180)
        return [(start,"+forward"),(on,"-forward"),(on+gap,"+forward"),
                (stop+gap+48,"-forward")]
    stop = r.randint(330,366)
    side = r.choice(["left","right"])
    on = r.randint(25,180)
    r.randint(85,170)  # Drawn before the critic chose the interruption.
    if group == "hold":
        return [(start,"+forward"),(on,"+"+side),(stop,"-"+side),(stop,"-forward")]
    if group == "pause":
        gap = r.randint(5,70)
        return [(start,"+forward"),(on+95,"-forward"),(on+95+gap,"+forward"),
                (stop+90,"-forward")]
    assert group == "pad"
    return [(start,f"+throttle=-{r.randint(250,780)}"),(stop,"-throttle")]


def stage(root, group, seed):
    play = actions(group,seed)
    name = "ascent" if group=="ascent" else "sprint"
    where = root / group / str(seed)
    where.mkdir(parents=True)
    for file in ("game.world","game.director"):
        (where/file).write_bytes((ROOT/name/file).read_bytes())
    (where/"play.log").write_text("".join(f"{t} 1 {a}\n" for t,a in play))
    stop = play[-1][0]
    return Trial(name,seed,where,stop+190,play[0][0],stop,[],(0.,0.,0.))


def grade(group, trial, rows, stats, boards):
    demand(not int(stats["bad"]) and not int(stats["judges"]),
           f"fall {stats['bad']} judges {stats['judges']}")
    demand(float(stats["height"])>1.0 and float(stats["up"])>.8, "upright torso")
    demand(float(stats["torque"])<=1. and float(stats["anchor"])<.01, "motor or joint")
    rest = stopped(rows,trial.release+120,len(boards))
    if group == "hold":
        turn(trial,rows[-1])
    if group == "ascent":
        for side in ("left","right"):
            support(rows,side,4)
        top = boards[-1].low
        demand(all(abs(r[key]-top)<.02 for key in ["lsole","rsole"] for r in rows[-60:]),
               "missed crest")
    elif group == "pad":
        demand(rows[-1]["pz"]>1., "no response to partial throttle")
    else:
        demand(math.hypot(rows[-1]["px"],rows[-1]["pz"])>4., "no sustained travel")
    if group in ("pause","ascent"):
        resumed = actions(group,trial.seed)[2][0]
        demand(rows[-1]["pz"] - rows[resumed-1]["pz"]>.1, "did not resume")
    return rest


def check(root, group, jobs, fresh):
    first = (93221 if group=="ascent" else 91781) + (2841 if fresh else 0)
    cases = [stage(root,group,seed) for seed in range(first,first+20)]
    assert len({(c.path/"play.log").read_bytes() for c in cases})==20
    boards = geometry(cases[0].name)
    measured = observe(cases,jobs=jobs)
    replayed = repeat(cases,jobs=jobs)
    bad = []
    matched = 0
    for case in cases:
        rows, stats = measured[case.seed]
        report = (group,case.seed,case.ticks,stats["hash"],stats["trace"],
                  "min up",stats["up"],"chest",stats["height"],"torque",stats["torque"],
                  "anchor",stats["anchor"],"progress",round(rows[-1]["pz"],5))
        try:
            demand(replayed[case.seed]==(stats["hash"],stats["trace"]),"replay")
            matched += case.ticks+1
            rest = grade(group,case,rows,stats,boards)
            print(*report, rest, "pass",flush=True)
        except ValueError as err:
            print(*report,"FAIL",err,flush=True)
            bad.append(case.seed)
    print(group,len(cases)-len(bad),"of",len(cases),"held",matched,"states matched",bad,flush=True)
    return bad


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--group",choices=GROUPS)
    cli.add_argument("--jobs",type=int,default=3)
    cli.add_argument("--fresh",action="store_true")
    args=cli.parse_args()
    with tempfile.TemporaryDirectory(dir="target") as folder:
        bad=[s for group in ([args.group] if args.group else GROUPS)
             for s in check(Path(folder),group,args.jobs,args.fresh)]
        print("Misses",bad)
        sys.exit(bool(bad))
