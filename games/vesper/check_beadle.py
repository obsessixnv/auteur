"""Check the Beadle in a spatial trace of the supplied Funeral Road encounter.

This includes every articulated joint, the timing of the catch, both
shoulder hammers and the clearance of all vertices against the playable
floor. Supply --story with seam.log for the follow-up damage comparison.
The script uses only the Python standard library.
"""
import math
from argparse import ArgumentParser
from pathlib import Path

from check_pose import anchor, clearance, models, poses, road_ground


def relative(body,p):
    x,y,z,a,b,c,d=body
    return anchor((0,0,0,-a,-b,-c,d),p[0]-x,p[1]-y,p[2]-z)


def check(game,trace,start,end,actor,story):
    ground=road_ground(game)
    first=10000+100*actor
    prefix=f"e{actor}_"
    ids=range(first,first+26)
    names,meshes=models(game,ids)
    assert names[0].endswith("host_gate.gltf")
    assert [Path(n).stem[5:]for n in names[20:]]==[
        "cuirass_l","cuirass_r","clasp","sanctus","hammer","hammer"]
    seam=limb=0
    worst=(math.inf,0,0)
    count=0
    contacts=0
    strikes=[]
    settled=[]
    states={}
    closed=[]
    released=[]
    for tick,bodies,row in poses(trace,ids,start,end):
        pose=[bodies[i]for i in ids]
        assert len(pose)==26 and pose[0][1]>-22,(tick,"inactive Beadle")
        assert tick==start+count
        vals={k[len(prefix):]:float(v)for item in row["values"].split()
              for k,v in [item.split("=")]if k.startswith(prefix)}
        mode,move,age=vals["mode"],vals["move"],vals["age"]
        impact=74 if move==3 else 52
        struck=mode==2 and age==impact
        y=[clearance(pose[i],meshes[name],ground)for i,name in enumerate(names)]
        worst=min(worst,(min(y),tick,y.index(min(y))))
        contacts+=min(y)<=.011
        for side in (0,1):
            for a,b,n in ((4,6,.673),(10,12,.602),(12,8,.581)):
                d=math.dist(pose[a+side][:3],pose[b+side][:3])
                limb=max(limb,abs(d-n))
            wrist=anchor(pose[2+side],0,.138,0)
            limb=max(limb,abs(math.dist(pose[6+side][:3],wrist)-.719))
            sign=2*side-1
            for a,b,off in ((0,16+side,(sign*.553,.187,.016)),
                            (16+side,24+side,(sign*.243,.209,-.024)),
                            (0,20+side,(sign*.35,-.018,-.367)),
                            (0,22,(0,-.366,-.401))):
                seam=max(seam,math.dist(anchor(pose[a],*off),pose[b][:3]))
            if struck:
                face=relative(pose[16+side],anchor(pose[24+side],0,-.411,-.097))
                assert math.dist(face,(sign*.3608,-.1965,-.024))<.002,(tick,face)
        support=relative(pose[0],pose[23])
        target=(0,.202,max(-.589,min(-.416,support[2])))
        seam=max(seam,math.dist(support,target))
        if struck:
            strikes.append((tick,int(move)))
            if move==3:
                print(f"Tick {tick}, slam, striking faces {y[2]*1000:.2f} and {y[3]*1000:.2f} mm above the ground")
                assert max(y[2],y[3])<=.015,(tick,y[2],y[3])
            if move==4:
                x,z=pose[3][0]-vals["x"],pose[3][2]-vals["z"]
                a=vals["yaw"]
                across=x*math.cos(a)-z*math.sin(a)
                reach=-x*math.sin(a)-z*math.cos(a)
                print(f"Tick {tick}, sweep, offset {across:.3f} m, reach {reach:.3f} m")
                assert abs(across)<.46 and 1.2<reach<1.78,(tick,across,reach)
        if mode==4 and age>=63:
            settled.append(tuple(pose[i] for i in range(26)))
        if mode!=4:
            left=relative(pose[0],anchor(pose[20],.343,0,-.214))
            right=relative(pose[0],anchor(pose[21],-.343,0,-.214))
            gap=right[0]-left[0]
            unlocked=vals["broken"]>0 or mode==6 or (mode==2 and age>impact)
            (released if unlocked else closed).append(gap)
            assert abs(gap-.05)>.001 and unlocked==(gap>.05),(tick,gap,unlocked)
            if vals["broken"]>10 and age>10:
                assert gap>1.1 and support[2]<-.586,(tick,gap,support)
            if not unlocked:
                assert support[2]>-.417,(tick,gap,support)
            states[tick]=(vals["broken"],vals["hp"],gap)
        count+=1
    print(f"{count} poses, {contacts} with a contact within 11 mm, "
          f"worst clearance {1000*worst[0]:.2f} mm at {worst[1]} on {names[worst[2]]}")
    print(f"Hinge or slide error {1000*seam:.3f} mm, limb error {1000*limb:.3f} mm, "
          f"{len(settled)} settled poses")
    print(f"At the middle of the breastplate, closed gaps reach {1000*max(closed):.1f} mm. "
          f"Released gaps range from {1000*min(released):.1f} to {1000*max(released):.1f} mm.")
    assert count==end-start+1 and contacts>0
    assert worst[0]>=-.008 and max(seam,limb)<.0005
    assert all(p==settled[0]for p in settled)
    assert strikes and max(closed)<min(released)
    if story:
        assert strikes==[(2155,3),(2412,3),(2542,4)],strikes
        assert states[2251][0]==0 and states[2252][0]==69
        assert states[2326][0]==1 and states[2327][0]==0
        assert states[2313][1]-states[2314][1]==32
        assert states[2368][1]-states[2369][1]==5
        assert len(settled)>20
        print("Guard broke at 2252 and returned at 2327. Follow-up damage was 32, then 5.")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("trace",type=Path)
    parser.add_argument("--actor",type=int,default=9)
    parser.add_argument("--start",type=int,default=1930)
    parser.add_argument("--end",type=int,default=2700)
    parser.add_argument("--story",action="store_true")
    args=parser.parse_args()
    check(args.game,args.trace,args.start,args.end,args.actor,args.story)
