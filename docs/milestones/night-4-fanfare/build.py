"""Build the separate two-bell course from the untouched Fanfare submission."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "night-4-authors"))
from studio import HERE as AUTHORS, ROOT, version, revision, sha

SOURCE = AUTHORS / "strict/04"
OUT = ROOT / "target/night4/fanfare"
DROP = Decimal(".34")

# On a miss, the bell remains visible. Test the basket's trailing
# edge against the far edge of the bell. The original contact test
# immediately above this branch still decides when a bell rings.
MISS = '''        w.sound("bell");
      } else if (bx - halfWidth > bell.position.x + bell.shape.radius) {
        hit = 4;
        w.effect("sparks", {x: bell.position.x, y: bell.position.y, z: .65},
                 {x: 0, y: 1, z: 0});
        w.sound("snag");
        break;
      }'''


def world(text):
    rows = []
    moved = set()
    for line in text.splitlines():
        key = line.split(" ", 1)[0]
        if key.endswith(".position") and key.split(".")[0].isdigit():
            number = int(key.split(".")[0])
            if number in (200,201,202,203,204,210,211,212,213,214):
                _, x, y, z = line.split()
                line = f"{key} {x} {Decimal(y)-DROP} {z}"
                moved.add(number)
        rows.append(line)
    assert len(moved) == 10 and rows[-1] == "world.complete"
    return "\n".join(rows) + "\n"


def parade(text):
    changes = [
        ('"FANFARE"', '"BELL RUN"'),
        ("W TO LAUNCH  -  CLEAR ALL 5 GATES INTACT", "W LAUNCH - CLEAR ROOFS AND FLY UNDER BRIDGES"),
        ("CATCH BELLS WITH THE BASKET FOR A BONUS", "REEL UP FOR ROOFS - LOWER TO RING BOTH BELLS"),
        ('y: 280, width: 542, height: 28', 'y: 296, width: 542, height: 28'),
        ('hit === 1 ?', 'hit === 4 ? "LOST! LOWER THE BASKET TO RING THE BELL" :\n      hit === 1 ?'),
        ('        w.sound("bell");\n      }', MISS),
        ('!hit && gates === 5 &&', '!hit && gates === 5 && bells === 2 &&'),
        ('WON!  PARADE COMPLETE  -  BOTH INTACT', 'WON!  FIVE GATES AND BOTH BELLS'),
        # Leave space for the bell's clapper and the miss on the last frame.
        ('y: 327, width: 312, height: 29', 'y: 337, width: 312, height: 21'),
        ('y: 327, width: 316, height: 29', 'y: 337, width: 316, height: 21'),
        ('y: 327, width: 632, height: 29', 'y: 337, width: 632, height: 21'),
    ]
    for before, after in changes:
        if text.count(before) != 1:
            raise ValueError(f"Different Fanfare rules near {before!r}")
        text = text.replace(before, after)
    return text


def edition():
    original = SOURCE / "game"
    meta = json.loads((SOURCE / "score.json").read_text())
    source_files = version(original)
    assert revision(source_files) == meta["delivered_revision"]
    for proof in meta["observed"].values():
        assert sha((original / proof["input"]).read_bytes()) == proof["log_hash"]
    files = {path:(original/path).read_bytes() for path in source_files}
    for path, change in [("game.world", world), ("rules/parade.ts", parade)]:
        files[path] = change(files[path].decode()).encode()
    return files


def build():
    return stage(edition())


def stage(files):
    # Content-address the scratch copy so a second build never changes
    # a running host. Refuse to overwrite any local modifications.
    bundle = hashlib.sha256()
    for key, data in sorted(files.items()):
        bundle.update(key.encode() + b"\0" + hashlib.sha256(data).digest())
    out = OUT / bundle.hexdigest()[:16] / "game"
    for key, data in files.items():
        dest = out / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            dest.write_bytes(data)
        if dest.read_bytes() != data:
            raise ValueError(f"local edit in {dest}")
    if version(out).keys() != files.keys() or (out / "game.director").exists():
        raise ValueError(f"unexpected files in {out}")
    return out


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    print(build())
