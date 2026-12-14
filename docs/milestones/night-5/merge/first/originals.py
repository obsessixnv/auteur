"""Require every M1 hash and each complete pre-correction depot trace."""
import csv
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "depot"))
import fit


def verify(folder):
    expected = Path("scenes/m1_hashes_a.txt").read_text().splitlines()
    m1 = folder / "m1.trace"
    fit.engine("run", "scenes/m1_chaos.scene", "--ticks", "600", "--epoch", "0",
               "--inputs", "scenes/m1_inputs_a.log", "--hashes", m1)
    actual = m1.read_text().splitlines()
    fit.require(len(expected) == len(actual) == 601, "incomplete M1")
    for a, b in zip(expected, actual, strict=True):
        fit.require(a == b, f"M1 expected {a}, got {b}")
    print("M1 matched all 601 states")

    path = Path(__file__).with_name("originals.sha256")
    digests = dict(line.split() for line in path.read_text().splitlines())
    depot = Path("scenes/look/depot/set")
    with (depot / "manifest.tsv").open() as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t") if r["family"] != "sample"]
    fit.require(len(rows) == len(digests) == 30 and {r["slug"] for r in rows} == digests.keys(),
                "unexpected set of depot models")
    models = shutil.copytree(depot / "models", folder / "models")
    (folder / "fit.director").write_text(
        f"30.intent touch 8 1\n30.tolerance {fit.GAP}\n"
        f"31.intent plant 8 1\n31.anchor1 0 0 0\n31.tolerance {fit.SPEED}\n")
    failures = []
    for row in rows:
        name = row["slug"]
        seed, size = fit.measure(models, row)
        fit.drop(folder, name, fit.world(seed, size), size)
        trace = (folder / f"{name}.trace").read_text()
        actual_digest = sha256(trace.encode("ascii")).hexdigest()
        if actual_digest != digests[name]:
            failures.append(name)
        print(name, seed, actual_digest, "match" if actual_digest == digests[name] else "changed")
    fit.require(not failures, f"changed depot traces {failures}")
    print("Depot matched 30 original traces, 5430 states, 6031 including M1")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        verify(Path(tmp))
