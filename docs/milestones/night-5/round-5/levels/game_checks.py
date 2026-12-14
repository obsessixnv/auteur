"""Measure the physical choices on each bridge in isolation with eng live."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess

from game import GAME, ROUTES, log, sections
from course import RADIUS, WIDTH

ENG = Path(os.environ.get("ENG", "target/release/eng")).resolve()
SEEDS = range(20)
BUDGET = 900


def trial(path, route, events, expect):
    """Use the same commands and observation budget for every control variant."""
    path.write_text(log(sorted(events)))
    run = subprocess.run(
        [ENG, "live", GAME/(route.name+".world"), "--rules", GAME/"rules", "--inputs", path],
        input=f"step {BUDGET}\nstatus\nbody 1\nquit\n", timeout=30, text=True, capture_output=True,
    )
    text = run.stdout
    path.with_suffix(".txt").write_text(text + run.stderr)
    assert run.returncode == 0 and f"ok tick {BUDGET} " in text, path
    assert "error " not in text and "clipped " not in text, path
    state = dict(re.findall(r"^value (\w+) (\S+)$", text, re.M))
    x, y, z = map(float, re.search(r"^position \[(.*)\]", text, re.M).group(1).split(","))
    stamps = [int(t)+1 for t in re.findall(r"^sound (\d+) stamp$", text, re.M)]
    assert int(state["stamped"]) == len(stamps) <= 1, path
    assert int(state["bells"]) == text.count(" bell\n") <= len(route.bells), path
    assert int(state["delivered"]) == int(state["mail"]) == int(expect == "delivery"), path
    if expect == "delivery":
        assert stamps and "outcome lost" not in text, path
        assert ("outcome won" in text) == (route == ROUTES[-1]), path
    elif expect == "missed":
        # A miss counts only if the capsule actually rests on the green tile.
        assert not stamps and "outcome " not in text and "GO BACK FOR BLUE" in text, path
        assert abs(z+route.goal) < 1 and abs(x-route.x(route.goal)) < WIDTH/2, path
        assert abs(y-RADIUS) <= .01, path
    elif expect == "idle":
        assert not stamps and "outcome " not in text and abs(x)+abs(z) < .01, path
    elif expect == "fall":
        assert "outcome lost" in text and y < -1.8, path
    else:
        raise ValueError(expect)
    return stamps


def interrupt(events, at, duration):
    """Let go of all controls, then resume after the interruption."""
    held = set()
    changed = []
    for t, action in events:
        if t < at:
            changed.append((t, action))
            if action.startswith("+"):
                held.add(action[1:])
            else:
                held.remove(action[1:])
        else:
            changed.append((t+duration, action))
    for key in sorted(held):
        changed.extend([(at, "-"+key), (at+duration, "+"+key)])
    return changed


def backtrack(route, skipped, checkpoint):
    """Land, brake, reverse through the missed stamp and approach the bend again."""
    stop = checkpoint + 42
    events = interrupt(skipped, stop, 120)
    # The next span turns east in Gorge and west in Summit. Steer back
    # towards the gate before trying to reverse between the posts.
    events.extend([(stop+18, "+down"), (stop+60, "-down")])
    if route.name == "gorge":
        events.extend([(stop+18, "+left"), (stop+60, "-left")])
    if route.name == "summit":
        events.extend([(stop+18, "+right"), (stop+43, "-right"),
                       (stop+78, "+left"), (stop+103, "-left")])
    # Drive forwards again after braking. Allow extra travel at the finish
    # because a glancing blow against a flagpost can cost forward speed.
    result = []
    for t, action in events:
        if t == stop+120 and (action == "+up" or route.name == "gorge" and action == "+right"):
            t -= 42
        if t > stop and action == "-up":
            t += 18
        result.append((t, action))
    return result


def probe(root, seed):
    counts = Counter()
    for route, (name, _, keys) in zip(ROUTES, sections(seed), strict=True):
        assert route.name == name

        def run(case, events, expect):
            result = trial(root/f"{seed:02}-{name}-{case}.log", route, events, expect)
            counts[case] += 1
            return result

        stamp, = run("clean", keys, "delivery")
        run("brake", interrupt(keys, stamp, 120), "delivery")
        skipped = sorted(keys + [(stamp-14, "+jump"), (stamp-5, "-jump")])
        run("skip", skipped, "missed")
        recovered, = run("reverse", backtrack(route, skipped, stamp), "delivery")
        assert recovered > stamp+60, (seed, name, stamp, recovered)
        if route.gaps:
            run("no_jump", [(t, a) for t, a in keys if a[1:] != "jump"], "fall")
        if seed == 0:
            run("straight", [(t, a) for t, a in keys if a[1:] == "up"], "fall")
            run("idle", [], "idle")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    totals = Counter()
    with ThreadPoolExecutor(args.jobs) as pool:
        for i, result in enumerate(pool.map(lambda seed: probe(args.out, seed), SEEDS)):
            print(i, dict(result), flush=True)
            totals.update(result)
    assert totals == Counter(clean=60, brake=60, skip=60, reverse=60, no_jump=40, straight=3, idle=3)
    print(totals.total(), "passed", dict(totals))


if __name__ == "__main__":
    main()
