"""Native snapshots after lifting the ward gates, bells and the two floods."""
import json
from pathlib import Path
import sys
from look import capture,VIEWS
from castle.plan import GATES,MOTION

def make(dest,target):
    frames=["arena","arena2","arena","arena2","breaker","altar","arena","breaker","altar","forge2","leap","ward"]
    events=[(2,MOTION["flood"]),(6,MOTION["break"]),(9,MOTION["forge"]+MOTION["cloister"]),
            (10,GATES["ward"]["parts"])]
    coords={}
    for raw in (Path(dest)/"castle.world").read_text().splitlines():
        if ".position " in raw:
            key,*args=raw.split()
            coords[int(key.split('.')[0])]=tuple(map(float,args))
    code=""
    for tick,parts in events:
        for i,dx,dy,dz in parts:
            x,y,z=coords[i]
            code+=f"if (w.tick==={tick-1}) w.body({i})!.place({x+dx},{y+dy},{z+dz});\n"
    names=[]
    for j,key in enumerate(frames):
        k=key+str(j)
        VIEWS[k]=VIEWS[key]
        names.append(k)
    capture(dest,target,names,setup=code)

make(sys.argv[1],sys.argv[2])
