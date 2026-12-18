"""Linework for the diver's brass sounding instrument and printed type."""
from functools import lru_cache
import math
import os
from pathlib import Path
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PAPER = "#fff1ce"
SALT = "#e7dfc7"
BRASS = "#c79b53"
GLINT = "#ffde90"
DULL = "#7b572e"
INK = "#070c12"
SEA = "#83d1cd"
RED = "#dc4737"
BLACK = (5,8,11,245)
S = 3  # pixels per logical unit at 1080p


@lru_cache(maxsize=80)
def face(family, px):
    family = {"roman": "NotoSerif-Medium", "book": "NotoSerif-Regular",
              "italic": "NotoSerif-Italic", "sans": "NotoSans-Medium",
              "bold": "NotoSans-Bold", "display":"NotoSerif-Light"}[family]
    fonts = Path(os.environ.get("SOUNDING_TYPE", "/usr/share/fonts/noto"))
    return ImageFont.truetype(str(fonts/(family+".ttf")), size=round(px))


def blank(w, h, color=(0,0,0,0)):
    return Image.new("RGBA", (round(w*S),round(h*S)), color)


def text(value, size=10, family="roman", colour=PAPER, spacing=0, shadow=True):
    """Render from the tight union of ink boxes, including descending letters."""
    font = face(family, round(size*S))
    if not spacing:
        runs = [(value,0)]
    else:
        pos = 0.
        runs = []
        for c in value:
            runs.append((c, round(pos)))
            pos += font.getlength(c)+spacing*S
    boxes = [(x+l,t,x+r,b) for line,x in runs for l,t,r,b in [font.getbbox(line)]]
    x0,t = (min(p[k] for p in boxes) for k in (0,1))
    w,h = max(p[2] for p in boxes)-x0,max(p[3] for p in boxes)-t
    pad = S * 2 if shadow else 1
    img = Image.new("RGBA", (w+2*pad,h+2*pad))
    layer = ImageDraw.Draw(img)
    if shadow:
        for line,x in runs:
            layer.text((x+pad-x0,pad-t+2),line,(0,0,0,244),font,stroke_width=2)
        img = img.filter(ImageFilter.GaussianBlur(2.4))
        layer = ImageDraw.Draw(img)
    for line,x in runs:
        layer.text((x+pad-x0,pad-t),line,colour,font)
    return img


def put(img, src, x, y, anchor="cc"):
    i = round(x*S - {"l":0, "c":src.width/2, "r":src.width}[anchor[0]])
    j = round(y*S - {"t":0, "c":src.height/2, "b":src.height}[anchor[1]])
    img.alpha_composite(src, (i,j))


def trace(img, points, fill, width=.42):
    pts = [(round(x*S),round(y*S)) for x,y in points]
    ImageDraw.Draw(img).line(pts, fill, max(1,round(width*S)), joint="curve")


def solid(img, points, fill, outline=None):
    pts = [(round(x*S),round(y*S)) for x,y in points]
    ImageDraw.Draw(img).polygon(pts, fill, outline)


def ring(img,x,y,r,stroke,width=.4,fill=None):
    box = tuple(round(n*S) for n in (x-r,y-r,x+r,y+r))
    ImageDraw.Draw(img).ellipse(box, fill, stroke, max(1,round(width*S)))


def kite(img,x,y,w,h,fill,edge=None):
    solid(img,[(x,y-h),(x+w,y),(x,y+h),(x-w,y)],fill,edge)


def scrim(w,h,axis=.68,opacity=228,colour=(4,9,13)):
    img = blank(w,h)
    u = np.linspace(-1,1,img.width)
    v = np.linspace(-1,1,img.height)[:,None]
    x = np.clip((1-abs(u))/(1-axis),0,1)
    y = np.clip((1-abs(v))/.32,0,1)
    alpha = np.rint(opacity*x*y).astype(np.uint8)
    img.paste((*colour,255),(0,0,img.width,img.height))
    img.putalpha(Image.fromarray(alpha))
    return img


def span(img,x,y,length,colour=BRASS):
    """A rule cut into two tapers, with a central lozenge."""
    for side in (-1,1):
        a,b = x+side*2.7,x+side*length*.5
        solid(img,[(a,y-.32),(b,y),(a,y+.32)],colour)
        kite(img,a+side*2.45,y,.72,.68,GLINT)
    kite(img,x,y,1.43,1.42,BRASS,GLINT)


