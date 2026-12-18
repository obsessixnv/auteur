"""Rose-window glass, lampwork and its projection through the nave.

The same lead pattern feeds the opal surface and the beam cast through it.
The colour, fog and projection are deterministic. No baked scene lighting is
used. Gains are set per opening, with reaches contained by its room.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from math import pi,tau,sin,cos,sqrt
import numpy as np

from castle.stonework import O,Y,Z,X,Surface,fmt,unit,cross,dot,mul,offset
from castle.pigments import Field,smooth,sat,tint,rgb,png,normals
from castle.gothic import wheel,band


HUES={
    "azure": ((17,49,71),(42,160,197),(190,228,218)),
    "amber": ((54,27,22),(197,73,28),(244,210,119)),
    "opal": ((58,66,73),(146,171,172),(236,227,192)),
    "lumen": ((32,50,59),(58,145,151),(238,219,168)),
}


def pattern(name,n):
    f=Field(n,n,7192+list(HUES).index(name))
    x=2*f.u-1
    y=1-2*f.v
    d=np.sqrt(x*x+y*y)
    a=np.arctan2(y,x)
    cloud=f.fbm(13,11,5,.65)
    fine=f.fbm(64,54,4,.65)
    # Radial tracery, lancet tops, vesica, oculi and a seeded crown.
    q=12*a/tau
    t=((q+.5)%1-.5)*(tau/12)
    radial=d*np.cos(t)
    lateral=d*np.sin(t)
    rose=np.sqrt((radial-.728)**2+lateral**2)
    inner=np.sqrt((radial-.391)**2+lateral**2)
    lead=np.minimum.reduce([
        np.abs(d-.97),np.abs(d-.947),np.abs(d-.918),np.abs(d-.586),
        np.abs(d-.542),np.abs(d-.211),np.abs(d-.156),np.abs(d-.1),
        np.abs(rose-.158),np.abs(rose-.134),np.abs(inner-.082),
        np.abs(inner-.061),np.abs(lateral)-np.maximum(.002,d*.008),
    ])
    tracery=np.abs(lateral)-.018
    mask=smooth(.001,.008,lead)
    # Tiny rectangular joins gently fracture the glow without hiding the mark.
    join1=(f.u+.009*cloud)*19
    join2=(f.v+.009*fine)*17
    joint=np.minimum(np.abs(join1-np.rint(join1)),np.abs(join2-np.rint(join2)))
    mask*=.61+.39*smooth(.004,.027,joint)
    mask*=1-smooth(.975,.992,d)
    mask*=.6+.4*smooth(-.004,.003,tracery)
    bands=.5+.5*np.cos(q*pi*2)
    beams=.55+.19*np.sin(q*pi)+.14*bands+.24*cloud
    ink,glass,gold=HUES[name]
    a=tint(ink,glass,sat(beams))
    lit=(d<.155)|((d>.546)&(d<.587))|((d<.949)&(d>.919))|(rose<.131)|(inner<.061)
    a=tint(a,gold,sat(lit.astype(np.float32)*.82+.13*fine+.11*cloud))
    a+=rgb((17,17,17))*cloud[...,None]
    a=tint((8,13,16),a,mask)
    height=.0016*fine+.0043*cloud+.014*(1-mask)
    finish=np.stack([mask,sat(.25+.29*(1-mask)+.081*fine),.08+.34*(1-mask)],-1)
    return a,normals(height,1.9,1.9,.68),finish*255


def leading(n):
    """Small diamond quarries, uneven glass and dark lead cames."""
    f=Field(n,n,3321)
    wave=f.fbm(13,9,5,.67)
    ripple=f.fbm(31,43,4,.63)
    u=3*f.u+.006*ripple
    v=3*f.v+.013*wave
    x=u+v+.5
    y=u-v+.5
    i,j=np.floor(x),np.floor(y)
    tint_index=(i+2*j)%3
    dist=np.minimum(np.abs(x-np.rint(x)),np.abs(y-np.rint(y)))
    bar=np.abs(v+.1-np.rint(v+.1))
    glass=smooth(.024,.043,dist)*smooth(.011,.026,bar)
    age=.37+.29*tint_index+.13*wave+.14*ripple
    a=tint((92,143,147),(252,240,201),sat(age))
    a=tint((42,39,32),a,glass)
    a+=rgb((17,17,17))*wave[...,None]
    height=.017*(1-glass)+.0018*ripple+.0023*wave
    finish=np.stack([glass,sat(.23+.4*(1-glass)+.081*ripple),.04+.48*(1-glass)],-1)
    return a,normals(height,1.43,2.1,.71),finish*255


def prepare(dest):
    folder=Path(dest)/"models"/"stone"
    folder.mkdir(exist_ok=True,parents=True)
    stamp=folder.parent.parent/".glass.stamp"
    mark=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    outputs=[folder/f"{k}_{tag}.png" for k in (*HUES,"quarries") for tag in "anf"]+[folder/"shafts.png"]
    if stamp.exists() and stamp.read_text()==mark and all(p.exists() for p in outputs):
        return
    n=512
    sheet=np.zeros((n*2,n*2,3),dtype=np.float32)
    for i,k in enumerate(HUES):
        a,b,c=pattern(k,n)
        for tag,array in zip("anf",(a,b,c)):
            png(folder/f"{k}_{tag}.png",array)
        x,y=i%2*n,i//2*n
        sheet[y:y+n,x:x+n]=a*1.12*(c[:,:,0:1]/255)
    for tag,array in zip("anf",leading(n)):
        png(folder/f"quarries_{tag}.png",array)
    png(folder/"shafts.png",sheet)
    stamp.write_text(mark)


MATERIALS={h:Surface(h,(1,1),detail=("emission 1.56 1.75 1.86 mask",)) for h in HUES}


MATERIALS["window"]=Surface("quarries",(1.43,2.1),detail=("emission .87 1.17 1.42 mask",))
MATERIALS["lit_pane"]=Surface("quarries",(1.67,2.49),detail=("emission 6.9 2.32 .51 mask",))


def rose(g,c,r,glass,*,frame="stone",spokes=True,order=2):
    """Stained circular rose with physically modelled leading and surround."""
    with g.frame(c):
        n=48
        shape=[]
        tex=[]
        for i in range(n):
            x,y=cos(i*tau/n),sin(i*tau/n)
            shape.append((x*r,y*r,0))
            tex.append((.5+.5*x,.5-.5*y))
        # Radial fan triangles avoid a long thin sliver at the rim.
        for j in range(n):
            g.tri(glass,O,shape[j-1],shape[j],uv=((.5,.5),tex[j-1],tex[j]),normal=Z)
        g.ring(frame,O,r,.102*r,.173*r,steps=32,back=False)
        g.ring("bronze",(0,0,.033*r),.926*r,.037*r,.069*r,steps=32,back=False)
        if order:
            g.ring(frame,(0,0,.018*r),.574*r,.041*r,.087*r,steps=32,back=False)
            g.ring(frame,(0,0,.024*r),.197*r,.039*r,.08*r,steps=24,back=False)
        if spokes:
            for i in range(12):
                with g.frame(axes=((cos(i*pi/6),sin(i*pi/6),0),(-sin(i*pi/6),cos(i*pi/6),0),Z)):
                    g.beam(frame,(.18*r,0,.036*r),(.94*r,0,.035*r),.021*r,.055*r)
                    if order>=2:
                        g.ring(frame,(.728*r,0,.023*r),.153*r,.024*r,.05*r,steps=12,back=False)


def quat_towards(direction):
    d=unit(direction)
    # Rotate the projector's -Z axis onto a desired world direction.
    a,b,c=d[1],-d[0],0.
    w=1-d[2]
    q=sqrt(a*a+b*b+c*c+w*w)
    return (0,1,0,0) if q<1.e-7 else (a/q,b/q,c/q,w/q)


def project(g,c,direction,dimensions,reach,gain,haze,glass):
    if g.counts["projectors"]>=16:
        raise ValueError("Beam atlas consumed")
    g.counts["projectors"]+=1
    i=g.id()
    n=list(HUES).index(glass)
    x,y=n%2*512,n//2*512
    q=quat_towards(direction)
    g.world.extend((f"{i}.body static",f"{i}.shape ball .018",f"{i}.collision off",
                    f"{i}.position {fmt(c)}",f"{i}.rotation {fmt(q)}",
                    f"{i}.colour .09 .13 .17",
                    f"{i}.projector {fmt(dimensions)} {reach} {gain} {haze} {x} {y} 512 512"))
