"""Illuminated music, yellowed linen and wine-red velvet for the Votary.

Run this module offline with the same import path as make.py to repaint
the three game textures. The builder reuses the saved maps by default.
"""
from math import cos, sin, tau
from pathlib import Path
import shutil

from host_art import Host, art
from host_loom import PIGMENT, SUFFIX, bake


NAME="host_anthem"
HERE=Path(__file__).resolve().parent
TINTS={
    **PIGMENT,
    "habit":("493643",129,0,0), "cowl":("772e32",154,2,0),
    "shroud":("e1d3b6",176,0,0), "pall":("dacba6",162,2,0),
    "selvedge":("671c27",113,8,0), "braid":("9b692e",104,86,0),
    "silk":("7f2027",111,33,0), "veil":("d5bd8c",128,1,0),
    "brocade":("42172b",119,11,0), "night":("232536",141,2,0),
    "black":("191520",154,0,0), "china":("ece1c7",103,13,0),
    "bone":("b79772",153,5,0), "ivory":("efe5c9",151,3,0),
    "iron":("433739",111,171,0), "gold":("dbac61",106,180,0),
    "tendon":("591822",124,3,0), "patina":("416b69",160,129,0),
}
GILT=((231,179,93),.95,114,128)
BRONZE=((160,105,66),.652,134,86)
IVORY=((241,228,185),.893,126,37)
RUBY=((127,30,31),.518,154,3)
INK=((57,33,39),.325,164,1)


class Choir(Host):
    def __init__(self):
        super().__init__(atlas=NAME)


# Four ruling lines, square notes and ligatures. The two halves of the
# phrase share their opening. The second runs out before the last bar.
_NOTES=(1,3,4,3,3,2,0,None,1,3,4,2,0,1,-1,None)
def antiphon(x,y):
    bar=x*len(_NOTES)
    j=int(bar)%len(_NOTES)
    a=bar%1-.5
    i=_NOTES[j]
    if i is not None:
        # Notes sit either on a line or half way up to the next.
        h=y*5.91+i-1.5
        if abs(a)<.241 and abs(h-.49*a)<.412:
            return IVORY if j%4 else GILT
        if j in (0,3,8,11) and abs(a-.197)<.061 and -2.3<h<.14:
            return IVORY
        if j in (1,9) and a>.197 and abs(h)<.17:
            return GILT
    if abs(y)<.585 and abs((y*2.953+.5)%1-.5)<.066:
        return BRONZE
    if j in (7,15) and abs(a)<.041 and abs(y)<.668:
        return GILT


def stitch(name,u,v):
    """Distressed thread is laid into both dye and normal relief."""
    x=2*u-1
    if name=="silk":
        y=2*v-1
        if abs(y)>.758:
            if abs(abs(y)-.932)<.025 or abs(abs(y)-.807)<.031:
                return GILT
            if (u*29)%1<.37:return BRONZE
        return antiphon(u,y)
    if name=="selvedge":
        t=(v*7+.5)%1-.5
        if abs(abs(x)-.849)<.061:return GILT
        if abs(x)<.073 and abs(t)<.226 or abs(x)<.391 and abs(t+.039)<.035:
            return IVORY
        s=abs(x)-.398
        if abs(s-.251*cos(t*tau))<.037:return GILT
    if name=="cowl":
        # A small damask bud surrounded by two half-tones.
        a=(v*11)%1-.5
        b=((u*17+.5*int(v*11))%1-.5)*2
        if abs(abs(b)-.792*cos(a*3.13))<.066:return RUBY
        if abs(b)<.113 and abs(a)<.176 or abs(b)<.28 and abs(a+.021)<.032:
            return BRONZE
    if name=="brocade":
        a=(u*9+.5)%1-.5
        b=(v*5+.5)%1-.5
        if abs(abs(a)+abs(b)-.419)<.047:
            return BRONZE
        if .14<abs(sin(tau*a)*sin(tau*b))<.34:
            return GILT
    if name in ("pall","shroud"):
        # Long raised pleats, drawn thread and small closing stitches.
        k=26 if name=="pall" else 15
        a=(u*k+.013*cos(v*5.7))%1-.5
        if abs(a)<.026 and (v*39)%1<.62:return IVORY
        if .108<v<.161 and (u*37)%1<.264:
            if abs(v-.129)<.009:return BRONZE
    if name=="habit":
        a=(u*13+.5)%1-.5
        b=(v*7.5+.5)%1-.5
        if abs(abs(a)-.283*cos(2.94*b))<.066:return INK
        if a*a+3*b*b<.009:return RUBY


def repaint(directory):
    bake(directory,atlas=NAME,palette=TINTS,stitch=stitch,seed=576814)


def paint():
    files=[HERE/(NAME+s+".png")for s in SUFFIX]
    if all(p.is_file() for p in files):
        for p in files:
            shutil.copyfile(p,art.MODELS/p.name)
    else:
        repaint(art.MODELS)


if __name__=="__main__":
    repaint(HERE)
