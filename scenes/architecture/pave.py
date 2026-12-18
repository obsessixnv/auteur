"""Dress the walkable flagstones of a district. Leave the control drawing untouched."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from authoring.architecture import build, read


def grating():
    """Fourteen iron drain covers per side. The two bearers sit below
    the fastening straps. Their top faces clear one another at the crosses."""
    return dict(name="grating", material="iron", at=[0, 0, -8.32],
                repeat=dict(count=14, step=[0, 0, 1.28]), items=[
        dict(name="crossbars", op="block", at=[0, .182, -.56], size=[.23, .026, .046],
             repeat=dict(count=8, step=[0, 0, .16])),
        dict(name="bearers", op="block", at=[-.042, .184, 0], size=[.019, .025, 1.265],
             repeat=dict(count=2, step=[.084, 0, 0])),
        dict(name="saddle", op="block", at=[0, .186, -.638], size=[.224, .024, .053]),
        dict(name="pins", op="lathe", at=[-.064, .194, -.638], sides=6, smooth=False,
             profile=[[.017, 0], [.017, .005], [.013, .007]],
             repeat=dict(count=2, step=[.128, 0, 0])),
        dict(name="tie", op="block", at=[0, .19, 0], size=[.08, .015, .08], rotate=[0, 45, 0])
    ])


def weathered(source):
    drawing = deepcopy(source)
    finish = drawing["materials"]["paving"]
    finish.update(kind="flagstone", span=3.56, base="655f56", patina="343b3c",
                  roughness=.568, depth=.0078, wet=.78, wear=.81, resolution=2048)
    court = next(a for a in drawing["assemblies"] if a["name"] == "court")
    for item in court["items"]:
        if item["name"] == "middle":
            item.update(rows=24, columns=8, variation=.35)
            # A broad way through the middle and a lighter turn to the sally stair.
            item["traffic"] = [[.1, -9, -.21, 9, 2.4], [-.65, -.61, 4.2, -.61, 1.08]]
        elif item["name"] == "aisles":
            item.update(rows=22, variation=.31)
            item["traffic"] = [[-1.77, -.61, 1.77, -.61, 1.12]]
        else:
            continue
        item.update(wear=.81, bevel=.012, joint=.007)
    for surface in drawing["navigation"]["surfaces"]:
        if surface["material"] == "paving" and "tiles" in surface:
            surface.update(wear=.74, bevel=.012)
            if surface["name"] == "quay":
                surface["tiles"] = [14, 14]
    drain = drawing["definitions"]["drain"]
    drain[:] = [grating() if part["name"] == "grating" else part for part in drain]
    return drawing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--resolution", type=int)
    args = parser.parse_args()
    report = build(weathered(read(args.drawing)), args.out, root=args.drawing.parent,
                   jobs=args.jobs, resolution=args.resolution)
    print(f"{report['triangles']:,} triangles in {len(report['models'])} batches")


if __name__ == "__main__":
    main()
