"""Measure the usable fight spaces, three furnace lanes and pool bypasses."""
from collections import deque
from math import hypot
import numpy as np
from castle.plan import BY_NAME,blockers

WALLS=np.array(list(blockers()))


def measure(names,start,via,step=.05,r=1.75):
    decks=[BY_NAME[k] for k in names]
    x0,z0=min(d.x0 for d in decks),min(d.z0 for d in decks)
    x1,z1=max(d.x1 for d in decks),max(d.z1 for d in decks)
    xx=np.arange(round((x1-x0)/step)+1)*step+x0
    zz=np.arange(round((z1-z0)/step)+1)*step+z0
    x,z=np.meshgrid(xx,zz)
    y=x*0-1000
    for d in decks:
        mask=(x>=d.x0)&(x<=d.x1)&(z>=d.z0)&(z<=d.z1)
        y[mask]=d.height(x[mask],z[mask])
    gap=np.where(y>-990,1000,0.)
    for a,b,c,d,lo,hi in WALLS:
        if c<=x0-3.5 or a>=x1+3.5 or d<=z0-3.5 or b>=z1+3.5:
            continue
        dist=np.maximum(0,np.maximum(a-x,x-c))**2+np.maximum(0,np.maximum(b-z,z-d))**2
        gap=np.minimum(gap,np.where((lo<y+1.86)&(hi>y+.2),dist,1000))
    gap=np.sqrt(gap)
    def index(p):
        return round((p[1]-z0)/step),round((p[0]-x0)/step)
    def flood(orig):
        a,b=index(orig)
        assert gap[a,b]>=r,(orig,gap[a,b])
        done=np.zeros_like(gap,dtype=bool)
        done[a,b]=True
        active=deque([(a,b)])
        while active:
            i,j=active.popleft()
            for u,v in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                if not (0<=u<len(zz) and 0<=v<len(xx)):
                    continue
                if done[u,v] or gap[u,v]<r or abs(y[u,v]-y[i,j])>.1:
                    continue
                done[u,v]=True
                active.append((u,v))
        return done
    reached=flood(start)
    missing=[]
    for p in via:
        i,j=index(p)
        print(f"  {p} clearance {gap[i,j]:.2f}m {'yes' if reached[i,j] else 'no'}")
        if not reached[i,j]:
            missing.append(p)
    assert not missing,missing
    return x,z,gap,reached


def audit():
    print("Cloister")
    x,z,gap,reached=measure(["cloister"],(46,-8.7),
         [(40.55,-15.2),(51.45,-15.2),(35.75,-14.5),(56.25,-14.5),
          (35.75,-23.5),(56.25,-23.5),(46,-21.5),(46,-29.3)])
    room=np.max(np.where((z<-18.7)&(z>-24.5)&(abs(x-46)<5)&reached,gap,0))
    assert room>=3
    print(f"  fight diameter {2*room:.2f} m")
    print("Foundry")
    x,z,gap,reached=measure(["forge","forge_hammer","forge_north","forge_centre","forge_south"],
          (-39,38),[(-47.5,27),(-47.5,38),(-47.5,49),(-52,38),(-54.5,32.5),(-54.5,43.5)])
    room=np.max(np.where((x<-50)&(abs(z-38)<6)&reached,gap,0))
    assert room>=3
    print(f"  fight diameter {2*room:.2f} m")


if __name__=="__main__":
    audit()
