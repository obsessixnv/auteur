"""Measure camera and docking conditions from archived approach traces."""
import os,csv,math,sys
from pathlib import Path
src=Path(os.environ["OUT"])

def normal(p):
    n=math.hypot(*p)
    return tuple(v/n for v in p)

def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def inspect(rows):
    margin = 700
    speed = 0
    upright = float("inf")
    total = 0
    for t,r in enumerate(rows):
        if r["level"]!="yard": break
        vx=tuple(float(x) for x in r["view"].split()[1:])
        eye=vx[:3]
        f=normal(sub(vx[3:6],eye))
        right=normal(cross(f,(0,1,0)))
        upward=cross(right,f)
        scale=180/math.tan(math.radians(vx[6]/2))
        words=r["bodies"].split()
        parts={int(words[i]):tuple(float(w) for w in words[i+1:i+8]) for i in range(0,len(words),8) if int(words[i]) in (10,11,12,22,32)}
        for part in (10,11,12,22,32):
            a=sub(parts[part][:3],eye)
            z=dot(a,f)
            sx=320+scale*dot(a,right)/z
            sy=180-scale*dot(a,upward)/z
            margin=min(margin,sx,sy,640-sx,360-sy)
            if part==10:
                upright=min(upright,1-2*(parts[part][3]**2+parts[part][5]**2))
        total+=1
    return (total,margin,upright, max(parts[i][1] for i in (22,32)))

if __name__=="__main__":
    paths=sorted((src/sys.argv[1]).glob("walk-*.tsv"))
    all=[]
    for p in paths:
        if not p.with_suffix('.txt').exists(): continue
        with p.open() as f:
            nums=inspect(csv.DictReader(f,delimiter="\t"))
            print(p.stem,*nums)
            all.append(nums)
    print("minimum",*map(min,zip(*all)))
    print("maximum",*map(max,zip(*all)))
    print("total",sum(x[0] for x in all))
