"""Create an Auteur project with local, versioned movement and combat rules."""
import argparse
from pathlib import Path
from . import create

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("out", type=Path, help="a new project directory")
parser.add_argument("--ids", type=int, nargs="+", required=True, help="stable actor IDs")
parser.add_argument("--source", type=Path, help="copy an existing project")
parser.add_argument("--stage", help="stage to receive actor state, default is the first")
args = parser.parse_args()
game = create(args.out, args.ids, args.source, args.stage)
print(game.root)
