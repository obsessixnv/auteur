"""Reproduce the two-push timing sweep during calibration. No stop is scored."""
from pathlib import Path
import random
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from courses import observe, stage
from measure import alternations, steps


def difficult(root):
    rng = random.Random(92655)
    for index in range(60):
        trial = stage("shove", 64700+index, root)
        sign = (-1, 1)[index % 2]
        # Place the second pulse near transfer of weight onto the outside shoe.
        second = rng.choice([393, 461] if sign > 0 else [359, 427])+rng.randrange(-5, 9)
        first = second-rng.randrange(201, 258)
        if first < 138:
            first += 68
            second += 68
        trial.pushes = [(first, sign), (second, -sign)]
        p = trial.path / "play.log"
        commands = [p.read_text().splitlines()[0]]
        for at, side in trial.pushes:
            commands += [f"{at} 2 +force_x={100*side}", f"{at+15} 2 -force_x"]
        trial.release = second+230
        commands.append(f"{trial.release} 1 "+p.read_text().splitlines()[-1].split(" ")[-1])
        p.write_text("\n".join(commands)+"\n")
        yield trial


def main():
    scratch = Path("target/night5-codex/summit/shove")
    scratch.mkdir(parents=True, exist_ok=True)
    misses = []
    with tempfile.TemporaryDirectory(dir=scratch) as root:
        cases = list(difficult(Path(root)))
        cases += [stage("shove", i, Path(root)) for i in range(65100, 65124)]
        for trial in cases:
            trial.ticks = min(trial.release-1, trial.pushes[-1][0]+211)
        traces = observe(cases, jobs=3)
        worst = []
        for trial in cases:
            rows, stats = traces[trial.seed]
            plants = steps(rows)
            before, after, changes = map(min, zip(*[
                (rows[at-1]["pz"]-rows[at-61]["pz"], rows[at+179]["pz"]-rows[at+14]["pz"],
                 alternations([(t, leg) for t, leg in plants if at+15 < t <= at+180]))
                for at, _ in trial.pushes]))
            failed = (int(stats["bad"]) or int(stats["judges"]) or int(stats["longest"]) > 2
                      or float(stats["height"]) <= 1 or float(stats["up"]) <= .8
                      or float(stats["anchor"]) >= .01 or float(stats["torque"]) > 1
                      or before <= .14 or after <= .50 or changes < 2)
            if failed:
                misses.append(trial.seed)
                print("miss", trial.seed, trial.pushes, stats["bad"], before, after, changes)
            worst.append((before, after, changes, float(stats["up"])))
    print("minimum before, after, changes, chest up", *map(min, zip(*worst)))
    print(f"{len(cases)-len(misses)}/{len(cases)} timing prefixes before stop")
    if misses:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
