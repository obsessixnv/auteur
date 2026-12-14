"""Twenty additional starts, each paired with a replay without forward input."""
import math
import os
from pathlib import Path
import random
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from measure import support
from plant import rest_motion

GAME = Path("scenes/body/summit/ascent")
WORK = Path("target/night5-codex/summit/ascent/evidence")
PROBE = Path(os.environ.get("PROBE","target/debug/examples/summit"))
SEEDS = range(68101, 68121)


def check_geometry():
    def fields(path):
        return dict(line.split(maxsplit=1) for line in path.read_text().splitlines()
                    if line and not line.startswith("#") and line != "world.complete")

    def rig(world):
        return {key: val for key, val in world.items() if key.startswith("world.")
                or (key.split(".")[0].isdigit() and 10 <= int(key.split(".")[0]) <= 64)}

    actual = fields(GAME / "game.world")
    reference = fields(Path("scenes/body/helm/game.world"))
    if rig(actual) != rig(reference):
        raise ValueError("the walker changed")
    if {k for k in actual if k.endswith(".body") and k not in rig(actual)} != {
            "1.body", "2.body", "3.body", "4.body"}:
        raise ValueError("unexpected body")
    top = .30 + 1.62 * math.tan(math.radians(15))
    for board, lo, hi, base, end, degrees in (
            (1, -2, .60, 0, 0, 0), (2, .60, 1.59, .30, .30, 0),
            (3, 1.59, 3.21, .30, top, -15), (4, 3.21, 9, top, top, 0)):
        shape, width, height, length = actual[f"{board}.shape"].split()
        x, y, z, w = map(float, actual[f"{board}.rotation"].split())
        _, cy, cz = map(float, actual[f"{board}.position"].split())
        angle = 2 * math.atan2(x, w)
        if (actual[f"{board}.body"] != "static" or shape != "box" or float(width) != 4
                or y or z or abs(math.degrees(angle) - degrees) > .0001):
            raise ValueError(f"wrong board {board}")
        for side, target_z, target_y in ((-1, lo, base), (1, hi, end)):
            h, d = .5 * float(height), .5 * side * float(length)
            ey = cy + h * math.cos(angle) - d * math.sin(angle)
            ez = cz + h * math.sin(angle) + d * math.cos(angle)
            if math.hypot(ez-target_z, ey-target_y) > .00001:
                raise ValueError(f"board {board} misses its target corner")


def move_start(seed):
    rng = random.Random(seed)
    dx = rng.uniform(-.20, .20)
    dz = rng.uniform(-.02, .02)
    across = rng.uniform(-.20, .20)
    first = rng.randrange(120)
    release = first + rng.randint(875, 955)
    steer = (seed % 3) - 1
    stick = seed % 2 == 0
    forward = "+throttle=-1000" if stick else "+forward"
    turn = ("+right", "", "+left")[steer + 1]
    if stick and steer:
        turn = f"+steer={-steer * rng.randint(620, 960)}"
    folder = WORK / str(seed)
    folder.mkdir(parents=True, exist_ok=True)
    lines = []
    for line in (GAME / "game.world").read_text().splitlines():
        if ".position " in line:
            key, x, y, z = line.split()
            ident = int(key.split(".")[0])
            if ident < 10:
                line = f"{key} {float(x) + across:.7f} {y} {z}"
            elif ident < 40:
                line = f"{key} {float(x) + dx:.7f} {y} {float(z) + dz:.7f}"
        lines.append(line)
    (folder / "game.world").write_text("\n".join(lines) + "\n")
    (folder / "game.director").write_bytes((GAME / "game.director").read_bytes())

    def log(actions):
        remove = " ".join("-" + a[1:].split("=")[0] for a in actions)
        return f"{first} 1 {' '.join(actions)}\n{release} 1 {remove}\n" if actions else ""

    (folder / "play.log").write_text(log([forward] + turn.split()))
    (folder / "idle.log").write_text(log(turn.split()))
    return folder, first, release, steer


