"""Can sliding, spinning or bouncing earn a clean sprint and rest?"""
from collections import Counter
import math
from pathlib import Path
import random
import tempfile
from types import SimpleNamespace

import measure
import negative
import plant
from courses import demand


def run(trial, cadence, dz, fault):
    rows = negative.track(cadence,dz,"run")
    # Keep the critic's cadence, speed and jump. A good stance holds the
    # same point on the board, with optional rotation about the toe.
    for r in rows:
        turn,phase = divmod(r["t"],cadence)
        for side in ["left","right"]:
            key=side[0]
            x = -.108 if key=="l" else .108
            z = (turn*cadence+.5*(cadence-7))*dz if r[side] else r[key+"z"]
            y = .045+r[key+"sole"]
            angle=0.
            if r[side]:
                if fault=="slide" or fault==side:
                    z = r["t"]*dz
                elif fault=="across":
                    x+=phase*dz
                elif fault=="reverse":
                    # Zero net travel over the stance, with a large skid.
                    x+=.046*math.sin(math.pi*phase/(cadence-8))
                elif fault=="twist":
                    angle=.01+.018*phase
                elif fault=="pivot":
                    # Reverse direction on alternate stances. Solve for
                    # the centre that pins the toe or heel in world space.
                    sign=1 if key=="l" else -1
                    angle=sign*(.01+.018*phase)
                    y=.045*math.cos(angle)+sign*.143*math.sin(angle)
                    z+=.045*math.sin(angle)+sign*.143*(1-math.cos(angle))
            values = [x,y,z,math.sin(angle*.5),0,0,math.cos(angle*.5)]
            for name,v in zip(["x","y","z","qx","qy","qz","qw"],values,strict=True):
                r[key+name]=v

    # Every counterfeit really passes all the original cadence tests.
    measure.sprint(trial,rows,[],None)
    return rows


def bob(h, fault, part):
    rows=[]
    for t in range(61):
        y=h*math.cos(4*math.pi*t/60)
        vy=-4*math.pi*h*math.sin(4*math.pi*t/60)
        r=dict(t=t+1,px=0,pz=0,vx=0,vz=0,py=.925,vy=0,chest_x=0,
               chest_z=0,chest_y=1.28,chest_vx=0,chest_vy=0,chest_vz=0,left=1,right=1)
        p,v = ("p","v") if part=="pelvis" else ("chest_","chest_v")
        if fault=="vertical":
            r[p+"y"]+=y
            r[v+"y"]=vy
        elif fault=="drift":
            r[p+"y"]+=t*2*h/60
            r[v+"y"]=2*h
        elif fault=="diagonal":
            for k in ("x","y","z"):
                r[v+k]=.090
                r[p+k]+=.090/60*min(t,3)
        elif fault=="drift-vector":
            for k in ("x","y","z"):
                r[v+k]=.032
                r[p+k]+=.032/60*t
        elif fault=="still":
            r[p+"y"]+=.15*y
            r[v+"y"]=.15*vy
        rows.append(r)
    return rows


def examine(folder):
    trial = SimpleNamespace(origin=(0.,0.,0.),path=folder)
    (folder/"play.log").write_text("1 1 +forward\n150 1 +left\n206 1 -left\n")
    held = Counter()
    for seed in range(64601,64621):
        rng=random.Random(seed)
        cadence=rng.randint(17,25)
        dz=rng.uniform(.026,.034)
        h=rng.uniform(.027,.04)
        for name in ["fixed","pivot","slide","left","right","across","reverse","twist"]:
            rows=run(trial,cadence,dz,name)
            clean=name in ["fixed","pivot"]
            try:
                result=measure.planted_run(trial,rows,[],None)
            except ValueError as err:
                demand(not clean,(seed,name,err))
                result=str(err)
            else:
                demand(clean,(seed,name,result))
            held[name]+=1
            print(seed,name,"accepted" if clean else "rejected",result)
        for part in ["chest","pelvis"]:
            for name in ["still","vertical","drift","diagonal","drift-vector"]:
                rows=bob(h,name,part)
                clean=name=="still"
                try:
                    result=measure.stopped(rows,1,1)
                except ValueError as err:
                    demand(not clean and "3D stop" in str(err),(seed,part,name,err))
                    result=str(err)
                else:
                    demand(clean,(seed,part,name,result))
                held[part+"-"+name]+=1
                print(seed,part,name,"accepted" if clean else "rejected",result)
    demand(len(held)==18 and set(held.values())=={20},held)
    print("20/20 per condition, 40 good runs and 40 quiet rests accepted,",
          "120 false runs and 160 false stops refused")


if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        examine(Path(tmp))
