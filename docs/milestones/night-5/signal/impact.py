"""Identify the first joint separation by transforming independent pivots.
Use the geometry of the base Mara model in metres.
"""
from pathlib import Path
import sys
import csv,math
from itertools import groupby
bod={10:(.505,.42,.237),11:.153,12:(.405,.155,.217),20:(.127,.404,.146),21:(.106,.392,.117),22:(.145,.09,.286),23:(.062,.19),24:(.055,.225)}
bod.update({n+10:b for n,b in bod.items() if n>=20})
def g(r,n):return (r[f'b{n}{s}'] for s in ["x","y","z","qx","qy","qz","qw"])
def low(r,n):
    _,h,_,x,y,z,w=g(r,n)
    rot=abs(2*(x*y+z*w)),abs(1-2*(x*x+z*z)),abs(2*(y*z-x*w))
    shape=bod[n]
    if n==11:return h-shape
    if len(shape)==2:return h-shape[0]-rot[1]*shape[1]*.5
    return h-sum(o*x*.5 for o,x in zip(rot,shape))
def d(r,n):return r[f'b{n}y']
def load():
    with open(root/'observations.csv') as f:
        for i,rs in groupby(csv.DictReader(f,delimiter=' '),lambda r:int(r['id'])):
            yield i,rs
def floats(rs):return [{k:float(v) if k!='hash' else v for k,v in r.items()} for r in rs]

def rot(a,b,n):
    _,_,_,*qa=g(a,n)
    _,_,_,*qb=g(b,n)
    return 2*math.acos(min(1.,abs(sum(i*j for i,j in zip(qa,qb)))))
def lin(a,b,n):
    return math.dist(list(g(a,n))[:3],list(g(b,n))[:3])
def condition(a,b,n):
    sh=bod[n]
    if n==11: radius=.153; th=.153
    elif len(sh)==2:radius=sh[0]+sh[1]*.5; th=sh[0]
    else: radius=math.hypot(*sh)*.5;th=min(sh)*.5
    return (lin(a,b,n)+radius*rot(a,b,n))/(th*.5)

def point(r,n,local):
    X,Y,Z,x,y,z,w=g(r,n)
    i,j,k=local
    t=2*(y*k-z*j);u=2*(z*i-x*k);v=2*(x*j-y*i)
    return X+i+w*t+y*v-z*u,Y+j+w*u+z*t-x*v,Z+k+w*v+x*u-y*t
def anchors(r):
    joints=[(40,12,10,(0,.08,0),(0,-.215,0)),(41,10,11,(0,.215,0),(0,-.155,0))]
    for b in [20,30]:
        sign=b==30 and 1 or -1
        joints.extend([(b+30,12,b,(sign*.108,-.085,0),(0,.205,0)),(b+31,b,b+1,(0,-.205,0),(0,.2,0)),(b+32,b+1,b+2,(0,-.2,0),(0,.045,0)),(b+33,10,b+3,(sign*.327,.144,0),(0,.16,0)),(b+34,b+3,b+4,(0,-.16,0),(0,.17,0))])
    return [(n,math.dist(point(r,a,aa),point(r,b,bb))) for n,a,b,aa,bb in joints]

def main():
    labels=['actor','idle','air','free','block','lower']
    print("seed label t first_anchors prior_lowest_mm next_lowest_mm prior_vy ccd_ratio max_gap_mm")
    for i,rs in load():
        u=floats(rs)
        name=labels[i%6]
        seed=i//6+53761
        first=next((k for k,r in enumerate(u) if r["anchor"]>.005),None)
        if first is None:continue
        c,a,b=u[first-2:first+1]
        bad=[f"{n}={1000*v:.1f}" for n,v in anchors(b) if v>.004]
        assert abs(b["anchor"]-max(v for n,v in anchors(b)))<2e-6
        candidates=[n for n in bod if low(b,n)<.006 and low(a,n)>.005]
        first_joint=max(anchors(b),key=lambda p:p[1])[0]
        child={40:10,41:11,**{j:j-30 for j in [50,51,52,53,54,60,61,62,63,64]}}
        for n in candidates or [child[first_joint]]:
            fields=[1000*low(a,n),1000*low(b,n),60*(d(a,n)-d(c,n)),condition(c,a,n),1000*max(t['anchor'] for t in u)]
            print(seed,name,first," ".join(bad),f"b{n}"," ".join(f"{x:.3f}" for x in fields))

if __name__=="__main__":
    root=Path(sys.argv[1])
    main()
