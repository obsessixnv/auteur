"""Two independent sideways loads during a live forward command.

Run from the root with a built eng and the summit example. Scratch contains
the exact variant worlds, separate logs and probe traces for investigation.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import subprocess


ROOT = Path("scenes/body/summit/shove")
OUT = Path(os.environ.get("SHOVE_OUT","target/night5-codex/summit/shove/trial"))
SEEDS = range(64121, 64141)
RIG = (10, 11, 12, 20, 21, 22, 23, 24, 30, 31, 32, 33, 34)


@dataclass
class Case:
    seed: int
    folder: Path
    first: int
    second: int
    sign: int
    release: int

    @property
    def ticks(self):
        return self.release + 180


def prepare(seed):
    rng = random.Random(seed)
    folder = OUT / str(seed)
    folder.mkdir(parents=True, exist_ok=True)
    x, z, floor_x, floor_z = [rng.randint(-800, 800)/1000 for _ in range(4)]
    lines = []
    for line in (ROOT / "game.world").read_text().splitlines():
        key = line.partition(" ")[0]
        if key == "1.position":
            line = f"1.position {floor_x} -0.06 {floor_z}"
        elif key.endswith(".position") and int(key.split(".")[0]) in RIG:
            _, a, b, c = line.split()
            line = f"{key} {x+float(a):.6f} {b} {z+float(c):.6f}"
        elif re.fullmatch(r"value\.p1_[xz]\d+", key):
            line = f"{key} {x if '_x' in key else z}"
        lines.append(line)
    (folder / "game.world").write_text("\n".join(lines)+"\n")
    shutil.copyfile(ROOT / "game.director", folder / "game.director")

    start = rng.randrange(55)
    sign = rng.choice((-1, 1))
    first = rng.randrange(168, 236)
    second = first + rng.randrange(210, 244)
    release = second + rng.randrange(215, 249)
    walk = "forward" if seed % 2 else f"throttle=-{rng.randint(850, 1000)}"
    press = f"{start} 1 +{walk}\n"
    stop = f"{release} 1 -{walk.split('=')[0]}\n"
    load = "".join(f"{at} 2 +force_x={100*d}\n{at+15} 2 -force_x\n"
                   for at, d in ((first, sign), (second, -sign)))
    (folder / "play.log").write_text(press+load+stop)
    (folder / "clean.log").write_text(press+stop)
    (folder / "idle.log").write_text("# No commands or loads.\n")
    return Case(seed, folder, first, second, sign, release)


def probe(batch):
    commands = [f"{c.folder} {c.ticks} log={c.folder}/{mode}.log\n"
                for c in batch for mode in ("play", "clean", "idle")]
    env = dict(os.environ, TRACE="1", MEASURE="1", JOBS="3")
    env.pop("EARLY", None)
    path = OUT / f"probe-{batch[0].seed}.txt"
    with path.open("w") as stream:
        subprocess.run([os.environ.get("PROBE","target/debug/examples/summit"), ROOT], input="".join(commands),
                       stdout=stream, text=True, env=env, check=True, timeout=90)
    data = [({}, {}) for _ in commands]
    with path.open() as stream:
        for line in stream:
            kind, ident, *fields = line.split()
            if kind == "#":
                keys = fields
            elif kind == "T":
                sample = dict(zip(keys, map(float, fields), strict=True))
                data[int(ident)][0][int(sample["t"])] = sample
            elif kind == "S":
                for k, v in zip(fields[::2], fields[1::2], strict=True):
                    data[int(ident)][1][k] = v if k in ("hash", "trace") else float(v)
    return [data[j:j+3] for j in range(0, len(data), 3)]


def replay(c):
    # Every state hash including the initial state, and independent readings
    # of the chest and hip through the entire last second.
    commands = "status\n" + "step 1\n"*(c.ticks-60) + "body 10\nbody 12\n"
    commands += "step 1\nbody 10\nbody 12\n"*60 + "quit\n"
    result = subprocess.run([os.environ.get("ENG","target/debug/eng"), "live", c.folder / "game.world",
                             "--rules", ROOT / "rules", "--inputs", c.folder / "play.log"],
                            input=commands, capture_output=True, text=True, check=True, timeout=90)
    if "error " in result.stdout:
        raise ValueError(f"{c.seed} failed live replay")
    states = {int(t): h for t, h in re.findall(r"^ok tick (\d+) hash (\w+)$", result.stdout, re.M)}
    digest = 0xcbf29ce484222325
    for t in range(c.ticks+1):
        for byte in int(states[t], 16).to_bytes(8, "little"):
            digest = ((digest ^ byte)*0x100000001b3) & ((1 << 64)-1)
    pairs = re.findall(r"^position (.*)\nrotation .*\nvelocity (.*)\n", result.stdout, re.M)
    origins = []
    drift = peak = 0.
    for i, (p, v) in zip(range(122), pairs, strict=True):
        x, y, z = json.loads(p)
        vx, vy, vz = json.loads(v)
        if not all(map(math.isfinite, (x, y, z, vx, vy, vz))):
            raise ValueError(f"{c.seed} nonfinite stop reading")
        if i < 2:
            origins.append((x, y, z))
        drift = max(drift, math.dist((x, y, z), origins[i % 2]))
        peak = max(peak, math.hypot(vx, vy, vz))
    return f"{digest:016x}", drift, peak


def landings(trace, first, last):
    # Measure airborne advance on +Z. Touching a board requires both
    # an actual contact and a lowest shoe corner within 1 cm of it.
    steps = []
    for foot, side in (("l", "left"), ("r", "right")):
        before = None
        height = 0.
        for t in range(first, last+1):
            row = trace[t]
            if not row[side] or row[foot+"sole"] > .01:
                height = max(height, row[foot+"sole"])
                continue
            if (before is not None and height >= .025
                    and row[foot+"z"] - before >= .14):
                steps.append((t, foot))
            before, height = row[foot+"z"], 0.
    steps.sort()
    return sum(a != b and left < right
               for (left, a), (right, b) in zip(steps, steps[1:]))


def check(c, runs, replayed):
    (play, s), (clean, _), (idle, _) = runs
    errors = []
    for (trace, summary), name in zip(runs, ("loaded", "clean", "idle"), strict=True):
        if (len(trace) != c.ticks or summary["ticks"] != c.ticks or summary["bad"]
                or summary["judges"] or summary["height"] <= 1 or summary["up"] <= .8
                or summary["torque"] > 1 or summary["anchor"] >= .01
                or summary["longest"] > 2 or summary["quiet"] >= .15
                or not all(math.isfinite(v) for row in trace.values() for v in row.values())):
            errors.append(name+" motion")
        airborne = 0
        for t, row in trace.items():
            down = ((row["left"] and row["lsole"] <= .01)
                    or (row["right"] and row["rsole"] <= .01))
            airborne = 0 if down else airborne + 1
            if airborne > 2 or row["goals"] != 11*t:
                errors.append(name+" support or goals")
                break
        rest = trace[c.ticks-60]
        for t in range(c.ticks-59, c.ticks+1):
            row = trace[t]
            if (not row["left"] or not row["right"]
                    or max(row["lsole"], row["rsole"]) > .01):
                errors.append(name+" stop")
                break
            for x, y, z in (("px", "py", "pz"), ("chest_x", "chest_y", "chest_z")):
                if math.hypot(rest[x]-row[x], rest[y]-row[y], rest[z]-row[z]) >= .05:
                    errors.append(name+" drift")
                    break
    if max(abs(r["pz"]-idle[1]["pz"]) for r in idle.values()) >= .05:
        errors.append("idle travel")
    if any(play[t]["px"] != clean[t]["px"] for t in range(1, c.first+1)):
        errors.append("preemptive response")
    measures = []
    for at, sign in ((c.first, c.sign), (c.second, -c.sign)):
        prior = play[at]["pz"]-play[at-60]["pz"]
        dx = max(sign*(play[t]["px"]-clean[t]["px"]) for t in range(at+1, at+46))
        after = play[at+180]["pz"]-play[at+15]["pz"]
        steps = landings(play, at+15, at+180)
        measures.append((prior, dx, after, steps))
        if prior < .15 or dx < .02 or after < .50 or not steps:
            errors.append(f"push at {at}")
    digest, drift, speed = replayed
    if digest != s["trace"] or drift >= .05 or speed >= .15:
        errors.append("replay or rest")
    before, response, onward, changes = map(min, zip(*measures))
    print(f"{c.seed} {c.first} {c.sign:+d} {c.second} {c.release} "
          f"{before:.5f} {response:.5f} {onward:.5f} {changes} "
          f"{s['height']:.5f} {s['up']:.5f} {s['air']:.0f} {s['anchor']:.6f} "
          f"{drift:.6f} {speed:.6f} {s['trace']} {digest} "
          f"{'FAIL '+', '.join(errors) if errors else 'ok'}", flush=True)
    return not errors


def main():
    cases = [prepare(seed) for seed in SEEDS]
    print("seed first sign second release before deflection onward changes "
          "chest up unsupported anchor drift speed probe replay result", flush=True)
    passed = 0
    for i in range(0, len(cases), 5):
        batch = cases[i:i+5]
        runs = probe(batch)
        with ThreadPoolExecutor(3) as pool:
            for c, measured, replayed in zip(batch, runs, pool.map(replay, batch), strict=True):
                passed += int(check(c, measured, replayed))
    print(f"{passed}/{len(cases)} loaded, clean and idle comparisons with independent replay")
    if passed != len(cases):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
