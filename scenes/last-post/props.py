"""The Sonnenpass express bench. Only the model and track length change."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent / "body" / "tandem.world"
PARTS = {2: "rack", 3: "rack", 4: "express",
         5: "dock", 6: "beacon", 7: "foot",
         8: "dock", 9: "beacon", 71: "foot"}


def _bench(start, travel, ids):
    source = BENCH.read_text().splitlines()
    settings = dict(row.split() for row in source if row.startswith("value."))
    original = int(settings["value.steps"]) * float(settings["value.stride"])
    rows = []
    for line in source:
        owner, dot, field = line.partition(".")
        if not (dot and owner.isdigit() and int(owner) in ids):
            continue
        i = int(owner)
        if field.startswith("position "):
            _, x, y, z = field.split()
            s = float(z) + start + (travel-original if i > 4 else 0)
            rows.append(f"{i}.position {x} {y} {s:.9g}")
        elif field.startswith("colour "):
            rows.append(f"{i}.model post/{PARTS[i]}.gltf")
        else:
            rows.append(line)
    return rows


def receiver(start: float, travel: float) -> list[str]:
    """The right-hand plinth, across from 5, 6 and 7."""
    return _bench(start, travel, (8, 9, 71))


def build(out: Path, start: float, travel: float) -> list[str]:
    """Write all five designs once. Return the rack, parcel and left plinth."""
    dest = out / "post"
    dest.mkdir(parents=True, exist_ok=True)
    # Isolate the older glTF writer's output folder from the yard builder.
    subprocess.run([sys.executable, "-B", HERE/"art"/"express.py", dest], check=True)
    return _bench(start, travel, range(2, 8))
