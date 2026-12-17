"""The belfry roof's stained marble, old bronze, gilding and rags.

Run this module with the same import path as make.py to bake a new set of
maps beside it. Without the baked maps the project builder makes its own.
"""
from math import cos, exp, sin, sqrt
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_surface import clouds


# Base colour, weathered colour, roughness, metalness and relief.
MATERIALS = {
    "nero":     ("504b4b", "8b8181", 132,   7, .39),
    "rose":     ("9f6b56", "ccaa7a", 147,   4, .45),
    "ivory":    ("c4b38e", "ebe0c4", 138,   6, .48),
    "slate":    ("716f78", "a7a5a1", 136,   9, .51),
    "bronze":   ("54341f", "306561", 115, 177, .46),
    "patina":   ("28605b", "89916f", 145, 114, .72),
    "iron":     ("302930", "845942", 119, 152, .49),
    "brass":    ("b47732", "578373", 104, 189, .53),
    "gold":     ("ecb758", "a46835",  84, 184, .35),
    "pearl":    ("ead4a6", "d2a864",  72, 131, .27),
    "enamel":   ("192336", "4a636e",  84,  71, .14),
    "shadow":   ("1e1a20", "362f34", 194,  13, .52),
    "wine":     ("731e22", "935041", 176,   4, .67),
    "wax":      ("e0b576", "f7daad", 112,   1, .41),
    "flame":    ("ffdc99", "ff962f", 129,   0, .04),
    "bone":     ("998c79", "514c45", 174,   7, .62),
}
TILE=320
SHEET="oculus_patina"
FILES=[SHEET+ext+".png" for ext in ("","_finish","_normal")]
TILES={name:divmod(i,4) for i,name in enumerate(MATERIALS)}


def clip(x):
    return min(255,max(0,round(x)))


def weight(x):
    return min(1.,max(0.,x))


def fractures(rng,count):
    """Distance to a cell edge after the strata have distorted the fault line."""
    cells=[[(x+.129+.742*rng.random(),y+.129+.742*rng.random())
            for x in range(count+2)] for y in range(count+2)]
    def edge(u,v):
        x,y=1+u*count,1+v*count
        i,j=min(count,max(1,int(x))),min(count,max(1,int(y)))
        first=second=9
        for line in cells[j-1:j+2]:
            for a,b in line[i-1:i+2]:
                d=(x-a)**2+(y-b)**2
                if d<first:
                    first,second=d,first
                elif d<second:
                    second=d
        return sqrt(second)-sqrt(first)
    return edge


def tile(name,seed):
    rng=Random(seed)
    base,rust,rough,metal,depth=MATERIALS[name]
    base,rust=bytes.fromhex(base),bytes.fromhex(rust)
    rgb=bytearray()
    finish=bytearray()
    height=[]
    stone=name in ("nero","rose","ivory","slate","bone")
    fracture=fractures(rng,13 if name=="enamel" else 7)
    layers=(clouds(rng,TILE,k) for k in (3,7,23,61,169,267))
    for j,(bank,cloud,flow,grain,grit,sand) in enumerate(zip(*layers)):
        x,y=j%TILE,j//TILE
        u,v=(x+.5)/TILE,(y+.5)/TILE
        edge=min(x,y,TILE-x-1,TILE-y-1)
        pock=rng.gauss(0,1)
        pit=max(0,grit+.71*grain+.21*flow+.126*sand-1.011)
        dirt=weight((19-edge+8*grain+3*grit)/17)
        wear=weight(.21+cloud*.48+flow*.37+grain*.14+grit*.092)
        surface=cloud*.39+grain*.28+grit*.154+sand*.063+pock*.074-2.67*pit-.4*dirt
        tone=11*cloud+12*flow+11*grain+6*grit+3*sand+3.8*pock-70*pit-23*dirt
        dull=8*grit+13*flow+11*cloud+46*pit
        oxide=0
        mask=0
        if stone:
            # Fracture veins follow separate distorted strata. Bright calcareous
            # threads turn into a wash of silt near the pitted joint surfaces.
            warp=.16*bank+.073*cloud+.014*flow+.006*grain+.0028*grit+.0014*sand
            s=11.687*u-5.814*v+19.21*warp
            t=7.633*u+14.771*v+13.79*warp+1.177*flow+.217*grain
            seam=fracture(u+.681*warp+.004*grit,v+.458*warp+.011*grain)
            fault=weight(.17+1.21*flow-.62*grain-.25*cloud)*exp(-27*seam)
            wisp=exp(-19*abs(sin(t)))
            broad=exp(-2.87*abs(sin(s)))
            calcite=exp(-31*abs(sin(s+.041*grit)))
            vein=.53*wisp+.417*broad+calcite
            wet=weight(.418+bank*1.04+cloud*.701+flow*.281-grain*.151+grit*.064)
            wear=weight(.28*wear+.31*vein+.217*cloud+.129*grain+.091*bank)
            tone+=29*vein-46*fault-15*max(0,flow)-11*max(0,cloud)-14*wet
            surface=(surface-.71*fault+.168*calcite+.269*bank)*(1-.52*wet)
            dull+=24*flow-13*vein+27*fault-49*wet
        elif name=="wine":
            weave=sin(x*1.87)+.55*cos(y*2.88)+.32*sin(x*2.729+y*.826)
            grid=max(0,.61-abs(sin(u*31.37+sin(v*38.1)))-abs(cos(v*32.1)))
            surface+=.153*weave+.66*grid
            tone+=6*weave+32*grid
        elif name=="flame":
            tone*=.13
            wear=weight(v+.12*cloud)
            mask=255
        elif name=="wax":
            tone*=.49
            mask=8
        else:
            # Fine radial tool marks are polished out on the exposed tack heads.
            turning=sin(187.38*sqrt((u+.683)**2+(v+.114)**2)+flow*.31)
            scrape=exp(-abs(sin(29.72*u-8.37*v+.14*flow))*17)*max(0,grain)
            oxide=weight((wear-.293)*2.11+dirt*.412+.117*bank)
            if name in ("gold","pearl","enamel"):
                oxide*=.53
            if name=="enamel":
                edge=fracture(u+.02*cloud+.007*grain,v+.014*cloud-.005*grain)
                crazed=exp(-29*edge)*weight(.21+flow*.69+cloud*.53+.149*grit)
                tone+=29*crazed+7*bank
                surface-=.826*crazed
                dull+=32*crazed+5*bank
                turning=0
            surface+=oxide*grain*.45-.494*scrape+.061*turning
            tone+=2.62*turning-17*oxide-27*scrape
            dull+=oxide*71+9*turning
            wear=oxide
        height.append(surface*depth)
        rgb.extend(clip(a+(b-a)*wear+tone) for a,b in zip(base,rust))
        finish.extend((mask,clip(max(44,rough+dull)),clip(metal*(1-.63*oxide)+grit*6)))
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
