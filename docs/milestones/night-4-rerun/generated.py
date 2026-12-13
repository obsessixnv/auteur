"""Verify the count in Night 3 item 15 using two empty directories per game."""
import hashlib
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
EXPECTED = {
    "crossfade": {"game.world", "outside.log", "repeat.log", "solve.log"},
    "echo": {"chime.wav", "early.log", "edges.log", "high.wav", "late.log",
             "low.wav", "miss.wav", "perfect.log", "wrong.log"},
    "sift": {"game.world", "harvest.log", "still.log"},
}


def measure(game, expected, scratch):
    source = ROOT / "games" / game
    generated = {}
    for trial in (1, 2):
        folder = scratch / f"{game}-{trial}"
        folder.mkdir()
        shutil.copyfile(source / "make.py", folder / "make.py")
        sp.run([sys.executable, "-B", "make.py"], cwd=folder, check=True, timeout=30)
        outputs = {str(f.relative_to(folder)): f.read_bytes() for f in folder.rglob("*")
                   if f.is_file() and f != folder / "make.py"}
        assert outputs.keys() == expected, outputs.keys()
        if trial == 1:
            generated = outputs
        else:
            assert outputs == generated
    for name, data in sorted(generated.items()):
        assert (source / name).read_bytes() == data
        print(game, name, len(data), hashlib.sha256(data).hexdigest())
    return len(generated)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled")
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as path:
        count = sum(measure(game, names, Path(path)) for game, names in EXPECTED.items())
        print(count, "distinct outputs, each generated twice and matched to the repository")
        assert count == 16
