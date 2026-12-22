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
