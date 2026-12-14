"""Inspect the two integrated misses, two late rebounds and nearby input timings."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from courses import observe, stage
from measure import alternations, steps


def case(root, seed, a, b):
    trial = stage("shove", seed, root)
    log = trial.path / "play.log"
    lines = log.read_text().splitlines()
    # The last two pairs are from a separate calibration sweep. Keep each
    # seeded origin and control style while varying the timing of the load.
    if seed in (64727, 64740):
        trial.pushes = ([(255, 1), (463, -1)] if seed == 64727
                        else [(185, -1), (424, 1)])
        lines[-1] = str(trial.pushes[-1][0]+230)+" "+lines[-1].split(" ", 1)[1]
    trial.pushes = [(t+delta, sign) for (t, sign), delta in zip(trial.pushes, [a, b])]
    commands = [lines[0]]
    for t, sign in trial.pushes:
        commands += [f"{t} 2 +force_x={100*sign}", f"{t+15} 2 -force_x"]
    commands.append(lines[-1])
    log.write_text("\n".join(commands)+"\n")
    trial.ticks = trial.pushes[-1][0]+211
    return trial


def main():
    scratch = Path("target/night5-codex/summit/shove")
    scratch.mkdir(parents=True, exist_ok=True)
    total = misses = 0
    print("seed first second ticks outside_x_4 up chest changes anchor bad")
    with tempfile.TemporaryDirectory(dir=scratch) as root:
        for a, b in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
            group = [case(Path(root)/f"{a}_{b}", seed, a, b) for seed in (64106, 64118, 64727, 64740)]
            traces = observe(group, jobs=3)
            for trial in group:
                total += 1
                rows, s = traces[trial.seed]
                (first, _), (second, sign) = trial.pushes
                foot = rows[second+3]["lx" if sign < 0 else "rx"]-trial.origin[0]
                plant = steps(rows)
                changes = min(alternations([(t, leg) for t, leg in plant if at+15 < t <= at+180])
                              for at in (first, second))
                bad = (int(s["bad"]) or int(s["judges"]) or int(s["longest"]) > 2
                       or float(s["height"]) <= 1 or float(s["up"]) <= .8
                       or float(s["anchor"]) >= .01 or changes < 2)
                misses += bool(bad)
                print(trial.seed, first, second, trial.ticks, f"{foot:.5f}", s["up"],
                      s["height"], changes, s["anchor"], s["bad"], "miss" if bad else "ok")
    print(f"{total-misses}/{total} prefixes only, no stop")
    if misses:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
