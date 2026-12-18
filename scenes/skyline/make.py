"""Bake an angular panorama and distant landscape to layer into an existing world."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from authoring import skyline


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--source", type=Path, help="world supplying the key light and fog")
    p.add_argument("--place", choices=("port", "alpine"), default="port")
    p.add_argument("--seed", type=int, default=skyline.DEFAULT_SEED)
    p.add_argument("--base", type=int, help="first object ID")
    p.add_argument("--centre", type=float, nargs=3, default=skyline.DEFAULT_CENTRE)
    p.add_argument("--heading", type=float, default=0., help="degrees from -Z toward +X")
    p.add_argument("--cover", type=float, default=skyline.DEFAULT_COVER)
    p.add_argument("--disk", type=float, default=skyline.DEFAULT_DISK, help="apparent radius in degrees")
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--draft", action="store_true", help="use a lower resolution sky")
    p.add_argument("--sky-only", action="store_true", help="omit all models")
    p.add_argument("--drawing", type=Path, help="compatible neighbouring roof drawing")
    args = p.parse_args()
    report = skyline.build(args.out, place=args.place, source=args.source or "", jobs=args.jobs,
                           seed=args.seed, base=args.base, draft=args.draft, cover=args.cover,
                           disk=args.disk, drawing=args.drawing, landscape=not args.sky_only,
                           centre=args.centre, heading=args.heading)
    print(f"{args.out}/skyline.fragment  {report['triangles']} triangles  "
          f"{len(report['models'])} batches  {report['bytes']} bytes")
