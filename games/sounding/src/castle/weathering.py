"""Surface deposits, wall scars and moving embers.

Atlas alpha is painted from fields in tile space and projected onto the
assembled room. Decals have no simulation or contact cost.
"""
from pathlib import Path
from math import cos,sin,pi,tau,sqrt
import hashlib
import numpy as np
from castle.pigments import Field,sat,smooth,rgb,tint,png,normals
from castle.stonework import fmt,Surface


TAGS=("salt","lime","ember","soot","rust","iron","wrack","kelp",
      "wet","worn","rock","sand","tide","black","leak","saliva")


def mark(i,n):
    f=Field(n,n,50+i*1781)
    x=f.u*2-1
    y=f.v*2-1
    cloud=f.fbm(5,5,5,.65)
    fine=f.fbm(31,39,4,.72)
    grit=f.grain()
    drip=f.fbm(35,3,4,.66)
    warped=f.fbm(11,7,5,.64)
    r=np.sqrt((x+.1*warped)**2+(y+.13*cloud)**2)
    edge=smooth(.99,.74,np.maximum(np.abs(x),np.abs(y)))
    if i in (0,1):
        a=tint((119,144,141),(228,218,191),sat(.71+.31*cloud+.23*grit))
        alpha=smooth(.19,.62,drip*.54+.24*warped+.41*cloud+.19*fine+.083*grit-.27*y)*smooth(.96,.44,r*.73)
    elif i in (2,3):
        a=tint((8,8,7),(62,47,37),sat(.52*cloud+.49*grit))
        smoke=np.exp(-((x+.162*cloud)/(1.11-y*.51))**2*5.7)
        alpha=sat(.71*smoke+.212*fine+.28*cloud)*smooth(1.09,.29,r)
    elif i in (4,5):
        a=tint((72,39,16),(138,68,31),sat(.63+.27*fine+.2*grit))
        alpha=smooth(.16,.76,.58*drip+.27*cloud+.16*warped+.21*fine-.32*y)*smooth(1.16,.44,r)
    elif i in (6,7):
        a=tint((28,34,21),(89,92,55),sat(.51+.31*grit-.22*cloud))
        alpha=smooth(-.04,.71,.76*cloud+.36*warped+.43*fine+.19*grit-.36*r)
    elif i in (8,9):
        a=tint((16,21,24),(41,47,44),sat(.52+.3*grit-.26*cloud))
        alpha=smooth(.18,.84,1-r+.36*cloud+.28*warped+.15*fine)
    elif i in (10,11):
        a=tint((38,34,32),(142,134,119),sat(.54+.31*fine+.21*grit))
        alpha=smooth(.49,.81,cloud*.68+.41*fine+.43*warped+.23*grit-.27*r)
    elif i in (12,13):
        a=tint((16,28,33),(44,47,36),sat(.33+.47*cloud+.14*grit))
        alpha=smooth(.23,.48,.41-.71*np.abs(y)+.52*cloud+.21*fine+.11*drip)
    else:
        a=tint((19,36,37),(77,109,91),sat(.37+.33*cloud+.18*grit))
        alpha=smooth(-.14,.66,.48*drip+.34*cloud+.31*warped+.21*fine-.31*y)*smooth(1.24,.52,r)
    return np.dstack((a,255*sat(alpha)*edge))


def coals(n):
    f=Field(n,n,670231)
    ch=f.fbm(10,9,5,.71)
    wave=f.fbm(28,9,5,.64)
    grit=f.grain()
    flame=f.warpnoise(f.u+.053*ch,f.v+.023*wave,19,7)
    veins=smooth(.44,.004,np.abs(wave+.21*flame+.13*grit))
    glow=sat(.41+.42*flame+.34*ch+.17*grit+.29*veins)
    a=tint((108,21,5),(255,179,71),glow)
    h=.002*ch+.001*wave-.004*veins+.0005*flame
    return a,normals(h,2.4,2.4,.74),255*np.stack((glow,.61-.31*glow,.02+0*glow),axis=-1)


def prepare(dest):
    folder=Path(dest)/"models"/"stone"
    folder.mkdir(exist_ok=True,parents=True)
    stamp=folder.parent.parent/".scars.stamp"
    checksum=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    outputs=[folder/("coals_"+k+".png") for k in "anf"]+[folder/"scars.png"]
    if stamp.exists() and stamp.read_text()==checksum and all(s.exists() for s in outputs):
        return
    n=256
    sheet=np.empty((4*n,4*n,4),dtype=np.float32)
    for i,tag in enumerate(TAGS):
        x,y=i%4*n,i//4*n
        sheet[y:y+n,x:x+n]=mark(i,n)
    png(folder/"scars.png",sheet)
    for k,data in zip("anf",coals(512)):
        png(folder/f"coals_{k}.png",data)
    stamp.write_text(checksum)


MATERIALS={
    "magma":Surface("coals",(2.25,2.23),detail=("emission 6.1 2.67 .53 mask","flow .043 .318")),
    "incandescent":Surface("coals",(1.41,1.51),detail=("emission 7.7 3.17 .87 mask","flow -.14 .832")),
}


def stain(g,tag,p,size,*,turn=0,wall=False,depth=.32,gain=1,opacity=.71):
    i=g.id()
    slot=TAGS.index(tag)
    g.counts["stains"]+=1
    a,b=sin(turn*.5),cos(turn*.5)
    k=sqrt(.5)
    q=(b*k,a*k,-a*k,b*k) if wall else (0,a,0,b)
    width,height=size
    x,y=slot%4*256,slot//4*256
    g.world.extend((f"{i}.body static",f"{i}.shape ball .006",f"{i}.collision off",
                    f"{i}.position {fmt(p)}",f"{i}.rotation {fmt(q)}",
                    f"{i}.colour .09 .103 .11",
                    f"{i}.decal {width} {height} {depth} {gain} {opacity} {x} {y} 256 256"))


def deposits(g):
    for x,z,w,h,tag in ((-8.0,46,3.8,3.6,"wet"),(-11.5,35,3.27,5.1,"kelp"),(4.5,48.42,3.3,4.2,"rust")):
        stain(g,tag,(x,3.977,z),(w,h))
    for x,tag in ((-10.74,"salt"),(-6.31,"lime"),(7.84,"leak")):
        stain(g,tag,(x,7.644,25.96),(4.81,7.2),wall=True,opacity=.59,gain=.154)
    for s in (-1,1):
        stain(g,"ember",(s*4.44,7.77,12.08),(3.1,3.6),wall=True,depth=1.86)
        stain(g,"tide",(s*8.01,1.04,62.32),(7,2.6),wall=True,depth=1.06,opacity=.93)
        stain(g,"salt",(s*9.41,1.01,62.57),(5,3.7),wall=True,depth=.74,opacity=.72,gain=.36)
