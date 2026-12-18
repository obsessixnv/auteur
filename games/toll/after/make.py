"""Try the court camera without editing the submitted game, evidence or saves."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("silver", type=Path, help="Output of games/toll/make.py")
    parser.add_argument("out", type=Path, help="New folder for the source and standalone build")
    parser.add_argument("--verify", action="store_true", help="Compare all five camera takes and saves")
    args = parser.parse_args()
    baseline, out = args.silver.resolve(), args.out.resolve()
    src = baseline / "vigil"
    if not (src / "scene.world").is_file() or not (src / "make/stone.py").is_file():
        parser.error("Build Silver first with games/toll/make.py")
    if args.out.is_symlink() or out.exists() or out.is_relative_to(baseline) or out.is_relative_to(HERE):
        parser.error("Choose a new directory outside the submitted game and this kit")
    engine = Path(os.environ.get("AUTEUR_ENGINE", REPO / "target/release/eng")).resolve()
    cli = Path(os.environ.get("AUTEUR", REPO / "auteur")).resolve()
    patch = shutil.which("patch")
    if not engine.is_file() or not cli.is_file() or not patch:
        parser.error("Build Auteur and provide GNU patch")
    env = dict(os.environ, AUTEUR_ENGINE=str(engine), AUTEUR=str(cli),
               PYTHONDONTWRITEBYTECODE="1", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    compiler = cli.parent / "node_modules/@typescript/typescript-linux-x64/lib/tsc"
    if compiler.is_file():
        env.setdefault("ENG_TSC", str(compiler))
    out.mkdir(parents=True)
    court = out / "court"
    shutil.copytree(src, court, ignore=shutil.ignore_patterns("*.save", "__pycache__", "*.pyc"))

    def run(*cmd, **kwargs):
        sp.run(cmd, check=True, cwd=court, env=env, **kwargs)

    with (HERE / "column.patch").open("rb") as changes:
        run(patch, "--batch", "--fuzz=0", "-p1", stdin=changes)
    for step in (("build.py", "stone"), ("opening.py",), ("build.py", "world")):
        run(sys.executable, "-B", "make/" + step[0], *step[1:])
    run(engine, "build", "scene.world", "--out", out / "player", "--target", "native",
        "--rules", "rules", "--keys", "play.keys", "--levels", "game.levels",
        "--render", "pbr", "--size", "1280x720")
    game = out / "player/linux/game"
    if args.verify:
        run(sys.executable, "-B", HERE / "check.py", src, court, out / "audit",
            "--controls", baseline / "evidence/controls")
        with (out / "restarts.json").open("w") as report:
            run(court / "game", "verify-build", game, "--jobs", "2", "--resume-all", stdout=report)
    print("New source", court)
    print("New player", game)


if __name__ == "__main__":
    main()
