"""Check both wrist mechanisms against a native --details spatial replay.

The supplied crossroads recording includes both hands, a heavy strike and
retraction. A journey also exercises the clasp at the last bell. Supply
--ending to require that scene through the bird's landing. The support
points measure the pose of the hands. The reeds have no collision shapes.
"""
import math
from argparse import ArgumentParser
from pathlib import Path

from check_pose import anchor, points, poses


def difference(a,b):
    return tuple(x-y for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def support(mesh):
    """Furthest possible reach towards a rail at any permitted wrist roll."""
    axis=(0,-.927183855,-.374606593)
    maximum=0
    for p in mesh:
        length=math.hypot(*p)
        if length==0:
            continue
        along=dot(p,axis)
        across=math.sqrt(max(0,length**2-along**2))
        # The projection along any direction with cos(theta) <= -.0349
        # peaks at the unconstrained maximum or the edge of that cone.
        c=min(-.0349,along/length)
        maximum=max(maximum,along*c+across*math.sqrt(1-c*c))
    return maximum


def check(game,trace,end,require_both,ending=False):
    def shape(name):
        return points(game/"models"/("pil_"+name+".gltf"))
    lines=dict(s.split(" ",1)for s in (game/"scene.world").read_text().splitlines() if " " in s)
    parts=("reed_slide","reed_pipe","reed_fork")
    bore=((.021,.0465),(.0128,.039),(.0072,.032))
    overlap=[]
    front=.2585
    for name,(width,depth) in zip(parts,bore):
        _,mesh=shape(name)
        assert max(abs(p[0]) for p in mesh)<width
        assert max(abs(p[2]) for p in mesh)<depth
        overlap.append(front+max(p[1] for p in mesh)-.196)
        front=-min(p[1] for p in mesh)
    assert min(overlap)>.033
    gloves=[support(shape("hand_"+side)[1]) for side in ("l","r")]
    lamp=shape("vessel")[0]
    assert max(gloves)<.0645 and lamp<.0501
    print(f"Smallest runner overlap {min(overlap)*1000:.2f} mm, "
          f"worst glove support {max(gloves)*1000:.2f} mm")
    arms=((114,"pil_l",-1),(124,"pil_r",1))
    for fore,key,side in arms:
        for index,name in enumerate(parts):
            label=str(fore+3+index)+"."
            assert lines[label+"mount"]==str(fore)
            assert lines[label+"model"]=="models/pil_"+name+".gltf"
            assert lines[label+"slide"]=="-y "+key+"_"+name
            assert tuple(map(float,lines[label+"position"].split()))==(side*.096,0.,0.)
    max_light=-math.inf
    strikes=set()
    occupied=0
    clasp=None
    resting=set()
    support_error=0.
    for tick,body,row in poses(trace,[114,115,124,125,131],1,end):
        values={k:float(v)for item in row["values"].split()for k,v in [item.split("=")]}
        mode,age=values["mode"],values["age"]
        if values["film"]==5:
            if clasp is None:
                clasp=values["clock"]
            n=values["clock"]-clasp
            # The right hand supports the vessel after the initial blend.
            # Both palms meet for the landing before the two choices diverge.
            if n>=36:
                support_error=max(support_error,math.dist(body[131][:3],anchor(body[125],-.072,-.116,-.049)))
            if 112<=n<=138:
                resting.add(n)
                support_error=max(support_error,math.dist(body[131][:3],anchor(body[115],.076,-.116,-.049)))
        else:
            clasp=None
        for fore,key,side in arms:
            wrist=body[fore+1]
            axis=difference(anchor(body[fore],side,0,0),body[fore])
            fingers=difference(anchor(wrist,0,-.927183855,-.374606593),wrist)
            projection=dot(fingers,axis)
            assert projection<=-.0349,(tick,key,"fingers",projection)
            error=math.dist(wrist[:3],anchor(body[fore],0,-.267,0))
            assert error<.0005,(tick,fore,error)
            if side==1:
                max_light=max(max_light,dot(difference(body[131],wrist),axis))
            prior=0
            for name in parts:
                travel=values[key+"_"+name]
                assert -1e-6<=travel-prior<=.196001,(tick,name,travel-prior)
                prior=travel
            occupied+=prior>0
            if mode in (2,9) and age==13 and side==(1 if values["combo"]%2 else -1):
                assert abs(prior-.588)<.00001,(tick,key,prior)
                strikes.add(side)
            if mode==3 and age==35:
                assert abs(prior-.588)<.00001,(tick,key,prior)
                strikes.add(0)
    print(f"{end} ticks, {occupied} moving or extended arms, "
          f"minimum lantern clearance {(0.068-lamp-max_light)*1000:.2f} mm")
    assert max_light+lamp<.065,max_light
    if ending or resting:
        print(f"Maximum palm error {support_error*1000:.3f} mm, {len(resting)} landing ticks")
        assert support_error<.0005,support_error
    if ending:
        assert len(resting)==27,"Missing part of the final clasp"
    if require_both:
        assert strikes=={-1,0,1},f"Expected left, right and heavy blows, saw {strikes}"


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("trace",type=Path)
    parser.add_argument("--end",type=int,default=2410)
    parser.add_argument("--partial",action="store_true",help="Allow an excerpt without every attack type.")
    parser.add_argument("--ending",action="store_true",help="Require both hands to support the vessel at the last bell.")
    args=parser.parse_args()
    check(args.game,args.trace,args.end,not args.partial,args.ending)
