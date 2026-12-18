"""Install the follow camera in a new copy of an editable project."""
import argparse
from pathlib import Path
from . import create

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("source",type=Path)
parser.add_argument("out",type=Path)
parser.add_argument("--views",nargs="+",type=int,default=[1])
parser.add_argument("--stage")
args=parser.parse_args()
try:
    print(create(**vars(args)).root)
except (ValueError,OSError) as error:
    parser.error(str(error))
