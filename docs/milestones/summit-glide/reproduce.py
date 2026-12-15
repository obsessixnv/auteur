"""Check the frozen short-stride experiment from an Auteur repository root."""
import argparse
from contextlib import chdir
import csv
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "docs/milestones/summit-transfer"))
import holdout
from holdout import fresh, repeat


def stage():
    repeat.stage()
    change = HERE / "glide.patch"
    assert sha256(change.read_bytes()).hexdigest() == "94600cf73b3c24603d9d54fac4e2a44acdcd55e42656386a65bc8829e5bb4c8d"
    subprocess.run(["patch", "-s", "-p1", "-F0", "-i", change], check=True)
    return fresh.check.geometry("sprint")


def records(filename):
    with (HERE / filename).open() as source:
        return list(csv.DictReader(source, delimiter="\t"))


def history(names):
    cases = Path("cases")
    cases.mkdir()
    expected = {r["case"]: r for r in records("history.tsv")}
    assert len(expected) == 161
    if not set(names) <= expected.keys():
        raise ValueError(f"Unknown starts {set(names) - expected.keys()}")
    primary = whole = total = 0
    for t in fresh.check.starts.stage(cases):
        key = t.path.name
        if names and key not in names:
            continue
        row = expected[key]
        samples, stats = fresh.observe([t], jobs=1)[t.seed]
        assert stats["trace"] == row["glide_trace"]
        if row["base_trace"] != row["glide_trace"]:
            assert fresh.replay(t)[1] == (stats["hash"], stats["trace"])
        stance = [(start, start + len(parts), sum(parts)) for side in ("left", "right")
                  for start, parts, _ in fresh.stances(samples, side)]
        included = max(path for a, b, path in stance if a <= 312 and b >= 144)
        peak = max(path for _, _, path in stance)
        assert fresh.more.grade(t, samples, stats) == row["glide_status"]
        assert included * 1000 == float(row["primary_mm"])
        assert peak * 1000 == float(row["glide_mm"])
        assert sum(path > .05 for _, _, path in stance) == int(row["glide_slides"])
        primary += included <= .05
        whole += peak <= .05
        total += 1
        print(key, stats["trace"], round(included * 1000, 3), round(peak * 1000, 3), flush=True)
    assert total == (len(set(names)) if names else 161)
    print("Original", primary, "whole", whole, "of", total)
    return whole != total


def regression(mode, boards):
    source = holdout.generated if mode == "holdout" else fresh.generated
    expected = records(mode + ".tsv")
    whole = 0
    for (group, seed, play), row in zip(source(), expected, strict=True):
        t = fresh.stage(Path("sample"), group, seed)
        assert (t.path / "play.log").read_text() == fresh.controls(play)
        assert t.ticks == play[-1][0] + 190
        grade = fresh.score(t, group, boards)
        result = (*grade, *holdout.episode(t, grade))
        assert tuple(str(x) for x in result) == tuple(row[k] for k in holdout.COLUMNS)
        whole += row["whole_combined"] == "pass"
        print(group, seed, row["combined"], row["whole_combined"], row["max_mm"], flush=True)
    print("Whole", whole, "of", len(expected))
    return whole != len(expected)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("suite", choices=["verify", "history", "holdout", "archived"])
    cli.add_argument("case", nargs="*", help="Optional historical case names")
    args = cli.parse_args()
    if args.case and args.suite != "history":
        cli.error("Use case names only with history")
    if "ENG_TSC" not in os.environ:
        os.environ["ENG_TSC"] = str(next(ROOT.glob("node_modules/@typescript/*/lib/tsc")))
    os.environ["ENG_TSC"] = str(Path(os.environ["ENG_TSC"]).resolve())
    holdout.verify()
    failed = False
    with tempfile.TemporaryDirectory() as work, chdir(work):
        os.environ["TMPDIR"] = work
        boards = stage()
        if args.suite == "verify":
            print("Matched the pinned protocol, controller patch and geometry.")
        elif args.suite == "history":
            failed = history(args.case)
        else:
            failed = regression(args.suite, boards)
    holdout.verify()
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
