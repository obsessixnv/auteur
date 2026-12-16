"""The belfry roof's stained marble, old bronze, gilding and rags.

Run this module with the same import path as make.py to bake a new set of
maps beside it. Without the baked maps the project builder makes its own.
"""
from math import cos, exp, sin, sqrt
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_surface import noise


# Base colour, weathered colour, roughness, metalness and relief.
MATERIALS = {
    "nero":     ("46444a", "787577", 126,   7, .39),
    "rose":     ("97685a", "b7987a", 148,   4, .45),
    "ivory":    ("c4b38e", "ebe0c4", 138,   6, .48),
    "slate":    ("666776", "888d91", 143,   9, .51),
    "bronze":   ("54341f", "306561", 115, 177, .46),
    "patina":   ("28605b", "89916f", 145, 114, .72),
    "iron":     ("302930", "845942", 119, 152, .49),
    "brass":    ("b47732", "578373", 104, 189, .53),
    "gold":     ("ecb758", "a46835",  84, 184, .35),
    "pearl":    ("ead4a6", "d2a864",  72, 131, .27),
    "enamel":   ("19243c", "4a636e",  59,  71, .14),
    "shadow":   ("1e1a20", "362f34", 194,  13, .52),
    "wine":     ("731e22", "935041", 176,   4, .67),
    "wax":      ("e0b576", "f7daad", 112,   1, .41),
    "flame":    ("ffdc99", "ff962f", 129,   0, .04),
    "bone":     ("998c79", "514c45", 174,   7, .62),
}
TILE=224
SHEET="oculus_patina"
FILES=[SHEET+ext+".png" for ext in ("","_finish","_normal")]
TILES={name:divmod(i,4) for i,name in enumerate(MATERIALS)}


def clip(x):
    return min(255,max(0,round(x)))


def weight(x):
    return min(1.,max(0.,x))


def tile(name,seed):
    rng=Random(seed)
    base,rust,rough,metal,depth=MATERIALS[name]
    base,rust=bytes.fromhex(base),bytes.fromhex(rust)
    rgb=bytearray()
    finish=bytearray()
    height=[]
    stone=name in ("nero","rose","ivory","slate","bone")
    for j,(cloud,flow,grain,grit) in enumerate(noise(rng,TILE)):
        x,y=j%TILE,j//TILE
        edge=min(x,y,TILE-x-1,TILE-y-1)
        pock=rng.gauss(0,1)
        pit=max(0,grit+.61*grain+.21*flow-.96)
        dirt=weight((13-edge+7*grain+3*grit)/12)
        wear=weight(.21+cloud*.45+flow*.31+grain*.14+grit*.092)
        surface=cloud*.47+grain*.31+grit*.29+pock*.11-2.8*pit-.4*dirt
        tone=10*cloud+12*flow+14*grain+8*grit+4.8*pock-70*pit-18*dirt
        dull=13*grit+16*flow+12*cloud+39*pit
        oxide=0
        mask=0
        if stone:
            # Fracture veins follow separate distorted strata.
            vein=exp(-abs(sin(.038*x-.024*y+1.6*cloud+.22*flow+.05*grain))*18)
            fine=exp(-abs(sin(.073*x+.040*y+2*cloud+.42*flow+.11*grain))*39)
            wear=weight(.27*wear+.23*vein+.26*fine+.26*cloud+.06*grain)
            tone+=32*vein-29*fine-15*max(0,flow)-11*max(0,cloud)
            surface+=.13*vein-.28*fine
            dull+=27*flow-12*vein
        elif name=="wine":
            weave=sin(x*1.9)+.55*cos(y*2.85)+.32*sin(x*2.7+y*.8)
            grid=max(0,.61-abs(sin(x*.137+sin(y*.17)))-abs(cos(y*.14)))
            surface+=.22*weave+.66*grid
            tone+=6*weave+32*grid
        elif name=="flame":
            tone*=.13
            wear=weight(y/TILE+.12*cloud)
            mask=255
        elif name=="wax":
            tone*=.49
            mask=8
        else:
            scrape=exp(-abs(sin(.12*x-.037*y+.14*flow))*25)*max(0,grain)
            oxide=weight((wear-.29)*2.21+dirt*.38)
            if name in ("gold","pearl","enamel"):
                oxide*=.66
            surface+=oxide*grain*.35-.47*scrape
            tone-=15*oxide+27*scrape
            dull+=oxide*66
            wear=oxide
        height.append(surface*depth)
        rgb.extend(clip(a+(b-a)*wear+tone) for a,b in zip(base,rust))
        finish.extend((mask,clip(rough+dull),clip(metal*(1-.63*oxide)+grit*6)))
    normal=bytearray()
    for i in range(len(height)):
        x,y=i%TILE,i//TILE
        a=height[i-1 if x else i]-height[i+1 if x+1<TILE else i]
        b=height[i+TILE if y+1<TILE else i]-height[i-TILE if y else i]
        s=127/sqrt(1+a*a+b*b)
        normal.extend((clip(128+a*s),clip(128+b*s),clip(128+s)))
    return rgb,finish,normal


def paint(directory):
    art.MODELS=directory
    atlas=[tile(name,13801+i*31) for i,name in enumerate(MATERIALS)]
    for channel,name in enumerate(FILES):
        def rows():
            for y in range(TILE*4):
                j=(y%TILE)*TILE*3
                yield b"".join(atlas[(y//TILE)*4+x][channel][j:j+3*TILE] for x in range(4))
        art.png(name[:-4],TILE*4,TILE*4,rows())


def prepare(directory):
    directory=Path(directory)
    source=Path(__file__).parent
    art.MODELS=directory
    if all((source/p).is_file()for p in FILES):
        for p in FILES:
            shutil.copyfile(source/p,directory/p)
    else:
        paint(directory)


if __name__=="__main__":
    paint(Path(__file__).parent)
