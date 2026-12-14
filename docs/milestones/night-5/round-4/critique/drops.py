"""Reproduce the depot misses on a single prop and on twenty spaced copies.

Run from the repo root with ENG set and a fresh output directory under
target. Leave the worlds, fitted hashes and failing measurements in place.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
import json
from math import hypot, isfinite
import os
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "depot"))
import fit

SINGLES = ("bedroll", "rope", "snowshoe", "clock")
SEEDS = range(99911, 99931)
DEPOT = Path("scenes/look/depot/set")
COUNT = fit.TICKS - fit.REST + 1


def replay(box, trace, size, seeds):
    """Match every box state with the fitted model and retain every missed tick."""
    hashes = trace.read_text().splitlines()
    fit.require(len(hashes) == fit.TICKS + 1, "incomplete fitted trace")
    inspect = "".join(f"body {i}\n" for i, _ in enumerate(seeds, 8))
    commands = inspect + ("step 1\n" + inspect) * fit.TICKS + "quit\n"
    output = fit.engine("live", box, commands=commands)
    box.with_suffix(".poses").write_text(output)
    lines = iter(output.splitlines())
    misses = {}
    for tick, state in enumerate(hashes):
        fit.require(re.fullmatch(fr"{tick} [0-9a-f]{{16}}", state), f"bad hash at {tick}")
        answer = "ok tick " + state.replace(" ", " hash ")
        if tick:
            fit.require(next(lines) == answer, f"step hash mismatch at {tick}")
        for seed in seeds:
            body = {}
            for field in ("position", "rotation", "velocity", "angular_velocity"):
                key, raw = next(lines).split(" ", 1)
                values = json.loads(raw)
                fit.require(key == field and len(values) == (4 if field == "rotation" else 3)
                            and all(map(isfinite, values)), f"bad {field} at {tick}")
                body[field] = values
            fit.require(next(lines) == answer, f"body hash mismatch at {tick} for {seed}")
            base = fit.bottom(body["position"], body["rotation"], size)
            if tick == 0:
                fit.require(base > .49, f"low start {seed}")
            if tick == 15:
                fit.require(body["velocity"][1] < -2, f"no free fall {seed}")
            if tick >= fit.REST:
                speed = hypot(*body["velocity"])
                spin = hypot(*body["angular_velocity"])
                if abs(base) > fit.GAP or speed > fit.SPEED or spin > fit.SPIN:
                    misses.setdefault(seed, []).append((tick, base, speed, spin))
    fit.require(next(lines, None) is None, "unexpected extra state")
    return misses


def judges(folder, trace):
    """fit.drop stops at the first missed tick. Still run both model judges."""
    verdict = fit.engine("live", folder / "fit.world",
                         commands=f"step {fit.REST - 1}\njudge {COUNT}\nquit\n")
    (folder / "judge.txt").write_text(verdict)
    lines = verdict.splitlines()
    hashes = trace.read_text().splitlines()
    for line, t in ((lines[0], fit.REST-1), (lines[-1], fit.TICKS)):
        fit.require(line == "ok tick " + hashes[t].replace(" ", " hash "), "judge hash mismatch")
    for judge, samples in (("mesh_gaps", COUNT), ("foot_sliding", COUNT-1)):
        fit.require(re.search(fr"^(pass|FAIL) {judge} .*measured at {samples} of {COUNT} ticks$",
                              verdict, re.M), verdict)
    return lines[1:-1]


def single(root, name, size, seed):
    folder = root / name / str(seed)
    folder.mkdir(parents=True)
    shutil.copytree(root / "models", folder / "models", copy_function=os.link)
    (folder / "fit.director").write_text(
        f"30.intent touch 8 1\n30.tolerance {fit.GAP}\n"
        f"31.intent plant 8 1\n31.anchor1 0 0 0\n31.tolerance {fit.SPEED}\n")
    try:
        fit.drop(folder, name, fit.world(seed, size), size)
    except ValueError as exc:
        # Never turn the original failure into a pass during diagnostics.
        trace = folder / f"{name}.trace"
        misses = replay(folder / "box.world", trace, size, [seed])
        verdict = judges(folder, trace)
        return misses, [str(exc), *verdict]
    return {}, []


def group(root, name, size):
    # Same seeds on a wider floor, separated by seven metres in a 5 by 4 grid.
    header = "world.gravity 0 -9.81 0\n1.body static\n1.shape box 60 .4 60\n1.position 0 -.2 0\n"
    model = plain = header
    dimensions = " ".join(str(Decimal.from_float(d)) for d in size)
    for j, seed in enumerate(SEEDS):
        pose = fit.world(seed, size).split("8.body dynamic\n")[1].splitlines()
        _, x, y, z = pose[0].split()
        x, z = float(x) + (j % 5 - 2)*7, float(z) + (j // 5 - 1.5)*7
        i = j + 8
        start = (f"{i}.body dynamic\n{i}.position {x} {y} {z}\n"
                 f"{i}.rotation {pose[1].split(' ', 1)[1]}\n")
        model += start + f"{i}.shape fit\n{i}.model models/{name}.gltf\n"
        plain += start + f"{i}.shape box {dimensions}\n"
    fitted, box = root / f"{name}.world", root / f"{name}-box.world"
    fitted.write_text(model + "world.complete\n")
    box.write_text(plain + "world.complete\n")
    trace = root / f"{name}.trace"
    fit.engine("run", fitted, "--ticks", str(fit.TICKS), "--hashes", trace)
    return replay(box, trace, size, SEEDS)


def report(kind, name, misses):
    for seed, bad in misses.items():
        first, last = bad[0][0], bad[-1][0]
        _, gap, speed, spin = (max(map(abs, values)) for values in zip(*bad))
        print(kind, name, seed, "FAIL", len(bad), "bad ticks", "first", first, "last", last,
              f"({first/60:.4f} to {last/60:.4f} s)",
              f"peak on misses {gap*1000:.7f} mm {speed:.8f} m/s {spin:.8f} rad/s",
              "ticks", ",".join(str(r[0]) for r in bad), flush=True)


def main(root):
    root.resolve().relative_to(Path("target").resolve())
    root.mkdir(parents=True)
    models = shutil.copytree(DEPOT / "models", root / "models")
    with (DEPOT / "manifest.tsv").open(newline="") as src:
        items = [r for r in csv.DictReader(src, delimiter="\t") if r["family"] != "sample"]
    fit.require(len(items) == len({r["slug"] for r in items}) == len({r["sha256"] for r in items})
                == 30, "expected 30 distinct depot props")
    sizes = {r["slug"]: fit.measure(models, r)[1] for r in items}
    print(f"Rest ticks {fit.REST} through {fit.TICKS}, limits {fit.GAP*1000} mm, "
          f"{fit.SPEED} m/s, {fit.SPIN} rad/s, seeds {SEEDS.start} through {SEEDS.stop-1}")
    missed = grouped = bad_ticks = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        tests = [(name, seed, pool.submit(single, root, name, sizes[name], seed))
                 for name in SINGLES for seed in SEEDS]
        for name, seed, task in tests:
            failures, details = task.result()
            if details:
                missed += 1
                print("single", name, seed, "fit.drop FAIL", *details)
                report("single", name, failures)
                bad_ticks += sum(map(len, failures.values()))
        repeats = [(name, pool.submit(group, root, name, size)) for name, size in sizes.items()]
        for name, task in repeats:
            failures = task.result()
            grouped += len(failures)
            bad_ticks += sum(map(len, failures.values()))
            print("group", name, len(SEEDS)-len(failures), "of", len(SEEDS), "held", flush=True)
            report("group", name, failures)
    n, m = len(tests), len(repeats)*len(SEEDS)
    print(f"Single {(n-missed)}/{n} held, {n} judge runs, {n*(fit.TICKS+1)} matching states")
    print(f"Grouped {(m-grouped)}/{m} held, {len(repeats)*(fit.TICKS+1)} matching world states")
    print(f"{(n+m)*(fit.TICKS+1)} body observations, {bad_ticks} of {(n+m)*COUNT} rest ticks missed")
    return int(bool(missed or grouped))


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
