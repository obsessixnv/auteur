"""Limestone, corroded bronze and engraved copper at the upper sea gate."""
from pathlib import Path
import hashlib
from math import tau
import numpy as np

from castle.pigments import Field,sat,smooth,tint,rgb,png,normals
from castle.stonework import Surface


MATERIALS={
    "shell":Surface("shell",(2.47,2.38)),
    "patina":Surface("patina",(1.74,2.09)),
    "votive":Surface("votive",(1.64,2.07),detail=("relief .0033",)),
}


def limestone(f):
    """Shell inclusions, solution channels, copper leachate and salt crystals."""
    a=f.fbm(5,6,6,.71)
    b=f.fbm(12,7,5,.67)
    c=f.fbm(41,36,4,.63)
    grain=f.grain()
    tide=f.warpnoise(f.u+.056*b,f.v+.034*a,17,7)
    salts=smooth(.08,.84,.59*c+.44*b+.16*a+.14*grain)
    lime=smooth(-.04,.91,a+.71*tide+.38*c+.18*grain)
    run=f.fbm(21,3,5,.67)
    oxide=smooth(.29,1.12,-.41*a+.29*b+.59*run-.27*c-.13*tide)
    beds=np.cos(tau*(f.u+3*f.v+.121*a+.019*c+.017*tide))
    veins=smooth(.873,1,beds)*smooth(-.54,.12,tide)
    pits=smooth(.946,1.61,.71*grain+.31*c+.47*run)
    base=tint((134,135,118),(196,186,159),sat(.43+.28*b+.32*a+.211*c))
    base=tint(base,(221,214,188),sat(.37*lime+.48*salts))
    base=tint(base,(56,86,84),oxide*.491)
    base+=rgb((17,17,17))*(c+.49*grain)[...,None]
    base*=1-.391*pits[...,None]-.141*veins[...,None]
    h=.0035*a+.0023*b+.0012*tide+.00057*c+.00019*grain-.0017*pits-.0011*veins
    rough=sat(.71-.246*oxide-.23*salts+.08*c+.081*grain)
    finish=np.stack([sat(.51-h*42),rough,.01+.12*oxide],-1)
    return base,normals(h,2.47,2.38,.94),255*finish


def bronze(f,engraved=False):
    a=f.fbm(6,7,6,.66)
    b=f.fbm(14,11,5,.71)
    c=f.fbm(43,49,4,.69)
    run=f.fbm(32,5,4,.64)
    grain=f.grain()
    pits=smooth(.91,1.6,.68*grain+.43*run+.21*c)
    edge=smooth(.23,.88,b-.27*c+.65*a)
    oxide=smooth(.03,.81,.62*a+.27*b+.61*run-.24*c+.124*grain)
    wear=smooth(.26,.86,.54*a+.69*b+.26*c+.14*grain)
    scratches=smooth(.005,.001,np.abs(np.cos(tau*(59*f.v+.281*a+.021*grain))))
    if engraved:
        # Narrow flutes behind the brass anchors, held by two rows of studs.
        u,v=f.u*8,f.v*3
        x,y=np.abs((u+.5)%1-.5),np.abs((v+.5)%1-.5)
        dx,dy=(u%1-.5)*.205,(v%1-.5)*.69
        bead=np.hypot(dx,dy)
        flute=.5+.5*np.cos(tau*u)
        groove=smooth(.123,.047,x)
        girth=smooth(.037,.022,y)
        lip=smooth(.041,.032,np.minimum(x,y))
        mark=smooth(.053,.039,bead)
        h=.009*flute-.004*groove+.013*girth+.004*lip+.012*mark
        brass=sat(.46*lip+.52*mark+.56*girth)
        base=tint((27,42,49),(58,74,67),sat(.476+.34*a+.37*b))
        base=tint(base,(117,95,59),brass)
        rough=sat(.55+.122*run+.091*grain+.146*oxide-.131*brass)
        metal=sat(.61+.23*brass-.49*oxide+.031*b)
        sx,sy=1.64,2.07
    else:
        h=.001*oxide+.00085*b
        base=tint((86,53,28),(217,163,91),sat(.56+.36*a+.29*b+.21*c))
        base=tint(base,(235,196,129),sat(.24*wear+.28*edge+.41*scratches))
        rough=sat(.39+.028*b+.287*oxide+.049*grain)
        metal=sat(.89-.683*oxide-.121*pits)
        sx,sy=1.74,2.09
    base=tint(base,(47,125,109) if not engraved else (26,75,72),oxide*.87)
    base+=rgb((13,13,13))*(c+.71*grain)[...,None]
    base*=1-.33*pits[...,None]
    h+=.00039*run+.00019*c+.000082*grain-.00059*pits-.00046*scratches
    finish=np.stack([sat(.7-h*27),rough,metal],-1)
    return base,normals(h,sx,sy,.81),255*finish


def prepare(dest,*,draft=False):
    folder=Path(dest)/"models"/"stone"
    folder.mkdir(exist_ok=True,parents=True)
    stamp=folder.parent.parent/".facing.stamp"
    source=Path(__file__)
    checksum=hashlib.sha256(source.read_bytes()+source.with_name("pigments.py").read_bytes()+bytes([draft])).hexdigest()
    outputs=[folder/f"{k}_{j}.png" for k in MATERIALS for j in "anf"]
    if stamp.exists() and stamp.read_text()==checksum and all(s.exists() for s in outputs):
        return
    n=448 if draft else 896
    for i,name in enumerate(MATERIALS):
        field=Field(n,n,13864+i*1711)
        maps=limestone(field) if name=="shell" else bronze(field,name=="votive")
        for code,data in zip("anf",maps):
            png(folder/f"{name}_{code}.png",data)
    stamp.write_text(checksum)
