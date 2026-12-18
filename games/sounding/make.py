#!/usr/bin/env python3
"""Start a new work folder for The Last Sounding, including its editable game."""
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
    parser.add_argument("out", type=Path, help="Fresh working directory")
    parser.add_argument("--package", action="store_true", help="Also make the offline Linux build")
    args = parser.parse_args()
    out = args.out.absolute()
    if out.exists() or out.is_symlink() or out.resolve().is_relative_to(HERE):
        parser.error("Use a new folder outside the game sources")
    env = dict(os.environ)
    engine = Path(env.get("AUTEUR_ENGINE", REPO / "target/release/eng")).resolve()
    cli = Path(env.get("AUTEUR", REPO / "auteur")).resolve()
    for path in (cli, engine):
        if not path.is_file() or not os.access(path, os.X_OK):
            parser.error(f"Missing executable {path}. See BUILD.md for the release build.")
    env.update(AUTEUR=str(cli), AUTEUR_ENGINE=str(engine), PYTHONPATH=str(out / "src"),
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    out.mkdir(parents=True)
    for folder in ("src", "tests"):
        shutil.copytree(HERE / folder, out / folder, ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run([cli, "new", "--template", "empty", "project"], cwd=out, env=env, check=True)
    build = [sys.executable, "-B", "src/game/build.py", "--rebuild", "all", "--check"]
    if args.package:
        build.extend(["--tag", "local"])
    subprocess.run(build, cwd=out, env=env, check=True)
    print("Editable game", out / "project")
    if args.package:
        print("Linux player", out / "exports/local/linux/game")


if __name__ == "__main__":
    main()
