"""Coarse linen, fired clay and salt-stained iron for the inhabitants of the Keep.

Run this module with the same import path as make.py to regenerate all
three texture maps. The game builder can also paint them if absent.
"""
from math import cos, exp, floor, sin, sqrt, tau
from pathlib import Path
from random import Random
import shutil

from cantor_art import art
from pilgrim_weave import MARGIN, noise, engraving
from pilgrim_paint import byte

HERE=Path(__file__).resolve().parent
NAME="host_pall"
SIZE=1536
SUFFIX=("", "-relief", "-finish")

# Larger charts occupy the cloth beside the eye, the chest piece and
# the broken mask. The lower two rows contain narrow ornaments.
CHART={
    "habit":(0,0,4,3), "cowl":(4,0,4,3), "china":(8,0,3,3), "selvedge":(11,0,1,3),
    "shroud":(0,3,4,3), "ivory":(4,3,3,3), "brocade":(7,3,2,3), "pall":(9,3,2,3), "braid":(11,3,1,3),
    "silk":(0,6,3,2), "night":(3,6,3,2), "iron":(6,6,2,2), "leather":(8,6,2,2), "patina":(10,6,2,2),
    "bone":(0,8,3,2), "wax":(3,8,3,2), "lacquer":(6,8,2,2), "veil":(8,8,2,2), "brass":(10,8,2,2),
    "ruby":(0,10,2,2), "sutured":(2,10,1,2), "gold":(3,10,1,2),
    "black":(4,10,2,2), "bound":(6,10,2,2), "tendon":(8,10,2,2),
    "jet":(10,10,1,1), "edge":(11,10,1,1), "ember":(10,11,1,1), "fire":(11,11,1,1)
}
# Initial diffuse pigment, roughness, metalness and emission mask.
PIGMENT={
    "habit":("969487",177,0,0), "cowl":("aaa397",168,0,0),
    "china":("ece1c7",93,30,0), "selvedge":("41373b",141,19,0),
    "shroud":("9d998e",167,0,0), "ivory":("dad0ad",151,8,0),
    "brocade":("9ba5a7",142,0,0), "pall":("655d5d",183,0,0),
    "braid":("765d3b",145,46,0), "silk":("7e8282",152,0,0),
    "night":("383644",180,0,0), "iron":("5a5355",101,188,0),
    "leather":("413535",140,0,0), "patina":("58716b",152,163,0),
    "bone":("c0a682",159,3,0), "wax":("b6936b",136,6,0),
    "lacquer":("631824",101,43,0), "veil":("b4a07e",139,2,0),
    "brass":("96713f",105,184,0), "ruby":("6f1c2d",154,4,0),
    "sutured":("634637",127,27,0), "gold":("d1aa64",89,192,0),
    "black":("191720",170,24,0), "bound":("786353",150,0,0),
    "tendon":("5c2226",111,3,0), "jet":("0e0a12",100,29,0),
    "edge":("deb478",92,169,0), "ember":("fd531c",95,14,187),
    "fire":("ffe8a6",93,21,250)
}
CLOTH={"habit","cowl","shroud","pall","brocade","selvedge","braid","silk","night","veil","black","bound","ruby"}
VITREOUS={"china","ivory","bone","wax"}


def uv(name,u,v):
    x,y,w,h=CHART[name]
    return ((x*128+MARGIN+u*(128*w-2*MARGIN))/SIZE,
            (y*128+MARGIN+v*(128*h-2*MARGIN))/SIZE)


