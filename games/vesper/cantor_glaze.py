"""Fired porcelain, woven velvet and chasing on the Cantor's reliquary.

The model and the painter share the mask's taper and eye line. Run with
the Vesper builder's import path to repaint the three PNGs in place.
"""
from math import cos, exp, floor, pi, sin, sqrt, tau
from pathlib import Path
from random import Random
import shutil

from cantor_art import art
from pilgrim_weave import MARGIN, noise, engraving
from pilgrim_paint import byte

HERE=Path(__file__).resolve().parent
NAME="can_enamel"
SIZE=2048
SUFFIX=("", "-relief", "-finish")

# Pigment, roughness, metalness and the intensity of a local light source.
TILES={
    "china":    ((0,0,8,8), "ebe1c9",108, 13,0),
    "brocade":  ((8,0,4,8), "6a1a33",163,  4,0),
    "train":    ((12,0,4,8),"3b3654",166,  2,0),
    "veil":     ((0,8,5,4), "39354e",153,  5,0),
    "silk":     ((5,8,3,4), "7b192f",116, 10,0),
    "night":    ((8,8,3,4), "39384c",174,  1,0),
    "ruby":     ((11,8,2,4),"a62b38",123,  2,0),
    "orphrey":  ((13,8,2,4),"451428",149,  5,0),
    "selvedge": ((15,8,1,4),"5d2c2d",131, 41,0),
    "bone":     ((0,12,3,2),"cdb398",142,  5,0),
    "ivory":    ((3,12,3,2),"decdb3",127,  4,0),
    "iron":     ((6,12,2,2),"564f58",106,185,0),
    "brass":    ((8,12,2,2),"a67943",105,184,0),
    "gold":     ((10,12,2,2),"d7ac68",83,201,0),
    "edge":     ((12,12,2,2),"fae2ad",72,195,0),
    "patina":   ((14,12,2,2),"55635f",147,142,0),
    "black":    ((0,14,2,2),"1a1421",154, 11,0),
    "lacquer":  ((2,14,2,2),"611125", 78, 40,0),
    "jet":      ((4,14,2,2),"0f0b15", 71, 76,0),
    "garnet":   ((6,14,2,2),"9e122c", 47,101,0),
    "glass":    ((8,14,2,2),"571520", 49, 77,0),
    "tongue":   ((10,14,2,2),"613332",137, 4,0),
    "silver":   ((12,14,2,2),"c9bdaf",97,206,0),
    "ember":    ((14,14,1,1),"fe3d19",98, 31,53),
    "fire":     ((15,14,1,1),"ffb475",66, 27,245),
    "honey":    ((14,15,1,1),"ed713d",79, 45,134),
    "glint":    ((15,15,1,1),"fff4d5",44,116,22),
}
CLOTH={"brocade","night","silk","ruby","train","orphrey","veil","selvedge","black"}


def uv(name,u,v):
    x,y,w,h=TILES[name][0]
    return ((x*128+MARGIN+u*(128*w-2*MARGIN))/SIZE,
            (y*128+MARGIN+v*(128*h-2*MARGIN))/SIZE)


def width(y):
    f=(y+.595)/1.19
    return (.061+.374*max(0,sin(pi*f))**.45)*(.744+.256*min(1,f*2.35))


def eye(u):
    # The lower lid is slightly heavier than the upper one.
    a=max(0,min(1,(u-.1)/.425))
    x=.075+.034*a-.006*sin(a*pi)
    r=.002+.059*max(0,sin(pi*a))**.717
    return x,r


def craquelure(w,h,rng):
    """Hairline fractures radiate from old impacts under the gilt repairs."""
    marks=[[0.]*w for _ in range(h)]

    def split(x,y,a,n,t,depth):
        for i in range(n):
            if i%4==0:
                a+=rng.uniform(-.272,.272)
                if rng.random()<.173:a+=rng.choice((-1,1))*.538
            x+=cos(a)
            y+=sin(a)
            if not (2<x<w-3 and 2<y<h-3):return
            force=t*(1-.519*i/n)
            for k in range(round(y)-1,round(y)+2):
                for l in range(round(x)-1,round(x)+2):
                    fade=1-((x-l)**2+(y-k)**2)*(.91 if force<.8 else .502)
                    marks[k][l]=max(marks[k][l],fade*force)
            if depth and rng.random()<.021:
                split(x,y,a+rng.choice((-1,1))*rng.uniform(.551,1.52),
                      int(n*rng.uniform(.09,.38)),t*.748,depth-1)

    for x,y,a in ((.21,.32,.412),(.79,.626,-2.26),(.511,.291,-.946),
                  (.673,.437,.965),(.406,.783,1.816),(.289,.675,-.169)):
        split(x*w,y*h,a,rng.randrange(145,318),1.25,3)
        split(x*w,y*h,a+3.06,rng.randrange(25,198),1.05,2)
    for i in range(157):
        x=rng.random()*w
        y=rng.random()*h
        a=rng.random()*tau
        split(x,y,a,rng.randrange(13,123),rng.uniform(.18,.62),1)
        split(x,y,a+pi,rng.randrange(8,71),rng.uniform(.13,.41),1)
    return marks


