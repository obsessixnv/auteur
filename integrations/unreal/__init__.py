"""Install and invoke the development-only recorder."""

import argparse
import shutil
import tempfile
from pathlib import Path

from core.jobs import lock

from . import provenance, take

SOURCE = Path(__file__).with_name("Auteur")
DEST = Path("Plugins/Auteur")


def host():
    projects = list(Path.cwd().glob("*.uproject"))
    if len(projects) != 1:
        raise ValueError("Select a game folder containing one .uproject")
    return projects[0]


def install():
    project = host()
    if DEST.exists() or DEST.is_symlink():
        for path in SOURCE.rglob("*"):
            if path.is_file():
                existing = DEST / path.relative_to(SOURCE)
                if not existing.is_file() or existing.read_bytes() != path.read_bytes():
                    raise ValueError(
                        f"Existing plugin differs at {existing}. Resolve the difference first."
                    )
        return "Recorder already installed."
    DEST.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        stage = Path(tmp) / "Auteur"
        shutil.copytree(SOURCE, stage, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        stage.rename(DEST)
    return (
        f"Installed {DEST} for {project.name}. Build the project's Editor target before recording."
    )


def record(args):
    project = host()
    if not (DEST / "Auteur.uplugin").is_file():
        raise ValueError("Run auteur install and build the Editor target first")
    with lock("gpu"):
        return take.run(args, project)


def repeat(old, out):
    base, meta, _ = old
    cmd = [str(base / "keys.txt"), str(out), "--ticks", str(meta["steps"])]
    if "builder" in meta:
        cmd += ["--by", meta["builder"]]
    if "scenario" in meta:
        scenario = meta["scenario"]
        if provenance.setup(scenario["name"])[0] != scenario:
            raise ValueError("Scenario settings changed since the reference was recorded")
        cmd += ["--scenario", scenario["name"]]
    if not meta["rendered"]:
        cmd.append("--null")
    if meta.get("depth"):
        cmd.append("--depth")
    if meta.get("audio"):
        cmd.append("--audio")
    if meta["frames"]:
        frames = meta["frames"]
        step = frames[1] - frames[0] if len(frames) > 1 else 1
        cmd += [
            "--frames",
            f"{frames[0]}:{frames[-1] + 1}:{step}",
            "--size",
            "x".join(map(str, meta["size"])),
        ]
    parser = argparse.ArgumentParser()
    take.options(parser)
    record(parser.parse_args(cmd))
