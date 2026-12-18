"""Structural elements of Saltwake's hydraulic Gothic.

All openings face local +Z, all pillars rise from Y=0. Pointed arcs are pairs
of circles with a shared vertical spring line, so the profile stays tangent to
its jambs at every span. Orders are separate stone and bronze rolls.
"""
from __future__ import annotations

from math import sqrt,sin,cos,pi,tau,acos,atan2
from random import Random
from castle.stonework import O,X,Y,Z,add,sub,mul,offset,lerp,length,unit,cross


def arch_points(r,h,w,n):
    if h<r:
        return [(0. if i==n else -(r+w)*cos(.5*pi*i/n),(h+w)*sin(.5*pi*i/n)) for i in range(n+1)]
    c=(h*h-r*r)/(2*r)
    R=c+r+w
    a=acos(c/R)
    return [(0. if i==n else c-R*cos(a*i/n),R*sin(a*i/n)) for i in range(n+1)]


def band(g,m,r,h,w,z0,z1,*,steps=7,inset=0,backs=True,gaps=0):
    """Hollow pointed arch between inset and inset+w above the spring line."""
    a=arch_points(r,h,inset,steps)
    b=arch_points(r,h,inset+w,steps)
    def pair(line,i,z,sign):
        return sign*line[i][0],line[i][1],z
    for sign in (1,-1):
        for i in range(steps):
            ap=pair(a,i,z1,sign)
            bp=pair(b,i,z1,sign)
            cp=pair(b,i+1,z1,sign)
            dp=pair(a,i+1,z1,sign)
            if sign>0:
                ap,bp,cp,dp=dp,cp,bp,ap
            if gaps:
                k=gaps/length(sub(cp,bp))
                ap,bp,cp,dp=lerp(ap,dp,k),lerp(bp,cp,k),lerp(cp,bp,k),lerp(dp,ap,k)
            ep,fp,gp,hp=[offset(p,Z,z0-z1) for p in (ap,bp,cp,dp)]
            g.quad(m,ap,bp,cp,dp,normal=Z)
            if backs:
                g.quad(m,hp,gp,fp,ep,normal=(0,0,-1))
            g.quad(m,bp,fp,gp,cp)
            g.quad(m,ep,ap,dp,hp)
            if gaps:
                g.quad(m,ep,fp,bp,ap)
                g.quad(m,dp,cp,gp,hp)


def arch_fill(g,m,r,h,*,z=0,steps=6,uv=None):
    """Closed pointed face. Texture coordinates are planar across both arcs."""
    line=arch_points(r,h,0,steps)
    at=lambda p:(p[0],p[1],z)
    for i,pt in enumerate(line):
        if i==0:
            continue
        x,y=line[i-1]
        a,b=pt
        if i==steps:
            g.tri(m,(x,y,z),(-x,y,z),(0,b,z),normal=Z)
        else:
            g.quad(m,(x,y,z),(-x,y,z),(-a,b,z),(a,b,z),normal=Z)


def spandrels(g,m,r,h,w,top,z0,z1,*,steps=7,span=None):
    """Carry both sides of the arch up to a horizontal deck."""
    line=arch_points(r,h,w,steps)
    assert top>line[-1][1]+.005
    for sign in (1,-1):
        for i in range(steps):
            x,y=line[i]
            X1,Y1=line[i+1]
            x*=sign
            X1*=sign
            g.quad(m,(x,y,z1),(X1,Y1,z1),(X1,top,z1),(x,top,z1),flip=sign<0)
            g.quad(m,(x,top,z0),(X1,top,z0),(X1,Y1,z0),(x,y,z0),flip=sign<0)
        if span is not None and span>r+w+.001:
            wid=span-r-w
            g.box(m,(sign*(r+w+wid*.5),top*.5,(z0+z1)*.5),(wid,top,z1-z0),omit="bt")
    g.box(m,(0,top,(z0+z1)*.5),(2*(span or r+w),.046,z1-z0))


