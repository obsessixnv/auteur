"""Identify the piece of an architectural drawing at a native survey sample."""

from pathlib import Path
import json

from ..project import read, require
from .materials import image_name
from .mesh import MAX_TRIANGLES, source_key
from .space import count, label


def _bytes(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 64*1024*1024:
        raise ValueError(f"Expected a local model file up to 64 MiB at {path}")
    return path.read_bytes()


def _revision(folder, model):
    # Match store::model::load for a Batch.write model. Each unique map is
    # read once in material order. Never follow a path supplied by a survey
    # or by a glTF URI. All file names are derived from drawing identifiers.
    stem = folder/f"mesh_{model['id']}"
    data = _bytes(stem.with_suffix(".bin"))
    text = _bytes(stem.with_suffix(".gltf"))
    doc = json.loads(text)
    require(model.get("source_key") == source_key(model, data, doc),
            "Drawing ranges or geometry have changed. Rebuild the drawing and survey it again.")
    images = doc["images"]
    require(isinstance(images, list) and len(images) in (3, 4), "Expected architecture maps")
    files = [image_name(model["material"], channel)
             for channel in ("base", "normal", "finish", "occlusion")[:len(images)]]
    require(images == [dict(uri=file) for file in files], "Unexpected drawing map names")
    revision = 0xcbf29ce484222325

    def feed(raw):
        nonlocal revision
        for byte in raw:
            revision = (revision ^ byte)*0x100000001b3 & 0xffffffffffffffff

    feed(_bytes(stem.with_suffix(".recipe")))
    feed(text)
    feed(data)
    for file in files:
        pixels = _bytes(folder/file)
        feed(len(pixels).to_bytes(8, "little"))
        feed(pixels)
    return f"{revision:016x}"


def _source(report, owner, face):
    require(owner["kind"] in ("model", "mount") and not owner["reduced"],
            "A drawing feature requires an unreduced architectural model")
    meta = read(report)
    name = label(meta["name"])
    folder = report.parent/name
    require(not folder.is_symlink(), "Use a local drawing folder")
    matches = [m for m in meta["models"] if str(m["id"]) == owner["id"]]
    require(len(matches) == 1, f"Expected exactly one drawing model for body {owner['id']}")
    model, = matches
    body = count(model["id"], 1, 2**32-1)
    size = count(model["triangles"], 1, MAX_TRIANGLES)
    require(owner["source"] == model["model"] == f"{name}/mesh_{body}.gltf" and
            size == owner["triangles"], "Survey and drawing model do not match")
    assembly = label(model["assembly"])
    material = label(model["material"])
    start = 0
    hit = None
    for region in model["ranges"]:
        feature = region["source"]
        require(count(region["first"], 0, size-1) == start and isinstance(feature, str)
                and feature, "Invalid drawing triangle ranges")
        length = count(region["count"], 1, size)
        if start <= face < start + length:
            hit = dict(assembly=assembly, material=material, feature=feature,
                       first=start, count=length, offset=face-start)
        start += length
    require(hit is not None and start == size, "Incomplete drawing triangle ranges")
    require(_revision(folder, model) == owner["revision"],
            "Drawing assets do not match the sampled model revision")
    return hit


def pick(report, survey, x, y):
    """Return the sampled owner and drawing part in the cell containing pixel (x,y)."""
    from ..art_direction.buffer import decode

    samples = decode(Path(survey).read_bytes())
    require(samples.triangles is not None, "Capture the survey with --faces on")
    h = samples.header
    step = h["step"]
    col = count(x, 0, h["width"]-1)//step
    row = count(y, 0, h["height"]-1)//step
    index = row*h["columns"] + col
    sampled = [min(col*step + step//2, h["width"]-1), min(row*step + step//2, h["height"]-1)]
    slot = samples.slots[index]
    owner = samples.owners[slot]
    face = samples.triangles[index] if slot else None
    part = _source(Path(report), owner, face) if slot else None
    return dict(camera=h, requested=[x,y], sampled=sampled, depth_m=samples.depths[index],
                owner=owner, triangle=face, part=part)
