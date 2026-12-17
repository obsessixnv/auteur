"""Check the first Votary on the Funeral Road using only the Python standard library.

Export with --details spatial --trace corner.tsv. This check compares the
actual eyelets on each articulated piece, checks where the lamp crosses the
target, and measures every vertex against the playable floor.
"""
import math
from argparse import ArgumentParser
from pathlib import Path

from check_pose import anchor, clearance, models, poses, road_ground


def check(game,trace,start,end,actor):
    ground=road_ground(game)
    first=10000+100*actor
    prefix=f"e{actor}_"
    ids=range(first,first+27)
    names,meshes=models(game,ids)
    assert names[0].endswith("host_pilgrim.gltf")
    assert names[21:25]==["models/host_censer_chain.gltf"]*4
    assert names[25].endswith("host_thurible.gltf") and names[26].endswith("host_maniple.gltf")
    seam=limb=0
    worst=(math.inf,0,0)
    count=0
    contacts=0
    hits=[]
    worst_lamp=math.inf
    settled=[]
    for tick,bodies,row in poses(trace,ids,start,end):
        pose=[bodies[i]for i in ids]
        assert len(pose)==27 and pose[0][1]>-22, (tick,"inactive Votary")
        assert tick==start+count
        vals={k[len(prefix):]:float(v)for item in row["values"].split()
              for k,v in [item.split("=")]if k.startswith(prefix)}
        eye=anchor(pose[3],.122,-.048,-.058)
        for i in range(21,26):
            seam=max(seam,math.dist(pose[i][:3],eye))
            eye=anchor(pose[i],0,-.18,0)
        for side in (0,1):
            for a,b,n in ((4,6,.408),(10,12,.457),(12,8,.441)):
                d=math.dist(pose[a+side][:3],pose[b+side][:3])
                limb=max(limb,abs(d-n))
            wrist=anchor(pose[2+side],0,.045,0)
            limb=max(limb,abs(math.dist(pose[6+side][:3],wrist)-.405))
        if vals["mode"]==2 and vals["age"]==41:
            x,y,z=anchor(pose[25],0,-.165,0)
            x-=vals["x"];y-=vals["y"];z-=vals["z"]
            a=vals["yaw"]
            across=x*math.cos(a)-z*math.sin(a)
            reach=-x*math.sin(a)-z*math.cos(a)
            print(f"Tick {tick}, lamp offset {across:.3f} m, height {y:.3f} m, reach {reach:.3f} m")
            hits.append((across,y,reach))
        y=[clearance(pose[i],meshes[name],ground)for i,name in enumerate(names)]
        worst=min(worst,(min(y),tick,y.index(min(y))))
        worst_lamp=min(worst_lamp,y[25])
        contacts+=min(y)<=.011
        if vals["mode"]==4 and vals["age"]>=73:
            settled.append(tuple(pose[i] for i in range(27)))
        count+=1
    print(f"{count} poses, {contacts} with a contact within 11 mm, "
          f"worst clearance {1000*worst[0]:.2f} mm at {worst[1]} on {names[worst[2]]}")
    print(f"Lamp minimum clearance {1000*worst_lamp:.2f} mm, "
          f"chain seam error {1000*seam:.3f} mm, limb error {1000*limb:.3f} mm, "
          f"{len(settled)} settled poses")
    assert count==end-start+1 and contacts>0
    assert worst[0]>=-.014 and max(seam,limb)<.0005
    assert hits and all(abs(x)<.075 and .9<y<1.3 and 1.51<d<2.03 for x,y,d in hits)
    assert len(settled)>1 and all(p==settled[0]for p in settled)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("trace",type=Path)
    parser.add_argument("--actor",type=int,default=0)
    parser.add_argument("--start",type=int,default=600)
    parser.add_argument("--end",type=int,default=990)
    args=parser.parse_args()
    check(args.game,args.trace,args.start,args.end,args.actor)
