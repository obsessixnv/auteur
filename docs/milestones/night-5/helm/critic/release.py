"""Measure movement between release and rest, in addition to the settled drift test."""
from concurrent.futures import ThreadPoolExecutor
import math
import os
import random
import tempfile

from check import DECISIONS, OUT, PERIOD, SCENE, sample


def held(seed, values):
    rng = random.Random(seed)
    action = ("forward", "back", "forward left", "forward right", "back left",
              "back right", "left", "right", "forward slow", "back left slow")[seed % 10]
    end = DECISIONS[0] + 1 + PERIOD*rng.randint(3, 10)
    start = rng.randint(0, 40)
    keys = action.split()
    log = f"{start} 1 +" + " +".join(keys) + f"\n{end} 1 -" + " -".join(keys) + "\n"
    rows = sample(f"release-{seed}", log, [start, end, end+180])
    (a, h0, _, _), (b, h1, _, _), (c, h2, _, digest) = rows.values()
    # Additional regression bound for the original late releases. Finish
    # within one second's commanded distance or angle at steady cadence.
    per_second = 60 / values["period"]
    walking = "forward" in keys or "back" in keys
    if walking:
        limit = per_second * values["slow" if "slow" in keys else "travel"]
        during, after, unit = math.dist(a, b), math.dist(b, c), "m"
    else:
        def degrees(delta):
            return abs(math.degrees(math.atan2(math.sin(delta), math.cos(delta))))
        limit = math.degrees(per_second * values["angle"])
        during, after, unit = degrees(h1-h0), degrees(h2-h1), "deg"
    # Require at least half a second's progress before release too.
    return during >= .5*limit and after <= limit, (
        f"{seed} {action} {start} {end} {unit} before {during:.5f} after {after:.5f} "
        f"limit {limit:.5f} hash {digest}")


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    values = {}
    for line in (SCENE / "game.world").read_text().splitlines():
        if line.startswith("value."):
            key, number = line.split()
            values[key.removeprefix("value.")] = float(number)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp, ThreadPoolExecutor(max_workers=2) as pool:
        for name in ("TMPDIR", "TMP", "TEMP"):
            os.environ[name] = os.path.abspath(tmp)
        jobs = [pool.submit(held, seed, values) for seed in range(60100, 60120)]
        count = 0
        for job in jobs:
            passed, line = job.result()
            print(line, "pass" if passed else "FAIL", flush=True)
            count += int(passed)
    print("Release paths passed", count, "of", len(jobs))
    if count != len(jobs):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
