"""Measure the 16:9 helm camera on 20 short inputs and the 30-second demo.

Run with python3 -B docs/milestones/night-5/helm/view.py. Only the copy
under target/helm-view gets the measurement rule and its named values.
Both hash runs use the untouched world without those extra values.
"""
from pathlib import Path
import hashlib
import math
import os
import random
import re
import shutil
import subprocess


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
SOURCE = REPO / "scenes/body/helm"
WORK = REPO / "target/helm-view/helm"
ENG = os.environ.get("ENG", REPO / "target/debug/eng")
DEMO = 1800
# Vertical and horizontal fractions of the half-frame, horizontal aim error
# in metres, rad/tick, rad/tick squared, change in horizontal reach in metres.
LIMITS = dict(vert=.86, horiz=.5, lag=.24, yaw=.010, accel=.0005, drift=.001)


def prepare():
    WORK.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE.parent / "footwork.ts", WORK.parent / "footwork.ts")
    for name in ("game.world", "game.director", "steer.ts", "walk.log"):
        shutil.copyfile(SOURCE / name, WORK / name)
    for folder in ("rules", "observed"):
        shutil.copytree(SOURCE / "rules", WORK / folder, dirs_exist_ok=True)
    shutil.copyfile(HERE / "observe.ts", WORK / "observed/observe.ts")
    shutil.copyfile(WORK / "game.director", WORK / "observed.director")
    lines = (WORK / "game.world").read_text().rstrip().splitlines()
    if lines.pop() != "world.complete":
        raise ValueError("Incomplete helm world")
    for key in (*LIMITS, "last", "speed", "reach", "samples"):
        lines.append(f"value.proj_{key} 0")
    (WORK / "observed.world").write_text("\n".join([*lines, "world.complete", ""]))

    (WORK / "fixed").mkdir(exist_ok=True)
    (WORK / "fixed/head.ts").write_text(
        '/// <reference path="../steer.ts" />\n'
        'rule("walk",w=>{steer(w,1,0,true);});\n'
    )


def recording(seed):
    rng = random.Random(seed)
    held = set()
    lines = []
    tick = 0
    while tick < 550:
        new = {rng.choice(("forward", "back", "forward", "")),
               rng.choice(("left", "right", "")), rng.choice(("slow", "", ""))} - {""}
        changes = ["-" + k for k in sorted(held - new)] + ["+" + k for k in sorted(new - held)]
        if changes:
            lines.append(f"{tick} 1 " + " ".join(changes))
        held = new
        tick += rng.randrange(12, 117)
    if held:
        lines.append("550 1 -" + " -".join(sorted(held)))
    path = WORK / f"{seed}.log"
    path.write_text("\n".join(lines) + "\n")
    return path


def measure(log, samples):
    command = [ENG, "live", WORK / "observed.world", "--rules", WORK / "observed",
               "--inputs", log]
    run = subprocess.run(command, input=f"step {samples}\nstatus\nquit\n", text=True,
                         stdout=subprocess.PIPE, timeout=120, check=True)
    values = {k: float(v) for k, v in re.findall(r"^value proj_(\w+) (\S+)$", run.stdout, re.M)}
    if values.get("samples") != samples or not LIMITS.keys() <= values.keys():
        raise ValueError(f"{log.name} incomplete measurement\n{run.stdout}")
    return {k: values[k] for k in LIMITS}


def demo_hashes(folder):
    trace = WORK / (folder + ".hashes")
    trace.unlink(missing_ok=True)
    subprocess.run([ENG, "run", WORK / "game.world", "--rules", WORK / folder,
                    "--inputs", WORK / "walk.log", "--ticks", str(DEMO), "--hashes", trace],
                   timeout=120, check=True)
    rows = trace.read_text().splitlines()
    if len(rows) != DEMO + 1 or any(not re.fullmatch(f"{i} [0-9a-f]{{16}}", row)
                                   for i, row in enumerate(rows)):
        raise ValueError(f"{folder} incomplete hash trace")
    return rows


def fields(values):
    return " ".join(f"{key}={value:.8g}" for key, value in values.items())


def main():
    prepare()
    print("Limits", fields(LIMITS))
    print("vert and horiz use half the frame, lag and drift in m, yaw in rad/tick, accel in rad/tick^2")
    cases = [(recording(seed), 700) for seed in range(11913, 11933)]
    # The observer reads the state at the start of each tick, including tick 0.
    cases.append((WORK / "walk.log", DEMO + 1))
    worst = dict.fromkeys(LIMITS, 0)
    failed = []
    for log, samples in cases:
        values = measure(log, samples)
        bad = [k for k, v in values.items() if not 0 <= v <= LIMITS[k]]
        if bad:
            failed.append(log.name)
        for key in worst:
            worst[key] = max(worst[key], values[key])
        print(log.name, samples, fields(values), "FAIL " + ",".join(bad) if bad else "pass", flush=True)
    print("Worst", fields(worst))
    print(f"At 640x360 the minimum vertical margin was {(1-worst['vert'])*180:.2f} px. "
          f"Peak turn rate {math.degrees(worst['yaw'])*60:.2f} degrees/s.")

    moving = demo_hashes("rules")
    fixed = demo_hashes("fixed")
    changed = [i for i in range(len(moving)) if moving[i] != fixed[i]]
    digest = hashlib.sha256(("\n".join(moving) + "\n").encode()).hexdigest()
    print(f"Demo with and without camera motion matched {len(moving)-len(changed)}/{len(moving)} states.")
    print("Demo final tick and hash", moving[-1], "SHA-256 of trace", digest)
    if changed:
        raise SystemExit(f"First unequal state at tick {changed[0]}")
    if failed:
        raise SystemExit("Failed views " + ", ".join(failed))
    print("Passed 20/20 short streams and 1/1 demo.")


if __name__ == "__main__":
    main()
