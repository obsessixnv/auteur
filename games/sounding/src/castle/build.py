"""Generate this independent portion of Saltwake and its navigation data."""
from pathlib import Path
import argparse
import sys
import time

# Run directly or from a containing asset build.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from castle import plan


def fmt(x):
    return " ".join(f"{n:.6g}" for n in x)


def coarse():
    """Navigation proxy for movement work and visual collision checks."""
    blocks=[]
    n=11000

    def box(b, colour=(.245,.262,.275), i=None):
        nonlocal n
        if i is None:
            i,n=n,n+1
        x,z,X,Z,y,Y=b
        blocks.extend((f"{i}.body static",f"{i}.collision off",
                      f"{i}.shape box {fmt((X-x,Y-y,Z-z))}",
                      f"{i}.position {fmt(((X+x)/2,(y+Y)/2,(z+Z)/2))}",
                      f"{i}.colour {fmt(colour)}"))

    floors={"wreck":(.28,.155,.06),"plank":(.29,.18,.1),
            "beach":(.59,.5,.4),"cloister":(.16,.3,.34)}
    for d in plan.DECKS:
        count=max(1,round(abs(d.y0-(d.y1 or 0))/.14)) if d.y1 is not None else 1
        for j in range(count):
            x,z,X,Z=d.x0,d.z0,d.x1,d.z1
            if d.axis=="x":
                dx=(X-x)/count
                x,X=x+dx*j,x+dx*(j+1)
            else:
                dz=(Z-z)/count
                z,Z=z+dz*j,z+dz*(j+1)
            y=d.height((x+X)/2,(z+Z)/2)
            box([x,z,X,Z,y-.5,y],floors.get(d.name,(.35,.355,.37)))
    for b in plan.blockers():
        box(b)
    for sign,key in [(-1,"fire_seal"),(1,"rain_seal")]:
        x=sign*8*.277
        box([x-.67,11.98,x+.67,12.02,6.1,7.43],(.83,.59,.19),plan.MOTION[key][0][0])
    for name,g in plan.GATES.items():
        box(g["wall"],(.36,.19,.09), g["parts"][0][0])
    box([-13,-65,13,-39,22.58,22.64],(.11,.24,.31),10041)
    box([-5,-65,5,-64.7,23,31],(.52,.3,.19),10042)
    for i,x in ((10051,-12.5),(10052,12.5)):
        box([x-.2,-52.8,x+.2,-51.2,23,27],(.16,.29,.32),i)
    box([-10,-54,10,-53,22.64,22.67],(.19,.28,.35),10053)
    box([-4,-64.4,4,-63.1,22.53,22.58],(.19,.28,.35),10054)
    for part in plan.MOTION["surge"]:
        y=-9.04 if part[0]==10059 else -4.5
        box([20.4,136.4,20.6,136.6,y-.1,y+.1],(.22,.38,.54),part[0])
    blocks.extend(f"value.hearth_{j} 1" for j in range(6))
    for key,lever in (("quench","blue_handle"),("break","gold_handle")):
        x,y,z=plan.PLACES[key]
        y+=1.07
        box([x-.402,z-.074,x+.402,z+.074,y-.071,y+.071],(.96,.75,.49),plan.MOTION[lever][0][0])
    for name in ("relic","forge","cloister"):
        x,y,z=plan.PLACES[name]
        r=.35 if name=="relic" else 1.07
        box([x-r,z-r,x+r,z+r,y+1,y+1+2*r],(.92,.56,.14),plan.MOTION[name][0][0])
    for name in ("ring_w","ring_e","rest","high","quench","break","shortcut"):
        x,y,z=plan.PLACES[name]
        if not name.startswith("ring"):
            y+=1.55
        box([x-.25,z-.25,x+.25,z+.25,y-.25,y+.25],(.9,.76,.35))
        blocks.extend((f"{n-1}.emission 1 .55 .11", f"{n-1}.light 1 .65 .3 1600 7"))
    blocks.extend(("world.sun .6 .61 -.43 1 .88 .75 4400",
                   "world.ambient .54 .72 .9 450","world.skylight .46",
                   "world.fog .6 .72 .77 .007","world.particles soft"))
    return blocks


def build(dest,proxy=False,draft=False):
    started=time.perf_counter()
    dest=Path(dest)
    (dest/"models"/"stone").mkdir(parents=True,exist_ok=True)
    plan.save(dest/"route.json")
    if proxy:
        from castle.rigging import wind_rule
        rows=coarse()
        wind_rule(dest,[])
        (dest/"castle.world").write_text("\n".join(rows)+"\n")
    else:
        from castle.compose import compose
        compose(dest,draft=draft)
    print(f"Saltwake · {len(plan.DECKS)} decks · {len(list(plan.blockers()))} blockers · {time.perf_counter()-started:.1f} s")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dest",type=Path)
    cli.add_argument("--proxy",action="store_true",help="Draw collision solids and numbered gate bodies")
    cli.add_argument("--draft",action="store_true",help="Render all materials at half resolution")
    opts=cli.parse_args()
    build(opts.dest,opts.proxy,opts.draft)
