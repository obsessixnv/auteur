"""The original benchmark would accept 500 bodies behind this bright panel."""
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "scenes/body"


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as folder:
        scene = Path(folder) / "scenes/body"
        scene.mkdir(parents=True)
        shutil.copytree(HERE / "cheer", scene / "cheer")
        shutil.copyfile(HERE / "jubilee.log", scene / "jubilee.log")
        world = (HERE / "jubilee.world").read_text()
        for field, value in [("shape", "box 13 3.8 0.06"),
                             ("position", "0 3.97 -0.65"),
                             ("colour", "1.0 0.95 0.95")]:
            world, n = re.subn(rf"^3\.{field} .*", f"3.{field} {value}", world, flags=re.M)
            assert n == 1
        (scene / "jubilee.world").write_text(world)
        result = sp.run([ROOT / "target/release/examples/jubilee"], cwd=folder,
                        capture_output=True, text=True, timeout=120)
        assert result.returncode != 0, "an opaque cover passed the moving-body test"
        match = re.search(r"body 10000 hidden at tick 1 .+", result.stderr)
        assert match, result.stderr[-500:]
        print("rejected opaque panel,", match[0])


if __name__ == "__main__":
    main()
