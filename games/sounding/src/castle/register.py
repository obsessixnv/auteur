"""An open register on the reliquary plinth. The words are ink on the mesh."""
from __future__ import annotations

from math import cos, exp, pi, sin, tau
import os
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from castle.pigments import Field, normals, png, sat
from castle.plan import PLACES
from castle.stonework import Surface

MATERIALS={
    "vellum":Surface("register",(1,1)),
    "leaves":Surface("oak",(.69,.069),tint=(1,.94,.76),rough=.92),
    "binding":Surface("cut",(.49,.53),tint=(.43,.094,.069),rough=.65),
    "sealing":Surface(tint=(.533,.048,.022),rough=.34),
    "book_gold":Surface("bronze",(.18,.18),tint=(1,.87,.61),rough=.37),
    "tallow":Surface(tint=(.96,.79,.53),rough=.8),
}

INK=(38,24,17)
SEA=(34,58,56)
RED=(122,25,11)
GOLD=(151,88,24)
W,H=2048,1440
# Two strips of leaves, bound at x=0. Top of the bronze support in plinth space.
BASE=1.074
SPAN=.444
REACH=.309
HEIGHT=.132

def manuscript():
    """Two hand-set pages with an illuminated ship and the last account."""
    canvas=Image.new("RGB",(W,H),(235,212,162))
    d=ImageDraw.Draw(canvas)
    root=Path(os.environ.get("SOUNDING_TYPE","/usr/share/fonts/noto"))
    rng=Random(17091)
    def title(x,y,words,size,colour=INK,face="Regular"):
        font=ImageFont.truetype(str(root/("NotoSerif-"+face+".ttf")),size)
        d.text((x,y),words,font=font,fill=colour,anchor="mm")
    def line(points,ink=INK,w=3):
        d.line(points,fill=ink,width=w,joint="curve")
    def medallion(x,y,r):
        for radius,width,ink in ((r,3,SEA),(.92*r,2,RED),(.76*r,2,GOLD),(.61*r,2,INK)):
            d.ellipse((x-radius,y-radius,x+radius,y+radius),outline=ink,width=width)
        for i in range(32):
            a=i*tau/32
            ray=.73*r if i%4==0 else .54*r if i%2==0 else .33*r
            p=[(x+cos(a+k)*t,y+sin(a+k)*t) for k,t in ((-.143,.14*r),(0,ray),(.143,.14*r))]
            d.polygon(p,fill=RED if i%4==0 else SEA)
        d.ellipse((x-r*.112,y-r*.112,x+r*.112,y+r*.112),fill=GOLD)
    for start in (0,1024):
        for delta,w,c in ((59,3,GOLD),(67,5,SEA),(78,2,RED)):
            d.rectangle((start+delta,delta,start+1024-delta,H-delta),outline=c,width=w)
        for x in (start+78,start+946):
            for y in (78,1362):
                medallion(x,y,29)
    title(512,194,"OF  SHIPS  LOST",64,RED,"Bold")
    title(512,281,"and shores kept",54,SEA,"Italic")
    # Copperplate ship. Concentric dividers and hatching run under the mast.
    for r in (256,288,300):
        d.ellipse((512-r,688-r,512+r,688+r),outline=GOLD,width=2)
    for i in range(72):
        a=tau*i/72
        line([(512+cos(a)*r,688+sin(a)*r) for r in (292,324 if i%4==0 else 301)],SEA,2)
    for x,y in ((379,575),(520,427),(671,537)):
        line([(x,y),(x,827)],INK,9)
        line([(x,y),(x+40,y+10),(x+79,y-1),(x+117,y+10),(x+75,y+23),(x+1,y+18)],RED,9)
        line([(x,y+5),(278,812)],SEA,3)
        line([(x,y+5),(795,802)],SEA,3)
        for level in range(2):
            top=y+42+(774-y-42)*level/2
            bottom=top+(774-y-42)/2-12
            w=(57+level*13)*(1.12 if x==520 else 1)
            p=[(x-w,top),(x+w,top),(x+w+12,bottom),(x,bottom-13),(x-w-10,bottom)]
            d.polygon(p,fill=(229,205,158),outline=INK,width=4)
            line([(x-w-13,top),(x+w+10,top)],INK,5)
            for i in (-.81,-.65,-.48,.61,.72,.88):
                line([(x+w*i,top),(x+w*i-6,(top+bottom)/2),(x+(w+5)*i,bottom-14)],GOLD if i<0 else INK,2)
            line([(x,top+3),(x,bottom-13)],RED,7)
            line([(x-w*.52,top+(bottom-top)*.39),(x+w*.52,top+(bottom-top)*.39)],RED,6)
    d.polygon([(201,771),(323,779),(405,811),(674,808),(771,763),(839,755),
               (785,862),(676,899),(356,900),(258,861)],fill=SEA)
    for y in range(820,874,13):
        line([(280,y-22),(402,y),(694,y-2),(789,y-36)],GOLD,3)
    for row in range(5):
        line([(116+i,890+row*27+9*sin(i*.067+row)) for i in range(0,796,4)],SEA,3)
    title(512,1112,"The Drowned Register",61,INK,"Italic")
    title(512,1213,"S A L T W A K E",46,RED)
    for x in (195,828): medallion(x,1211,40)
    title(1536,178,"THE  LAST  TIDE",63,RED,"Bold")
    line([(1140,253),(1926,253)],GOLD,4)
    line([(1140,262),(1926,262)],SEA,2)
    title(1322,331,"Vessel",54,SEA,"Italic")
    title(1735,331,"Village spared",53,SEA,"Italic")
    line([(1514,296),(1514,1169)],GOLD,3)
    for i,(ship,town) in enumerate((
        ("Osprey","Fallow Bay"),("The Rill","Greyhaven"),("Skua","East Bar"),
        ("Ardent","Mercy Fell"),("Thistle","Stonecross"),("Linnet","Nessa"))):
        y=453+121*i
        line([(1140,y+52),(1926,y+52+rng.randint(-2,2))],(142,101,64),2)
        final=i==5
        title(1320,y,ship,79 if final else 54,RED if final else INK,"Bold" if final else "Italic")
        title(1731,y+rng.randint(-4,5),town,89 if final else 54,
              RED if final else INK,"BoldItalic" if final else "Italic")
        if final:
            line([(1572,1110),(1720,1106),(1860,1101),(1882,1092)],RED,5)
    title(1536,1247,"By the Keeper’s hand",45,SEA,"Italic")
    return np.asarray(canvas,dtype=np.float32)


