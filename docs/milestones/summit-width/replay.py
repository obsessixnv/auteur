"""Reproduce the two fixed support corrections on the original regression inputs."""
import argparse
from contextlib import chdir
import csv
from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
sys.dont_write_bytecode = True
glide = ROOT / "docs/milestones/summit-glide"
if not glide.exists():
    glide = HERE.parent / "summit-glide"
sys.path.insert(0, str(glide))
import standing as reference

standing = reference.standing


def stage(arm):
    reference.reproduce.stage()
    subprocess.run(["patch", "-p1", "-F0", "-s", "-i", HERE / (arm + ".patch")], check=True)
    return standing.check.geometry("sprint")


def pilot(arm, selected):
    with (HERE / (arm + ".tsv")).open() as f:
        rows = {r["case"]: r for r in csv.DictReader(f, delimiter="\t")}
    assert list(rows) == (HERE / "matrix.txt").read_text().split()
    if not set(selected) <= rows.keys():
        raise ValueError(f"Unknown matrix cases {set(selected)-rows.keys()}")
    path = Path("cases")
    path.mkdir()
    tasks = {t.path.name: t for t in standing.check.starts.stage(path)}
    failed = False
    for name in selected or rows:
        t = tasks[name]
        r = rows[name]
        sample, stats = standing.observe([t], jobs=1)[t.seed]
        assert stats["hash"] == r["hash"] and stats["trace"] == r["trace"]
        if r["changed"] == "1":
            assert standing.replay(t)[1] == (stats["hash"], stats["trace"])
        assert standing.more.grade(t, sample, stats) == r["status"]
        poses = [(a, a + len(parts), sum(parts)) for side in ("left", "right")
                 for a, parts, _ in standing.stances(sample, side)]
        primary = max(s for a, b, s in poses if a <= 312 and b >= 144)
        worst = max(s for _, _, s in poses)
        assert 1000 * primary == float(r["primary_mm"]) and 1000 * worst == float(r["worst_mm"])
        failed |= worst > .05
        print(name, round(1000 * primary, 3), round(1000 * worst, 3), flush=True)
    return failed


def long_checks(boards):
    records = list(standing.samplekeys())
    controls = "".join(f"{g} {s} {n+1920} {k.replace(chr(10), '|')}\n" for g, s, k, n in records)
    assert controls == (standing.HERE / "independent.txt").read_text()
    with (HERE / "extended.tsv").open() as f:
        expected = {int(r["seed"]): r for r in csv.DictReader(f, delimiter="\t")}
    failed = False
    for group, seed, record, stop in records:
        if group != "pad":
            continue
        t = standing.stage(Path("sample"), group, seed)
        assert t.release == stop and record == (t.path / "play.log").read_text()
        trial = replace(t, ticks=stop+1920)
        score = standing.extended(trial, group, boards)
        sample, stats = standing.observe([trial], jobs=1)[trial.seed]
        assert (stats["hash"], stats["trace"]) == score[3:5]
        peak, start, end, side = max((sum(parts), a, a + len(parts), p[0])
                                     for p in ("left", "right")
                                     for a, parts, _ in standing.stances(sample, p))
        ok = score[-2:] == ("pass", "pass") and peak <= .05
        result = ("width", *score, round(peak * 1000, 6), start, end, side, "pass" if ok else "fail")
        assert tuple(map(str, result)) == tuple(expected[seed].values())
        print(*result, flush=True)
        failed |= not ok
    return failed


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("suite", choices=["verify", "width", "unwind", "extended"])
    cli.add_argument("case", nargs="*")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Enable assertions")
    if args.case and args.suite in ("verify", "extended"):
        cli.error("Use case names only with a historical pilot")
    if "ENG_TSC" not in os.environ:
        os.environ["ENG_TSC"] = str(next(ROOT.glob("node_modules/@typescript/*/lib/tsc")))
    os.environ["ENG_TSC"] = str(Path(os.environ["ENG_TSC"]).resolve())
    reference.reproduce.holdout.verify()
    failed = False
    with tempfile.TemporaryDirectory() as work, chdir(work):
        os.environ["TMPDIR"] = work
        boards = stage("unwind" if args.suite == "unwind" else "width")
        if args.suite == "extended":
            failed = long_checks(boards)
        elif args.suite != "verify":
            failed = pilot(args.suite, args.case)
    reference.reproduce.holdout.verify()
    sys.exit(failed)
