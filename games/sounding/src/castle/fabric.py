"""Walkable and enclosing fabric of the sea fortress.

The stair tread centres coincide with the inclined navigation plane. The
direction of rise always comes from the same floor survey as the foot solver.
"""
from __future__ import annotations

from math import ceil,cos,pi,sin,sqrt,tau
from random import Random

from castle.plan import BY_NAME,DECKS,H,W,WALLS,PILLARS,FOUNDRY_BANKS
from castle.stonework import O,Y,Z,add,sub,mul,offset,face_yaw
from castle.gothic import gate_arch,pier,band,lancet


GROUPS=[
    ("foreshore",("wreck","plank","beach","relic_steps","reliquary","salt_steps")),
    ("trades",("yard","smithy","forge_steps","forge","narthex","ward_steps",*FOUNDRY_BANKS)),
    ("conduit",("arcade","cistern","cloister_steps","cloister","leap","landing")),
    ("ascent",("east_wall","shortcut_steps","watch_steps","lookout","procession","duel","heart_bridge")),
    ("sanctum",("chapel","arena")),
]


def floor(g,d,rng):
    x,z,u,v=d.x0,d.z0,d.x1,d.z1
    w,l=u-x,v-z
    y=d.y0
    cx,cz=(x+u)*.5,(z+v)*.5
    mat="damp" if d.name in ("cistern","cloister","arcade","landing") else "pave"
    if d.name in ("plank","wreck"):
        boards=14 if d.name=="plank" else 34
        pitch=w/boards
        for i in range(boards):
            with g.shift(rng.random(),rng.random()):
                x0=x+pitch*i+.003
                x2=x0+pitch-.006
                lengths=1 if d.name=="plank" else 3
                zs=[z]+[z+(i+rng.uniform(-.31,.31))*l/lengths for i in range(1,lengths)]+[v]
                for a,b in zip(zs,zs[1:]):
                    a+=.004
                    b-=.004
                    p0=(x0,d.height(x0,a)+rng.uniform(-.014,.014),a)
                    p2=(x2,d.height(x2,b)+rng.uniform(-.017,.017),b)
                    g.quad("oak",(x0,p2[1],b),p2,(x2,p0[1],a),p0)
                    g.quad("oak",p0,(x2,p0[1],a),(x2,p0[1]-.12,a),(x0,p0[1]-.12,a))
                    g.quad("oak",(x2,p2[1],b),(x0,p2[1],b),(x0,p2[1]-.12,b),(x2,p2[1]-.12,b))
        g.beam("oak",(cx,d.height(cx,z)-.23,z),(cx,d.height(cx,v)-.23,v),w,.32,front=Y)
        return
    if d.name=="beach":
        pass  # Continuous tide line generated in coast.py.
        return
    if d.y1 is not None and abs(d.y0-d.y1)/max(w if d.axis=="x" else l,.1)>.105:
        steps=max(1,round(abs(d.y1-d.y0)/.145))
        along_x=d.axis=="x"
        delta=(w if along_x else l)/steps
        span=l if along_x else w
        direction=1 if d.y1>d.y0 else -1
        yaw=(pi*.5 if along_x else 0)+(pi if direction>0 else 0)
        base=min(d.y0,d.y1)
        for i in range(steps):
            a=delta*(i+.5)
            p=(x+a,0,cz) if along_x else (cx,0,z+a)
            h=d.height(p[0],p[2])
            with g.frame((p[0],h,p[2]),turn=yaw),g.shift(rng.random(),rng.random()):
                # Thin cut-stone nosing over visibly larger risers.
                g.box("stone",(0,-.116,0),(span,.232,delta+.005),omit="tbwe")
                g.box("pave",(0,-.033,.013),(span,.066,delta+.031),omit="bn")
        # A continuous sloped bed supports the small risers.
        a=(cx,d.height(cx,z)-.46,z) if not along_x else (x,d.height(x,cz)-.46,cz)
        b=(cx,d.height(cx,v)-.46,v) if not along_x else (u,d.height(u,cz)-.46,cz)
        g.beam("stone",a,b,span,.69,front=Y)
        return
    if d.y1 is not None:
        p=(x,d.y0,z)
        q=(u,d.y0,z)
        r=(u,d.y1,v)
        s=(x,d.y1,v)
        g.quad(mat,s,r,q,p)
        g.quad("stone",offset(p,Y,-.85),offset(q,Y,-.85),offset(r,Y,-.85),offset(s,Y,-.85))
        for a,b in ((p,q),(q,r),(r,s),(s,p)):
            g.quad("stone",a,b,offset(b,Y,-.85),offset(a,Y,-.85))
    else:
        thick=.77 if d.name in ("east_wall","lookout","duel","chapel","arena") else .68
        g.box(mat,(cx,y-thick*.5,cz),(w,thick,l))


