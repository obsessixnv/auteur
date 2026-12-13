"""Measure the actual body after short commands and near the stick dead zone.

Run from the root with python3 -B docs/milestones/night-5/helm/critic/check.py.
These inputs retain the original timing even if the walking cadence changes.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import tempfile


ENG = Path(os.environ.get("ENG", "target/debug/eng"))
SCENE = Path(os.environ.get("HELM_SCENE", "scenes/body/helm"))
OUT = Path(os.environ.get("HELM_RUN", "target/helm-critic"))
# The original planner first committed at tick 45 and the swing began at 59.
# Test both boundaries, including a one-tick timing change at each.
DECISIONS = (45, 59)
PERIOD = 34


def sample(label, inputs, ticks, bodies=(12,)):
    log = OUT / f"{label}.log"
    log.write_text(inputs)
    commands = []
    previous = 0
    for tick in ticks:
        if tick > previous:
            commands.append(f"step {tick-previous}")
        commands.extend(f"body {part}" for part in bodies)
        previous = tick
    commands.append("quit")
    result = subprocess.run(
        [ENG, "live", SCENE / "game.world", "--rules", SCENE / "rules", "--inputs", log],
        input="\n".join(commands) + "\n", text=True, capture_output=True, timeout=180)
    if result.returncode:
        raise RuntimeError(f"{label} exited {result.returncode} {result.stderr}")
    rows = re.findall(r"^position (.*)\nrotation (.*)\nvelocity (.*)\nangular_velocity .*\n"
                      r"ok tick (\d+) hash ([0-9a-f]{16})$", result.stdout, re.M)
    expected = ((t, part) for t in ticks for part in bodies)
    data = {}
    for (tick, part), (pos, rot, vel, seen, digest) in zip(expected, rows, strict=True):
        if int(seen) != tick:
            raise ValueError(f"{label} measured tick {seen}, expected {tick}")
        p, q, v = map(json.loads, (pos, rot, vel))
        if not all(map(math.isfinite, p + q + v)):
            raise ValueError(f"{label} nonfinite measurements at {tick}")
        x, y, z, w = q
        heading = math.atan2(2*(x*z + w*y), 1 - 2*(x*x + y*y))
        data[tick, part] = (p[0], p[2]), heading, math.hypot(v[0], v[2]), digest
    return data


def commands(seed, shift):
    """Ten releases per stream, including taps after a reversal or a turn."""
    rng = random.Random(seed)
    options = ["forward", "back", "forward left", "forward right", "back left",
               "back right", "left", "right", "forward slow", "back left slow"]
    tick = DECISIONS[0] + 1 + shift + PERIOD*rng.randint(2, 5)
    lines, stops = [], []
    for _ in range(10):
        first = rng.choice(options + [""]*4).split()
        second = rng.choice(options).split()
        begin = max(shift, tick-rng.randint(38, 130))
        release = tick + rng.randint(1, 5)
        if first:
            lines.append(f"{begin} 1 +" + " +".join(first))
        # Keep the original repeat event when a random hold was reasserted.
        if first == second:
            first = []
        change = ["-" + k for k in first if k not in second]
        change += ["+" + k for k in second if k not in first]
        lines.append(f"{tick} 1 " + " ".join(change))
        lines.append(f"{release} 1 -" + " -".join(second))
        stops.append(release)
        tick += PERIOD*rng.randint(10, 11)
    return "\n".join(lines) + "\n", stops


def stop(label, inputs, releases):
    # Observe the whole rest after the two-second allowance. The state
    # at the next press precedes processing its input. Include 140 idle
    # samples after settling at the end of each recording.
    events = [int(line.split()[0]) for line in inputs.splitlines()]
    windows = []
    for release in releases:
        until = next((t for t in events if t > release), release + 260)
        if until - release < 180:
            raise ValueError(f"{label} short rest from {release} to {until}")
        windows.append((release + 120, until))
    ticks = [t for start, end in windows for t in range(start, end+1)]
    rows = sample(label, inputs, ticks, (10, 12))
    records = []
    for start, end in windows:
        times = range(start+1, end+1)
        drift = max((math.dist(rows[start, b][0], rows[t, b][0]), t, b)
                    for t in times for b in (10, 12))
        speed = max((rows[t, b][2], t, b) for t in times for b in (10, 12))
        records.append((drift, speed, start-120))
    failed = sum(d[0] >= .05 or v[0] >= .15 for d, v, _ in records)
    (d, tick, body), _, release = max(records)
    peak, ts, part = max(row[1] for row in records)
    return failed == 0, (f"{label} stops {len(records)-failed}/{len(records)} "
                         f"speed {peak:.6f} tick {ts} body {part} "
                         f"drift {d:.6f} release {release} tick {tick} body {body} "
                         f"hash {rows[tick, body][3]}")


def change(label, inputs, start, end):
    rows = sample(label, inputs, [start, end+180])
    (a, h1, _, _), (b, h2, _, _) = rows[start, 12], rows[end+180, 12]
    angle = math.degrees(math.atan2(math.sin(h2-h1), math.cos(h2-h1)))
    return math.dist(a, b), b[1]-a[1], angle


def taps(seed, boundary):
    rng = random.Random(seed)
    duration = rng.randint(3, 10)
    pivot = boundary + PERIOD*rng.randint(4, 8)
    key = ["forward", "back", "left", "right"][seed % 4]
    sign = 1 if key in ("forward", "left") else -1
    walk = key in ("forward", "back")
    values = []
    for offset in (0, 1):
        a, b = pivot-duration+offset, pivot+offset
        log = f"{a} 1 +{key}\n{b} 1 -{key}\n"
        distance, forward, angle = change(f"tap-{seed}-{boundary}-{offset}", log, a, b)
        if walk:
            values.append(distance if sign*forward > 0 else -distance)
        else:
            values.append(sign*angle)
    # Both taps must produce useful movement in the requested direction.
    minimum, tolerance, unit = (.04, .01, "m") if walk else (3., 1., "degrees")
    passed = min(values) >= minimum and abs(values[0]-values[1]) <= tolerance
    return passed, (f"tap-{seed}-{boundary} {key} {duration} ticks {unit} "
                    f"{values[0]:.6f} {values[1]:.6f}")


def stick(seed):
    rng = random.Random(seed)
    steer = rng.choice((-1, 1))*rng.randint(380, 850)
    throttle = rng.choice((-1, 1))
    start = rng.randint(0, 51)
    end = start + rng.randint(245, 360)
    turns = []
    for value in (0, throttle):
        press = f" +throttle={value}" if value else ""
        release = " -throttle" if value else ""
        log = f"{start} 1 +steer={steer}{press}\n{end} 1 -steer{release}\n"
        angle = change(f"stick-{seed}-{value}", log, start, end)[2]
        turns.append(-angle if steer > 0 else angle)
    passed = min(turns) >= 25 and .95 <= turns[1]/turns[0] <= 1.05
    return passed, (f"stick-{seed} steer {steer} throttle 0/{throttle} "
                    f"degrees {turns[0]:.6f} {turns[1]:.6f}")


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    failed = []
    with tempfile.TemporaryDirectory(dir=OUT) as tmp, ThreadPoolExecutor(max_workers=4) as pool:
        for name in ("TMPDIR", "TMP", "TEMP"):
            os.environ[name] = str(Path(tmp).resolve())
        quick = "0 1 +left\n114 1 -left\n386 1 +back\n391 1 -back\n"
        groups = [("quick-9", [pool.submit(stop, "quick-9", quick, [114, 391])])]
        for boundary in DECISIONS:
            shift = boundary - DECISIONS[0]
            stops = [pool.submit(stop, f"short-{s}-{shift}", *commands(s, shift))
                     for s in range(60160, 60180)]
            pairs = [pool.submit(taps, s, boundary) for s in range(60120, 60140)]
            groups.extend([(f"stops+{shift}", stops), (f"taps+{shift}", pairs)])
        groups.append(("stick", [pool.submit(stick, s) for s in range(60180, 60200)]))
        for name, jobs in groups:
            successes = 0
            for job in jobs:
                passed, line = job.result()
                if not passed:
                    failed.append(line.split()[0])
                successes += int(passed)
                print(line, "pass" if passed else "FAIL", flush=True)
            print(name, "passed", successes, "of", len(jobs), flush=True)
    if failed:
        raise SystemExit("Failed " + ", ".join(failed))


if __name__ == "__main__":
    main()
