"""Profile a recorded Auteur case in the same project environment used to play it."""
import argparse
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from authoring.project import Project


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("sizes",nargs="*")
    parser.add_argument("--render",choices=["pbr","balanced"],default="pbr")
    args=parser.parse_args()
    project=Project(args.project.absolute())
    for size in args.sizes or ['1920x1080','2560x1440']:
        with project.command('profile','scene') as command:
            print(size,args.render,flush=True)
            subprocess.run(command+['--inputs','takes/clean.log','--ticks','750','--frames','240',
                                    '--size',size,'--render',args.render],
                           cwd=project.root,env=project.environment(),check=True,timeout=240)
