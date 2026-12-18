"""Add delayed decisions to a copy of an editable combat project."""
import argparse
from pathlib import Path
from . import create

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--ids", nargs="+", type=int, required=True)
parser.add_argument("--stage")
args = parser.parse_args()
try:
    print(create(**vars(args)).root)
except (ValueError, OSError) as error:
    parser.error(str(error))