def prepare(dest):
    folder=Path(dest)/"models"/"stone"
    folder.mkdir(exist_ok=True,parents=True)
    f=Field(W,H,1376)
    paper=manuscript()
    rough=f.fbm(12,9,6)
    wet=f.fbm(3,3,6,.68)
    hair=f.noise(170,62)
    edge=np.minimum(np.minimum(np.abs(f.u-.5),np.minimum(f.u,1-f.u)),.64*np.minimum(f.v,1-f.v))
    worn=np.exp(-edge*39)*(.65+.16*rough)
    rings=np.hypot((f.u-.185)*1.42,f.v-.69)+.021*wet
    leak=sat(.5+.97*wet)*worn+.36*sat(2.2*(.22-rings))+.14*sat(1-130*np.abs(rings-.204))
    ink=1-sat((paper[:,:,0]-121)/102)
    grain=f.grain()
    fibres=f.fbm(211,43,3,.6)
    stains=.97-.19*worn+.04*rough+.019*hair+.015*grain+.03*wet+.018*fibres
    pigment=stains[:,:,None]*paper-leak[:,:,None]*np.array([92,119,128],dtype=np.float32)
    relief=.00034*rough+.000035*fibres+.000012*grain-.000075*ink
    png(folder/'register_a.png',pigment)
    png(folder/'register_n.png',normals(relief,2*SPAN,2*REACH))
    gold=(paper[:,:,0]==GOLD[0])&(paper[:,:,1]==GOLD[1])
    png(folder/'register_f.png',np.stack((.51+10*relief,.79+.055*rough-.1*ink-.27*gold,.49*gold),axis=2)*255)

def page_height(x,z):
    # The paper rises over the folded signatures, then curls at the outer edge.
    u=abs(x)/SPAN
    v=z/REACH
    return (.123-.064*exp(-u*16)-.052*u**1.7+.004*sin(6.7*u+v)
            +.005*sin(2.6*v+u*5)+.028*max(0,u+v-1.42)**2)