def seal(img,x,y,r,dark=False):
    """A lead line, a split bell and a submerged star, all drawn by hand."""
    a = r/20
    def pt(dx,dy):
        return x+dx*a,y+dy*a
    def path(line,c,w):
        trace(img,[pt(*p) for p in line],c,w*a)
    if dark:
        ring(img,x,y,r,DULL,1,INK)
        ring(img,x,y,r*.92,BRASS,.4,"#15191b")
    for rad,c,thickness in [(19,DULL,.56),(18,GLINT,.35),(15.5,BRASS,.50),(14.6,DULL,.38)]:
        ring(img,x,y,rad*a,c,thickness*a)
    for i in range(72):
        p = i*math.tau/72
        rr=15.6 if i%6==0 else 16.8
        trace(img,[pt(math.cos(p)*z,math.sin(p)*z) for z in [rr,18]],
              GLINT if i%6==0 else BRASS,.26*a)
    for side in (-1,1):
        kite(img,*pt(side*17,0),5*a,1.7*a,DULL,GLINT)
        # Forked lips, bent up by the weight of the tide.
        outer = [(1.9,-8),(4.5,-6.8),(6,-4.6),(6.9,.9),(9.7,4.4),
                 (8.4,4.1),(2.6,4.1),(5.4,2.4),(4.2,-4.2)]
        solid(img,[pt(side*u,v) for u,v in outer],BRASS,GLINT)
        path([(side*u,v) for u,v in [(3.2,-6.7),(4.7,-3.3),(5.4,.9)]],PAPER,.45)
        for k in (0,1):
            path([(side*u, v+1.8*k) for u,v in [(1.7,6),(4.6,5.3),(8.2,6.1),(11,5.8)]],
                 BRASS if k else GLINT,.47)
    ring(img,*pt(0,-8.7),2*a,BRASS,.8*a)
    path([(0,-18),(0,11)],GLINT,.58)
    kite(img,*pt(0,-16),1.2*a,6.3*a,GLINT,DULL)
    kite(img,*pt(0,1),2*a,5*a,PAPER,BRASS)
    kite(img,*pt(0,14.2),1.8*a,7.8*a,BRASS,GLINT)
    ring(img,*pt(0,10.8),1.3*a,DULL,.6*a,SEA)


def chased(value,size,spacing):
    mask = text(value,size,"roman","#ffffff",spacing,False).getchannel("A")
    alpha = np.array(mask).astype(np.float32)/255
    h,w=alpha.shape
    z=np.array(mask.filter(ImageFilter.GaussianBlur(1.7)),dtype=float)/255
    dy,dx=np.gradient(z)
    metal=np.random.default_rng(8731)
    u,v=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h))
    flake = metal.normal(0,8,(h,w)) + 6*np.sin(290*u+4*v)
    edge = 104*dy+83*dx
    spec = 35*np.exp(-((v-.23-.18*np.sin(u*19))/.091)**2)
    patina = 19*np.cos(v*10+u*3)+flake+edge+spec
    base = np.array([222.,198.,148.])[None,None,:] - np.array([28,39,50])*v[:,:,None]
    rgba=np.dstack((np.clip(base+patina[:,:,None],0,255),255*alpha)).astype("uint8")
    main=Image.fromarray(rgba)
    image=Image.new("RGBA",(w+24,h+24))
    border=Image.new("RGBA",image.size)
    border.paste((8,5,4,236),(12,16,12+w,16+h),mask.filter(ImageFilter.MaxFilter(5)))
    image.alpha_composite(border.filter(ImageFilter.GaussianBlur(4.5)))
    image.alpha_composite(main,(12,12))
    return image


def title():
    image = blank(460,141)
    put(image,scrim(454,99,.48,169),230,82)
    put(image,scrim(218,68,.0,125),230,38)
    seal(image,230,30,20.7)
    for side in (-1,1):
        for u,w in [(28,39),(31,26)]:
            v=30 if u==28 else 31
            solid(image,[(230+side*u,v-.3),(230+side*(u+w),v),(230+side*u,v+.3)],BRASS)
        kite(image,230+side*26,30,1.2,1.3,GLINT)
    put(image,text("THE LAST",11.4,"roman",PAPER,4.4),230,62)
    put(image,chased("SOUNDING",41.5,4.2),230,92)
    span(image,230,120,155)
    return image
