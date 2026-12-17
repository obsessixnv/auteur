"""Audit the Votary's parry and the return strike in a mounted trace.

The supplied reply recording takes the chain at the eye of the first
link. Earlier or later taps can meet the chain farther out. Every link,
the steel, the flash and the sound must remain together through hit stop.
"""
import math
import re
from argparse import ArgumentParser
from pathlib import Path

from check_pose import anchor, poses


def nearest(point,a,b):
    v=[b[i]-a[i] for i in range(3)]
    d=sum(x*x for x in v)
    u=sum(v[i]*(point[i]-a[i]) for i in range(3))/d
    return math.dist(point,[a[i]+max(0,min(u,1))*v[i] for i in range(3)])


def check(trace,impact=510,*,story=True):
    ids=[114,115,10003,*range(10021,10026)]
    error=drift=seam=0.
    cues=[]
    caught=None
    for tick,bodies,row in poses(trace,ids,impact-20,impact+(48 if story else 4)):
        v={k:float(x) for pair in row["values"].split() for k,x in [pair.split("=")]}
        assert v["hp"]==120 and v["deaths"]==0,(tick,v["hp"])
        sounds=row["sounds"]
        if tick==impact-20:
            assert f"sound {tick} warning at" in sounds
            if story:
                assert v["ui_tutorial"]==19
        if tick==impact:
            assert " sweep " not in sounds and " pain " not in sounds
            assert v["e0_broken"]==65 and v["parries"]==1
            assert v["ui_tutorial"]==20
            sound=re.search(r" parry at (-?\d+) (-?\d+) (-?\d+) ",sounds)
            assert sound,sounds
            cues.append(tuple(int(q)/1000 for q in sound.groups()))
            flashes=[k[:-5] for k,n in v.items()
                     if k.startswith("rite_") and k.endswith("_start") and n==v["clock"]]
            assert len(flashes)==1,flashes
            cues.append(tuple(v[flashes[0]+k] for k in "xyz"))
        if impact<=tick<=impact+4:
            assert v["mode"]==8 and v["reply"]==42
            fork=v["pil_l_reed_fork"]
            point=anchor(bodies[114],-.096,-.253-.7*fork,.7*.027)
            chain=[anchor(bodies[10003],.122,-.048,-.058)]
            for i in range(10021,10026):
                seam=max(seam,math.dist(chain[-1],bodies[i][:3]))
                chain.append(anchor(bodies[i],0,-.18 if i<10025 else -.165,0))
            error=max(error,min(nearest(point,a,b) for a,b in zip(chain,chain[1:])))
            if caught is None:
                caught=bodies
            for i in ids:
                drift=max(drift,math.dist(caught[i],bodies[i]))
            assert max(math.dist(point,c) for c in cues)<.001,(tick,point,cues)
        if story and tick==impact+22:
            assert v["mode"]==9 and v["age"]==13 and v["ripostes"]==1
            assert v["e0_hp"]==35 and f"sound {tick} riposte at" in sounds
        if story and tick==impact+48:
            assert v["e0_hp"]==0 and v["kills"]==1
    assert seam<.0005 and drift<.0005 and error<.002,(seam,drift,error)
    return error,seam,drift


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("trace",type=Path)
    args=parser.parse_args()
    gap,seam,drift=check(args.trace)
    print(f"Parry gap {gap*1000:.3f} mm, chain seam {seam*1000:.3f} mm, "
          f"largest change during the hold {drift:.6f}")
