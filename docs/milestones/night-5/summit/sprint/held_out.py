"""One independent examination of the frozen runner, from the repository root."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from courses import demand, geometry, observe, repeat, stage
from measure import score


def main():
    scratch = Path("target/night5-codex/summit/sprint")
    scratch.mkdir(parents=True, exist_ok=True)
    boards = geometry("sprint")
    with tempfile.TemporaryDirectory(dir=scratch) as root:
        trials = [stage("sprint", seed, Path(root), seed % 4 == 2)
                  for seed in range(68801, 68821)]
        demand(len({trial.origin for trial in trials}) == 20, "repeated start")
        demand(len({(trial.path / "play.log").read_bytes() for trial in trials}) == 20,
               "repeated input")
        print("Sprint held out, 20 distinct inputs and origins", flush=True)
        active = observe(trials, jobs=3)
        still = observe(trials, "idle", jobs=3)
        straight = observe(trials, "straight", jobs=3)
        replay = repeat(trials, 3)
        misses = []
        matched = 0
        for trial in trials:
            seed = trial.seed
            rows, summary = active[seed]
            control = straight[seed][1]
            report = (f"{seed} start {trial.start} release {trial.release} "
                      f"bad {summary['bad']} straight_bad {control['bad']} "
                      f"height {summary['height']} up {summary['up']} "
                      f"torque {summary['torque']} anchor {summary['anchor']} "
                      f"hash {summary['hash']} trace {summary['trace']}")
            try:
                demand(replay[seed] == (summary["hash"], summary["trace"]), "replay")
                matched += trial.ticks + 1
                info = score(trial, boards, active[seed], still[seed], straight[seed])
            except ValueError as exc:
                misses.append(seed)
                print(report, "FAIL", exc)
            else:
                print(report, info, "pass")
        print("Passed", 20-len(misses), "of 20, misses", misses, "matching states", matched)
        return bool(misses)


if __name__ == "__main__":
    raise SystemExit(main())