def leaf(g):
    from castle.stonework import unit
    def vertex(x,z):
        y=page_height(x,z)
        e=.0001
        normal=unit((page_height(x-e,z)-page_height(x+e,z),2*e,
                     page_height(x,z-e)-page_height(x,z+e)))
        return (x,y,z),(.5+x/(2*SPAN),.5+z/(2*REACH)),normal
    def edge(p,q):
        a,b=p[0],q[0]
        def layer(point,t):
            x,y,z=point
            over=.0055*sin(t*pi)
            return x*(1+over),.027+(y-.027)*t,z*(1+over)
        for i in range(5):
            lo=i/5
            hi=(i+1)/5
            g.quad("leaves",layer(a,lo),layer(b,lo),layer(b,hi),layer(a,hi))
    us=[0,.009,.021,.046,.078,.115,.165,.225,.31,.405,.49,.59,.7,.805,.914,1]
    columns=[SPAN*u for u in [-x for x in reversed(us[1:])]+us]
    rows=[-REACH+2*REACH*i/10 for i in range(11)]
    for i,(l,r) in enumerate(zip(columns,columns[1:])):
        for j,(t,b) in enumerate(zip(rows,rows[1:])):
            a,c,d,e=vertex(l,t),vertex(l,b),vertex(r,b),vertex(r,t)
            pos,uv,normals=zip(a,c,d,e)
            g.quad("vellum",*pos,uv=uv,normals=normals)
            if i==0: edge(c,a)
            if i==len(columns)-2: edge(e,d)
            if not j: edge(a,e)
            if j==len(rows)-2: edge(d,c)

def fixtures(g):
    g.box("binding",(0,.013,0),(.932,.026,.655))
    for sign in (-1,1):
        for end in (-1,1):
            with g.frame((sign*.441,0,end*.305)):
                g.box("book_gold",(0,.017,0),(.063,.033,.059))
                g.lathe("book_gold",(sign*.013,.031,end*.012),[(0,.009),(.007,.007),(.01,.002)],sides=8)
        g.box("book_gold",(sign*.468,.029,.026),(.014,.047,.067))
        g.box("iron",(sign*.468,.027,.026),(.019,.011,.036))
        # The edge of the binding is stamped in gold over the red leather.
        g.box("book_gold",(0,.013,sign*.328),(.84,.003,.003))
    for i in range(-4,5):
        g.box("book_gold",(i*.098,.013,.3295),(.019,.008,.003))
    # A strip of sealing silk slips out from between the leaves.
    for i in range(14):
        a=i/14
        b=(i+1)/14
        def ribbon(t,side):
            return (-.106+.022*side-.043*t,.038-.015*t-.205*t*t,.306+.305*t)
        g.quad("sealing",ribbon(a,-1),ribbon(b,-1),ribbon(b,1),ribbon(a,1))
    # Two short candles set on the brass lip.
    for i,h in enumerate((.16,.22)):
        with g.frame((-.496,.001,.076-i*.20)):
            g.lathe("bronze",(0,0,0),[(0,.064),(.016,.054),(.047,.031),(.068,.063),(.077,.067)])
            g.lathe("tallow",(0,0,0),[(.077,.033),(.111,.032),(h-.013,.03),(h,.026),(h-.004,.013)])
            g.pole("black",(0,h-.006,0),(0,h+.023,.006),.003)
            g.lathe("flame",(0,h+.013,0),[(0,.002),(.016,.012),(.039,.008),(.061,.001)])
            g.lamp((0,h+.07,0),(1,.649,.359),84,1.27,bulb=.003)
    # A broken wax seal and signet impression below the last line.
    with g.frame((.36,page_height(.36,.24)-.004,.24)):
        g.lathe("sealing",(0,0,0),[(0,.033),(.008,.04),(.013,.031),(.01,.025)],sides=17)
        g.lathe("book_gold",(0,0,0),[(.011,.019),(.012,.017)],sides=12)
        for a in range(4):
            g.box("sealing",(0,.013,0),(.006,.003,.039),turn=pi*a/4)

def build(g):
    with g.section("register"),g.frame(PLACES["relic"],turn=pi*.5),g.frame((0,BASE,.024)):
        fixtures(g)
        leaf(g)