def pier(g,c,h,r,*,m="stone",sides=8,order=2):
    if order==0:
        g.lathe(m,c,[(0,r*1.14),(.21*r,r*1.14),(.57*r,r*.82),(h-.26*r,r*.75),(h,r*1.14)],
                sides=sides,spin=pi/sides,smooth=False)
        return
    with g.frame(c):
        k=min(r,h/6)
        g.box(m,(0,.21*k,0),(2*r,.42*k,2*r),omit="b")
        g.lathe(m,O,[(.42*k,1.05*r),(.52*k,1.05*r),(.63*k,.88*r),(.82*k,.88*r),
                     (.89*k,.77*r),(1.13*k,.75*r),(1.19*k,.8*r),(1.27*k,.8*r),
                     (1.34*k,.65*r),(h-1.42*k,.62*r),(h-1.31*k,.74*r),(h-1.18*k,.74*r),
                     (h-1.11*k,.68*r),(h-.42*k,1.04*r),(h-.29*k,1.04*r)],
                sides=sides,spin=pi/sides,smooth=False,cap=False)
        g.box(m,(0,h-.145*k,0),(2.14*r,.29*k,2.14*r),omit="t")
        if order>=2:
            for a in range(4):
                t=a*pi*.5
                dx,dz=.53*r*cos(t),.53*r*sin(t)
                g.lathe(m,(dx,0,dz),[(1.19*k,.27*r),(1.42*k,.22*r),(h-1.4*k,.21*r),(h-1.13*k,.26*r)],
                        sides=6,spin=pi/6,cap=False)
            for y in (1.3*k,h-1.24*k):
                g.lathe("bronze",(0,y,0),[(-.052*k,r*.82),(.052*k,r*.82)],
                        sides=sides,spin=pi/sides,smooth=False,cap=False)


def gate_arch(g,opening,spring,rise,*,width=.6,depth=1.15,step=9,top=None,
              span=None,order=2,stone="stone",wall="wall",piers=True):
    """Full pointed opening with recessed archivolts and a drafted keystone."""
    r=opening*.5
    k=width
    z=.5*depth
    for sign in (1,-1):
        x=sign*(r+.5*k)
        g.box(stone,(x,spring*.5,0),(k,spring,depth),omit="tb")
        if piers:
            pier(g,(sign*(r+.57*k),0,z*.94),spring,k*.54,m=stone,order=max(order-1,0))
            if order>1:
                pier(g,(sign*(r+.57*k),0,-z*.94),spring,k*.54,m=stone,order=1)
    with g.frame((0,spring,0)):
        band(g,stone,r,rise,k,-z,z,steps=step)
        if order>0:
            band(g,stone,r,rise,k*.79,-z-.105*k,z+.105*k,steps=step,inset=k*.11,gaps=.008)
            band(g,stone,r,rise,k*.22,-z-.23*k,z+.23*k,steps=step,inset=k*.34)
        if order>=2:
            band(g,"bronze",r,rise,.083*k,-z-.261*k,z+.261*k,steps=step,inset=.47*k)
            c=(rise*rise-r*r)/(2*r)
            peak=sqrt((r+c+k)**2-c*c)
            g.prism(stone,[(-.29*k,rise-.14*k),(.29*k,rise-.14*k),(.47*k,peak+.13*k),(-.47*k,peak+.13*k)],-z-.34*k,z+.34*k)
        if top is not None:
            spandrels(g,wall,r,rise,k,top-spring,-z,z,steps=step,span=span)


