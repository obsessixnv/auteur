"""Periodic PBR surfaces for the coast.

The functions operate in metres and construct albedo, tangent normals and
packed depth/roughness/metal data in one pass so their pits and chips coincide.
Random fields wrap exactly at the edges of a tile. All seeds are fixed.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import time
from math import tau

import numpy as np
from PIL import Image

from castle.stonework import Surface


def sat(v):
    return np.clip(v,0,1)


def smooth(lo,hi,x):
    t=sat((x-lo)/(hi-lo))
    return t*t*(3-2*t)


def mix(a,b,x):
    return a+(b-a)*x


def rgb(c):
    return np.asarray(c,dtype=np.float32)


def tint(a,b,f):
    return mix(rgb(a),rgb(b),f[...,None])


def png(path,im):
    a=np.clip(np.rint(im),0,255).astype(np.uint8)
    Image.fromarray(a).save(path,compress_level=3, optimize=False)


def lattice(i,n):
    t=i*n
    a=np.floor(t).astype(np.int32)
    f=t-a.astype(np.float32)
    return a%n,(a+1)%n,f*f*(3-2*f)


class Field:
    def __init__(self,width,height,seed=851):
        self.w,self.h=width,height
        self.rng=np.random.default_rng(seed)
        self.u=(np.arange(width,dtype=np.float32)[None,:]+.5)/width
        self.v=(np.arange(height,dtype=np.float32)[:,None]+.5)/height

    def noise(self,n,m=None):
        """Signed lattice noise with seamless toroidal wrapping."""
        m=m or n
        a=self.rng.uniform(-1,1,(m,n)).astype(np.float32)
        i,j,t=lattice(self.u,n)
        a=mix(a[:,i[0]],a[:,j[0]],t)
        i,j,t=lattice(self.v,m)
        return mix(a[i[:,0]],a[j[:,0]],t)

    def grain(self):
        return self.rng.standard_normal((self.h,self.w),dtype=np.float32)

    def fbm(self,n,m=None,layers=4,gain=.57):
        m=m or n
        a=self.noise(n,m)
        amp=gain
        for i in range(1,layers):
            a+=amp*self.noise(n<<i,m<<i)
            amp*=gain
        return a

    def warpnoise(self,u,v,n,m):
        a=self.rng.uniform(-1,1,(m,n)).astype(np.float32)
        x,X,p=lattice(u,n)
        y,Y,q=lattice(v,m)
        return mix(mix(a[y,x],a[y,X],p),mix(a[Y,x],a[Y,X],p),q)


def normals(h,sx,sy,scale=1):
    """Gradient of the physical height in metres in the increasing UV frame."""
    w=h.shape[1]
    d=h.shape[0]
    x=(np.roll(h,1,1)-np.roll(h,-1,1))*(.5*w/sx*scale)
    y=(np.roll(h,1,0)-np.roll(h,-1,0))*(.5*d/sy*scale)
    g=1/np.sqrt(1+x*x+y*y)
    return (np.stack((x*g,y*g,g),axis=-1)+1)*127.5


def stone(f,material):
    floor=material=="pave"
    width,height=CATALOG[material].metres
    rng=f.rng
    rows=5 if floor else 9
    bed=f.fbm(7,8,4,.65)
    fine=f.fbm(86,87,4,.72)
    chips=f.fbm(44,59,5,.65)
    warp=f.fbm(16,21,5,.67)
    grain=f.grain()
    # Irregular staggered courses. Each row has its own pitch and phase.
    v=f.v*rows+(.011 if floor else .031)*bed+.006*warp+.004*chips
    row=np.floor(v).astype(np.int32)%rows
    cols=np.array([5,4,5,4,5] if floor else [6,5,6,6,5,7,5,6,5],dtype=np.float32)
    phase=rng.random(rows,dtype=np.float32)
    u=f.u*cols[row]+phase[row]+.102*f.noise(4,rows)+.017*warp+.004*chips
    col=np.floor(u).astype(np.int32)%cols[row].astype(np.int32)
    def by_block():
        return rng.uniform(-1,1,(rows,8)).astype(np.float32)[row,col]
    du=width*(.5-np.abs(u%1-.5))/cols[row]
    dv=height*(.5-np.abs(v%1-.5))/rows
    diag=(du+dv-.034-.022*by_block())*.69
    abrasion=(.0035 if floor else .0074)*fine+.004*chips
    dist=np.minimum(np.minimum(du,dv),diag)+abrasion
    # Inset mortar. A second shoulder leaves the arris lit on a grazing view.
    size=.010 if floor else .015
    face=smooth(size-.005,size+.004,dist)
    rim=smooth(size-.006,size+.023,dist)
    core=smooth(size*.55,size+.08,dist)
    # A network of stress fractures, localized to one patch per face.
    joint_noise=f.warpnoise(f.u+.033*warp+.001*fine,
                            f.v+.019*bed+.0011*chips,14,12)
    crack=smooth(.04,.005,np.abs(joint_noise))*smooth(.26,.7,bed-.46*chips)
    spaul=smooth(.64,1.14,chips+.21*fine)*smooth(.13,.01,dist)
    crust=f.fbm(21,29,6,.63)
    grain2=f.grain()
    pore=smooth(1.02,1.54,fine*.63+grain2*.41)
    streak=f.fbm(111,4,4,.65)
    stain=smooth(.65,1.49,-bed*.67+.38*chips-.23*streak)
    lichen=smooth(.4,1.42,.71*crust+.51*bed+.17*grain)
    salt=smooth(.49,1.17,.54*crust+.6*chips+.43*streak+.1*grain)
    salt*=1-smooth(.012,.148,dist)*.81
    shade=by_block()
    temp=by_block()
    alto=by_block()
    # Warm chert, cold limestone and thin wet layers.
    base=tint((83,91,93) if floor else (76,82,85),
              (139,131,117) if floor else (143,139,126),
              sat(.46+.36*temp+.13*bed))
    base+=(shade*16+15*crust+7*fine+4.4*streak+7*grain-11*pore)[...,None]
    base=tint(base,(56,68,56),lichen*.64)
    base=tint(base,(39,39,36),stain*.37)
    base=tint(base,(206,196,171),salt*.7)
    base*=((.66+.23*rim+.11*core)*(1-.52*crack)*(1-.28*spaul))[...,None]
    mortar=rgb((45,46,43) if floor else (61,59,53))+(grain*8+fine*12+chips*6)[...,None]
    base=tint(mortar,base,face)
    wear=smooth(-.1,.75,f.fbm(6,7,4,.54)+.33*crust-.31*alto)
    if floor:
        wet=smooth(-.06,.21,-.51*alto+.83*bed+.19*warp+.08*chips)
        gloss=smooth(.53,.69,bed*.75+.28*warp-.29*alto)
    else:
        wet=smooth(-.2,.87,.62*streak+.27*crust-.21*chips)
        gloss=.0
    base*=((1-.21*wet)*(1-.05*wear))[...,None]
    rough=sat(.74+.085*fine+.06*shade-.37*wet-.21*gloss+.052*grain+.12*salt)
    rough=np.maximum(rough,.09)
    pitted=.0021*chips+.0011*crust+.00084*fine-.0008*pore+.00031*grain
    if floor:
        pitted*=1-.76*gloss
    h=(.016 if floor else .024)*(.06*face+.72*rim+.22*core)
    h+=face*(.004*alto-.003*crack-.011*spaul)+pitted
    d=sat(1-h/(.027 if floor else .037))
    return base,h,rough,0,d


def cut(f,material):
    """Dressed stone with tiny beds of fossil shells and dragged chisel lines."""
    broad=f.fbm(4,6,5,.59)
    chisel=f.fbm(81,19,3,.65)
    quartz=f.fbm(27,37,5,.69)
    fine=f.fbm(109,127,3,.58)
    grit=f.grain()
    pore=smooth(.71,1.3,quartz+.13*grit-.31*chisel)
    veins=smooth(.082,.009,np.abs(f.noise(9,8)+.15*quartz+.2*broad))
    salt=smooth(.68,1.31,broad+.4*chisel+.38*fine)
    albedo=tint((88,96,98),(166,155,135),sat(.42+.33*broad+.21*quartz))
    albedo+=(-24*pore+8*grit+8*chisel+6*fine+13*veins+31*salt)[...,None]
    h=.0026*broad+.00087*fine+.0007*chisel+.0013*quartz-.0029*pore+.00023*grit
    return albedo,h,sat(.65+.13*broad+.09*grit+.08*pore),0,sat(.48-54*h)


def metal(f,material):
    """Salt-corroded iron and hammered bronze; rust and patina are dielectrics."""
    bright=material=="bronze"
    temper=f.fbm(7,6,6,.63)
    texture=f.fbm(39,48,4,.65)
    fine=f.fbm(102,110,3,.59)
    grit=f.grain()
    drip=f.fbm(81,8,4,.61)
    nicks=f.warpnoise(f.u+.023*temper+.00092*fine,f.v,86,9)
    score=smooth(.038,.002,np.abs(nicks))*smooth(.08,.38,temper+.25*drip)
    hammered=f.noise(41,42)
    pits=smooth(.85,1.42,.64*texture+.61*fine+.21*grit)
    rust=smooth(.54,1.02,temper*.8+texture*.31+.16*drip+.21*fine+.15*grit)
    bloom=smooth(.45,1.2,rust+.19*drip+.4*texture+.23*grit)
    if bright:
        a=tint((92,50,27),(228,191,112),sat(.61-.28*texture-.18*temper))
        ox=tint((33,56,48),(94,142,121),sat(bloom*.9+.1*grit))
    else:
        a=tint((46,48,49),(139,142,146),sat(.43-.29*texture-.16*temper))
        ox=tint((70,45,29),(160,97,48),sat(bloom*.7+.09*grit))
    a=tint(a,ox,sat(rust+.44*bloom+.18*pits))
    a+=(score*29+grit*6+fine*8+drip*7-22*pits)[...,None]
    rough=sat((.38 if bright else .49)+.39*rust+.08*grit+.08*texture-.13*score)
    metall=sat(.94-.79*rust-.21*bloom-.09*pits)
    h=.0016*hammered+.0024*rust+.0006*fine-.00054*score-.00091*pits+.0002*grit
    return a,h,rough,metall,sat(.5-67*h)


def wood(f,material):
    """Riven white oak, quartered grain and plugs. Long grain follows V."""
    bed=f.fbm(6,3,6,.56)
    warp=f.fbm(17,5,4,.63)
    twist=f.fbm(33,7,4,.75)
    fibers=f.fbm(191,14,3,.63)
    grit=f.grain()
    distortion=.026*bed+.006*warp+.0023*twist
    voids=np.zeros_like(fibers)
    for x,z,r in ((.09,.61,.087),(.34,.38,.064),(.76,.55,.09),(.56,.89,.053)):
        dx=f.u-x
        dz=(f.v-z+.5)%1-.5
        d2=(dx/r)**2+(dz/(r*1.35))**2
        distortion-=dx*np.exp(-d2)*1.61
        voids+=smooth(.19,.012,d2)
    u=f.u+distortion
    veins=f.warpnoise(u,f.v,82,9)
    grain=f.warpnoise(u,f.v,211,4)
    deep=f.warpnoise(u,f.v,29,6)
    rings=np.sin(tau*(u*67+deep*.57+veins*.45))
    split=smooth(.03,.003,np.abs(veins))*smooth(.32,.68,bed+.41*deep)
    winter=sat(.47+.25*deep+.28*warp+.13*grain)
    a=tint((45,32,27),(139,102,68),winter)
    a+=(fibers*7+grain*14+rings*7+grit*3+veins*7-37*voids-41*split)[...,None]
    silver=smooth(.21,1.21,.37*fibers+.56*bed-.31*grain)
    a=tint(a,(165,158,142),.48*silver)
    h=.0012*veins+.0019*deep+.00047*grain-.0047*voids-.0035*split+.0003*rings
    rough=sat(.58+.23*silver+.083*grit+.19*veins-.09*bed)
    return a,h,rough,0,sat(.5-56*h)


def sand(f,material):
    """Sodden sand and gravel. Shell grit collects in leeward ripples."""
    sea=f.fbm(6,5,5,.62)
    current=f.fbm(7,16,5,.63)
    beds=f.fbm(44,34,4,.71)
    mica=f.fbm(141,127,3,.57)
    grit=f.grain()
    stripes=np.sin(tau*(f.v*11+current*.26+sea*.32))
    waves=(.5+.5*stripes)**3
    chips=smooth(.65,1.15,beds+.41*mica+.17*grit)
    shingle=smooth(.86,1.17,beds-.4*current+.32*sea)
    wet=smooth(-.21,.38,.82*sea+.23*current+.14*beds-.15*grit)
    a=tint((61,62,60),(175,156,126),sat(.56-.31*wet+.17*current+.12*chips))
    a+=(grit*13+mica*15-13*waves+chips*23-43*shingle)[...,None]
    h=.005*waves+.0031*sea+.003*chips+.00068*mica+.00069*grit+.0072*shingle
    rough=sat(.81-.52*wet+.095*grit)
    return a,h,rough,0,sat(.65-34*h)


def crag(f,material):
    """Banded volcanic rock. Angular cracks follow weak beds."""
    bed=f.fbm(5,9,5,.63)
    cut=f.fbm(21,19,6,.68)
    veins=f.fbm(11,7,4,.69)
    fine=f.fbm(98,117,3,.57)
    grit=f.grain()
    saw=np.abs(np.sin(tau*(f.v*7+bed*.26+veins*.22+.09*cut)))
    cracks=smooth(.27,.012,np.abs(veins+.23*bed+.051*fine))
    pore=smooth(.8,1.51,.59*cut+.32*grit+.37*fine)
    seam=smooth(.088,.012,saw)
    salts=smooth(.68,1.31,cut*.4+bed*.81+.29*fine)
    a=tint((41,50,50),(112,104,97),sat(.37+.24*bed+.28*veins+.28*cut))
    a+=(7*grit+13*fine-15*cracks-17*pore+8*seam+44*salts)[...,None]
    h=.013*bed+.011*cut+.009*veins+.002*seam-.007*cracks-.002*pore+.0014*fine
    return a,h,sat(.56+.19*bed+.08*grit),0,sat(.48-8*h)


def slate(f,material):
    row=f.v*12
    column=f.u*9+.5*np.floor(row)
    x=column%1
    y=row%1
    noise=f.fbm(28,49,4,.66)
    fine=f.fbm(71,81,3,.59)
    cut=np.minimum(.5-np.abs(x-.5),.5-np.abs(y-.5))
    bevel=smooth(.012,.061,cut+.014*noise)
    val=f.rng.random((12,9),dtype=np.float32)[np.floor(row).astype(np.int32),np.floor(column).astype(np.int32)%9]
    a=tint((23,38,44),(79,95,101),val*.9)
    a*=((.58+.42*bevel)*(.75+.25*y))[...,None]
    a+=(fine*7+noise*5+f.grain()*4)[...,None]
    h=.014*y+.005*bevel+.0015*noise+.0007*fine
    return a,h,sat(.42+.08*noise+.08*fine+.15*val),.1,sat(.76-34*h)


def water(f,material):
    spray=material=="spume"
    falls=material=="sluice"
    surge=f.fbm(13,9,5,.71)
    ripple=f.fbm(42,35,5,.64)
    fine=f.fbm(111,83,3,.63)
    grit=f.grain()
    swell=np.sin(tau*(f.u*4+f.v*8+.47*surge+.19*ripple))
    lift=f.fbm(7,10,5,.6)
    if falls:
        run=f.fbm(71,6,4,.74)
        h=.014*run+.009*ripple+.0027*fine
        foam=sat(.26+.36*run+.28*surge+.22*fine)
        a=tint((22,59,61),(172,208,211),foam)
        return a,h,sat(.21+.21*foam),.13,foam
    h=.027*surge+.0034*swell+.0078*ripple+.0031*fine+.022*lift
    foam=smooth(.66,1.35,.72*lift+.37*ripple+.22*grit+.31*surge)
    body=tint((11,28,33),(37,81,87),sat(.46+.21*lift+.16*surge+.1*ripple))
    if spray:
        foam=sat(.39+.37*lift+.19*surge+.27*ripple+.17*fine+.12*grit)
        body=tint((15,35,41),(182,200,192),foam)
    a=tint(body,(159,190,189),.58*foam)
    rough=sat(.139+.051*ripple+.042*fine+.23*foam)
    return a,h,np.maximum(rough,.067),.22,foam


def canvas(f,material):
    """Salt-stiffened sailcloth with yellowed selvages and exposed flax warp."""
    red=material=="sail"
    cloud=f.fbm(5,6,6,.68)
    dye=f.fbm(36,24,5,.65)
    fine=f.fbm(98,89,3,.6)
    grit=f.grain()
    warp=f.fbm(114,9,3,.57)
    u=f.u+.004*cloud
    v=f.v+.003*cloud
    fiber=np.sin(tau*215*u)*.42+np.cos(tau*169*v)*.37
    d=.5-np.abs(u%1-.5)
    seam=smooth(.008,.002,d)
    border=smooth(.014,.007,np.abs(d-.043))+smooth(.009,.002,np.abs(d-.069))
    mend=smooth(.006,.001,.5-np.abs((u*4)%1-.5))
    wear=smooth(.61,1.12,.51*cloud+.53*dye+.21*fine+.2*grit)
    a=tint((53,11,7),(151,51,32),sat(.71+.25*cloud-.13*warp)) if red else tint((84,73,56),(190,173,136),sat(.7+.24*cloud-.11*warp))
    a=tint(a,(197,150,78),sat(.85*border+seam))
    a=tint(a,(203,178,129),.68*wear)
    a+=(7*grit+7*warp+8*fine+4*fiber-19*mend)[...,None]
    h=.002*seam-.0021*mend+.00073*warp+.00024*grit+.00041*fiber+.00123*wear
    return a,h,sat(.78+.12*warp+.09*grit),0,sat(.47-39*h)


@dataclass(frozen=True)
class Recipe:
    size:tuple
    metres:tuple
    seed:int
    generate:object
    bump:float=1.


CATALOG={
    "sail":Recipe((768,768),(3.1,4.5),13245,canvas,.94),
    "linen":Recipe((512,512),(3.1,4.5),1518,canvas,.89),
    "iron":Recipe((768,768),(1.83,1.83),543238,metal,.82),
    "bronze":Recipe((768,768),(1.53,1.53),88354,metal,.66),
    "oak":Recipe((1024,1024),(2.14,3.8),13439,wood,1.04),
    "sand":Recipe((1024,1024),(5.5,5.5),7137,sand,.73),
    "basalt":Recipe((1024,1024),(6.1,6.1),5223,crag,.68),
    "slate":Recipe((512,512),(3.1,3.55),1279,slate,.95),
    "sea":Recipe((1024,1024),(9.82,8.4),6420,water,.53),
    "spume":Recipe((512,512),(5.7,4.2),5332,water,.56),
    "sluice":Recipe((512,512),(3.7,5.8),4122,water,.6),
    "ashlar":Recipe((1536,1536),(5.4,4.32),820342,stone,1.08),
    "pave":Recipe((1536,1536),(4.1,4.1),8790,stone,.95),
    "cut":Recipe((768,768),(2.3,2.3),541250,cut,.94),
}


def generate(folder,key,*,draft=False,force=False):
    rec=CATALOG[key]
    stamp=folder.parent.parent/("."+key+".stamp")
    mark=hashlib.sha256(Path(__file__).read_bytes()+bytes([draft])).hexdigest()
    files=[folder/f"{key}_{tag}.png" for tag in "anf"]
    if not force and stamp.exists() and stamp.read_text()==mark and all(p.exists() for p in files):
        return
    start=time.perf_counter()
    w,h=rec.size
    if draft:
        w,h=w//2,h//2
    field=Field(w,h,rec.seed)
    albedo,heights,rough,metal,depth=rec.generate(field,key)
    normal=normals(heights,*rec.metres,rec.bump)
    finish=np.stack(np.broadcast_arrays(depth,rough,metal),axis=-1)*255
    for target,pixels in zip(files,(albedo,normal,finish)):
        png(target,pixels)
    stamp.write_text(mark)
    print(f"{key:10s} {sum(p.stat().st_size for p in files)/1.e6:6.1f} MB {time.perf_counter()-start:6.2f}s")


def prepare(dest,*,draft=False,force=False,keys=None):
    folder=Path(dest)/"models"/"stone"
    folder.mkdir(exist_ok=True,parents=True)
    for k in keys or CATALOG:
        generate(folder,k,draft=draft,force=force)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest")
    parser.add_argument("keys",nargs="*")
    parser.add_argument("--draft",action="store_true")
    parser.add_argument("--force",action="store_true")
    opt=parser.parse_args()
    prepare(opt.dest,draft=opt.draft,force=opt.force,keys=opt.keys)
