#!/usr/bin/env python3
"""Recreate The Last Toll from the Silver submission and build its Linux player."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="New folder for source, controls and Linux build")
    parser.add_argument("--verify", action="store_true", help="Replay the original submission tests")
    args = parser.parse_args()
    out = args.out.resolve()
    if args.out.is_symlink() or out.exists() or out.is_relative_to(HERE / "silver"):
        parser.error("Choose a fresh work directory outside the submitted source")
    cli = Path(os.environ.get("AUTEUR", REPO / "auteur")).resolve()
    engine = Path(os.environ.get("AUTEUR_ENGINE", REPO / "target/release/eng")).resolve()
    for path in (cli, engine):
        if not path.is_file() or not os.access(path, os.X_OK):
            parser.error(f"Missing executable {path}. See BUILD.md")
    env = dict(os.environ, AUTEUR=str(cli), AUTEUR_ENGINE=str(engine),
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    compiler = cli.parent / "node_modules/@typescript/typescript-linux-x64/lib/tsc"
    if compiler.is_file():
        env.setdefault("ENG_TSC", str(compiler))
    out.mkdir(parents=True)
    project = out / "vigil"
    subprocess.run([cli, "new", "--template", "empty", project], cwd=out, env=env, check=True)
    (project / "takes/smoke.log").unlink(missing_ok=True)
    for folder in ("art", "audio"):
        (project / folder).mkdir(exist_ok=True)
    shutil.copytree(HERE / "silver", out, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    def run(*cmd):
        subprocess.run(cmd, cwd=project, env=env, check=True)

    for step in ("organ", "score", "build", "opening"):
        run(sys.executable, "-B", f"make/{step}.py")
    run(sys.executable, "-B", "make/build.py", "world")
    run(engine, "build", "scene.world", "--out", "../playable", "--target", "native",
        "--rules", "rules", "--keys", "play.keys", "--levels", "game.levels",
        "--render", "pbr", "--size", "1280x720")
    if args.verify:
        subprocess.run([out / "verify"], cwd=out, env=env, check=True)
    print("Play with", out / "play")
    print("Edit in", project)


if __name__ == "__main__":
    main()
