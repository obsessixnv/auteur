"""Profile isolated views with optional lighting, projection and relief controls.

The test passes only a static scene to eng, with no characters, player rules
or persistence. The delivery team separately measures complete gameplay.
"""
from pathlib import Path
import argparse
import os
import subprocess
import time

from look import VIEWS
from castle.stonework import fmt


def variant(world,mode):
    if mode=="full":
        return world
    omit={
        "lights":(".light ",),
        "relief":(".relief ",),
        "projectors":(".projector ","world.projections "),
        "decals":(".decal ","world.decals "),
        "unlit":(".light ",".projector ","world.projections ",".decal ","world.decals ",".relief "),
    }
    return "".join(line for line in world.splitlines(keepends=True)
                   if not any(k in line for k in omit[mode]))


def profile(source,views,*,size,frames,render,mode):
    source=Path(source).absolute()
    world=(source/"castle.world").read_text()
    for key in views:
        for select in mode:
            a,b=VIEWS[key]
            header=f"1.view 56\n1.position {fmt(a)}\n1.target {fmt(b)}\n"
            dst=source/f"panel_{key}_{select}.world"
            dst.write_text(header+variant(world,select)+"world.complete\n")
            args=[os.environ["AUTEUR_ENGINE"],"profile",dst.name,
                  "--ticks",str(frames*4),"--frames",str(frames),
                  "--size",size,"--render",render]
            t=time.perf_counter()
            print(key,select,render,size,frames,flush=True)
            result=subprocess.run(args,cwd=source,capture_output=True,encoding="utf-8")
            output=result.stdout+result.stderr
            log=dst.with_suffix(".log")
            log.write_text(output)
            print(output.rstrip(),flush=True)
            print("Wall time",round(time.perf_counter()-t,3),"seconds",flush=True)
            result.check_returncode()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("views",nargs="+",choices=VIEWS.keys())
    parser.add_argument("--size",default="1280x720")
    parser.add_argument("--frames",type=int,default=60)
    parser.add_argument("--render",default="pbr")
    parser.add_argument("--mode",nargs="+",default=["full"],
                        choices=["full","lights","relief","projectors","decals","unlit"],
                        help="full keeps everything. Other modes omit a feature for comparison.")
    profile(**vars(parser.parse_args()))
