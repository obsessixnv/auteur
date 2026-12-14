"""Different directions for the same performer. Run at the repo root."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
import os
import subprocess as sp
import sys

SCENE = Path("scenes/body/signal")
sys.path.insert(0,str(SCENE.resolve()))
from build import build, gestures

SEEDS = range(53761,53781)
RULES = SCENE/"rules"
ENG = Path(os.environ.get("ENG","target/debug/eng"))
OBSERVER = Path(os.environ.get("OBSERVER","target/debug/examples/gesture"))


def script(seed):
    r = Random(seed)
    t = r.randrange(75,117)
    cues = []
    for name,lo,hi in (("wave",155,186),("point",123,171),("sit",310,368)):
        span = r.randrange(lo,hi)
        cues.append((t,t+span,name))
        t += span+r.randrange(15,35)
    start = dict(x=r.uniform(-1.0,1.0), z=r.uniform(-1.0,1.0),
                 height=r.uniform(.985,.993), top=r.uniform(.439,.470),
                 back=r.uniform(-.448,-.410))
    return cues, start, r.uniform(-1.65,-1.55), r.uniform(.49,.67), r.uniform(.418,.54)


def prepare(root):
    for seed in SEEDS:
        folder = root/str(seed)
        cues, start, pitch, dip, wall = script(seed)
        actions = gestures(pitch,dip)
        end = cues[-1][1]
        point = cues[1]
        hold = point[1]-point[0]
        isolated = [(90,90+hold,"point")]
        for label,ticks,params in [
            ("actor",end,dict(cues=cues)),
            ("idle",end,dict(cues=[])),
            ("air",end,dict(cues=cues,seat=False)),
            ("free",90+hold,dict(cues=isolated)),
            ("block",90+hold,dict(cues=isolated,wall=wall)),
            ("lower",90+hold,dict(cues=isolated,clips=gestures(pitch+.55,dip))),
        ]:
            path = folder/label
            params.setdefault("clips",actions)
            build(path,**start,**params)
            yield path,ticks


def playback(path, ticks):
    cues = script(int(path.parent.name))[0]
    start = cues[1][0] + (int(path.parent.name)%3)*70
    cmd = [ENG,"run",path/"game.world","--rules",RULES,"--inputs",path/"play.log",
           "--timeline",path/"show.timeline"]
    for first,label in [(0,"play"),(start,"seek")]:
        out = path/f"{label}.hashes"
        sp.run([*cmd,"--ticks",str(ticks-first),"--from",str(first),"--hashes",out],
               check=True,stdout=sp.PIPE,timeout=140)


def run(root):
    cases = list(prepare(root))
    commands = "".join(f"{path} {ticks}\n" for path,ticks in cases)
    print(f"{len(cases)} scenes, {sum(n+1 for _,n in cases)} observations",flush=True)
    with ThreadPoolExecutor(2) as pool:
        replays = [pool.submit(playback,path,n) for path,n in cases if path.name=="actor"]
        with (root/"observations.csv").open("w") as out:
            sp.run([OBSERVER,RULES],env={**os.environ,"JOBS":os.environ.get("JOBS","5")},
                   text=True,input=commands,stdout=out,check=True,timeout=360)
        for job in replays:
            job.result()
    print("Completed 20 full engine runs, 20 seeks and all observer cases")


if __name__=="__main__":
    run(Path(sys.argv[1]))
