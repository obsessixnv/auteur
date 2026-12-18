"""Game-facing controls, gauges and the etched field guide."""
import math
import numpy as np
from PIL import Image, ImageDraw

from engraving import (
    BRASS, DULL, GLINT, INK, PAPER, RED, SALT, SEA, S, blank, kite, put,
    ring, scrim, seal, solid, span, text, trace,
)


def gauge(width, height, colour):
    c = np.array(list(bytes.fromhex(colour[1:])),dtype=float)
    u,v = np.meshgrid(np.linspace(0,1,width*S), np.linspace(0,1,height*S))
    sheen = .67+.38*np.cos(1.5*np.pi*v-.83)+.19*u
    noise = np.random.default_rng(width+height).normal(0,7,u.shape)
    channel = c[None,None,:]*sheen[:,:,None] + noise[:,:,None]
    channel[0,:,:] = np.mean([c,[255,224,184]],axis=0)
    channel[-1,:,:] = c * .49
    return Image.fromarray(channel.clip(0,255).astype("uint8")).convert("RGBA")


def surround(img,x,y,length,height,ends=True):
    def bar(dx,dy,c):
        solid(img,[(x-dx,y-dy),(x+length+dx,y-dy),
                   (x+length+dx,y+height+dy),(x-dx,y+height+dy)],c)
    bar(1.5,1.5,(4,6,9,230))
    bar(.87,.86,DULL)
    bar(.43,.5,"#16181a")
    trace(img,[(x,y-.85),(x+length,y-.85)],"#b6986d",.34)
    if ends:
        for i in [x-2.7,x+length+2.7]:
            kite(img,i,y+height/2,2.1,height*.57,DULL,BRASS)
            ring(img,i,y+height/2,.77,GLINT,.34,INK)


def player_plate():
    # Mounts on screen at 5,6. The ruby and turquoise ribbons start at 45,17.
    img=blank(196,45)
    put(img,scrim(201,40,.76,146),95,19)
    for width,y,h in [(137,11,5),(106,20,3),(76,27,2)]:
        surround(img,40,y,width,h,False)
        end=width+40
        trace(img,[(end+1,y-1),(end+4,y+h*.5),(end+1,y+h+1)],BRASS,.42)
        kite(img,end+4.4,y+h*.5,1.6,1.6,GLINT,DULL)
    seal(img,23,20.6,16.3,True)
    # A hand on the escapement joins the seal to all three ribbons.
    trace(img,[(38,9),(38,30)],BRASS,.56)
    for y in (13.5,21.5,28):
        kite(img,38,y,1.2,1.5,BRASS,GLINT)
    return img


def cordial(n):
    img=blank(72,29)
    put(img,scrim(70,23,.68,179),35,14)
    # Four small notches distinguish the last sip without a colour judgement.
    ring(img,14,14,10.6,DULL,.48,INK)
    ring(img,14,14,9.45,BRASS,.31,"#0a1116")
    solid(img,[(12,7),(16,7),(16,11),(19,14.4),(18.7,18),(14,20.4),
               (9.3,18),(9,14.4),(12,11)],"#441d21" if n else INK,GLINT)
    if n:
        solid(img,[(10.3,14),(17.65,14),(17.85,17.1),(14,19.1),(10.1,17.1)],"#d54f32")
        trace(img,[(10.5,14.2),(17.8,14.2)],"#ffc691",.55)
        trace(img,[(11.6,14.5),(11.3,16.4)],PAPER,.56)
    trace(img,[(11.4,8.5),(16.6,8.5)],BRASS,1.08)
    put(img,text(str(n),13.3,"roman",PAPER if n else "#ad9d85"),32,13.3)
    for i in range(4):
        kite(img,42+i*5.7,14,1.8,2.5,"#e95334" if i<n else INK,GLINT if i<n else DULL)
    return img


def vow(ember):
    img=blank(18,18)
    ring(img,9,9,7.8,BRASS,.49,INK)
    c = "#f08332" if ember else SEA
    if ember:
        solid(img,[(9,3),(12,7),(11.3,9),(13.2,7.7),(13.3,11.1),(9,14.2),
                   (5.2,11),(5.4,7.5),(7,8.3)],c,GLINT)
        kite(img,9,11.1,1.5,2.1,PAPER)
    else:
        for x,y in [(9,7.7),(5.9,10.5),(12.1,10.5)]:
            kite(img,x,y,1,3.8,c,PAPER)
    return img


