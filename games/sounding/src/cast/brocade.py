"""The diver's velvet. Left and right skirts have different woven maps.

A long vertical grain and slubs follow the worn shape. Salt flowers, lifted
warp, several broken wheels and the old depth scale are carried by the UVs.
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .loom import field, smoothstep, clamp, paint, darken, TAU

def ornament(side):
    # Draw face-up thread silhouettes at 2x, then sample the curved loops.
    image=Image.new('L',(1024,2048))
    g=ImageDraw.Draw(image)
    def line(points,w=2,shade=255):
        g.line([(round(x*2),round(y*2)) for x,y in points],width=round(w*2),fill=shade,joint='curve')
    def disk(x,y,r,shade=255):
        g.ellipse(((x-r)*2,(y-r)*2,(x+r)*2,(y+r)*2),fill=shade)
    def arc(x,y,r,a,b,width=3,shade=255,stretch=1):
        q=np.linspace(a,b,85)
        line(zip(x+r*np.sin(q),y-r*np.cos(q)*stretch),width,shade)
    for x,w in [(16,2),(22,4),(30,1.3),(58,2),(65,3.8),(71,1.8),(470,2.7),(479,1.5),(490,3.3)]:
        line([(x,4),(x,1021)],w)
    for y in range(0,1040,54):
        line([(31,y),(45,y+14),(58,y+27),(45,y+41),(31,y+54)],2.3)
        line([(58,y),(45,y+14),(31,y+27),(45,y+41),(58,y+54)],2.3)
        disk(45,y+27,4.8)
        line([(471,y+9),(487,y+21),(471,y+33)],1.35)
        for i in [3,9,15,21,27,33,39,45,51]:
            line([(499,y+i),(503,y+i+2)],1.6)
    # A matched compass rose, starboard or port.
    y0=596 if side<0 else 652
    x0=279
    def mark(angle,r,scale=1.):
        return x0+r*math.sin(angle),y0-r*math.cos(angle)*scale
    for radius,width,shade in [(152,1.8,210),(144,6.6,255),(126,2.3,255),(105,2,172),(69,4.6,238),(58,1.4,229)]:
        arc(x0,y0,radius,-2.427,2.427,width,shade,.963)
    for a in np.linspace(-2.39,2.39,13):
        d=.074
        b=84 if abs(a)<1.9 else 98
        line([mark(a,b),mark(a-d,111),mark(a,141),mark(a+d,111),mark(a,b)],2.6)
        line([mark(a,64),mark(a,124)],1.9)
        disk(*mark(a,142),5.2)
        line([mark(a,153),mark(a,167)],3)
    # Weighted sounding line.
    line([(x0,287),(x0,y0+218)],4.3)
    line([(x0-12,y0-119),(x0-12,y0+218)],1.4)
    line([(x0+12,y0-119),(x0+12,y0+218)],1.4)
    for j in range(11):
        y=y0-290+j*15
        line([(x0-16,y),(x0+16,y-3)],1.8)
        if j%3==0:
            line([(x0-21,y+6),(x0+21,y+3)],2.5)
    line([(x0-14,y0+211),(x0+14,y0+211),(x0+26,y0+256),(x0,y0+277),
         (x0-26,y0+256),(x0-14,y0+211)],3)
    for k in (-1,1):
        line([(x0+k*6,y0+152),(x0+k*71,y0+119),(x0+k*91,y0+134)],4.3)
        line([(x0+k*18,y0+152),(x0+k*71,y0+129)],1.8)
        line([(x0+k*14,y0+196),(x0+k*82,y0+168),(x0+k*103,y0+141)],1.6)
        for j in range(3):
            y=234+57*j
            line([(x0+k*41,y+24),(x0+k*77,y),(x0+k*77,y+14),(x0+k*41,y+36)],2.3)
        arc(x0+k*85,y0-187,27,.56,5.723,2,166,.61)
    disk(x0,y0,19)
    disk(x0,y0,11,0)
    disk(x0,y0,6)
    for y,w in [(928,1.7),(942,5),(957,1.7),(965,2.1),(993,3.3)]:
        q=np.arange(0,516,8)
        line(zip(q,y+2.25*np.sin(q*.063)),w)
    for j in range(9):
        x=j*44+95
        line([(x,981),(x+18,970),(x+36,981),(x+18,992),(x,981)],2)
    if side>0: image=image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return np.asarray(image.resize((512,1024),Image.Resampling.LANCZOS),dtype=np.float32)/255.

def cut(side):
    n=512
    g=np.random.default_rng(763+side)
    x,y=np.meshgrid(np.arange(n,dtype=np.float32)/n,np.arange(n*2,dtype=np.float32)/(2*n))
    def f(i,j=None): return field(g,x,y,i,j or i*2)
    sky=f(7)
    flake=f(17)
    wet=f(29)
    vein=f(57)
    tuft=f(130)
    grain=g.normal(size=x.shape).astype(np.float32)
    warp=f(197,41)
    streak=f(71,13)
    fold=.55*sky+.34*flake+.31*wet+.25*vein+.17*tuft
    w=np.sin((x*141+wet*.081+vein*.08)*TAU)
    v=np.cos((y*283+wet*.096+vein*.06)*TAU)
    weave=w+v-.39*w*v
    slub=clamp(.24*grain+.62*tuft+.25*warp+.34*vein)
    worn=clamp(.21+.4*fold+.32*slub+.17*warp)
    margin=np.minimum(x,1.-x)
    edge=1.-smoothstep(.0,.053,margin+.012*fold)
    wetline=y+.074*sky+.059*flake+.043*vein
    soak=smoothstep(.72,.985,wetline)
    salt=clamp((1.-smoothstep(.003,.051,abs(wetline-.891)))*(.41+.382*tuft+.32*vein))
    stain=smoothstep(.03,.54,fold+.38*vein+.21*sky+.14*grain)
    pin=smoothstep(.58,.93,slub+.18*wet+.28*sky)
    # A faded jacquard ground woven into both panels. The lower third has
    # a distinct salt line running across the gold, regardless of thread.
    diamond=np.minimum(abs(np.sin(TAU*(x*6.5+y*7.1))),abs(np.sin(TAU*(x*6.5-y*7.1))))
    damask=(1.-smoothstep(.0,.19,diamond))*(.54+.46*stain)
    cloth=paint((130,12,23),(190,38,38),worn)
    cloth=darken(cloth,1.+.117*weave+.084*grain+.184*fold+.103*damask+.064*warp)
    cloth=paint(cloth,(83,29,25),clamp(.821*soak+.34*edge+.213*stain+.422*pin))
    warp_break=clamp(.717+fold*.36+.296*tuft+.15*grain+.17*wet-.33*soak)
    crest=ornament(side)
    main=(x>.138)&(x<.897)&(y<.901)
    thread=crest*warp_break*np.where(main,.931,.941)
    gold=paint((174,103,54),(229,175,104),clamp(.397+.44*streak+.377*grain+.42*tuft))
    relief=thread*(1.15+.28*weave+.27*warp)
    dyed=paint(cloth,gold,thread)
    dyed=paint(dyed,(144,131,109),clamp(.62*salt+.29*pin+.19*edge))
    dyed=darken(dyed,1.-.263*soak-.133*stain-.073*pin+.082*grain)
    h=.128*weave+.421*fold+.126*grain+.19*tuft+.136*warp+relief+.943*salt+.36*damask
    rough=.752+.058*warp+.058*grain+.07*fold-.169*soak-.266*thread+.126*stain
    metal=.022+.34*thread+.07*soak
    dv,du=np.gradient(h)
    normal=np.dstack((-du,-dv,np.ones_like(h)))
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    return (dyed,(normal+1.)*127.5,np.dstack([np.zeros_like(rough),np.clip(rough,.12,.98),clamp(metal)])*255.)

def bake(folder:Path):
    l,r=cut(-1),cut(1)
    for key,a,b in zip(('dye','stitch','wax'),l,r):
        pixels=np.concatenate([a,b],axis=1)
        Image.fromarray(np.rint(pixels).clip(0,255).astype(np.uint8)).save(folder/f'shroud_{key}.png',compress_level=2)