def lancet(g,c,r,height,*,fill="black",trim="stone",frame=.15,depth=.12,
           order=1,light=None):
    """Blind relief, deeply splayed window, or luminous slit."""
    rise=min(height*.55,r*1.5)
    spring=height-rise
    with g.frame(c):
        if fill:
            g.quad(fill,(-r,0,0),(r,0,0),(r,spring,0),(-r,spring,0),normal=Z)
            with g.frame((0,spring,0)),g.shift(g.tex_origin[0],g.tex_origin[1]-spring/g.surfaces[fill].metres[1]):
                arch_fill(g,fill,r,rise,steps=4)
        if order:
            for sign in (1,-1):
                g.box(trim,(sign*(r+frame*.5),spring*.5,depth*.29),(frame,spring,depth),omit="btn")
            g.box(trim,(0,-frame*.27,depth*.39),(2.22*(r+frame),frame*.6,depth*1.51),omit="n")
            with g.frame((0,spring,0)):
                band(g,trim,r,rise,frame,-.13*depth,.9*depth,steps=4,backs=False)
        if order>=2:
            for sign in (-1,1):
                with g.frame((sign*r*.48,spring*.69,.046)):
                    band(g,trim,r*.46,r*.69,frame*.46,-.02,depth*.72,steps=3,backs=False)
            g.box(trim,(0,spring*.345,.03),(frame*.71,spring*.69,depth),omit="btn")
            g.ring(trim,(0,spring+rise*.17,.052),r*.363,frame*.5,depth,steps=14,back=False)
        if light:
            g.lamp((0,height*.53,.41),*light)


def wheel(g,c,r,*,m="bronze",core="iron",spokes=13,order=2,light=None):
    """Ora's fractured nimbus, with one missing sector near the foot."""
    with g.frame(c):
        a,b=-pi*.325,pi*1.325
        n=spokes*2+2
        g.ring(m,O,r,.112*r,.15*r,steps=n,start=a,end=b)
        if order>=1:
            g.ring(core,O,r*.823,.065*r,.113*r,steps=n,start=a+.09,end=b-.09)
            g.ring(m,(0,0,.081*r),r*1.008,.028*r,.037*r,steps=n,start=a,end=b)
        if order>=2:
            g.ring(core,(0,0,0),r*.64,.049*r,.09*r,steps=n,start=a+.19,end=b-.19)
            if light:
                g.ring(light,(0,0,.08*r),r*.96,.018*r,.031*r,steps=n,start=a,end=b)
        for i in range(spokes):
            t=a+(b-a)*i/(spokes-1)
            u,v=cos(t),sin(t)
            q=(u,v,0)
            reach=r*(1.16+(.19 if i%3==0 else .015))
            if i==0 or i==spokes-1:
                reach=r*1.08
            f=r*(.48 if order else .83)
            g.beam(m,mul(q,f),mul(q,reach),.055*r,.068*r)
            if order:
                g.pole(m,mul(q,reach-.01*r),mul(q,reach+.17*r),.066*r,r2=.005*r,sides=4,cap=False,smooth=False)
            if order>=2:
                p=mul(q,r)
                g.pole(core,p,offset(p,Z,.128*r),.049*r,sides=6)
                if i%3==0:
                    g.pole(m,mul(q,.52*r),mul(q,.36*r),.063*r,r2=.008*r,sides=4,cap=False,smooth=False)


def crown(g,c,r,h,*,m="slate",facets=8,filigree=False):
    """Folded roof with a broad skirt, narrow spire and distinct caps."""
    with g.frame(c):
        g.lathe("stone",O,[(-.08*r,r),(.07*r,r*1.08)],sides=facets,spin=pi/facets,smooth=False)
        g.lathe(m,O,[(0,r*1.12),(h*.17,r*.72),(h*.63,r*.29),(h,r*.044)],
                sides=facets,spin=pi/facets,smooth=False,cap=False)
        g.lathe("bronze",(0,h,0),[(-.04*r,.046*r),(.02*r,.077*r),(.16*r,.023*r),(.35*r,.012*r)],
                sides=6,cap=False)
        if filigree:
            for i in range(facets):
                a=(i+.5)*tau/facets
                d=cos(a),0,sin(a)
                for j,k,h0,h1 in ((1.12,.72,0,.17),(.72,.29,.17,.63),(.29,.044,.63,1.)):
                    g.beam("iron",offset(mul(d,j*r),Y,h*h0),offset(mul(d,k*r),Y,h*h1),r*.034)


