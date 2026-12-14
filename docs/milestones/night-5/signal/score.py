"""Grade the *simulated* joints. A target angle cannot prove a gesture."""
import csv
from itertools import groupby
import math
from pathlib import Path
import sys
from takes import SEEDS, script


def pos(r,n):
    return [r[f"b{n}{axis}"] for axis in "xyz"]


def up(r,n):
    x,y,z,w = (r[f"b{n}q{axis}"] for axis in "xyzw")
    return 2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w)


def dot(a,b):
    return sum(i*j for i,j in zip(a,b,strict=True))


def arm(r):
    # Both box centres lie halfway between the glTF pivots. Extend
    # the upper arm to the shoulder and the forearm to the glove.
    a,b = up(r,33),up(r,34)
    shoulder = [v+.16*dy for v,dy in zip(pos(r,33),a)]
    glove = [v-.17*dy for v,dy in zip(pos(r,34),b)]
    return glove[1]-shoulder[1],glove[2]-shoulder[2],dot(a,b)


def upright(r):
    return r["b12y"]>.86 and up(r,10)[1]>.95


def wave(rows,span):
    # Two full out-back strokes. Count at least 20 cm per leg and
    # reset when the glove drops to within 20 cm of shoulder height.
    start,end,_ = span
    best = edges = 0
    for r in rows[start+1:end+1]:
        high,forward,_ = arm(r)
        if high<.20:
            edges = 0
        elif (forward>.38 if edges%2==0 else forward<.18):
            edges += 1
            best = max(best,(edges-1)//2)
    return best


def point(rows,span):
    start,end,_ = span
    longest = ticks = 0
    for r in rows[start+1:end+1]:
        high,forward,straight = arm(r)
        good = abs(high)<.18 and forward>.50 and straight>math.cos(.20) and upright(r)
        ticks = ticks+1 if good else 0
        longest = max(longest,ticks)
    return longest


def seated(r,stand):
    if stand-r["b12y"]<.25 or min(up(r,n)[1] for n in (10,12))<.94:
        return False
    if max(r["speed10"],r["speed12"])>=.15:
        return False
    for n in (20,30):
        if not (math.cos(1.95)<dot(up(r,n),up(r,n+1))<math.cos(1.10)):
            return False
        for bit,gap,k in [("seat","gap",n),("foot","fgap",n+2)]:
            if not (r[f"{bit}{k}"] and r[f"{gap}{k}"]<=.002 and r[f"impulse{k}"]>0):
                return False
    return True


def matching(folder,rows):
    full = [f"{i} {r['hash']}" for i,r in enumerate(rows)]
    assert (folder/"play.hashes").read_text().splitlines()==full
    suffix = (folder/"seek.hashes").read_text().splitlines()
    first = script(int(folder.parent.name))[0][1][0]+(int(folder.parent.name)%3)*70
    assert suffix==full[first:] and len(suffix)>60
    return len(suffix)


def score(seed,root,cases):
    actor,idle,air,free,block,lower = cases
    cues,start,pitch,dip,wall = script(seed)
    end = cues[-1][1]
    total = 90+cues[1][1]-cues[1][0]
    assert [len(case) for case in cases]==[end+1]*3+[total+1]*3
    for case in cases:
        for i,r in enumerate(case):
            assert r["t"]==i and r["goals"]==(12 if i else 0)
            assert 0<=r["joint"]<=r["tolerance"]<=.01 and 0<=r["torque"]<=1 and 0<=r["anchor"]<=.005
    seeks = matching(root/str(seed)/"actor",actor)
    assert all(upright(r) for r in actor[:cues[-1][0]])
    strokes,held = wave(actor,cues[0]),point(actor,cues[1])
    assert strokes>=2 and held>=30, (strokes,held)
    assert wave(idle,cues[0])==point(idle,cues[1])==0 and all(map(upright,idle))
    stand = actor[cues[-1][0]]["b12y"]
    rest = actor[-60:]
    assert all(seated(r,stand) for r in rest), ("unsupported",sum(seated(r,stand) for r in rest))
    assert air[-1]["b12y"]<.30 and up(air[-1],10)[1]<.55
    assert all(not seated(r,stand) for r in idle+air)
    loads = [sum(r[f"impulse{n}"] for r in rest) for n in (22,32,20,30)]
    assert min(loads[:2])>10 and min(loads[2:])>100 and abs(sum(loads)-70*9.81)<15, loads
    # The wall changes no performance or commands. Measure the held
    # section only, including every tick in the middle half-second.
    assert all(a[k]==b[k] for a,b in zip(free[91:],block[91:]) for k in ("m41","m63","m64"))
    mid = 90+(total-90)//2
    both = slice(mid-14,mid+16)
    assert all(r["hit34"] and r["impulse34"]>0 and upright(r) for r in block[both])
    shortfall = min(arm(a)[1]-arm(b)[1] for a,b in zip(free[both],block[both]))
    assert shortfall>.065 and point(free,(90,total,"point"))>=30, shortfall
    # Replacing just the model's shoulder keys must lower the hand.
    assert all(abs(r["m63"]-pitch)<2e-6 for r in free[both])
    assert all(abs(r["m63"]-pitch-.55)<2e-6 for r in lower[both])
    delta = min(arm(a)[0]-arm(b)[0] for a,b in zip(free[both],lower[both]))
    assert delta>.22, delta
    return dict(seed=seed,ticks=end,seeks=seeks,seat_m=start["top"],back_m=-start["back"],
                wall_m=wall,shoulder_rad=pitch,wave_rad=dip,strokes=strokes,point_ticks=held,
                min_drop_m=stand-max(r["b12y"] for r in rest),
                min_up=min(up(r,10)[1] for r in rest),
                seat_max_mps=max(max(r["speed12"],r["speed10"]) for r in rest),
                foot_left_N=loads[0],foot_right_N=loads[1],seat_left_N=loads[2],seat_right_N=loads[3],
                wall_Ns=sum(r["impulse34"] for r in block[both]),shortfall_m=shortfall,
                lower_m=delta,air_y=air[-1]["b12y"],
                torque_fraction=max(r["torque"] for case in cases for r in case),
                anchor_mm=max(r["anchor"] for case in cases for r in case)*1000,
                joint_rad=max(r["joint"] for case in cases for r in case))


def grade(root):
    count=0
    results=[]
    with (root/"observations.csv").open() as f:
        groups = groupby(csv.DictReader(f,delimiter=" "),lambda r:int(r["id"]))
        for index,seed in enumerate(SEEDS):
            cases=[]
            for j in range(6):
                i,raw=next(groups)
                assert i==index*6+j
                rows=[{k:v if k=="hash" else float(v) for k,v in row.items()} for row in raw]
                count+=len(rows)
                cases.append(rows)
            try:
                results.append(score(seed,root,cases))
            except AssertionError as e:
                print("FAILED",seed,"line",e.__traceback__.tb_next.tb_lineno,e)
        assert next(groups,None) is None
    print(len(results),"of",len(SEEDS),"held. Observed",count,"states in",len(SEEDS)*6,"worlds")
    assert len(results)==len(SEEDS)
    print(sum(a["ticks"]+1 for a in results),"observer and engine hashes matched and",
          sum(a["seeks"] for a in results),"more after seeking")
    with (root/"scores.csv").open("w") as f:
        out=csv.DictWriter(f,fieldnames=results[0].keys(),lineterminator="\n")
        out.writeheader()
        for row in results:
            out.writerow({k:round(v,7) for k,v in row.items()})
    for field in results[0]:
        low,high=min(r[field] for r in results),max(r[field] for r in results)
        print(f"{field:18s} {low:11.6f} .. {high:11.6f}")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("The audit requires Python assertions")
    grade(Path(sys.argv[1]))
