"""Reapply one experimental Summit controller in scratch space, from the repository root."""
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
sys.path.insert(0, str(ROOT / "docs/milestones/summit-generalization"))
import fresh


def stage():
    fresh.check.stage(False)
    script = Path("scenes/body/summit/sprint/rules/run.ts")
    assert sha256(script.read_bytes()).hexdigest() == "2267f031300155db6836cb70da98bf08421b263716aed7b91c3680affdc82823"
    subprocess.run(["patch", "-p1", "-s", "-F0", "-i", HERE / "controller.patch"], check=True)
    assert sha256(script.read_bytes()).hexdigest() == "f4f5a495484ca0c91d6c7df0fb3b28379b2fd29a3aba0355085a96f257eca6fb"
    return fresh.check.geometry("sprint")


def archived(boards):
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(fresh.COLUMNS)
    failed = False
    for group, seed, play in fresh.generated():
        t = fresh.stage(Path("test"), group, seed)
        assert (t.path / "play.log").read_text() == fresh.controls(play)
        assert t.ticks == play[-1][0] + 190
        row = fresh.score(t, group, boards)
        writer.writerow(row)
        sys.stdout.flush()
        if row[fresh.COLUMNS.index("combined")] != "pass":
            failed = True
    return failed


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("verify", "historical", "archived"))
    mode = cli.parse_args().mode
    if "ENG_TSC" not in os.environ:
        os.environ["ENG_TSC"] = str(next(ROOT.glob("node_modules/@typescript/*/lib/tsc")))
    os.environ["ENG_TSC"] = str(Path(os.environ["ENG_TSC"]).resolve())
    fresh.verify()
    with tempfile.TemporaryDirectory() as work, chdir(work):
        os.environ["TMPDIR"] = work
        boards = stage()
        if mode == "verify":
            print("Verified original streams, grading, stage geometry and candidate SHA256.")
            return 0
        if mode == "historical":
            cases = Path("cases")
            cases.mkdir()
            failed = fresh.check.starts.check(cases, jobs=1)
        else:
            failed = archived(boards)
    fresh.verify()
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
