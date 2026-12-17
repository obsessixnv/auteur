"""Check both of the Singer's calls and her interrupted fall in the exported east court duel."""
import math
from argparse import ArgumentParser
from pathlib import Path

from check_pose import anchor, clearance, models, poses, road_ground


def relative(body,p):
    x,y,z,a,b,c,d=body
    return anchor((0,0,0,-a,-b,-c,d),p[0]-x,p[1]-y,p[2]-z)


def hinge(parent,leaf,axis):
    # Transform one child axis into the parent's frame. Read the
    # angle about the pin without depending on the quaternion sign.
    x,y=(axis+1)%3,(axis+2)%3
    d=[0,0,0]
    d[x]=1
    a=relative(parent,leaf)
    b=relative(parent,anchor(leaf,*d))
    return math.degrees(math.atan2(b[y]-a[y],b[x]-a[x]))


def seams(p,dead,age):
    # Every error is a vector between nominally coincident fittings.
    errors=[]
    def joint(parent,k,x,y,z,tip=(0,0,0)):
        errors.append(math.dist(anchor(p[parent],x,y,z),anchor(p[k],*tip)))
    for j in (0,1):
        s=j*2-1
        joint(0,19+j,s*.188,.102,.141)
        joint(19+j,21+j,s*.481,.238,.079)
        joint(0,4+j,s*.281,.232,.016)
        joint(4+j,6+j,0,-.493,0)
        joint(6+j,2+j,0,-.548,0,(0,.045,0))
        joint(1,14+j,s*.143,.173,.244)
        joint(6+j,16+j,0,0,0)
    for k in range(6):
        a=k*math.pi/3
        joint(0,8+k,.167*math.sin(a),-.443,-.137*math.cos(a))
    joint(1,18,0,.073,.164)
    joint(1,23,0,-.034,-.017)
    joint(0,24,0,.247,-.19)
    def ramp(a,b):
        u=max(0,min(1,(age-a)/(b-a)))
        return u*u*(3-2*u)
    # The tied neck shortens on impact.
    slack=.067*ramp(23,43)-.043*ramp(43,47)*(1-ramp(47,54))if dead else 0
    x,y,z=anchor(p[0],0,.545,-.047)
    errors.append(math.dist((x,y-slack,z),p[1][:3]))
    return max(errors)


def cue(p,age,height,flash=0):
    left=hinge(p[19],p[21],2)
    right=-hinge(p[20],p[22],2)
    mouth=-hinge(p[1],p[23],0)
    hands=.5*(p[2][1]+p[3][1])-height
    assert (abs(left-60)<.01 and abs(right-60)<.01)==(age==33),(age,left,right)
    if age==33:
        assert mouth>19 and math.dist(p[2][:3],p[3][:3])>1.75,(mouth,hands)
    if age==72:
        # A fresh wound draws the hands down just before the stroke.
        # Keep the unrecoiled pose strict. Test the final drop in both cases.
        assert hands>(3 if flash>0 else 3.1),hands
    if age==85:
        assert 1.55<hands<1.73 and mouth>27,(hands,mouth)
    return left,right,mouth,hands


def check(game,trace):
    ground=road_ground(game)
    start,end=2250,2750
    actor=6
    first=10000+100*actor
    prefix=f"e{actor}_"
    ids=range(first,first+25)
    names,meshes=models(game,ids)
    assert names[0].endswith("host_lattice.gltf")
    assert [Path(n).stem[5:]for n in names[18:]]==[
        "corona","harp_l","harp_r","fan_l","fan_r","lip","chime"]
    pose={}
    seam=0
    worst=(math.inf,0,0)
    count=settled=pauses=0
    locks=[]
    strikes=[]
    wounds=[]
    state=None
    mark=None
    prev_hp=None
    for tick,bodies,row in poses(trace,ids,start,end):
        before=pose
        pose={k-first:v for k,v in bodies.items()}
        assert len(pose)==25 and pose[0][1]>-22,(tick,"inactive Singer")
        assert tick==start+count
        vals={k[len(prefix):]:float(v)for item in row["values"].split()
              for k,v in [item.split("=")]if k.startswith(prefix)}
        mode,move,age=vals["mode"],vals["move"],vals["age"]
        y=[clearance(pose[i],meshes[name],ground)for i,name in enumerate(names)]
        worst=min(worst,(min(y),tick,y.index(min(y))))
        seam=max(seam,seams(pose,mode==4,age))
        now=mode,age,vals["x"],vals["z"]
        if mode==2:
            assert move==2
            left,right,mouth,hands=cue(pose,age,vals["y"],vals["flash"])
            target=tuple(vals["mark_"+k]for k in "xyz")
            if age<=32 or mark is None:
                mark=target
            assert mark==target,(tick,age,mark,target)
            if state!=now and age==33:
                locks.append(tick)
                print(f"Tick {tick}, mark fixed, shutters {left:.4f} and {right:.4f} degrees")
            if state!=now and age==85:
                strikes.append(tick)
                print(f"Tick {tick}, impact, palms {hands:.3f} m high and jaw {mouth:.2f} degrees")
        else:
            mark=None
        if mode==4 and age>=67:
            assert pose==before,tick
            settled+=1
        if mode in (2,3,4) and now==state and (mode!=4 or age<67):
            assert pose==before,tick
            pauses+=1
        if prev_hp is not None and vals["hp"]!=prev_hp:
            wounds.append((tick,int(vals["hp"])))
        state=now
        prev_hp=vals["hp"]
        count+=1
    print(f"{count} poses, least clearance {1000*worst[0]:.2f} mm at {worst[1]} on {names[worst[2]]}")
    print(f"Greatest joint error {1000*seam:.3f} mm, {settled} settled poses and {pauses} frozen ticks")
    print("Damage",wounds)
    assert count==end-start+1
    assert worst[0]>=-.008 and seam<.0005
    assert locks==[2331,2503] and strikes==[2383,2557],(locks,strikes)
    assert wounds==[(2321,120),(2420,97),(2446,70),(2480,31),(2506,8),(2570,0)],wounds
    assert pauses==14 and settled==111,(pauses,settled)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("trace",type=Path)
    args=parser.parse_args()
    check(args.game,args.trace)