def crackle(width,height,rng,deep):
    """Crazed porcelain splits under a clear shell of glaze."""
    field=[[0.0]*width for _ in range(height)]

    def line(x,y,a,n,depth):
        strength=.39+.61*rng.random()
        for i in range(n):
            if i%3==0:
                a+=.61*rng.random()-.31
                if rng.random()<.092:a+=rng.choice((-1,1))*.824
            x+=cos(a)
            y+=sin(a)
            if not (1<x<width-2 and 1<y<height-2):return
            energy=strength*(1-.44*i/n)
            for u in range(int(x)-1,int(x)+2):
                for v in range(int(y)-1,int(y)+2):
                    q=max(0,1-.74*((u-x)**2+(v-y)**2))
                    field[v][u]=max(field[v][u],q*energy)
            if depth and rng.random()<.021:
                line(x,y,a+rng.choice((-1,1))*rng.uniform(.61,1.55),rng.randrange(8,n//2+12),depth-1)

    for i in range(19 if deep else 9):
        x,y=rng.uniform(.09,.91)*width,rng.uniform(.07,.93)*height
        a=rng.uniform(0,tau)
        line(x,y,a,rng.randrange(27,156),2 if deep else 1)
        line(x,y,a+3.1,rng.randrange(13,79),1)
    return field


def border(name,u,v):
    # Small repeating iron crosses and opposed quatrefoil arches. The
    # raised highlights continue over the exposed edges of every robe.
    x=abs(2*u-1)
    wave=abs((v*4.5+.25)%1-.5)*2
    motif=abs(x-.52*sin(1.37*wave))
    outer=min(abs(x-.821),abs(x-.948))
    if name=="selvedge":
        return min(outer*1.12,motif,abs(x-.621)*1.48)<.031
    if name=="braid":
        return min(motif,outer,abs(x-.37*cos(1.8*wave)))<.073
    return False


def bake(directory, *, atlas=NAME, palette=PIGMENT, stitch=None, seed=423337):
    rng=Random(seed)
    color,relief,finish=[bytearray(SIZE*SIZE*3) for _ in range(3)]
    for name,chart in CHART.items():
        xo,yo,w,h=(v*128 for v in chart)
        tone,rough,metal,glow=palette[name]
        weave=name in CLOTH
        fired=name in VITREOUS
        polished=metal>90
        dye=bytes.fromhex(tone)
        scratch=engraving(rng,w,h,polished) if polished or name in ("leather","sutured") else []
        crack=crackle(w,h,rng,name=="china") if fired else []
        heights=[]
        layers=zip(*(noise(w,h,k,rng)for k in (3,8,24,69,117)))
        for j,(cloud,dirt,speck,tooth,nap) in enumerate(layers):
            v=(j-MARGIN)/(h-2*MARGIN)
            row=[]
            for i in range(w):
                u=(i-MARGIN)/(w-2*MARGIN)
                a,b,c,d,e=cloud[i],dirt[i],speck[i],tooth[i],nap[i]
                fuzz=rng.random()-.5
                uneven=.39*a+.28*b+.18*c+.097*d+.06*e
                lip=max(0,1-26*min(u,1-u,v,1-v))
                r=rough
                m=metal
                value=1+.205*uneven+.057*fuzz
                height=.138*c+.142*d+.096*e
                pigment=dye
                warmth=0
                if weave:
                    twill=sin(j*2.174+.51*i+.237*c)*cos(i*2.018+.25*b)
                    warp=cos(i*.32+.421*c+.713*b)*cos(j*.187-.36*d)
                    fold=cos(i*.133+2.931*a+.994*b+.883*v)
                    stripe=sin(i*.197+1.23*b+.184*c)
                    weak=max(0,-.157-.6*b-.17*d-.37*c-.29*fuzz)
                    stain=max(0,-.052-.481*a-.354*b-.137*c+.119*stripe)
                    wet=max(0,min(1,.217-.682*uneven+.111*stripe+.12*c))
                    salt=max(0,.66*c+.48*d+.19*fuzz+.33*b-.461)
                    lower=max(0,v-.68)*2.71 if name in ("cowl","shroud","pall") else 0
                    bleed=max(0,lower-.52+.37*fold+.22*c)
                    wet=min(1,wet+lower*.39)
                    height+=.35*twill+.139*fuzz+.128*warp+.089*fold+.192*stripe
                    height-=.22*weak+.123*stain
                    value*=max(.15,1+.108*fold+.064*warp+.093*twill+
                              .141*salt-.59*stain-.31*weak-.154*wet-.31*bleed)
                    r+=14*e+16*lip+11*d-52*wet+17*salt
                    warmth=.176*stain+.061*b+.087*bleed
                    if name in ("cowl","habit","pall","shroud","bound","veil"):
                        # Buckled seams, flaking dye and a trace of old wax.
                        seam=sin(u*tau*7+.331*b+.077*c)
                        worn=.76*weak+.17*d+.23*lip+.42*bleed
                        value*=1-.106*max(0,seam)**6
                        if worn>.544:
                            pigment=(77,57,51) if weak<.69 else (54,41,43)
                            height-=.41
                        if salt>.413 and seam>.924:
                            pigment=(178,135,81)
                            height+=.7
                            r-=21
                    elif name in ("selvedge","braid"):
                        if border(name,u,v) and weak<.631:
                            pigment=(172,133,81)
                            height+=.83+.28*warp
                            r=111+24*c
                            m=127
                        elif .82<abs(2*u-1)<.929:
                            value*=.584
                    elif name=="brocade":
                        x=.5-abs((u*4+v*.17)%1-.5)
                        y=abs((v*6+.5)%1-.5)
                        if abs(.411*cos(3*y)-x)<.041 and weak<.522:
                            pigment=(175,148,101)
                            height+=.612
                            m=71
                elif fired:
                    line=crack[j][i]
                    pit=max(0,-.532-.72*e-.21*d+.353*fuzz)
                    stain=max(0,-.122-.58*a+.24*d-.34*b)
                    pore=abs(sin(i*.254+1.7*b+.613*c))
                    stain+=.105*max(0,1-4.2*pore)
                    if name=="china":
                        stain*=.58
                        pit*=.63
                    else:
                        line*=.573
                    r+=48*stain+91*pit+81*line+14*e
                    height+=.151*fuzz-.697*pit-1.42*line+.071*pore-.25*stain
                    warmth=.105*stain+.168*line
                    value*=max(.083,1-.61*stain-.945*line-.336*pit-.143*lip+.091*e)
                elif polished:
                    dent=scratch[j][i]
                    rust=max(0,-.114-.372*a-.56*b-.26*c-.18*e)
                    pit=max(0,-.374-.63*d-.32*e+.33*fuzz)
                    value*=max(.141,1+.34*dent-.48*rust+.08*c+.146*lip-.71*pit)
                    r+=.77*rough*rust+95*pit+16*d-42*dent
                    m-=122*rust+115*pit+17*e
                    height+=.169*fuzz+.095*b-.771*dent-1.14*pit-.293*rust
                    if rust>.41 and name!="edge":
                        pigment=(80,87,73) if name in ("patina","brass","gold")else(88,58,43)
                elif not glow:
                    dent=scratch[j][i] if scratch else 0
                    grain=sin(i*.51+.136*j+1.72*b+.319*c)
                    tendril=max(0,sin(i*.204+.64*b+.14*c))**7 if name=="tendon" else 0
                    height+=.237*fuzz+.18*grain+.54*tendril-.932*dent
                    value*=max(.123,1+.17*grain+.172*tendril+.46*dent+.113*d)
                    r+=23*d-17*dent
                    if name=="sutured":
                        x=abs(2*u-1)
                        if .737<x<.844 and (v*37)%1<.69:
                            pigment=(161,119,74)
                            height+=.944
                if stitch and weave:
                    motif=stitch(name,u,v)
                    if motif and .38*d+.18*fuzz+.39*b>-.56:
                        pigment,raise_by,r,m=motif
                        height+=raise_by+.18*twill
                        value*=1+.17*twill-.11*wet
                at=3*((yo+j)*SIZE+xo+i)
                color[at]=byte(pigment[0]*value*(1+warmth))
                color[at+1]=byte(pigment[1]*value)
                color[at+2]=byte(pigment[2]*value*(1-warmth))
                finish[at]=glow
                finish[at+1]=byte(r)&254
                finish[at+2]=byte(m)&254
                row.append(height)
            heights.append(row)

        # The same fibres that lighten the dye catch grazing light.
        for j,row in enumerate(heights):
            low=heights[max(0,j-1)]
            high=heights[min(h-1,j+1)]
            for i in range(w):
                dx=.363*(row[max(0,i-1)]-row[min(w-1,i+1)])
                dy=.363*(high[i]-low[i])
                strength=127/sqrt(1+dx*dx+dy*dy)
                at=3*((yo+j)*SIZE+xo+i)
                relief[at]=byte(128+strength*dx)&254
                relief[at+1]=byte(128+strength*dy)&254
                relief[at+2]=byte(128+strength)&254
    previous=art.MODELS
    art.MODELS=Path(directory)
    try:
        for suffix,pixels in zip(SUFFIX,(color,relief,finish)):
            row=SIZE*3
            art.png(atlas+suffix,SIZE,SIZE,[pixels[i:i+row]for i in range(0,len(pixels),row)])
    finally:
        art.MODELS=previous


def paint():
    files=[HERE/(NAME+s+".png")for s in SUFFIX]
    if all(p.is_file() for p in files):
        for p in files:
            shutil.copyfile(p,art.MODELS/p.name)
    else:
        bake(art.MODELS)


if __name__=="__main__":
    bake(HERE)
