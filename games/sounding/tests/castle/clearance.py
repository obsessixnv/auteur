"""Audit each landing and the assembled skyline for unintended obstructions.

Run after the castle asset build. A few decorative points near the edge of a
ledge may be acceptable. A cross-route obstruction should never be accepted.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import math
import numpy as np
from castle.plan import DECKS,PLACES,GATES,MOTION,edges,blockers

WALLS=np.array(list(blockers()))


def body_hits(x,y,z,r,h=1.86):
    dx=np.maximum(WALLS[:,0]-x,x-WALLS[:,2])
    dz=np.maximum(WALLS[:,1]-z,z-WALLS[:,3])
    return np.flatnonzero((WALLS[:,5]>y+.2)&(WALLS[:,4]<y+h)&(np.maximum(dx,0)**2+np.maximum(dz,0)**2<r*r))


def audit_links(radius=.37):
    links=[]
    bad=[]
    for i,d in enumerate(DECKS):
        for other in DECKS[i+1:]:
            for side,c,start,end in edges(d):
                for opp,c2,a,b in edges(other):
                    if {"s":"n","e":"w","n":"s","w":"e"}[side]!=opp or c!=c2:
                        continue
                    lo,hi=max(start,a),min(end,b)
                    if hi<=lo:
                        continue
                    def xz(t,delta=0):
                        return (t,c+delta) if side in "ns" else (c+delta,t)
                    mid=(lo+hi)*.5
                    if abs(d.height(*xz(mid))-other.height(*xz(mid)))>.2:
                        continue
                    links.append((d.name,other.name))
                    clear=0
                    for t in np.arange(lo+radius,hi-radius,.25):
                        for delta in np.arange(-.92,1.01,.08):
                            x,z=xz(t,delta)
                            floor=d if d.x0<=x<=d.x1 and d.z0<=z<=d.z1 else other
                            y=floor.height(x,z)
                            hit=body_hits(x,y,z,radius)
                            if hit.size:
                                break
                        else:
                            clear+=1
                    if clear<3:
                        bad.append((d.name,other.name,clear,hit))
    print(len(links),"seams checked",len(bad),"obstructions")
    assert not bad,bad
    assert len(links)>=len(DECKS)-1
    for p in ("wreck","land_w","land_e","ora","lookout"):
        hit=body_hits(*PLACES[p],radius)
        assert not hit.size,(p,hit)


def meshes(dest):
    poses={}
    parents={}
    moving={p[0] for a in MOTION.values() for p in a}
    moving.update(p[0] for a in GATES.values() for p in a["parts"])
    for row in (dest/"castle.world").read_text().splitlines():
        if not row or "." not in row:
            continue
        key,*args=row.split()
        owner,field=key.split(".",1)
        if not owner.isdigit():
            continue
        i=int(owner)
        if field=='position':
            poses[i]=np.array(args,dtype=float)
        if field=='mount':
            parents[i]=int(args[0])
        if field!='model' or i in moving or parents.get(i) in moving:
            continue
        path=dest/args[0]
        if path.stem in ("ocean_sea","sound_sea"):
            continue
        doc=json.loads(path.read_text())
        data=(path.parent/doc["buffers"][0]["uri"]).read_bytes()
        def load(i,type,dim):
            view=doc["bufferViews"][i]
            return np.frombuffer(data,dtype=type,offset=view["byteOffset"],count=view["byteLength"]//4).reshape(-1,dim)
        pos=load(0,"<f4",3)+poses[i]
        if i in parents:
            pos+=poses[parents[i]]
        tris=load(-1,"<u4",3)
        v=pos[tris]
        samples=np.concatenate([pos,(v[:,0]+v[:,1])*.5,(v[:,0]+v[:,2])*.5,(v[:,1]+v[:,2])*.5,v.mean(axis=1)])
        yield path.stem,samples


def visual(dest,r=.31):
    for name,samples in meshes(dest):
        x1,y1,z1=samples.min(axis=0)
        x2,y2,z2=samples.max(axis=0)
        for deck in DECKS:
            if x1>=deck.x1-r or x2<=deck.x0+r or z1>=deck.z1-r or z2<=deck.z0+r:
                continue
            if y2<min(deck.y0,deck.y1 if deck.y1!=None else deck.y0)+.24:
                continue
            x,y,z=samples.T
            mask=(x>deck.x0+r)&(x<deck.x1-r)&(z>deck.z0+r)&(z<deck.z1-r)
            if not np.any(mask):
                continue
            P=samples[mask]
            x,y,z=P.T
            dy=y-deck.height(x,z)
            P=P[(dy>.24)&(dy<2.74)]
            if not len(P):
                continue
            x,y,z=P.T
            mask=np.ones(len(x),dtype=bool)
            for x0,z0,x3,z3,b,t in WALLS:
                if x0>deck.x1 or x3<deck.x0 or z0>deck.z1 or z3<deck.z0:
                    continue
                mask&=~((x>x0-r)&(x<x3+r)&(z>z0-r)&(z<z3+r)&(y>b-.1)&(y<t+.15))
            P=P[mask]
            if not len(P):
                continue
            print(f"{deck.name:16} {name:28} {len(P):6} {P.min(axis=0).round(2)} – {P.max(axis=0).round(2)}")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dest",type=Path,nargs="?")
    cli.add_argument("--margin",type=float,default=.31)
    opts=cli.parse_args()
    audit_links()
    if opts.dest:
        visual(opts.dest,opts.margin)
