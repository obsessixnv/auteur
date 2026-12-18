"""Film the eastern haven with the final lock left shut or opened."""
from argparse import ArgumentParser
import json
from pathlib import Path
from castle.harbour import CENTRE
from castle.plan import MOTION
from look import capture,VIEWS


DARK=(.263,.345,.446,.534,.646,.819)


def here(x,y,z):
    return (CENTRE[0]+x*.6-z*.8,y,CENTRE[2]+x*.8+z*.6)


def blend(a,b,t):
    return tuple(x+t*(y-x) for x,y in zip(a,b))


def scene(t):
    a=t*t*(3-2*t)
    eye=blend(here(-3.43,11.67,30.83),here(-1.857,12.418,30.064),a)
    focus=blend(here(.15,6.284,0),here(.45,6.491,-.381),a)
    return eye,focus


def shots(mode):
    if mode=="sites":
        for tag in ("over","out","deck","close"):
            yield tag,VIEWS[tag],0
        for lens in (("primary",*scene(0)),("later",*scene(1)),("pier",here(-11.11,4.5,26),here(.14,5.1,2.1)),
                     ("bell",here(8.7,9.3,25),here(1.7,5.7,0)),("spire",here(-4,6.1,18),here(3.1,6.6,-1.34)),
                     ("cross",here(-21,9.1,15),here(0,5,0))):
            yield lens[0],lens[1:],0
        for tag in ("primary","bell","pier"):
            eye,focus={"primary":scene(1),"bell":(here(8.7,14.4,25),here(1.7,10.4,0)),
                       "pier":(here(-11.11,14.4,26),here(.14,10.7,2.1))}[tag]
            yield "open_"+tag,(eye,focus),1
    elif mode=="stills":
        for u in (0,.231,.32,.411,.489,.59,.66,.72,.816,.93,1):
            yield f"sea_{round(100*u):03}",scene((20+138*u)/179),u
    else:
        for i in range(180):
            s=i/179
            u=min(1,max(0,(i-20)/138)) if mode=="open" else 0
            yield f"harbour_{i:03}",scene(s),u


def film(source,dest,size="1280x720",mode="sites"):
    keys=[]
    phases=[]
    for tag,shot,u in shots(mode):
        VIEWS[tag]=shot
        keys.append(tag)
        phases.append(u)
    s=json.dumps(phases)
    values=json.dumps(DARK)
    coords={}
    for line in Path(source,"castle.world").read_text().splitlines():
        if ".position " in line:
            key,*args=line.split()
            coords[int(key.split(".")[0])]=list(map(float,args))
    deltas=json.dumps([row+coords[row[0]] for row in MOTION["surge"]])
    code=f"""
 const f={s}
 const starts={values}
 const u=f[Math.min(f.length-1,w.tick+1)]
 for(const [i,dx,dy,dz,x,y,z] of {deltas}) w.body(i)!.place(x+u*dx,y+u*dy,z+u*dz)
 for(let j=0;j<starts.length;j++) {{
   const v=Math.max(0,Math.min(1,(u-starts[j])/.024))
   w.set("hearth_"+j,1-v*v*(3-2*v))
 }}
"""
    capture(source,dest,keys,size,setup=code,fov=53)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("source")
    cli.add_argument("dest")
    cli.add_argument("--size",default="1280x720")
    cli.add_argument("--mode",choices=("watch","open","sites","stills"),default="sites")
    film(**vars(cli.parse_args()))
