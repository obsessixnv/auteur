"""Print navigation, combat advice and narrative captions without hard-wiring game state."""
from functools import lru_cache
import re

from engraving import (
    BRASS, DULL, GLINT, INK, PAPER, RED, SALT, SEA, S, blank, kite, put,
    ring, scrim, span, text, trace,
)


def zone(value):
    name=text(value.upper(),15.8,"roman",PAPER,1.2)
    width=min(414,max(212,round(name.width/S)+78))
    assert name.width < (width-18)*S, value
    img=scrim(width,44,.53,188)
    put(img,name,width/2,19)
    span(img,width/2,33,width*.68)
    return img


def caption(value):
    # Captions sit inside an independent lower letterbox bar.
    if isinstance(value,dict):
        name=text(value["speaker"].upper(),9.2,"roman",GLINT,1.1)
        line=text(value["line"],11.8,"book","#fff6de")
        img=blank((name.width+line.width)/S+19,19)
        if img.width>554*S:
            raise ValueError(f"Dialogue is too long: {value}")
        put(img,name,3,9.5,"lc")
        kite(img,9.5+name.width/S,9.5,1.4,1.9,BRASS)
        put(img,line,img.width/S-3,9.5,"rc")
        return img
    lines=value.split("\n")
    stamps=[text(s,11.8,"book","#fff6de") for s in lines]
    w=max(t.width for t in stamps)
    if w>548*S or len(lines)>2:
        raise ValueError(f"Caption is too long: {value}")
    img=blank(w/S+6,15*len(lines)+4)
    for n,stamp in enumerate(stamps):
        put(img,stamp,img.width/(2*S),9.5+n*15)
    return img


def hint(value):
    # A two-space gap separates a binding from an action. A longer gap
    # separates commands. Controller and keyboard share the same baseline.
    segments=[]
    for group in re.split(" {5,}",value):
        words=re.split(" {2,}",group,maxsplit=1)
        if segments:
            segments.append((None,9))
        if len(words)==2:
            stamp=text(words[0],9.5,"bold",GLINT)
            segments.append((stamp,stamp.width/S+1))
        stamp=text(words[-1],10.4,"sans",PAPER)
        segments.append((stamp,stamp.width/S))
    content=sum(w for _,w in segments)
    w=round(content+45)
    if w>570:
        raise ValueError(f"Hint is too long: {value}")
    img=scrim(w,24,max(.45,1-38/w),231)
    x=(w-content)/2
    for stamp,width in segments:
        if stamp is None:
            kite(img,x+width/2,12,1.5,1.4,DULL,BRASS)
        else:
            put(img,stamp,x+width/2,12)
        x+=width
    return img


def quest(value):
    stamp=text(value,9.3,"roman",PAPER)
    width=max(96,round(stamp.width/S)+37)
    assert width<222, value
    img=scrim(width,22,.77,172)
    put(img,stamp,width-26,11,"rc")
    kite(img,width-18,11,3.8,5.25,INK,BRASS)
    kite(img,width-18,11,1.75,2.38,GLINT,DULL)
    return img


def alert(value):
    special=value in ("The tide takes you","The flood rises")
    bits=re.split(" {2,}",value,maxsplit=1)
    main=text(bits[0].upper(),15.5 if special else 10.1,"roman",
              "#ffac98" if special else GLINT,.9)
    extra=text(bits[1],9.7,"sans",SALT) if len(bits)>1 else None
    h=40 if extra else 31
    w=round(max(main.width/S,extra.width/S if extra else 0)+83)
    assert w<401,value
    img=scrim(w,h,.57,203)
    cy=13.7 if extra else h/2
    put(img,main,w/2,cy)
    if extra:
        put(img,extra,w/2,26.5)
    for sign in (-1,1):
        cx=w/2+sign*(main.width/(2*S)+7)
        kite(img,cx,cy,1.6,1.6,BRASS,GLINT)
        trace(img,[(cx+sign*3,cy),(cx+sign*16,cy)],BRASS,.38)
    return img


def ending(value):
    heading,description=value.split("\n",1)
    img=scrim(408,104,.48,196)
    put(img,text(heading.upper(),21,"roman",GLINT,2.2),204,28)
    span(img,204,49,148)
    put(img,text(description,11.2,"book",PAPER),204,67)
    return img
