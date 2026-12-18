"""Bake an angular environment and place authored, collision-free skyline layers."""
import json
from math import radians, sin
from pathlib import Path
import re
import subprocess

from ..architecture.materials import png
from ..architecture.space import count, scalar, unit, vector
from ..project import destination
from .distant import PORT, Reach, build_landscape

__all__ = ["build", "merge", "panorama", "PORT", "Reach"]

DEFAULT_SEED = 216715
DEFAULT_COVER = .504
DEFAULT_DISK = 3.72
DEFAULT_CENTRE = (0,0,0)


def _tokens(text):
    return [parts for line in text.splitlines() if (parts := line.split("#", 1)[0].split())]


def _world(source):
    if isinstance(source, Path):
        return source.read_text(encoding="utf-8")
    if not isinstance(source, str):
        raise ValueError("Supply the world text or a Path to it")
    return source


def _direction(text, field, fallback):
    records = [row for row in _tokens(text) if row[0] == field]
    if not records:
        return fallback
    if len(records) != 1 or len(records[0]) < 4:
        raise ValueError(f"Expected one XYZ triple in {field}")
    return tuple(map(float, records[0][1:4]))


def panorama(*, place="port", source="", seed=DEFAULT_SEED, jobs=1, draft=False,
             cover=DEFAULT_COVER, disk=DEFAULT_DISK, heading=0.):
    """Return a seamless RGB8 PNG and a report. Sun and fog default to the example lighting."""
    if place not in ("port", "alpine"):
        raise ValueError("Choose port or alpine")
    if type(draft) is not bool:
        raise ValueError("draft must be true or false")
    text = _world(source)
    alpine = place == "alpine"
    key = (.401, .348, -.681) if alpine else (-.742, .938, .288)
    haze = (.611, .701, .796) if alpine else (.374, .431, .518)
    sun = unit(vector(_direction(text, "world.sun", key)))
    if sun[1] < sin(radians(3)):
        raise ValueError("The sky volume needs a light at least 3 degrees above the horizon")
    fog = vector(_direction(text, "world.fog", haze), low=0, high=1)
    width = 1536 if draft else 3072
    recipe = dict(width=width, height=width*5//12, size=256 if draft else 448,
                  layers=42 if draft else 72, seed=count(seed, 1, 2**32-1), sun=sun,
                  fog=[255*k for k in fog], cover=scalar(cover, 0, 1), disk=scalar(disk, 0, 10),
                  alpine=alpine, heading=scalar(heading, -360, 360))
    script = Path(__file__).with_name("air.cjs")
    work = dict(recipe, jobs=count(jobs, 1, 8))
    raw = subprocess.run(["node", str(script)], input=json.dumps(work).encode(),
                         stdout=subprocess.PIPE, check=True).stdout
    return png(width, recipe["height"], raw), recipe


def merge(world, fragment):
    """Replace one optional horizon, preserve other lines, reject duplicate IDs."""
    world, fragment = _world(world), _world(fragment)
    existing, new = _tokens(world), _tokens(fragment)
    if sum(row[0] == "world.horizon" for row in existing) > 1:
        raise ValueError("Multiple horizons in the source world")
    if sum(row[0] == "world.horizon" for row in new) != 1:
        raise ValueError("Need one horizon in the fragment")
    if (sum(row[0] == "world.complete" for row in existing) != 1
            or existing[-1] != ["world.complete"]):
        raise ValueError("Expected world.complete at the end of the source world")
    if any(row[0].startswith("world.") and row[0] != "world.horizon" for row in new):
        raise ValueError("Skyline fragments cannot replace other world settings")

    def identities(rows):
        return {int(m[1]) for row in rows if (m := re.match(r"^(\d+)\.", row[0]))}

    duplicate = identities(existing) & identities(new)
    if duplicate:
        raise ValueError(f"Skyline ID {min(duplicate)} is already in use")
    result = []
    for line in world.splitlines():
        field = line.split("#", 1)[0].split()[:1]
        if field == ["world.complete"]:
            result.append(fragment.rstrip())
        if field != ["world.horizon"]:
            result.append(line)
    return "\n".join(result)+"\n"


def _records(models):
    yield "world.horizon skyline/sea.png 360 .6 0"
    if not models:
        return
    base = models[0]["id"]
    root = models[0]["at"]
    yield f"{base}.body static"
    yield f"{base}.shape ball .01"
    yield f"{base}.collision off"
    for model in models:
        key = model["id"]
        if key != base:
            yield f"{key}.mount {base}"
        offset = root if key == base else tuple(x-y for x, y in zip(model["at"], root))
        yield f"{key}.position "+" ".join(f"{n:.10g}" for n in offset)
        yield f"{key}.model {model['model']}"
        if model["lit"]:
            yield f"{key}.emission 1.94 1.26 .81 mask"
        else:
            yield f"{key}.unlit on"


def build(out, *, place="port", source="", seed=DEFAULT_SEED, jobs=1, draft=False,
          cover=DEFAULT_COVER, disk=DEFAULT_DISK, base=None, drawing=None, landscape=True,
          centre=DEFAULT_CENTRE, heading=0., reaches=PORT):
    """Write skyline.fragment, skyline/ and report.json to a new directory.

    Supply source as world text or a Path. Centre and heading place the
    outer landscape around the area of play. A neighbouring roof drawing
    already has world coordinates and follows its original placements.
    """
    if base is None:
        base = 23400 if place == "alpine" else 23000
    count(base, 1, 2**32-1000)
    centre = vector(centre, low=-9800, high=9800)
    if type(landscape) is not bool:
        raise ValueError("landscape must be true or false")
    text = _world(source)
    with destination(Path(out)) as dest:
        assets = dest/"skyline"
        assets.mkdir()
        image, sky = panorama(place=place, source=text, seed=seed, jobs=jobs, draft=draft,
                              cover=cover, disk=disk, heading=heading)
        (assets/"sea.png").write_bytes(image)
        models = []
        if landscape:
            models = build_landscape(assets, base, place, sky, text, drawing, centre, reaches)
        fragment = "\n".join(_records(models))+"\n"
        (dest/"skyline.fragment").write_text(fragment, encoding="utf-8")
        report = dict(place=place, centre=centre, sky=sky, models=models,
                      triangles=sum(m["triangles"] for m in models),
                      bytes=sum(p.stat().st_size for p in assets.iterdir()))
        (dest/"report.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n",
                                        encoding="utf-8")
    return report
