"""Generate the Watch outfit for a file-bound Auteur walker. No external art."""
import argparse
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from scenes.look.rescue import buoyancy, helmet, parts, shell

# Imported skin slot (zero is the chest), rigid model and optional lamp mask.
ATTACHMENTS = ((1, "helmet", True), (0, "pfd", False),
               (2, "belt", False), (0, "comms", True))
FIRST = 7301


def generate(out):
    """Write all 16 local files. Re-running intentionally replaces this outfit."""
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    shell.cut(out)
    helmet.make(out)
    buoyancy.make(out)
    request = dict(out=str(out.resolve()), size=shell.SIZE, pad=shell.PAD,
                   panels=shell.PANELS, enamel=parts.PANELS)
    subprocess.run(["node", HERE/"paint.mjs"], input=json.dumps(request), text=True, check=True)


def parents(ids, first=FIRST):
    return {first+i: ids[slot] for i, (slot, _, _) in enumerate(ATTACHMENTS)}


def dress(world, folder="models/crew", chest=10, first=FIRST):
    """Return a world text replacing one existing fitted Porter outfit.

    Preserve the binding order and all gameplay fields. An explicit chest
    colour can tint the dyeable fabric. The four mounts use parent-local axes.
    """
    folder = PurePosixPath(folder)
    if folder.is_absolute() or ".." in folder.parts or any(c.isspace() for c in str(folder)):
        raise ValueError("use a local model directory relative to the world")
    lines = world.splitlines()
    fields = {}
    for i, line in enumerate(lines):
        words = line.split("#", 1)[0].split()
        if words:
            fields[words[0]] = (i, words[1:])
    if "world.complete" not in fields or f"{chest}.skin" not in fields:
        raise ValueError(f"expected a complete world with {chest}.skin")
    index, (old, *parts) = fields[f"{chest}.skin"]
    ids = [chest, *map(int, parts)]
    if (len(set(ids)) != 13 or len(ids) != 13 or old == "hiker" or
            any(fields.get(f"{i}.shape", (None, None))[1] != ["bone"] for i in ids)):
        raise ValueError("use a 13-part file-bound Porter with fitted bone shapes")
    mounts = []
    for i, (slot, name, lit) in enumerate(ATTACHMENTS, first):
        if any(key.startswith(f"{i}.") for key in fields):
            raise ValueError(f"mount ID {i} is occupied")
        mounts += [f"{i}.mount {ids[slot]}", f"{i}.model {folder/name}.gltf"]
        if lit:
            mounts.append(f"{i}.emission .7 .8 .9 mask")
    lines[index] = lines[index].replace(old, str(folder/"watch.gltf"), 1)
    lines[index+1:index+1] = mounts
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="directory for the five models, recipes and six PNGs")
    args = parser.parse_args()
    generate(args.out)