def tower(g,c,r,h,*,spire=0,sides=10,detail=2,stone="wall",lit=False,fluted=True):
    """Multistage watchtower with a corbel table, loop lights and finials."""
    with g.frame(c):
        k=min(.13*h,.37*r)
        spin=pi/sides
        g.lathe(stone,O,[(0,r*1.16),(h*.096,r*1.03),(h*.28,r),(h-k*1.9,r*.925),
                         (h-k*1.16,r*.925),(h-k*.84,r*1.043),(h,r*1.043)],
                sides=sides,spin=spin,smooth=False)
        ratios=[.34,.66] if h>r*4.8 else [.51]
        for q in ratios+[None]:
            rr=(1.03-.11*q)*r if q else 1.083*r
            y=h*q if q else h-.05*k
            g.lathe("stone",(0,y,0),[(-k*.31,rr*.962),(-k*.1,rr),(0,rr),(.065*k,rr*.983)],
                    sides=sides,spin=spin,smooth=False,cap=False)
        face=cos(pi/sides)
        chord=2*r*sin(pi/sides)
        for i in range(sides):
            angle=tau*i/sides+(pi*.5)%(tau/sides)
            with g.frame(turn=angle):
                if detail:
                    # Slightly offset from the tapered shaft to avoid coplanar faces.
                    loop_r=.14*chord
                    ht=min(2.38*chord,.221*h)
                    bottom=h-1.53*k-ht
                    with g.frame((0,bottom,.974*r*face)):
                        lancet(g,O,loop_r,ht,fill="lit_pane" if lit and i%3==0 else "black",
                               frame=.099*chord,depth=.089*r,order=1 if detail>=2 else 0)
                    if detail>=2 and h>4.5*r:
                        lancet(g,(0,.375*h,1.007*r*face),.1*chord,ht*.78,
                               fill="lit_pane" if lit and i%4==1 else "black",order=0)
                    g.box("stone",(0,h-k*1.11,r*face),(.37*chord,k*.61,.23*r),omit="n")
                    if not spire:
                        g.box(stone,(0,h+.25*chord,r*face),(.54*chord,.53*chord,r*.25),omit="b")
            if fluted:
                with g.frame(turn=angle+spin):
                    g.beam(stone,(0,h*.105,r*1.01),(0,h-1.01*k,r*.928),chord*.15,.14*r)
        if spire:
            crown(g,(0,h,0),1.04*r,spire,facets=sides,filigree=detail>=2)


def chain(g,a,b,width,*,m="iron",sag=0,style=1):
    """Cable with woven links. style 0 reserves a silhouette for distant runs."""
    n=max(1,int(length(sub(b,a))/(width*(2.33 if style else 9))))
    def p(i):
        t=i/n
        return offset(lerp(a,b,t),Y,-4*t*(1-t)*sag)
    for i in range(n):
        start,end=p(i),p(i+1)
        if style==0:
            g.pole(m,start,end,width*.45,sides=5,cap=False,smooth=False)
            continue
        dy=unit(sub(end,start))
        dz=Z if abs(dy[2])<.87 else X
        dx=unit(cross(dy,dz))
        dz=cross(dx,dy)
        if i%2:
            dx,dz=dz,mul(dx,-1)
        h=length(sub(end,start))*.56
        with g.frame(lerp(start,end),axes=(dx,dy,dz)):
            if style>=2:
                r=width*.46
                k=h-r+.19*width
                for sign in (-1,1):
                    g.box(m,(sign*r,0,0),(width*.29,2*k,width*.29),omit="tb")
                g.ring(m,(0,k,0),r,.29*width,.29*width,steps=4,start=0,end=pi)
                g.ring(m,(0,-k,0),r,.29*width,.29*width,steps=4,start=pi,end=tau)
            else:
                g.box(m,(0,0,0),(width,2*h,width*.48),omit="tb" if width<.125 else "")
