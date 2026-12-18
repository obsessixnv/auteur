"""Windblown salt spray between the outer walls.

The world contains several rooms closed to the sky. A rain field that follows
the player would enter those rooms. Slanted additive sheets hung offshore
carry fine drops downwind exclusively where the weather can reach.
"""
from pathlib import Path
from math import cos,sin,pi
from random import Random
import hashlib

import numpy as np

from castle.pigments import png,smooth
from castle.stonework import Surface


MATERIALS={
    "rain":Surface("rain",(16,12),detail=("emission .243 .294 .37 mask","additive on","flow 0 -.857")),
    "rain_far":Surface("rain",(22,18),detail=("emission .171 .201 .237 mask","additive on","flow 0 -.589")),
}


def prepare(dest):
    folder=Path(dest)/"models"/"stone"
    folder.mkdir(exist_ok=True,parents=True)
    stamp=folder.parent.parent/".squall.stamp"
    checksum=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    outputs=[folder/("rain_"+k+".png") for k in "anf"]
    if stamp.exists() and stamp.read_text()==checksum and all(s.exists() for s in outputs):
        return
    n=1024
    rng=Random(8823)
    drops=np.zeros((n,n),dtype=np.float32)
    for i in range(1280):
        x=rng.randrange(2,n-2)
        y=rng.randrange(n)
        l=rng.randrange(5,22)
        scale=rng.uniform(.31,1.0)*min(1,x*.021,(n-x)*.021)
        ys=np.arange(l)
        envelope=np.sin((ys+.5)*np.pi/l)**.8*scale
        drops[(y+ys)%n,x]+=envelope
        drops[(y+ys)%n,x+1]+=envelope*rng.uniform(.06,.491)
    colour=np.empty((n,n,3),dtype=np.uint8)
    colour[:]=255
    png(outputs[0],colour)
    colour[:]=(127,127,255)
    png(outputs[1],colour)
    colour[:]=(0,198,0)
    colour[:,:,0]=np.minimum(drops,1)*255
    png(outputs[2],colour)
    stamp.write_text(checksum)


def sheet(g,p,width,height,turn,rng,*,far=False):
    """X component of the prevailing wind projected into the sheet tangent."""
    m="rain_far" if far else "rain"
    drift=.212*cos(turn)+.087*sin(turn)
    u=width*.5
    with g.frame(p,turn=turn),g.shift(rng.random(),rng.random()):
        for offset in (-.003,.003):
            v=height
            g.quad(m,(-u,0,offset),(u,0,offset),(u-drift*v,v,offset),(-u-drift*v,v,offset),
                   uv=((-u,0),(u,0),(u,-v),(-u,-v)),flip=offset<0)


def build(g):
    rng=Random(1277)
    a=pi*.5
    with g.section("seaspray"):
        sheet(g,(0,-.8,117.11),29,22,-.13,rng,far=True)
        for side in (-1,1):
            sheet(g,(side*6.75,-.6,98.61),22,14,a+.072*side,rng)
            sheet(g,(side*17.64,-.6,75.61),27,21,a-.126*side,rng,far=True)
            sheet(g,(side*12.39,-.6,90.34),17.6,19,.14*side,rng)
            sheet(g,(side*10.67,-.6,64.173),13.1,14,.36*side,rng)
        # Oblique curtains break up long views towards the coastal gate.
        sheet(g,(0,0,81.89),28,22,-.125,rng,far=True)
        sheet(g,(0,0,70.54),29,19,.086,rng)
    with g.section("saltwind"):
        for side in (-1,1):
            sheet(g,(-2+side*7.42,19.5,46.6),22,21,a+.03*side,rng,far=True)
            sheet(g,(-2+side*12.92,16.9,18.3),18,22,a+.113*side,rng,far=True)
            sheet(g,(-2+side*5.41,19.5,-4.43),29,16,a-.03*side,rng)
        sheet(g,(-1,18.7,62.2),24.38,29,.17,rng)
        sheet(g,(-1,10.06,-14.53),31,9,.06,rng)
        sheet(g,(7.26,1,-7.42),19,27,a-.071,rng)
        sheet(g,(19.3,9,7.36),23,21,-.117,rng)
        sheet(g,(37,9.21,29.89),45,17,a+.062,rng,far=True)
        sheet(g,(24.9,10,21.2),27,18,a-.021,rng)
        sheet(g,(31.45,9,56.59),29,18,.13,rng)
    with g.section("forge_gust"):
        sheet(g,(-34.21,8.36,37.83),24,21,a+.14,rng)
        sheet(g,(-59.22,8.36,37.83),26,14,a-.03,rng,far=True)
    with g.section("cloister_gust"):
        sheet(g,(35.41,9.71,-18.04),23,15,a+.03,rng)
        sheet(g,(56.67,9.65,-19.94),24,18,a-.068,rng,far=True)
