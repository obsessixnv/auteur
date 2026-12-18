"""Independent walkability check for Saltwake's exported navigation.

Sample one foot position every quarter metre. Flood from each side of the
breach with a human-width capsule. Opening the ward should expose the west
eye, and the shortcut should join both sides without the chain. Reach at
each lever excludes the space occupied by the object itself.
"""
from collections import defaultdict,deque
from pathlib import Path
import argparse
import json
import numpy as np


STEP=.25
SIDES=((1,0),(-1,0),(0,1),(0,-1))


def populate(data,opened,r=.37,h=1.86):
    """Cover every deck independently, then index by horizontal grid column."""
    out=defaultdict(list)
    walls=data["walls"]+[g["wall"] for k,g in data["gates"].items() if k not in opened]
    for name,row in zip(data["names"],data["floors"]):
        a,b,c,d,sw,se,nw,ne=row
        i,j=np.meshgrid(np.arange(round(a/STEP),round(c/STEP)),
                        np.arange(round(b/STEP),round(d/STEP)))
        i=i.ravel()
        j=j.ravel()
        x=(i+.5)*STEP
        z=(j+.5)*STEP
        u,v=(x-a)/(c-a),(z-b)/(d-b)
        y=((1-u)*nw+u*ne)*(1-v)+((1-u)*sw+u*se)*v
        good=np.ones(len(x),dtype=bool)
        for x0,z0,x1,z1,y0,y1 in walls:
            if x0>=c+r or x1<=a-r or z0>=d+r or z1<=b-r:
                continue
            if y1<=min(sw,se,nw,ne)+.2 or y0>=max(sw,se,nw,ne)+h:
                continue
            dx=np.maximum(0,np.maximum(x0-x,x-x1))
            dz=np.maximum(0,np.maximum(z0-z,z-z1))
            good&=~((dx**2+dz**2<r*r)&(y1>y+.2)&(y0<y+h))
        for t in np.flatnonzero(good):
            out[(int(i[t]),int(j[t]))].append((float(y[t]),name))
    return out


def cell(p):
    x,y,z=p
    return (int(x//STEP),int(z//STEP))


def walk(data,opened,origin,want,excluding):
    grid=populate(data,set(opened))
    p=data["places"][origin]
    x,z=cell(p)
    candidates=[((i-x)**2+(j-z)**2,i,j,y,name)
                for i in range(x-9,x+10) for j in range(z-9,z+10)
                for y,name in grid.get((i,j),()) if abs(y-p[1])<.2]
    assert candidates,("no footing near",origin)
    distance,x,z,y,name=min(candidates)
    assert distance*STEP**2<2.25**2
    reached={(x,z,name):0}
    queue=deque([(x,z,y,name)])
    while queue:
        i,j,y,name=queue.popleft()
        for u,v in SIDES:
            for yy,tag in grid.get((i+u,j+v),()):
                key=(i+u,j+v,tag)
                if abs(yy-y)>.18 or key in reached:
                    continue
                reached[key]=reached[i,j,name]+1
                queue.append((i+u,j+v,yy,tag))
    def near(point):
        p=data["places"][point]
        x,z=cell(p)
        distance=2.65
        k=int(distance/STEP)+1
        found=[]
        for i in range(x-k,x+k+1):
            for j in range(z-k,z+k+1):
                for yy,name in grid.get((i,j),()):
                    if abs(yy-p[1])>1.17:
                        continue
                    d2=((i+.5)*STEP-p[0])**2+((j+.5)*STEP-p[2])**2
                    if d2<=distance**2 and (i,j,name) in reached:
                        found.append(reached[i,j,name])
        return min(found)*STEP if found else None
    status={k:near(k) for k in want+excluding}
    desc=origin+" with "+(", ".join(opened) if opened else "gates closed")
    for k in want:
        assert status[k] is not None,("unreachable",k,desc)
    for k in excluding:
        assert status[k] is None,("bypass",k,desc)
    decks={name for x,z,name in reached}
    print(f"{desc:40} {len(reached)*STEP**2:7.1f} m² across {len(decks):2} decks")
    return decks


def audit(data):
    lower=["rest","relic","forge","cloister"]
    return_path=["shortcut","lookout","high"]
    heart=["ora","quench","break"]
    walk(data,[],"wreck",lower,["land_w","land_e"]+return_path+heart)
    walk(data,["ward"],"wreck",lower+["land_w"],["land_e"]+return_path+heart)
    walk(data,["ward"],"land_e",return_path,["land_w","wreck"]+lower+heart)
    walk(data,["ward","shortcut"],"rest",return_path+["land_e","land_w"],heart)
    decks=walk(data,["ward","shortcut","arena"],"wreck",lower+return_path+heart,[])
    assert decks==set(data["names"]),("missing decks",set(data["names"])-decks)
    print("Both routes and all interactable stations reached.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dest",type=Path)
    opt=cli.parse_args()
    audit(json.loads((opt.dest/"route.json").read_text()))
