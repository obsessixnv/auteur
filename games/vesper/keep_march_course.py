"""Bake the near stone and iron on the Funeral Road.

One quarter of the sheet contains coursed rubble. The other cells are
single pieces of carved stone or metal. The bright parts of a mineral
seam carry a lip of relief, with a damp pit running just below it.
"""
from math import cos, sin, tau
from pathlib import Path
from random import Random

from workshop import art
from keep_march_stone import Field, ease
from keep_surface import clouds, maps


# Three maps share the layout. Cell names describe which face of an
# object receives the finish, including the marks left by rain.
TILES = {
    'rubble':(0,0), 'stone':(2,0), 'ivory':(3,0),
    'shadow':(2,1), 'black':(3,1),
    'stain':(0,2), 'moss':(1,2), 'sill':(2,2), 'slate':(3,2),
    'iron':(0,3), 'lead':(1,3), 'gold':(2,3), 'copper':(3,3),
}
PIGMENT = {
    'rubble':(137,129,117), 'stone':(166,154,138), 'ivory':(203,191,165),
    'shadow':(91,86,80), 'black':(34,30,27), 'stain':(171,151,131),
    'moss':(123,118,101), 'sill':(161,154,135), 'slate':(122,120,115),
    'iron':(85,85,91), 'lead':(134,140,146),
    'gold':(229,178,101), 'copper':(171,116,76),
}


def courses(rng):
    """The outer mortar joint follows the inset of the stonework UVs."""
    rows=[]
    y=.033
    for j,d in enumerate((.422,.599,.449,.292,.486,.449,.493)):
        n=(6,4,5,7,5,4,6)[j]
        x=[.043]+[3.922*(k+rng.uniform(-.31,.27))/n for k in range(1,n)]+[3.877]
        pieces=[]
        for a,b in zip(x,x[1:]):
            pieces.append((a,b,rng.uniform(-18.,21.),rng.uniform(-1,1),rng.random()*tau))
        rows.append((y,y+d,pieces))
        y+=d
    return rows


def mortar(rows,u,v,fold,grain,dust,crystal):
    p=3.92*u+.0095*fold+.0083*grain+.0064*dust
    q=3.26*v+.0071*fold+.0053*grain+.0042*dust
    for low,high,stones in rows:
        if q<high:
            break
    for x0,x1,tone,slant,angle in stones:
        if p<x1:
            break
    a,b=min(p-x0,x1-p),min(q-low,high-q)
    spall=max(0.,dust+.37*grain-.341)
    dist=min(a,b,a+b-.039+.014*grain)-.038*spall*spall-.0051*crystal
    contact=1-ease((dist-.008)*11.3)
    dark=1-ease((dist-.005)*101.)
    bevel=ease((dist-.004)*43.)
    fall=slant*(p-.5*(x0+x1))
    s=(p-x0)*cos(angle)+(q-low)*sin(angle)
    return tone+fall*17,dark,contact,bevel,fall,s


