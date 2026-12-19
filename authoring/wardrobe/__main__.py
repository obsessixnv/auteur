"""Dress or restore a generated combat directory.

    python3 -B -m authoring.wardrobe dress DIRECTORY [--draft] [--outfit 100=warden] [--outfit 200=none]
    python3 -B -m authoring.wardrobe undress DIRECTORY
    python3 -B -m authoring.wardrobe list
"""
import argparse
import json
from pathlib import Path

from . import designs, dress, undress


def main():
    parser = argparse.ArgumentParser(prog="python3 -B -m authoring.wardrobe", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    put = commands.add_parser("dress", help="replace the drawings of combat.fragment or scene.world")
    put.add_argument("directory", type=Path)
    put.add_argument("--draft", action="store_true", help="512 px maps and fewer shading rays")
    put.add_argument("--outfit", action="append", default=[], metavar="ID=NAME",
                     help="a design for one actor, or ID=none to leave it as it is")
    put.add_argument("--copy", action="append", default=[], metavar="NEW=SOURCE",
                     help="give a roster copy the source outfit with its own pivots")
    put.add_argument("--jobs", type=int, default=6, choices=range(1, 9), help="parallel baking workers")
    put.add_argument("--no-ao", action="store_false", dest="occlusion", help="older renderer")
    put.add_argument("--sway", action="store_true",
                     help="cloth trails the body on pivots of its own; adds bodies, values and a rule")
    commands.add_parser("undress", help="restore the recorded text and remove the art").add_argument(
        "directory", type=Path)
    commands.add_parser("list", help="name the designs")
    args = parser.parse_args()
    if args.command == "list":
        for name, module in designs().items():
            print(f"{name}: {module.__doc__.strip().splitlines()[0]}")
    elif args.command == "undress":
        undress(args.directory)
        print(f"restored {args.directory}")
    else:
        def choices(items, *, copy=False):
            values = {}
            for item in items:
                actor, _, name = item.partition("=")
                if not actor.isdecimal() or not (name.isdecimal() if copy else name in (*designs(), "none")):
                    parser.error(f"unexpected selection {item!r}")
                if int(actor) in values:
                    parser.error(f"repeated actor {actor}")
                values[int(actor)] = int(name) if copy else name
            return values
        chosen = choices(args.outfit)
        for report in dress(args.directory, outfits=chosen, draft=args.draft, occlusion=args.occlusion,
                            sway=args.sway, copies=choices(args.copy, copy=True), jobs=args.jobs):
            sizes = ", ".join(f"{name.split('_', 1)[1]} {a['size']} px at {a['texels_per_metre']:.0f} px/m"
                              for name, a in report["atlases"].items())
            print(f"{report['base']} {report['design']}: {report['triangles']:,} triangles in "
                  f"{len(report['meshes'])} meshes. {sizes}")


if __name__ == "__main__":
    main()
