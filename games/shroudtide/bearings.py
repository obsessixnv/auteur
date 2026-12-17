"""Exercise the published compass from both sides of gates and open water."""
from argparse import ArgumentParser
import os
from pathlib import Path
import subprocess
import tempfile


HERE=Path(__file__).resolve().parent


def check(project):
    compiler=Path(os.environ.get("ENG_TSC",HERE.parents[1]/"node_modules/.bin/tsc")).resolve()
    source=project.resolve()/"rules/main.ts"
    with tempfile.TemporaryDirectory() as work:
        subprocess.run([compiler,"--target","es2022","--noCheck","--module","commonjs",
                        "--outDir",work,source],check=True)
        proof=Path(work)/"compass.cjs"
        proof.write_text((Path(work)/"main.js").read_text()+"\n"+(HERE/"bearings.cjs").read_text())
        subprocess.run(["node",proof,"grid"],check=True,timeout=90)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path,help="generated visual project with instruments")
    check(p.parse_args().project)