def rampart(g,wall):
    a,b=wall.lo,wall.hi
    w=W[wall.kind]
    h=H[wall.kind]
    def p(t,dy):
        return wall.p(t,-w*.5,dy)
    for mid,width,thick,m in ((-.37,w+.05,.82,"wall"),(.081,w+.071,.19,"stone"),
                              (.42,w-.074,.61,"wall"),(.81,w,.135,"stone")):
        y=(mid*h/.92 if mid>0 else mid)
        g.beam(m,p(a,y),p(b,y),thick if mid<0 else thick*h/.92,width,
               front=(0,0,1) if wall.horizontal else (1,0,0))
    n=max(1,round((b-a)/1.32))
    for j in range(n):
        t=a+(b-a)*j/n
        u=a+(b-a)*(j+1)/n
        g.beam("stone",p(t+.006,h-.052),p(u-.006,h-.052),.14,w+.099,
               front=Z if wall.horizontal else (1,0,0))
        if wall.kind=="rail" and n>=2 and j%3==0:
            s=p(t+.16,h)
            g.box("stone",s,(w+.14,.29,w+.14),omit="b")
            g.box("iron",offset(s,Y,.181),(w+.087,.09,w+.087),omit="b")


def shell(g,wall,rng):
    if wall.kind in ("rail","stair","view"):
        rampart(g,wall)
        return
    if wall.kind in ("surf","ship","rope"):
        return
    lo,hi=wall.lo,wall.hi
    w,h=W[wall.kind],H[wall.kind]
    span=hi-lo
    y=max(wall.deck.height(*wall.xz(lo)),wall.deck.height(*wall.xz(hi)))
    x,z=wall.xz((lo+hi)*.5)
    base=-5
    # Tie the west passage and east cistern to their own vaults. Stone
    # extends down to the sea on all exterior faces.
    if wall.deck.name in ("relic_steps","reliquary","arena","chapel"):
        base=-2.5
    with g.frame((x,y,z),turn=face_yaw(wall.side)):
        g.box("wall",(0,(base+h)/2,-w*.5),(span,h-base,w),omit="b")
        for yy,ww,hh in ((.13,.14,.26),(.385,.09,.19),(.52,.145,.082),
                         (h-.36,.16,.19),(h-.108,.25,.24)):
            g.box("stone",(0,yy,-w*.5),(span+.046,hh,w+ww*2),omit="b")
        if wall.kind in ("vault","crypt"):
            return
        if wall.kind in ("keep","iron","pool") and span>2.6:
            count=max(1,round(span/1.76))
            step=span/count
            for j in range(count):
                x=(j+.5)*step-.5*span
                g.box("wall",(x,h+.55,-w*.49),(step*.59,1.14,w*.92),omit="b")
                g.box("stone",(x,h+1.17,-w*.49),(step*.61,.14,w*.98),omit="b")


def construction(g):
    rng=Random(89245)
    for name,decks in GROUPS:
        with g.section(name):
            for d in DECKS:
                if d.name in decks:
                    with g.shift(rng.random(),rng.random()):
                        floor(g,d,rng)
            for w in WALLS:
                if w.deck.name in decks:
                    with g.shift(rng.random(),0):
                        shell(g,w,rng)
    for side in (-1,1):
        with g.section("east_columns" if side>0 else "west_columns"):
            for x,y,z,r,h in PILLARS:
                if y>=20 or 1<x<16 or x*side<0:
                    continue
                pier(g,(x,y,z),6.04 if y==10 else h,r,order=2 if z<0 or x<0 else 1)
    with g.section("upper_columns"):
        for x,y,z,r,h in PILLARS:
            if y>=20:
                pier(g,(x,y,z),h,r,order=2)
    with g.section("gate_frames"):
        for xyz,yaw,span,h0,h1,depth,top,edge in (
            ((0,4,12),0,8,4.4,4.41,1.13,10.45,5.1),
            ((10,4,37),-pi*.5,6,4.32,3.8,1.16,9.43,4.2),
            # Recess the winch panels on the chapel side without moving
            # the leaf or exposing the gallery at the back of the jamb.
            ((0,23,-39.247),0,8,5.2,5.59,1.086,13,10.1),
        ):
            with g.frame(xyz,turn=yaw):
                gate_arch(g,span,h0,h1,width=.82,depth=depth,top=top,span=edge)
                for sign in (-1,1):
                    w=edge-span*.5-.82
                    if w>.01:
                        g.box("wall",(sign*(span*.5+.82+w*.5),h0*.5,0),(w,h0,depth),omit="tb")
        for x in (3.2,11.8):
            with g.frame((x,10,-8),turn=-pi*.5):
                gate_arch(g,6.1,3.8,3.67,width=.94,depth=.98,step=9)
                for sign in (-1,1):
                    pier(g,(sign*3.55,0,0),3.8,.59,order=2)
