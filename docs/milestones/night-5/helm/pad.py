"""Compare keyboard and stick logs, then measure half and full stick on the pelvis.

Run python3 -B docs/milestones/night-5/helm/pad.py from the checkout.
The CLI unit tests cover raw device decoding. This check starts at named inputs.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile


ENG = Path(os.environ.get("ENG", "target/debug/eng"))
OUT = Path("target/helm-pad")
SEEDS = range(50101, 50121)
REST = (0, 0, False)


def recording(keys, events, strength):
    """Zero strength selects the keyboard. The stick uses signed thousandths."""
    lines, previous = [], {}
    for tick, (x, y, slow) in events:
        now = {}
        if strength:
            if x:
                now[keys["pad_axis_x"]] = x * strength
            if y:
                now[keys["pad_axis_y"]] = y * strength
        else:
            if x:
                now[keys["left" if x < 0 else "right"]] = 1
            if y:
                now[keys["w" if y < 0 else "s"]] = 1
        if slow:
            now[keys["pad_west" if strength else "shift_left"]] = 1
        changes = [f"-{k}" for k in previous if k not in now]
        changes += [f"+{k}={v}" for k, v in now.items() if previous.get(k) != v]
        if changes:
            lines.append(f"{tick} 1 " + " ".join(changes))
        previous = now
    return "\n".join(lines) + "\n"


def run(scene, path, events, strength, ticks, sample=None):
    keys = dict(line.split("#")[0].split() for line in (scene / "play.keys").read_text().splitlines()
                if line.split("#")[0].strip())
    log = path / f"{strength or 'keyboard'}.log"
    log.write_text(recording(keys, events, strength))
    args = [scene / "game.world", "--rules", scene / "rules", "--inputs", log]
    if sample is None:
        trace = log.with_suffix(".hashes")
        subprocess.run([ENG, "run", *args, "--ticks", str(ticks), "--hashes", trace],
                       check=True, timeout=30)
        rows = trace.read_text().splitlines()
        assert len(rows) == ticks + 1, (trace, len(rows), ticks + 1)
        for i, row in enumerate(rows):
            assert re.fullmatch(fr"{i} [0-9a-f]{{16}}", row), (trace, i, row)
        return rows

    commands = f"body 12\nstep {sample}\nbody 12\nstep {ticks - sample}\nbody 12\nquit\n"
    result = subprocess.run([ENG, "live", *args], input=commands, capture_output=True,
                            text=True, timeout=30)
    log.with_suffix(".out").write_text(result.stdout + result.stderr)
    result.check_returncode()
    seen = re.findall(r"^ok tick (\d+) hash [0-9a-f]{16}$", result.stdout, re.M)
    assert list(map(int, seen)) == [0, sample, sample, ticks, ticks], (log, seen)
    pos = [json.loads(p) for p in re.findall("^position (.*)$", result.stdout, re.M)]
    rot = [json.loads(q) for q in re.findall("^rotation (.*)$", result.stdout, re.M)]
    assert len(pos) == len(rot) == 3, log
    return pos, rot


def equivalent(scene, path, events, ticks):
    keys = run(scene, path, events, 0, ticks)
    full = run(scene, path, events, 1000, ticks)
    for a, b in zip(keys, full):
        assert a == b, f"{path} first different keyboard and stick hashes {a} / {b}"
    return full


def reversal(scene, path, seed):
    """Change sign before the first step, without a neutral tick."""
    rng = random.Random(seed)
    sign = rng.choice((-1, 1))
    start = rng.randint(0, 6)
    flip = start + rng.randint(1, 8)
    stop = flip + rng.randint(1, 8)
    x, y = (sign, 0) if seed % 2 else (0, sign)
    events = [(start, (x, y, False)), (flip, (-x, -y, False)), (stop, REST)]
    full = equivalent(scene, path, events, 160)
    return len(full), "steer" if x else "throttle", sign, start, flip, stop


def mixed(scene, path, seed):
    rng = random.Random(seed)
    controls = [(0, -1, False), (1, 0, False), (0, 1, True),
                (-1, 0, False), (1, -1, True), (-1, 1, False)]
    rng.shuffle(controls)
    tick, events = 0, []
    for i, direction in enumerate(controls):
        events.append((tick, direction))
        tick += rng.randint(1, 8) if i % 2 == 0 else rng.randint(40, 76)
        events.append((tick, REST))
        tick += rng.randint(4, 17)
    ticks = tick + 90
    full = equivalent(scene, path, events, ticks)
    half = run(scene, path, events, 500, ticks)
    changed = sum(a != b for a, b in zip(full, half))
    assert changed >= ticks // 2, (path, changed, ticks)
    return len(full), changed


def heading(q):
    x, y, z, w = q
    return math.atan2(2 * (x*z + y*w), 1 - 2 * (x*x + y*y))


def pelvis(scene, path, seed):
    """Measure signed travel, then turn in place. Allow two seconds after each."""
    rng = random.Random(seed)
    forward, turn = rng.choice((-1, 1)), rng.choice((-1, 1))
    start = rng.randint(1, 35)
    stop = start + rng.randint(226, 283)
    pivot = stop + 120
    rest = pivot + rng.randint(200, 265)
    events = [(start, (0, -forward, False)), (stop, REST),
              (pivot, (-turn, 0, False)), (rest, REST)]

    def measure(strength):
        pos, rot = run(scene, path, events, strength, rest + 120, pivot)
        assert min(p[1] for p in pos) > .85, (path, strength, pos)
        distance = forward * (pos[1][2] - pos[0][2])
        angle = turn * math.degrees(heading(rot[2]) - heading(rot[1]))
        return distance, angle

    d, a = measure(1000)
    dh, ah = measure(500)
    assert d > 0 and a > 0 and dh > .30 and ah > 16, (path, d, dh, a, ah)
    assert .40 <= dh/d <= .60 and .40 <= ah/a <= .60, (path, dh/d, ah/a)
    return d, dh, a, ah, dh/d, ah/a


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="run-", dir=OUT))
    scene = folder / "helm"
    (scene / "rules").mkdir(parents=True)
    # Freeze one copy so a live edit cannot straddle a pair of trials.
    for name in ("footwork.ts", "helm/game.world", "helm/game.director", "helm/play.keys",
                 "helm/steer.ts", "helm/rules/head.ts"):
        shutil.copyfile(Path("scenes/body") / name, folder / name)
        print(name, hashlib.sha256((folder / name).read_bytes()).hexdigest())
    print("logs and hashes", folder, flush=True)
    results = {}
    with tempfile.TemporaryDirectory(dir=folder) as tmp, ThreadPoolExecutor(max_workers=2) as pool:
        for var in ("TMPDIR", "TMP", "TEMP"):
            os.environ[var] = str(Path(tmp).resolve())
        for test, columns in (
            (reversal, "hashes axis initial_sign press flip release"),
            (mixed, "matching_hashes different_half_stick_hashes"),
            (pelvis, "full_m half_m full_deg half_deg travel_ratio turn_ratio"),
        ):
            print("test seed", columns, flush=True)
            jobs = {}
            for seed in SEEDS:
                path = folder / test.__name__ / str(seed)
                path.mkdir(parents=True)
                jobs[seed] = pool.submit(test, scene, path, seed)
            rows = results[test] = []
            for seed, job in jobs.items():
                try:
                    row = job.result()
                except (AssertionError, ValueError, OSError, subprocess.SubprocessError) as error:
                    print(test.__name__, seed, "FAIL", error, flush=True)
                    continue
                rows.append(row)
                values = [f"{v:.6f}" if isinstance(v, float) else v for v in row]
                print(test.__name__, seed, *values, flush=True)
            print(test.__name__, "passed", len(rows), "of", len(SEEDS), flush=True)
    assert all(len(rows) == 20 for rows in results.values()), "see failed seeds above"
    for test, count in ((reversal, 3220), (mixed, 6852)):
        matched = sum(row[0] for row in results[test])
        assert matched == count, (test.__name__, matched, count)
        print(test.__name__, matched, "matching keyboard and full-stick hashes")
    print("mixed", sum(row[1] for row in results[mixed]), "different half-stick hashes")
    for label, values in zip(("full m", "half m", "full degrees", "half degrees",
                              "travel ratio", "turn ratio"), zip(*results[pelvis])):
        print(label, f"{min(values):.6f} to {max(values):.6f}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