def threat():
    img=blank(34,24)
    ring(img,17,12,10,"#fbab79",.55,(92,14,10,228))
    for sign in (-1,1):
        trace(img,[(17+sign*13,7),(17+sign*16,12),(17+sign*13,17)],"#ff784b",1.3)
    kite(img,17,10,1.7,5.6,PAPER)
    ring(img,17,17.8,1.25,GLINT,.3,PAPER)
    return img


def trauma():
    u,v=np.meshgrid(np.linspace(-1,1,600),np.linspace(-1,1,338))
    r=np.sqrt(u*u+.73*v*v)
    edge=np.clip(.92*(r-.59)**2*3,0,1)*np.clip(r/.93,0,1)
    edge = np.maximum(edge*np.clip((r-.55)*13,0,1),np.maximum(
        abs(u)**11,abs(v)**10)*.68)
    jitter=np.random.default_rng(1166).normal(1,.044,r.shape)
    img=Image.new("RGBA",(600,338),(150,16,13,0))
    img.putalpha(Image.fromarray((edge*212*jitter).clip(0,245).astype("uint8")))
    return img


def target(boss=False):
    width=316 if boss else 147
    h=5 if boss else 3
    img=blank(width+60,43)
    put(img,scrim(width+60,43,.77,190),img.width/(2*S),21)
    surround(img,30,20,width,h)
    surround(img,30,24+h,width,2,False)
    for side in (-1,1):
        x=30+(width if side==1 else 0)+side*14
        for line in (0,1):
            trace(img,[(x+side*7,19+line*7),(x-side*2,22.5),
                       (x+side*11,22.5)],GLINT if not line else BRASS,.55)
        kite(img,x-5*side,22.5,1.2,2.4,BRASS,GLINT)
    if boss:
        put(img,text("ORA, KEEPER OF THE FLOOD",11.8,"roman",PAPER,1),width/2+30,10.4)
    return img


def guide():
    img=blank(510,310,(5,10,15,243))
    # A printed tide card with two columns of engraved controls.
    for i,c in [(4,DULL),(6,BRASS)]:
        w,h=510-i,310-i
        trace(img,[(i,i),(w,i),(w,h),(i,h),(i,i)],c,.44)
        for x in (i,w):
            for y in (i,h):
                kite(img,x,y,2,2,BRASS,GLINT)
    seal(img,39,33,16.9)
    put(img,text("SALTWAKE",16.3,"roman",PAPER,2),63,27,"lc")
    put(img,text("FIELD NOTES",7.7,"bold",BRASS,1.1),64,42,"lc")
    put(img,text("PAUSED",9.1,"bold",BRASS,1.4),480,33,"rc")
    span(img,255,58,453)
    rows = (
        (("Move", "W A S D", "L"),("Look", "Mouse", "R"),("Sprint", "Shift", "L3"),
         ("Interact", "E", "A"),("Evade", "Space", "B"),("Lock on", "Q / MMB", "R3")),
        (("Tap to cut", "LMB", "RB"),("Heavy cut", "RMB", "RT"),("Chain", "F", "LT"),
         ("Cordial", "R", "X"),("Skip", "Enter", "A"),("Guide", "Tab", "Start")),
    )
    for i,col in enumerate(rows):
        x=30+237*i
        for label,offset,anchor in [("ACTION",0,"l"),("KEYS",124,"c"),("PAD",191,"c")]:
            put(img,text(label,7.1,"bold",BRASS,1,False),x+offset,71,anchor+"c")
        for j,(action,keys,pad) in enumerate(col):
            y=88+j*16.6
            put(img,text(action,10.3,"sans",PAPER,shadow=False),x,y,"lc")
            put(img,text(keys,9.5,"sans",SALT,shadow=False),x+124,y)
            put(img,text(pad,9.7,"bold",SEA,shadow=False),x+191,y)
    span(img,255,185,453)
    for i,(tag,copy) in enumerate([
        ("THE CHAIN","Pull shields aside or hook the Keeper’s raised hand."),
        ("THE DUEL","Lock to aim. Evade at impact. Heavy cuts break posture."),
        ("THE LIGHT","Rest at a lantern to save and refill your cordials."),
    ]):
        y=203+20*i
        put(img,text(tag,8,"bold",BRASS,.68,False),30,y,"lc")
        put(img,text(copy,10.1,"book",SALT,shadow=False),126,y,"lc")
    span(img,255,260,453)
    put(img,text("TAB   /   START     Resume",10.2,"sans",GLINT,shadow=False),255,281)
    return img
