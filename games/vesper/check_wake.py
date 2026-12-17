"""Audit rendered weapon trails against a native --details mounted trace.

Use the 2,410-tick crossroads recording to exercise both light attacks and
the two-handed stroke. The first point is measured on the rendered long
tine. Each subsequent pair of links must reach its earlier position.
"""
from argparse import ArgumentParser
import math
from pathlib import Path

from check_pose import anchor, poses


def mounts(text):
    row=text.split()
    assert len(row)%8==0
    return {int(row[i]):tuple(map(float,row[i+1:i+8])) for i in range(0,len(row),8)
            if 114<=int(row[i])<=191}


def check(trace,end,partial):
    history={}
    seen=set()
    worst=longest=0.
    strokes=segments=held=0
    for tick,_,row in poses(trace,[114,124],1,end):
        values=dict(v.split("=") for v in row["values"].split())
        m=mounts(row["mounts"])
        sizes=dict(t.split("=") for t in row["stretch"].split())
        mode,age,combo=(int(values[k]) for k in ("mode","age","combo"))
        count=int(values["wake_length"])
        assert count==6
        active=values["film"]=="0" and float(values["hp"])>0
        for key,fork,start,side in (("l",119,160,0),("r",129,180,1)):
            pieces=range(start,start+2*count)
            enabled=active and ((mode in (2,9) and combo%2==side and 5<age<21) or
                                (mode==3 and 19<age<44))
            heat=float(values["light_"+key+"_heat"])
            assert 0<=heat<=1 and (heat>0)==enabled,(tick,key,heat,mode,age)
            if not enabled:
                assert not any(i in m or str(i) in sizes for i in pieces),(tick,key,"stale")
                history.pop(key,None)
                continue
            tip=anchor(m[fork],0,-.253,.027)
            prior=history.get(key)
            if not prior or prior[0]!=mode or math.dist(tip,prior[2][0])>1.3:
                points=[tip]*(count+1)
                strokes+=1
            elif prior[1]==age:
                # The solver can finish settling during a battle pause.
                points=[tip]+prior[2][1:]
                held+=1
            else:
                points=[tip]+prior[2][:count]
            history[key]=mode,age,points
            cursor=tip
            for i in pieces:
                assert (i in m)==(str(i) in sizes),(tick,i)
                if i in m:
                    distance=float(sizes[str(i)])
                    assert 0<distance<=.81,(tick,i,distance)
                    longest=max(longest,distance)
                    segments+=1
                    seen.add((mode,side))
                    worst=max(worst,math.dist(cursor,m[i][:3]))
                    cursor=anchor(m[i],0,0,-distance)
                if i%2:
                    worst=max(worst,math.dist(cursor,points[(i+1-start)//2]))
                assert worst<.00025,(tick,i,key,worst)
    if not partial:
        assert {(2,0),(2,1),(3,0),(3,1)}<=seen,seen
        assert held>0,"Recording never held a stroke on contact"
    print(f"{end} ticks, {strokes} strokes, {segments} visible links, "
          f"{held} held arm poses, longest link {longest:.3f} m, "
          f"worst attachment or join error {worst*1000:.3f} mm")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("trace",type=Path)
    parser.add_argument("--end",type=int,default=2410)
    parser.add_argument("--partial",action="store_true",help="Allow an excerpt without every attack type.")
    args=parser.parse_args()
    check(args.trace,args.end,args.partial)
