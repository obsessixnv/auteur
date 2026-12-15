"""Reproduce the Summit transfer experiment without editing the tracked scene."""
from argparse import ArgumentParser
from contextlib import chdir, redirect_stdout
import csv
from dataclasses import replace
from io import StringIO
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
NIGHT = ROOT / "docs/milestones/night-5"
BODY = Path("scenes/body")
sys.dont_write_bytecode = True
sys.path.insert(0, str(NIGHT / "round-4/sprint"))
for key, default in (("ENG", "target/release/eng"), ("PROBE", "target/release/examples/summit")):
    os.environ[key] = str(Path(os.environ.get(key, default)).resolve())

import starts
import interruptions
from courses import demand, geometry, observe, replay
from plant import planted_distance, stances


def stage(original):
    for name in ("footwork.ts", "helm/game.world", "summit/sprint/game.world",
                 "summit/sprint/game.director", "summit/sprint/rules/run.ts"):
        dest = BODY / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / dest, dest)
    if not original:
        subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", HERE / "controller.diff"],
                       check=True)
    return geometry("sprint")


def motions():
    # Keep the original grader, including nonzero status on a reproduced failure.
    root = Path("starts")
    root.mkdir()
    with redirect_stdout(StringIO()) as capture:
        failed = starts.check(root, jobs=1)
    output = capture.getvalue()
    print(output, end="")
    demand(output == (HERE / "starts.txt").read_text(), "161-start transcript mismatch")
    print("Matched the entire archived transcript")
    return failed


def cases(suite):
    with (HERE / "replays.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    group = [r for r in rows if r["suite"] == suite]
    expected = {"smoke": 2, "heldout": 20, "original": 20, "rest": 8}
    demand(len(group) == expected[suite], f"incomplete {suite} suite")
    demand(len({(r["seed"], r["ticks"]) for r in group}) == len(group), "duplicate trial")
    return group


def replays(suite, boards, prefixes):
    root = Path(suite)
    root.mkdir()
    canonical = {t.path.name: t for t in starts.stage(root)}
    existing = {(t.path / "play.log").read_bytes() for t in canonical.values()}
    demand(len(existing) == 161, "invalid official inputs")
    passed = states = 0
    tests = cases(suite)
    for r in tests:
        seed, ticks = int(r["seed"]), int(r["ticks"])
        reserved = suite in ("heldout", "original")
        if reserved:
            trial = interruptions.stage(root, "pause", seed)
            demand(98720 <= seed < 98740 and ticks == trial.ticks, "unexpected seed or length")
        else:
            trial = replace(canonical[f"pause-{seed}"], ticks=ticks)
        keys = ("press", "release", "resume", "stop")
        log = "".join(f"{r[k]} 1 {s}forward\n" for k, s in zip(keys, "+-+-"))
        demand((trial.path / "play.log").read_bytes() == log.encode(), "input mismatch")
        if reserved:
            demand(log.encode() not in existing, "repeated held-out input")
            existing.add(log.encode())

        rows, stats = observe([trial], jobs=1)[trial.seed]
        observed = stats["hash"], stats["trace"]
        _, repeated = replay(trial)
        expected = r["final"], r["trace"]
        demand(observed == repeated == expected,
               f"hash mismatch {seed} at {ticks}, {observed=} {repeated=} {expected=}")
        hashes = (trial.path / "hashes.txt").read_bytes()
        demand(hashes.startswith(prefixes.get(seed, b"")), "continuation changed the prefix")
        prefixes[seed] = hashes
        states += ticks + 1
        worst = max(sum(parts) for side in ("left", "right")
                    for tick, parts, _ in stances(rows, side)
                    if tick <= 312 and tick + len(parts) >= 144)
        demand(round(1000 * worst, 3) == float(r["grip_mm"]), f"grip mismatch {seed}")
        try:
            status = starts.more.grade(trial, rows, stats)
            if reserved:
                interruptions.grade("pause", trial, rows, stats, boards)
            demand(rows[-1]["pz"] - rows[int(r["resume"]) - 1]["pz"] > .1, "no restart")
            demand(worst <= .05, "slip")
        except ValueError as ex:
            status = f"FAIL {ex}"
        ok = not status.startswith("FAIL")
        demand(ok == (r["grade"] == "pass"), f"unexpected verdict {seed} {status}")
        passed += ok
        if ok:
            demand(status.split()[3] == r["drift_m"], f"drift mismatch {seed}")
        print(suite, seed, ticks, stats["trace"], round(1000 * worst, 3), status, flush=True)
        if suite == "rest":
            rest = rows[trial.release + 119:]
            for foot in "lr":
                path = sum(planted_distance(a, b, foot) for a, b in zip(rest, rest[1:]))
                end = math.hypot(*(rest[-1][foot+k] - rest[0][foot+k] for k in "xz"))
                print(foot, "sole path mm", round(1000*path, 2), "shoe offset mm", round(1000*end, 2))
    print(suite, passed, "of", len(tests), "passed,", states, "states matched", flush=True)
    return passed != len(tests)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("suite", nargs="?", default="smoke",
                        choices=("smoke", "heldout", "original", "rest", "starts", "all"))
    suite = parser.parse_args().suite
    if not __debug__:
        parser.error("Enable assertions")
    if "ENG_TSC" in os.environ:
        os.environ["ENG_TSC"] = str(Path(os.environ["ENG_TSC"]).resolve())
    else:
        compilers = sorted(ROOT.glob("node_modules/@typescript/*/lib/tsc"))
        demand(bool(compilers), "Run npm ci or set ENG_TSC")
        os.environ["ENG_TSC"] = str(compilers[0])
    with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
        os.environ["TMPDIR"] = str(Path.cwd())
        boards = stage(suite == "original")
        suites = ("smoke", "rest", "heldout", "starts") if suite == "all" else (suite,)
        prefixes = {}
        failed = False
        for name in suites:
            failed |= motions() if name == "starts" else replays(name, boards, prefixes)
        return int(failed)


if __name__ == "__main__":
    sys.exit(main())