def pattern(name,u,v):
    """Pointed arches and opposing stems of a brocaded thistle head."""
    x=abs(2*u-1)
    y=v*(4 if name=="brocade" else 3)
    z=abs((y+.5)%1-.5)*2
    border=min(abs(x-.844),abs(x-.951),abs(x-.896+.033*sin(tau*v*18)))
    if name=="selvedge":
        return min(border,abs(x-.551*sin(1.8*z)),abs(x-.32*cos(3*z)))<.056
    bud=abs((v*9)%1-.5)
    picket=abs(x-.698-.05*sin(17*pi*bud))
    flower=abs(sqrt((x-.268)**2+(.93*z-.39)**2)-.119)
    petal=abs(sqrt((x-.457)**2+(.91*z-.52)**2)-.117)
    arch=abs(x-.642*(1-z**3)**.72)
    tendril=abs(x-.177-.161*cos(pi*2*z))
    if name=="orphrey":
        return min(border,arch,tendril,flower,picket*1.41)<.029 or x<.082 and z<.254
    if name=="brocade":
        return min(border,arch,petal,flower,tendril,picket*1.43)<.015 or x<.051 and z<.172
    if name=="train":
        return (.79<v<.985 and (min(border,arch,petal,tendril)<.018 or
                abs(v-.919+.016*cos(8*pi*x))<.0035)) or (v>.166 and picket<.0085)
    if name=="veil":
        return min(border,abs(.643+.119*sin(7*pi*v)-x))<.012
    return border<.018 and x>.881 and (v*53)%1<.731