def samples(size):
    rng=Random(311431)
    rows=courses(rng)
    stain=Field(rng,43,9)
    rivulets=Field(rng,193,14)
    stripes=Field(rng,46,263)
    fracture=Field(rng,29,39)
    branch=Field(rng,94,117)
    grain=Field(rng,358,307)
    names={pt:key for key,pt in TILES.items()}
    fields=[clouds(rng,size,f) for f in (12,38,116,287,551)]
    scale=(size/1536)**.69
    for i,(cloud,fold,grit,chalk,dust) in enumerate(zip(*fields)):
        x,y=i%size,i//size
        u,v=(x+.5)/size,(y+.5)/size
        a,b=int(4*u),int(4*v)
        mat=names.get((a,b),'rubble')
        red,green,blue=PIGMENT[mat]
        x,y=4*u-a,4*v-b
        jitter=rng.uniform(-1,1)
        p=u+.00211*fold+.00057*grit+.00013*chalk
        q=v+.00371*cloud+.00151*grit+.00027*chalk
        vertical=stain(u+.0039*cloud,v)
        streak=rivulets(p,v)
        run=ease(.53+.33*vertical+.44*streak+.23*cloud+.21*grit)
        bed=stripes(u+.002*fold,v+.016*cloud+.0041*fold+.00063*chalk)
        crystal=grain(p+.00084*grit,q)
        faults=fracture(p+.006*fold,q+.004*cloud)
        seams=branch(p+.0012*chalk,q+.0017*grit)
        pit=ease(4.391*(.35*grit+.59*chalk+.434*crystal+.363*dust+.27*jitter-.431))
        pin=ease(5.1*(.591*dust+.334*chalk+.42*jitter-.652))
        edge=abs(faults+.051*grit+.027*seams+.014*chalk)
        chip=ease(2.93*(.671*cloud+.312*grit+.32*fold+.3*dust-.241))
        crack=ease((.026-edge)*39.)*chip
        lip=ease((.093-edge)*13.41)*chip
        quartz=ease((.076-abs(seams+.31))*18.13)*ease(1.7*fold+.49*grit)
        band=ease(2.35*(.56*bed+.44*grit+.32*cloud+.2*dust-.223))
        wet=ease(.662*run+.423*cloud+.299*fold+.173*grit-.074)
        light=(14*cloud+9*fold+12*grit+12*chalk+7*dust+8*crystal+5*jitter)
        h=.452*cloud+.352*fold+.267*grit+.162*chalk+.074*crystal+.044*dust+.033*jitter

        if b==3:
            # Oxidized pockets retain less specular reflection than the high
            # ridges, where centuries of handling have worn through the skin.
            copper=mat in ('copper','gold')
            old=mat in ('copper','iron')
            wear=ease(3.683*(.47*cloud+.33*fold+.24*chalk+.32*dust+.411*run-.176))
            rust=ease(.61*wear+.22*grit+.151*chalk+.069*jitter+(.167 if old else -.124))
            if copper:
                oxide=(61+18*cloud,88+31*fold,78+12*fold)
            else:
                oxide=(111+21*streak,63+9*fold,37+15*chalk)
            etch=.37*pit+.41*pin
            oxidize=min(1.,rust+.58*etch)
            polish=ease(3.14*(.7*dust+.31*grit+.237*chalk+.29*jitter-.443))
            detail=light*.64+19*polish-26*etch-17*rust+9*quartz
            rgb=[c+(r-c)*oxidize+detail for c,r in zip((red,green,blue),oxide)]
            relief=.54*h+.126*bed+.096*seams-.391*etch+.238*rust+.08*polish
            roughness=(.462 if mat=='iron' else .362)*255+90*oxidize-24*polish-33*wet
            yield rgb,relief*scale,roughness,219-183*oxidize,0
            continue

        hue=3*cloud+6*grit+3*bed
        light+=5*bed+9*band+26*quartz-41*pit-43*pin+11*lip-58*crack
        relief=h+.137*bed+.178*band+.104*quartz-.286*pit-.196*pin-.881*crack-.147*lip
        roughness=161+18*grit+19*chalk+38*pit
        if mat=='rubble':
            tone,dark,contact,bevel,fall,s=mortar(rows,2*u,2*v,fold,grit,dust,crystal)
            light+=tone+6*cos(18*s+3.46*cloud+fold)-23*contact
            hue+=.224*tone
            relief+=1.731*bevel+.7*fall
            mix=1-.76*dark
            light*=mix
            red,green,blue=(red*mix,green*mix,blue*mix)
            roughness+=24*contact
        else:
            # The close blocks use hammer marks and small veins with no
            # mortar. The bevel and the bed joint come from the cut stone.
            light+=4.3*sin(162.25*(x+.68*y)+4.76*fold+grit)
            if mat in ('stain','sill'):
                drip=ease(3.6*(run+.38*vertical-.21*fold+.19*chalk-.53-.3*y))
                fan=ease(1.21-y+.361*grit+.54*streak+.129*dust)
                deposit=drip*(.55+.45*fan)
                salt=ease(4.85*(.37*grain(u,v)+.27*grit+.613*deposit-.451))
                if mat=='sill':
                    red-=54*deposit
                    green-=39*deposit
                    blue-=51*deposit
                else:
                    red-=25*deposit
                    green-=54*deposit
                    blue-=62*deposit
                light+=17*salt-34*ease(1.-6.7*y)
                relief+=.128*salt-.221*deposit
                wet=max(wet,.8*deposit)
            if mat=='black':
                light*=.34
                relief*=.52
            if mat=='shadow':
                light*=.69

        moss=ease(.62*wet+.413*grit+.331*chalk+.22*dust+.18*jitter-
                  (.12 if mat=='moss' else .461))
        light-=25.*wet
        rgb=(red+light+hue-38*moss,green+light-14*moss,blue+light-.71*hue-39*moss)
        relief+=.311*moss
        yield rgb,relief*scale,roughness-84*wet+41*moss,5,0


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    size=1024
    maps('march_course',samples(size),size)