def run(batch):
    requests = []
    for folder, _, release, _ in batch:
        for name in ("play", "idle"):
            requests.append(f"{folder} {release + 180} log={folder}/{name}.log")
    env = dict(os.environ, JOBS="3", TRACE="1", MEASURE="1", MASKS="1")
    env.pop("EARLY", None)
    data = subprocess.run([PROBE, GAME], input="\n".join(requests) + "\n",
                          capture_output=True, text=True, env=env, timeout=90)
    if data.returncode:
        raise RuntimeError(data.stderr)
    results = []
    for line in data.stdout.splitlines():
        label, number, *cols = line.split()
        if label == "#":
            fields, rows = cols, []
        elif label == "T":
            rows.append(dict(zip(fields, map(float, cols))))
        elif label == "S":
            if int(number) != len(results):
                raise ValueError("unexpected probe order")
            results.append((dict(zip(cols[::2], cols[1::2])), rows))
    if len(results) != len(requests):
        raise ValueError("missing probe summaries")
    return zip(batch, results[::2], results[1::2])


def measured(info, active, idle):
    folder, first, release, steer = info
    result, rows = active
    control, rest = idle
    failures = []
    for report, series in (active, idle):
        if (len(series) != release + 180 or int(report["bad"]) or int(report["judges"])
                or int(report["air"]) or float(report["up"]) <= .80
                or float(report["anchor"]) > .01 or float(report["torque"]) > 1
                or not all(math.isfinite(x) for r in series for x in r.values())):
            failures.append("physics")
    counts, step_heights, ramps = [], [], []
    for foot in ("left", "right"):
        try:
            support(rows,foot,4)
        except ValueError as err:
            failures.append(str(err))
        contacts = [r for r in rows if r[foot]]
        boards = [int(r[foot]) for r in contacts]
        counts.append([boards.count(b) for b in range(1, 5)])
        order = [b for i, b in enumerate(boards) if not i or b != boards[i-1]]
        if order != [1, 2, 3, 4] or min(counts[-1]) < 30:
            failures.append(foot)
            continue
        low = contacts[boards.index(2)-1]
        high = contacts[boards.index(2)]
        sole = foot[0] + "sole"
        step_heights.append(high[sole] - low[sole])
        if high["t"] - low["t"] <= 2 or not .28 <= step_heights[-1] <= .32:
            failures.append("step")
        on_ramp = [r[foot[0]+"z"] for r in contacts if r[foot] == 3]
        ramps.append(on_ramp[-1] - on_ramp[0])
        if ramps[-1] < 1:
            failures.append("ramp")
    try:
        rest_motion(rows[-61:])
    except ValueError as err:
        failures.append(str(err))
    stop = rows[-60:]
    drift = max(math.hypot(r[x] - stop[0][x], r[z] - stop[0][z])
                for x, z in (("px", "pz"), ("chest_x", "chest_z")) for r in stop)
    speed = max(math.hypot(r[x], r[z]) for x, z in
                (("vx", "vz"), ("chest_vx", "chest_vz")) for r in stop)
    if (speed >= .15 or drift >= .05 or any(
            r["left"] != 4 or r["right"] != 4 or min(r["lback"], r["rback"]) < 3.21
            for r in stop)):
        failures.append("stop")
    dx = rows[-1]["px"] - rows[0]["px"]
    if steer and steer * dx < .20:
        failures.append("steering")
    still = max(math.hypot(r["px"] - rest[0]["px"], r["pz"] - rest[0]["pz"]) for r in rest)
    if still >= .05 or int(control["lb"]) != 2 or int(control["rb"]) != 2:
        failures.append("idle")
    return [folder.name, first, release, steer, dx, rows[-1]["pz"], still, result["air"],
            result["up"], result["anchor"], result["torque"], min(step_heights, default=0.),
            min(ramps, default=0.), *(min(a, b) for a, b in zip(*counts)), speed, drift,
            result["trace"], control["trace"], ",".join(failures) or "ok"]


def main():
    check_geometry()
    print("seed start release steer dx final_z idle_m air up anchor_m torque_fraction step_m "
          "ramp_m low ledge slope top stop_mps drift_m play_trace idle_trace result".replace(" ", "\t"))
    failed = []
    starts = [move_start(seed) for seed in SEEDS]
    for i in range(0, len(starts), 5):
        for info, active, idle in run(starts[i:i+5]):
            row = measured(info, active, idle)
            print("\t".join(f"{n:.6f}" if isinstance(n, float) else str(n) for n in row), flush=True)
            if row[-1] != "ok":
                failed.append(row[0])
    if failed:
        raise SystemExit("failed seeds " + ", ".join(failed))


if __name__ == "__main__":
    main()