def bake(directory):
    rng=Random(31129)
    color,relief,finish=[bytearray(SIZE*SIZE*3)for _ in range(3)]
    for name,(chart,tone,rough,metal,glow) in TILES.items():
        xo,yo,w,h=(v*128 for v in chart)
        china=name=="china"
        woven=name in CLOTH
        polished=metal>130
        shade=bytes.fromhex(tone)
        scratch=engraving(rng,w,h,True) if polished else []
        crack=craquelure(w,h,rng) if china else []
        gradients=[]
        if china:
            for i in range(w):
                u=2*(i-MARGIN)/(w-2*MARGIN)-1
                ey,r=eye(abs(u))
                gradients.append((sin(abs(u)*1.49),ey,r))
        heights=[]
        layers=zip(*(noise(w,h,k,rng)for k in (2,6,18,53,113)))
        for j,(cloud,dirt,speck,tooth,nap) in enumerate(layers):
            v=(j-MARGIN)/(h-2*MARGIN)
            y=.595-1.19*v
            scale=width(y)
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
                pigment=shade
                warmth=0
                if china:
                    # Haematite blush, soot from the grilles, old oil beneath
                    # the eyes. The gilt is thinnest over the moving seam.
                    x,ey,rad=gradients[i]
                    x*=scale
                    point=abs(2*u-1)
                    orbit=exp(-((x-.184)/.151)**4-((y-ey)/.121)**2)
                    rim=exp(-((x-.184)/.133)**4-((abs(y-ey)-rad)/.034)**2)
                    blush=exp(-((x-.266)/.128)**2-((y+.084)/.094)**2)
                    lips=exp(-(x/.158)**4-((y+.279)/.067)**2)
                    shadow=exp(-((x-.063)/.036)**2-((y+.151)/.026)**2)
                    fade=max(0,point-.591)*1.35+.157*max(0,1-point*37)
                    stain=max(0,.071-.38*a-.18*b-.146*c-.11*d-.11*e)
                    pit=max(0,-.43-.634*e-.272*d+.37*fuzz)
                    stain*=.118+fade+.632*orbit+.2*blush
                    chip=crack[j][i]
                    value*=max(.291,1-.197*orbit-.473*rim-.157*lips-.361*shadow+
                           .031*e-.451*stain-.431*pit-.32*fade-.113*blush)
                    warmth=.13*blush+.143*stain+.153*lips+.125*orbit
                    height=.041*c+.067*d+.055*e+.093*fuzz-.961*pit-.315*stain
                    height-=1.32*chip
                    r+=43*stain+91*pit+38*orbit+29*chip+16*e
                    if chip>.83 and d+.4*b>-.23:
                        pigment=(207,149,66)
                        r=79
                        m=172
                        height+=.881
                    else:
                        value*=max(.093,1-chip)
                    # Sink tiny gold droplets into the outer cheek lacquer.
                    if point>.575 and .18<v<.82 and .511*b+.32*d+.29*fuzz>.581:
                        pigment=(192,138,69)
                        m=146
                        height+=.27
                elif woven:
                    twill=sin(j*2.51+.65*i+.34*c)*cos(i*2.147+.25*b)
                    warp=cos(i*.29+.421*c+.713*b)*cos(j*.227-.36*d)
                    fold=cos(i*.104+3.061*a+1.164*b+1.59*v)
                    stripe=sin(i*.216+2.32*b+.19*c)
                    weak=max(0,-.159-.62*b-.247*d-.283*c-.292*fuzz)
                    stain=max(0,-.046-.458*a-.44*b-.13*c+.131*stripe)
                    wet=max(0,min(1,.24-.67*uneven+.121*stripe+.12*c))
                    salt=max(0,.66*c+.48*d+.19*fuzz+.33*b-.461)
                    lower=max(0,v-.584)*2.281 if name in ("train","silk","brocade") else 0
                    bleed=max(0,lower-.52+.319*fold+.33*c)
                    wet=min(1,wet+lower*.39)
                    height+=.413*twill+.139*fuzz+.151*warp+.089*fold+.182*stripe
                    height-=.22*weak+.123*stain
                    value*=max(.183,1+.145*fold+.064*warp+.093*twill+
                              .141*salt-.573*stain-.29*weak-.154*wet-.33*bleed)
                    r+=14*e+16*lip+11*d-52*wet+17*salt
                    warmth=.105*stain+.059*b+.087*bleed
                    if pattern(name,u,v) and weak+.171*d<.514:
                        pigment=(199,143,78) if twill+.391*warp<.45 else (226,183,117)
                        height+=.812+.26*warp+.213*twill
                        r=121+27*c
                        m=122
                    elif .793<abs(2*u-1)<.929 and name in ("brocade","orphrey","selvedge"):
                        value*=.64
                    elif name in ("night","train","veil","brocade"):
                        # Flashed damask is visible mostly in the grazing light.
                        dmask=abs((u*5+.314*v+.17*cos(24*v))%1-.5)
                        arch=abs((v*6+.092*sin(14*u))%1-.5)
                        motif=abs(dmask-.373*cos(arch*5))
                        if motif<.033 or abs(dmask+arch-.39)<.019:
                            value*=1.33
                            r-=23
                            height+=.311
                elif polished:
                    dent=scratch[j][i]
                    rust=max(0,-.135-.39*a-.533*b-.28*c-.16*e)
                    pit=max(0,-.418-.67*d-.35*e+.325*fuzz)
                    value*=max(.147,1+.36*dent-.52*rust+.08*c+.146*lip-.61*pit)
                    r+=.77*rough*rust+95*pit+16*d-42*dent
                    m-=122*rust+115*pit+17*e
                    height+=.191*fuzz+.131*b-.771*dent-1.14*pit-.293*rust
                    if rust>.384 and name!="edge":
                        pigment=(71,87,74) if name in ("patina","brass","gold")else(87,59,48)
                elif name in ("bone","ivory"):
                    streak=sin(i*.227+.94*a+1.565*b+.591*c)
                    line=abs(streak)**14
                    age=max(0,.022-.571*a-.318*b+.198*d)+lip*.26
                    value*=max(.16,1-.454*age-.13*line+.079*e)
                    height+=.147*fuzz-.351*line-.215*age
                    warmth=.211*age
                    r+=27*age+23*d
                elif name in ("garnet","glass","lacquer","jet"):
                    facet=abs(sin(i*.054+j*.062+1.67*b+.131*c))
                    chip=max(.0,.612*d+.48*c+.332*fuzz-.76)
                    value*=1+.368*facet+.41*a-.77*chip
                    height=.042*d+.06*b+.046*e-.56*chip
                    r+=11*c+49*chip
                at=3*((yo+j)*SIZE+xo+i)
                color[at]=byte(pigment[0]*value*(1+warmth))
                color[at+1]=byte(pigment[1]*value)
                color[at+2]=byte(pigment[2]*value*(1-warmth))
                finish[at]=glow
                finish[at+1]=byte(r)&254
                finish[at+2]=byte(m)&254
                row.append(height)
            heights.append(row)

        for j,row in enumerate(heights):
            low=heights[max(0,j-1)]
            high=heights[min(h-1,j+1)]
            for i in range(w):
                dx=.351*(row[max(0,i-1)]-row[min(w-1,i+1)])
                dy=.351*(high[i]-low[i])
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
            art.png(NAME+suffix,SIZE,SIZE,[pixels[i:i+row]for i in range(0,len(pixels),row)])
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
