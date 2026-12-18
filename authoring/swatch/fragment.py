"""Fit metre-scaled swatches to a fresh copy of the observatory mechanism."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from authoring import architecture


def material(folder, slot):
    """Adapt the runtime maps, with physical units from the bake."""
    meta = json.loads((folder/"material.json").read_text())
    channels = [item["uri"] for item in meta["gltf"]["images"]]
    return dict(slot=slot, kind="maps", resolution=meta["pixels"], span=meta["tile_m"],
                depth=meta["tile_m"]*meta["relief"], relief=True,
                maps={Path(name).stem: f"{folder.name}/{name}" for name in channels})


def mechanism(root, output, control=False):
    doc = architecture.read(ROOT/"scenes/architecture/observatory.json")
    doc["assemblies"] = [part for part in doc["assemblies"]
                         if part["name"] in ("foundation", "drive", "dais")]
    doc["views"] = [view for view in doc["views"] if view["id"] == 2]
    doc["probes"] = []
    # Keep both UV repeats continuous around the changing radius. Increase
    # only the silhouette tessellation for this close-up in both variants.
    grip = next(row for row in doc["definitions"]["driving_wheel"] if row["name"] == "handle")
    grip.update(sides=48, turns=2)
    # Match the side count on the adjoining collar to avoid a scalloped join.
    cap = next(row for row in doc["definitions"]["driving_wheel"] if row["name"] == "caps")
    fitting = deepcopy(doc["definitions"][cap["use"]])
    fitting[0].update(sides=grip["sides"])
    cap["use"] = "grip_cap"
    doc["definitions"][cap["use"]] = fitting
    # A raking key exposes the contact surfaces beneath the overhang.
    # Keep both the lamps and times of day fixed across comparisons.
    doc["lights"].update(sun=[-.74, .53, .52, 1, .84, .71, 5750],
                         ambient=[.64, .78, .96, 403], skylight=.64, reflections=False)
    for lamp in doc.get("lamps", []):
        if lamp["id"] == 29802:
            lamp.update(lumens=710, range=2.1)
    bindings = {"ivory": "stone", "bronze": "bronze", "garnet": "leather", "brass": "polished"}
    for key, name in bindings.items():
        folder = root/(name + ("-coarse" if control else ""))
        doc["materials"][key] = material(folder, doc["materials"][key]["slot"])
    report = architecture.build(doc, output, root=root, resolution=512, jobs=2)
    (output/"game.levels").write_text("levels 1\nlevel mechanism scene.world\nlevels.complete\n")
    (output/"rules").mkdir()
    shutil.copyfile(HERE/"approach.ts", output/"rules/approach.ts")
    return report


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] != "--coarse"):
        raise SystemExit("usage: fragment.py CHECK_DIRECTORY NEW_DIRECTORY [--coarse]")
    report = mechanism(Path(sys.argv[1]), Path(sys.argv[2]), len(sys.argv) == 4)
    print(f'{len(report["models"])} meshes and {report["triangles"]} triangles')
