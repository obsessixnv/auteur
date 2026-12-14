"""Reproduce the short sprint calibration. This stops 20 ticks before the exam."""
from dataclasses import replace
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "summit"))
import circle
from courses import ROOT, Trial, demand, geometry, observe, stage
from measure import alternations, landings, sprint
from plant import check_run, rest_motion


def cases(folder):
    # Revisit the five previous misses with the inputs that missed.
    for seed in [64110, 68267, 68280, 68817, 68818]:
        trial = stage("sprint", seed, folder, seed in (68267, 68280, 68818))
        yield trial, "straight" if seed == 68818 else "play"
    training = [stage("sprint", seed, folder, seed % 4 == 2)
                for seed in range(71901, 71914)]
    for trial in training:
        yield trial, "play"
    for trial in training[:6]:
        yield trial, "straight"
    yield Trial("sprint", 0, ROOT / "sprint", 530, 0, 340, [], (0, 0, 0)), "play"
    pads = [circle.aim(stage("sprint", seed, folder, True))
            for seed in [69401, 69402, 69406, 69408, 69413, 69418]]
    for mode in ["play", "straight"]:
        for trial in pads:
            yield trial, mode


def main():
    boards = geometry("sprint")
    scratch = Path("target/night5-codex/r3/sprint")
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as root:
        runs = [(replace(t, ticks=t.release + 170), mode) for t, mode in cases(Path(root))]
        measured = {}
        for mode in ["play", "straight"]:
            group = [trial for trial, log in runs if log == mode]
            measured[mode] = observe(group, mode, jobs=2)
        misses = []
        print("Calibration only. Stop samples span release + 120 through release + 170.")
        for trial, mode in runs:
            rows, stats = measured[mode][trial.seed]
            label = trial.seed or "recording"
            print(label, mode, "release", trial.release, "until", len(rows),
                  "bad", stats["bad"], "up", stats["up"], "height", stats["height"],
                  "anchor", stats["anchor"], "torque", stats["torque"], end=" ")
            try:
                demand(not int(stats["bad"]) and not int(stats["judges"]), "fall or judge")
                demand(float(stats["up"]) > .8 and float(stats["height"]) > 1., "upright")
                demand(float(stats["anchor"]) < .01 and float(stats["torque"]) <= 1., "joints")
                if mode == "play":
                    print(sprint(trial, rows, boards, None), end=" ")
                print(check_run(rows, landings(rows), alternations), end=" ")
                rest = rows[trial.release + 119:]
                demand(len(rest) == 51 and all(r["left"] == r["right"] == 1 for r in rest),
                       "lost support")
                speed, drift = rest_motion(rest)
                print(f"peak3 {speed:.5f} drift3 {drift:.6f}")
            except ValueError as exc:
                misses.append((label, mode))
                print("FAIL", exc)
        print("Prefixes", len(runs), "misses", misses)
        return bool(misses)


if __name__ == "__main__":
    raise SystemExit(main())
