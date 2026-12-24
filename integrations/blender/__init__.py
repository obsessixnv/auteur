"""Run Blender separately. Only the scene inspector needs bpy."""

import json
import subprocess
import tempfile
from pathlib import Path


def inspect(path):
    if path.suffix.lower() != ".blend":
        raise ValueError("Select a .blend file")
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "scene.json"
        subprocess.run(
            [
                "blender",
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                str(path),
                "--python-exit-code",
                "1",
                "--python",
                str(Path(__file__).with_name("scene.py")),
                "--",
                str(report),
            ],
            check=True,
            timeout=180,
        )
        return json.loads(report.read_text(encoding="utf-8"))


def import_motion(source, output, scale, rights):
    import math

    from core import assets, project

    project.require_project()
    source = project.local(source)
    if (
        source.suffix.lower() not in (".fbx", ".bvh")
        or not math.isfinite(scale)
        or scale <= 0
        or not rights.strip()
    ):
        raise ValueError("Provide a trusted FBX or BVH, positive scale and rights")
    if output.exists() or not output.resolve().is_relative_to(Path.cwd().resolve()):
        raise ValueError("Choose a new folder inside the game")
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "clip"
        stage.mkdir()
        subprocess.run(
            [
                "blender",
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "--python",
                str(Path(__file__).with_name("performance.py")),
                "--",
                str(source),
                str(stage),
                str(scale),
            ],
            check=True,
            timeout=600,
        )
        info = json.loads((stage / "performance.json").read_text(encoding="utf-8"))
        stage.rename(output)
    info["asset"] = str(assets.register(source, rights, output / "performance.blend"))
    return info
