"""Reproduce the full-episode historical comparison, isolated from the checkout."""
from argparse import ArgumentParser
from contextlib import chdir
import csv
from hashlib import sha256
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def classify(start, end, t):
    if end < 144:
        return "early"
    if start <= 312:
        return "scored"
    if start < t.release:
        return "travel"
    return "terminal" if end == t.ticks else "brake"


def grade(t, rows, stats, fresh):
    try:
        status = fresh.more.grade(t, rows, stats)
    except ValueError as exc:
        status = f"FAIL {exc}"
    try:
        contacts = [(sum(parts), classify(start, start + len(parts), t))
                    for side in ("left", "right")
                    for start, parts, _ in fresh.stances(rows, side)]
        scored = max(m for m, mode in contacts if mode == "scored")
        peak = max(m for m, _ in contacts)
        slides = sum(m > .05 for m, _ in contacts)
    except ValueError as exc:
        scored = peak = math.inf
        slides = str(exc)
    original = scored <= .05 and not status.startswith("FAIL")
    return (stats["trace"], scored * 1000, peak * 1000, slides, status,
            int(original), int(original and peak <= .05))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("arm", choices=("base", "yaw", "twist", "lateral"))
    cli.add_argument("--transfer", type=Path, default=HERE.parent / "summit-transfer")
    cli.add_argument("--verify-only", action="store_true")
    args = cli.parse_args()
    sys.path.insert(0, str(args.transfer.resolve()))
    import repeat
    from repeat import fresh
    fresh.verify()
    if "ENG_TSC" not in os.environ:
        os.environ["ENG_TSC"] = str(next(Path.cwd().glob("node_modules/@typescript/*/lib/tsc")))
    os.environ["ENG_TSC"] = str(Path(os.environ["ENG_TSC"]).resolve())
    with (HERE / f"{args.arm}.tsv").open() as f:
        archived = {r["tag"]: r for r in csv.DictReader(f, delimiter="\t")}
    assert len(archived) == (24 if args.arm == "lateral" else 161)
    with tempfile.TemporaryDirectory() as work, chdir(work):
        os.environ["TMPDIR"] = work
        repeat.stage()
        if args.arm != "base":
            subprocess.run(["patch", "-p1", "-s", "-F0", "-i", HERE / f"{args.arm}.patch"], check=True)
        fresh.check.geometry("sprint")
        digest = sha256(Path("scenes/body/summit/sprint/rules/run.ts").read_bytes()).hexdigest()
        assert f"{digest}  {args.arm}" in (HERE / "rules.sha256").read_text().splitlines()
        folder = Path("cases")
        folder.mkdir()
        cases = [
            t for t in fresh.check.starts.stage(folder) if t.path.name in archived]
        assert [t.path.name for t in cases] == list(archived)
        if args.verify_only:
            print("Verified", args.arm, digest, len(cases), "inputs")
            return 0
        original = full = 0
        for t in cases:
            rows, stats = fresh.observe([t], jobs=1)[t.seed]
            result = grade(t, rows, stats, fresh)
            row = archived[t.path.name]
            keys = ("trace", "score", "worst", "slides", "status", "original", "full")
            assert all(str(v) == row[k] for k, v in zip(keys, result, strict=True)), t.path.name
            original += result[-2]
            full += result[-1]
    fresh.verify()
    print(args.arm, len(cases), "matched. Original passes", original, "whole passes", full)
    return int(full != len(cases))


if __name__ == "__main__":
    sys.exit(main())
