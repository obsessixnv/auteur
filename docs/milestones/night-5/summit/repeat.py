"""Two separate jump requests on the same body, with no reset or snapshot."""
from dataclasses import replace
from pathlib import Path
import math
import random
import tempfile
from courses import stage, observe, repeat, geometry, demand
from measure import airborne, gap, runs
from plant import rest_motion


def double(seed, root):
    c = stage("gap", seed, root)
    rng = random.Random(seed)
    again = c.start + rng.randint(184,299)
    let_go = again + rng.randint(1,38)
    with (c.path/"play.log").open("a") as out:
        print(f"{again} 1 +jump\n{let_go} 1 -jump", file=out)
    return replace(c, release=again, ticks=again+260)


def check(c, observation, match, boards):
    rows, stats = observation
    demand(match==(stats["hash"], stats["trace"]), "independent replay")
    demand(not int(stats["bad"]) and not int(stats["judges"]), "fell")
    demand(float(stats["torque"])<=1. and float(stats["anchor"])<.01,
           f"motor {stats['torque']} joint separation {stats['anchor']}")
    demand(float(stats["height"])>1 and float(stats["up"])>.8, "upright torso")
    first = gap(c, rows[:c.release], boards, None)
    air = [g for g in runs(rows[c.release:],airborne) if len(g)>=5]
    demand(len(air)==1, "second press did not produce one jump")
    span = air[0]
    take, land = int(span[0]["t"])-2, int(span[-1]["t"])
    clearance = max(min(r['lsole'], r['rsole']) for r in span)
    travel = rows[land]["cz"] - rows[take]["cz"]
    demand(rows[take]["cvy"]>.25 and travel>.30 and clearance>.03, "short flight")
    rest = rows[-61:]
    demand(all(r["left"]==r["right"]==2 for r in rest), "unsupported stop")
    speed = drift = 0.
    for x,z,vx,vz in [('px','pz','vx','vz'),('chest_x','chest_z','chest_vx','chest_vz')]:
        speed = max(speed,max(math.hypot(r[vx],r[vz]) for r in rest))
        drift = max(drift,max(math.hypot(r[x]-rest[0][x],r[z]-rest[0][z]) for r in rest))
    demand(speed<.15 and drift<.05, f"stop {speed:.5f} drift {drift:.5f}")
    peak3,drift3 = rest_motion(rest)
    return (f"speed3 {peak3:.5f} drift3 {drift3:.5f} {first} again {c.release} unsupported {len(span)} travelled {travel:.5f} "
            f"clearance {clearance:.5f} stop {speed:.5f} drift {drift:.5f} anchor {stats['anchor']}")


def main():
    boards = geometry("gap")
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        trials = [double(seed, Path(tmp)) for seed in range(65401,65421)]
        data = observe(trials)
        checks = repeat(trials,4)
        failed = []
        for c in trials:
            try:
                result = check(c,data[c.seed],checks[c.seed],boards)
                print(c.seed, *checks[c.seed], result, "pass")
            except ValueError as e:
                failed.append(c.seed)
                print(c.seed, *checks[c.seed], "FAIL", e)
        print(len(trials)-len(failed), "of", len(trials), "misses", failed)
        if failed:
            raise SystemExit(1)


if __name__=="__main__":
    main()
