"""Clock works above the flooded streets. All lengths are in metres."""
from math import cos, pi, sin, tau
from random import Random

from road import bake, surround, rags
import ascent_gate
import ascent_sky
from ascent_steps import flight, railing
from ascent_relics import chaff, salvage
import ascent_train
import ascent_vault


# Centre of each great wheel, yaw and direction of rotation.
CLOCKS=(
    (-6,1.49,60,0,1),
    (-52,6.99,36,pi/2,-1),
    (0,10.26,25,0,1),
    (52.6,7.37,36,-pi/2,-1),
    (1.05,5.64,127,pi,-1),
)


def furnish(s):
    """The clock dials flank the bridges. Their works hang over empty air."""
    surround(s,style=1,railing=("ascent_rail_",railing))
    rng=Random(311517)
    s.lines[:]=[("world.fog .325 .26 .263 .0155" if line.startswith("world.fog") else
                 "world.sun -.745 .242 -.621 1 .411 .288 7540" if line.startswith("world.sun")
                 else line) for line in s.lines]
    machines=0

    def turn(model,position,yaw,rate,zero):
        nonlocal machines
        # The clock is driven by the scene tick. Keep every moving part in
        # the same local frame, including drums on the perpendicular walls.
        k=str(machines)
        s.props["train"+k]=s.emit(model,position,yaw=yaw,glow=(3.57,1.42,.51))
        for name,value in (("yaw",yaw),("spin",rate),("zero",zero)):
            s.props[name+k]=value
        machines+=1

    def clock(i,group,phase):
        x,y,z,yaw,direction=CLOCKS[i]
        def p(u,v,d):
            return x+cos(yaw)*u+sin(yaw)*d,y+v,z+cos(yaw)*d-sin(yaw)*u

        # Mount each part of the distant city with the nearest fixed arch.
        # The radial positions below are the pivots of the moving models.
        axis=p(0,0,-.619)
        s.emit(bake(s,f"clock_masonry{i}",ascent_vault.housing,i,group,axis,yaw),
               axis,yaw=yaw)
        rim=p(0,0,-.62)
        s.emit(bake(s,f"clock_watches{i}",ascent_vault.crown,i,group,rim,yaw),
               rim,yaw=yaw,glow=(3.2,1.29,.57))
        kind=(0,2,1,1,2)[i]
        s.emit(bake(s,f"ascent_dial{kind}",ascent_train.dial,kind),
               p(0,0,.263),yaw=yaw,glow=(3.14,1.531,.562))
        w=.123*direction
        turn(bake(s,f"ascent_wheel{kind}",ascent_train.great,kind),p(0,0,0),yaw,w,0)
        turn(bake(s,"ascent_weight",ascent_train.long_case),p(0,.15,1.751),yaw,0,phase)
        # Smaller gears turn twice as fast. Stagger one by half a tooth.
        for sign in (-1,1):
            turn(bake(s,"ascent_pinion",ascent_train.pinion),p(6*sign,-10.39,0),yaw,-2*w,pi/48)
            s.emit(None,p(6.76*sign,-4.59,2.52),size=(.029,.029,.029),
                   glow=(4,1.24,.27,1),light=(1,.383,.146,88247,12.87))

    phases=[tau*rng.random() for _ in CLOCKS]
    for i,group in enumerate(ascent_sky.districts(rng,CLOCKS)):
        clock(i,group,phases[i])
    s.props["trains"]=machines

    # Keep the trailing edges clear of the stairway camera.
    for i,(x,z,a) in enumerate(((-11.82,98,pi/2),(-.32,96,pi/2),(-44.7,89,pi/2),(-44.7,78,pi/2),
                               (-33.38,68,-pi/2),(-33.34,44,pi/2),(-24,30.36,pi),(-20,30.36,pi),
                               (10.4,64.2,-pi/2),(21.72,64.2,-pi/2),(35,30.4,pi),(44.67,18,-pi/2),
                               (28,6.23,pi),(24,6.23,pi),(-13.2,17.64,0))):
        s.emit(bake(s,"rag_"+str(i%3),rags,i%3,3.75),(x,s.elevation(x,z),z),yaw=a)
    for i in range(4):
        for j,(x,z,a) in enumerate(((-8+2.06*i,117.36,pi),(-41.94+2.06*i,91.46,pi),
                                    (33.95+2.86*i,6.48,0),(-14.246,6.9+i*2.7,pi/2))):
            y=s.elevation(x,z)
            s.emit(bake(s,f"ascent_shrine{i}",ascent_gate.chapel,i),(x,y,z),yaw=a,glow=(4.73,2.35,1))
            s.exclude(x,z,.63 if j==3 else 1.435,1.435 if j==3 else .63,2.33)
    for i,(x,z,turns) in enumerate(((-10,99,0),(-8,116,0),(-14,79,0),(-43,85,1),
                                   (-34.7,90,1),(-44,69,1),(-42,31,0),(-33,40,0),(-16,31,0),
                                   (-8,40,0),(11,63,1),(20,63,1),(18,58,1),(30,41,0),
                                   (34,9,1),(30,7,0),(19,7,0),(-8,16,0),(-13,10,1))):
        for name,fn,delta in (("salvage",salvage,0),("chaff",chaff,.587)):
            s.emit(bake(s,"debris_"+name+str(i%4),fn,i%4),(x,s.elevation(x,z),z+delta),
                   yaw=turns*pi/2+rng.uniform(-.135,.135))
