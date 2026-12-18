"""Import one local glTF animation as a read-only Auteur performance."""
import argparse
from pathlib import Path
from . import create

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("file",type=Path,help="local .gltf or .glb")
parser.add_argument("out",type=Path,help="new output directory")
parser.add_argument("--key",required=True,help="lower-case identifier for clip_KEY")
parser.add_argument("--animation",help="exact source action name, required for multiple actions")
parser.add_argument("--scale",type=float,default=1.,help="multiplier on source metres")
parser.add_argument("--root",help="joint to measure along the travel axis")
parser.add_argument("--ticks",type=int,help="interval count for travel_KEY")
parser.add_argument("--axis",nargs=3,type=float,default=(0.,0.,-1.),metavar=("X","Y","Z"))
parser.add_argument("--source",type=Path,help="install in a copy of an existing project")
args = parser.parse_args()
try:
    print(create(**vars(args)))
except (OSError,ValueError) as error:
    parser.error(str(error))
