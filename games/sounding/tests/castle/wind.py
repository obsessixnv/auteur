"""Film the moving rig on the wreck, the lookout shots and the sea gate."""
from look import capture,VIEWS
import argparse


def move(a,b,t):
    t=t*t*(3-2*t)
    return tuple(tuple(x+(y-x)*t for x,y in zip(p,q)) for p,q in zip(VIEWS[a],VIEWS[b]))


def make(source,dest,size="640x360",mode="sail"):
    shots=[]
    if mode=="sail":
        shots=[("wind_sail",VIEWS["wind_sail"])]*84+[("wind_gate",VIEWS["wind_gate"])]*54+[("guard",VIEWS["guard"])]*42
    elif mode=="bay":
        shots=[("over",move("over","out",i/136)) for i in range(137)]
        shots.extend(("deck",move("deck","deck2",i/147)) for i in range(148))
    names=[]
    for i,(tag,view) in enumerate(shots):
        name=f"{tag}_{i:03}"
        names.append(name)
        VIEWS[name]=view
    capture(source,dest,names,size)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source")
    cli.add_argument("dest")
    cli.add_argument("--size",default="640x360")
    cli.add_argument("--mode",choices=("sail","bay"),default="sail")
    make(**vars(cli.parse_args()))
