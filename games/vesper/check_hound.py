"""Check one hound in a native Vesper Road trace using only Python's standard library.

Run eng with --details spatial --trace take.tsv. Pass a contiguous range in
which the chosen hound is active. The check uses the generated glTF vertices
and the exported ground, including individual treads where configured.
"""
import math
from argparse import ArgumentParser
from pathlib import Path

from check_pose import clearance, models, poses, road_ground


def check(args):
    ground=road_ground(args.game)
    first=10000+100*args.actor
    ids=range(first,first+23)
    names,meshes=models(args.game,ids)
    assert names[0].endswith("host_ribs.gltf")
    peak=0
    worst=(math.inf,0,0)
    count=0
    contact=0
    for tick,bodies,_ in poses(args.trace,ids,args.start,args.end):
        pose=[bodies[i]for i in ids]
        assert len(pose)==23 and pose[0][1]>-22, (tick,"inactive hound")
        assert tick==args.start+count
        for i in range(4):
            for a,b,n in ((4,8,.354),(8,18,.343),(18,12,.155 if i<2 else .229)):
                peak=max(peak,abs(math.dist(pose[a+i][:3],pose[b+i][:3])-n))
        y=[clearance(pose[i],meshes[name],ground)for i,name in enumerate(names)]
        worst=min(worst,(min(y),tick,y.index(min(y))))
        contact+=min(y)<=.011
        count+=1
    print(f"{count} poses, {contact} touching within 11 mm, worst clearance {1000*worst[0]:.2f} mm"
          f" at {worst[1]} on {names[worst[2]]}, link error {1000*peak:.3f} mm")
    assert count==args.end-args.start+1 and contact>0
    assert worst[0]>=-.014 and peak<.0005


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("trace",type=Path)
    for name in ("actor","start","end"):
        parser.add_argument(name,type=int)
    check(parser.parse_args())
