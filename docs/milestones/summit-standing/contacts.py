"""Reproduce the four remaining grip misses on the frozen 158 controller."""
from contextlib import chdir
import csv
import os
from pathlib import Path
import tempfile
import sys

from compare import ROOT, check, demand, observe, replay, stage, stances
from starts import stage as legacy


def inspect(case, expected):
    rows, stats = observe([case], jobs=1)[case.seed]
    _, played = replay(case)
    demand(played == (stats["hash"], expected) and stats["trace"] == expected,
           f"unexpected trace at {case.path}")
    # Report the full judgement even when an inversion invalidates the run.
    def worst(samples):
        return max((sum(parts), start, side, parts)
                   for side in ("left", "right")
                   for start, parts, _ in stances(samples, side)
                   if start <= 312 and start + len(parts) >= 144)
    try:
        peak = worst(rows)
        diagnosis = "slide"
        demand(peak[0] > .05, "case no longer misses")
    except ValueError as exc:
        demand(str(exc) == "shoe upside down at 502.0", "unexpected measurement error")
        diagnosis = str(exc) + " (prefix through 392 only)"
        peak = worst(rows[:392])
    total, start, side, parts = peak
    demand(len(parts) >= 6, "overlapping intervals")
    distance = (sum(parts[:3]), sum(parts[3:-3]), sum(parts[-3:]), total)
    return (start, start + len(parts), side, *[round(1000*d, 3) for d in distance],
            expected, diagnosis)


def main():
    directory = ROOT / "docs/milestones"
    with (directory / "summit-generalization/candidate.tsv").open() as f:
        blind = next(r for r in csv.DictReader(f, delimiter="\t") if r["seed"] == "164294")
    lines = (directory / "summit-balance/starts.txt").read_text().splitlines()
    historical = {r[0]: r[5] for r in (line.split() for line in lines[:-1])}
    check.stage(False)
    folder = Path("cases")
    folder.mkdir()
    cases = {trial.path.name: trial for trial in legacy(folder)}
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("input start end foot first_mm middle_mm last_mm total_mm trace reason".split())
    writer.writerow(("pause-164294", *inspect(stage(folder, "pause", 164294), blind["trace"])))
    for name in ("pause-72063", "pause-82038", "hold-94630"):
        writer.writerow((name, *inspect(cases[name], historical[name])))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if "ENG_TSC" not in os.environ:
        os.environ["ENG_TSC"] = str(next(ROOT.glob("node_modules/@typescript/*/lib/tsc")))
    os.environ["ENG_TSC"] = str(Path(os.environ["ENG_TSC"]).resolve())
    with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
        os.environ["TMPDIR"] = tmp
        main()
