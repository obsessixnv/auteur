"""Run with python3 -m authoring.architecture."""

from argparse import ArgumentParser
import json
from inspect import signature
from pathlib import Path
from subprocess import TimeoutExpired

from . import build, compare, pick
from .project import OPERATORS


def main():
    parser = ArgumentParser(description="Compile metric architectural drawings for Auteur.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("tools", help="List primitives and their parameters")
    hit = commands.add_parser("pick", help="Identify the drawing part at a surveyed picture pixel")
    hit.add_argument("report", type=Path, help="report.json beside the drawing assets")
    hit.add_argument("survey", type=Path, help="Survey captured with --faces on")
    hit.add_argument("--pixel", type=int, nargs=2, required=True, metavar=("X", "Y"))
    source = ArgumentParser(add_help=False)
    source.add_argument("drawing", type=Path)
    source.add_argument("out", type=Path, help="New directory")
    source.add_argument("--resolution", type=int, help="Cap generated material size for previews")
    source.add_argument("--jobs", type=int, default=1, help="Bake up to 8 maps in parallel")
    command = commands.add_parser("build", parents=[source], help="Write local assets, world and measurements")
    command.add_argument("--blockout", action="store_true", help="Plain layout pass")
    command.add_argument("--cache", type=Path, help="Reuse unchanged meshes and generated maps here")
    pair = commands.add_parser("compare", parents=[source], help="Capture matching native PBR views")
    pair.add_argument("--views", type=int, nargs="+", help="Use these IDs, or all authored views")
    pair.add_argument("--size", default="1280x720")
    pair.add_argument("--step", type=int, default=3, help="Odd survey spacing in pixels")
    pair.add_argument("--minimum", type=float, default=.01, help="Minimum fraction of changed samples")
    args = parser.parse_args()
    if args.command == "tools":
        for name, operation in OPERATORS.items():
            params = list(signature(operation).parameters.values())[1:]
            print(f"{name}({', '.join(map(str, params))})\n    {operation.__doc__}")
        return
    try:
        if args.command == "pick":
            print(json.dumps(pick(args.report, args.survey, *args.pixel), indent=2))
            return
        if args.command == "compare":
            report = compare(args.drawing, args.out, views=args.views, size=args.size, step=args.step,
                             minimum=args.minimum, jobs=args.jobs, resolution=args.resolution)
            for view in report["views"]:
                print(f"view {view['camera']['view']}  {view['changed']}/{view['samples']} changed  "
                      f"required {view['required']}")
            print(args.out/"comparison.json")
            if not report["passed"]:
                raise SystemExit(1)
            return
        report = build(args.drawing, args.out, blockout=args.blockout,
                       resolution=args.resolution, jobs=args.jobs, cache=args.cache)
    except (OSError, ValueError, TypeError, KeyError, TimeoutExpired) as err:
        parser.error(str(err))
    print(f"{args.out / 'scene.world'}  {len(report['models'])} batches  "
          f"{report['triangles']}/{report['budget']} triangles  "
          f"{len(report['probes'])} rays passed")


if __name__ == "__main__":
    main()
