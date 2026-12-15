"""Reproduce the three long analogue trials on one frozen controller."""
import argparse
from contextlib import chdir
import csv
from dataclasses import replace
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import sys
import tempfile

import reproduce

source = reproduce.ROOT / "docs/milestones/summit-standing/compare.py"
spec = importlib.util.spec_from_file_location("standing_test", source)
standing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(standing)


def measure(arm):
    trials = list(standing.samplekeys())
    controls = "".join(f"{family} {seed} {stop+1920} {keys.replace(chr(10), '|')}\n"
                       for family, seed, keys, stop in trials)
    assert controls == (source.parent / "independent.txt").read_text()
    assert sha256(controls.encode()).hexdigest() == "d87758d8421a65fdc9e430fb03e2f2953efacef16e294cb7c213e349ef358b7e"
    boards = reproduce.repeat.stage() if arm == "transfer" else reproduce.stage()
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(("arm group seed ticks final trace grip_mm rest_drift_mm left_path_mm right_path_mm "
                  "left_offset_mm right_offset_mm missing physics rest_grip max_mm first last foot whole").split())
    failed = False
    for family, seed, record, stop in trials:
        if family != "pad":
            continue
        t = standing.stage(Path("sample"), family, seed)
        assert t.release == stop and record == (t.path / "play.log").read_text()
        trial = replace(t, ticks=stop + 1920)
        scored = standing.extended(trial, family, boards)
        rows, stats = standing.observe([trial], jobs=1)[trial.seed]
        assert scored[3:5] == (stats["hash"], stats["trace"])
        peak, first, last, foot = max((sum(parts), start, start + len(parts), side)
                                     for side in ("left", "right")
                                     for start, parts, _ in standing.stances(rows, side))
        ok = scored[-2:] == ("pass", "pass") and peak <= .05
        out.writerow((arm, *scored, round(peak * 1000, 6), first, last, foot, "pass" if ok else "fail"))
        sys.stdout.flush()
        failed |= not ok
    return failed


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("arm", choices=("transfer", "glide"))
    if not __debug__:
        cli.error("Enable assertions")
    mode = cli.parse_args().arm
    if "ENG_TSC" not in os.environ:
        os.environ["ENG_TSC"] = str(next(reproduce.ROOT.glob("node_modules/@typescript/*/lib/tsc")))
    os.environ["ENG_TSC"] = str(Path(os.environ["ENG_TSC"]).resolve())
    reproduce.holdout.verify()
    with tempfile.TemporaryDirectory() as work, chdir(work):
        os.environ["TMPDIR"] = work
        status = measure(mode)
    reproduce.holdout.verify()
    sys.exit(status)
