"""Both resting chapels, the reliquary, votive lights and weathered fabric."""
from __future__ import annotations

from random import Random
from math import pi,tau,sin,cos
from castle.stonework import O,Y,X,Z,add,sub,mul,offset
from castle.gothic import wheel,gate_arch,pier,tower,crown,chain,band,lancet
from castle.ornament import compass,channel,cascade,ribbed_vault
from castle.rigging import canvas,lantern,line,spar
from castle.coast import puddle,block,grit
from castle.glass import rose,project
from castle.instruments import AMBER,CYAN


def candles(g,p,rng,n=5,spread=.46,s=1,m="white",*,light=0):
    """Thin bundles of oath candles, occasional wax drips and one shared glow."""
    for i in range(n):
        t=tau*(i+rng.random()*.54)/n
        x=spread*rng.uniform(.25,.91)*cos(t)
        z=spread*rng.uniform(.16,.76)*sin(t)
        h=rng.uniform(.08,.51)*s
        r=rng.uniform(.028,.059)*s
        c=add(p,(x,0,z))
        g.lathe(m,c,[(0,r),(h,r*.89)],sides=6,smooth=False)
        g.lathe("wick",offset(c,Y,h),[(0,r*.26),(.02*s,r*.52),(.092*s,r*.049)],sides=5,cap=False)
        if i%2==0:
            g.pole(m,add(c,(r*.8,h-.014,0)),add(c,(r*.91,h*.55,0)),r*.226,
                   sides=4,r2=r*.21,cap=False)
    if light:
        g.lamp(add(p,(0,.38*s,0)),AMBER,light,4.1,bulb=.013,emission=(3,.91,.26))


def pennant(g,rng,c,width,height,*,m="sail",turn=0,slant=0,shred=.32,gust=None):
    with g.frame(c,turn=turn):
        w=width*.5
        a=(-w,0,0)
        b=(w,slant,0)
        spar(g,(-w-.151,0,0),(w+.151,slant,0),min(.071,.061*w),m="iron",sides=6)
        for x in (-w,w):
            k=.26*(x/w+1)
            g.pole("bronze",(x-.086,slant*k*1.92,0),(x+.086,slant*k*1.92,0),.089,sides=7)
        canvas(g,rng,m,a,b,(-w*.86,-height,.071),(w*.95,-height*.961,.14),
               across=10,down=9,blow=.19*width,scallop=.215,shred=shred,holes=.019,gust=gust)
        for s in (-1,1):
            line(g,(s*w,slant if s==1 else 0,0),(s*w,.61,-.37),.023,sag=.036,segments=3)


def anchor(g,c,h,*,m="iron"):
    """Mariner's funerary anchor set into the shrines and carved pediments."""
    with g.frame(c):
        g.beam(m,(0,.046*h,0),(0,.803*h,0),.051*h)
        g.beam("bronze",(-.251*h,.661*h,0),(.251*h,.661*h,0),.068*h)
        g.ring(m,(0,.88*h,0),.09*h,.034*h,.049*h,steps=14)
        g.ring(m,(0,.469*h,0),.429*h,.047*h,.047*h,steps=11,start=pi*1.165,end=pi*1.835)
        for s in (-1,1):
            shape=[(.273*h,.259*h),(.387*h,.178*h),(.424*h,.387*h)]
            g.prism(m,[(x*s,y) for x,y in (shape if s>0 else reversed(shape))],-.041*h,.041*h)
            g.pole("bronze",(s*.224*h,.662*h,-.036*h),(s*.224*h,.662*h,.057*h),.039*h,sides=6)


def high(g,rng):
    # The inward gate is followed by a low vaulted chamber with votive stalls.
    with g.section("high_chapel"):
        ribbed_vault(g,(0,28.16,-29),19.6,20.36,5.21,bands=4)
        g.box("wall",(0,34.02,-29),(20.74,.72,20.61))
        for s in (-1,1):
            with g.frame((s*9.96,23,-29),turn=-s*pi*.5):
                for x in (-6.77,-2.27,2.27,6.77):
                    lancet(g,(x,.78,.024),1.711,5.28,fill="votive",trim="shell",frame=.27,depth=.194,order=2)
                    rose(g,(x,4.01,.213),.873,"amber" if s<0 else "lumen",order=1,spokes=False)
                    anchor(g,(x,1.08,.187),1.94,m="patina")
                for x in (-4.51,0,4.51):
                    pier(g,(x,0,-.17),5.31,.422,order=1)
                    lantern(g,(x,3.54,.369),scale=1.09,blue=s>0,light=11690 if x==0 else 0,bracket=0.513)
                for x in (-6.66,-3.18,1.45,7.36):
                    candles(g,(x,.22,.077),rng,n=4,s=1.32)
        # Recessed west and east silhouette windows in the approach from the sea.
        with g.frame((-2,23,-18.68)):
            gate_arch(g,6,3.62,4.99,width=.68,depth=1.13,step=9,order=2,top=10.72,span=4.4)
            for s in (-1,1):
                g.box("wall",(s*3.93,1.89,0),(.61,3.77,1.14))
            g.box("stone",(2,10.87,-.25),(22.91,.54,1.95))
            g.box("wall",(2,13.41,-.839),(21.72,4.81,1.477))
            g.prism("ashlar",[(-8.88,15.72),(12.88,15.72),(2,23.14)],-2.59,-.121)
            for s in (-1,1):
                g.beam("stone",(2+s*11.88,15.28,0),(2,23.51,0),.81,.98)
                g.beam("bronze",(2+s*11.89,15.39,.54),(2,23.66,.56),.083,.116)
            rose(g,(2,15.648,.211),3.29,"opal",order=2)
            wheel(g,(2,15.648,.581),1.59,spokes=11,order=1)
            for x in (-6.95,6.87,10.1):
                lancet(g,(x,2.51,.819),.8,5.78,fill="votive",trim="shell",frame=.253,depth=.27,order=2)
                lantern(g,(x,4.31,1.13),scale=1.37,light=7890,radius=6.9,bracket=0.44)
                anchor(g,(x,2.601,1.022),1.17,m="patina")
                g.box("stone",(x,2.33,.928),(2.28,.19,.56))
            for s in (-1,1):
                pier(g,(s*4.77,0,.68),10.57,.534,order=2)
                pennant(g,rng,(s*4.77,9.43,1.68),1.63,6.81,m="sail",shred=.22,gust=(1,3,.177,2.1+s))
                g.beam("bronze",(s*5.11,4.641,.653),(s*4.77,5.38,1.56),.117)
                chain(g,(s*5.1,9.78,.76),(s*4.84,5.51,1.39),.057,sag=.093)
        for s in (-1,1):
            tower(g,(s*12.33,-4,-20.71),2.16,42.29,spire=11.2,sides=8,detail=2,lit=True)
            tower(g,(s*7.61,33.92,-20.81),1.23,7.82,spire=6.36,sides=7,detail=1)
            g.beam("slate",(s*11.66,38.39,-28.21),(0,46.72,-28.21),.55,20.02)
        rose(g,(0,31.72,-37.911),.85,"amber",order=1)
        project(g,(8.97,27.52,-28.9),(-1,-.38,-.2),(3.8,4.7),15.9,1.46,.019,"lumen")
    with g.section("chapel_floor"):
        compass(g,(-1.32,23.008,-28.36),4.79,points=24,order=2)
        for s in (-1,1):
            channel(g,(-1.41+s*4.094,23,-29.03),18.21,width=.141,m="bronze",wet=False)
        for p in ((-8.51,23,-31.79),(-7.64,23,-33.28),(-6.76,23,-33.42),(-7.7,23,-30.73)):
            candles(g,p,rng,n=6,s=1.26)
        for z in (-35.26,-33.61,-26.44,-24.12):
            candles(g,(9.61,23,z),rng,n=5)
        for x in (-3.81,3.83):
            lantern(g,(x,26.61,-37.67),scale=1.35,light=13800,radius=8.12,bracket=1.33)


def reliquary(g,rng):
    with g.section("crypt"):
        # Low ribbed crypt with an inner ring of carved drowning anchors.
        with g.frame((-27,1,69),turn=pi*.5):
            ribbed_vault(g,(0,3.94,0),17.57,14.61,2.43,bands=3)
            g.box("stone",(0,6.816,0),(18.71,.56,14.71))
            with g.frame((0,0,7.01)):
                gate_arch(g,6,2.72,3.06,width=.47,depth=.71,top=6.62,span=3.79,order=2)
            for x in (-7.15,-3.81,3.81,7.15):
                lancet(g,(x,.721,-6.86),1.13,4.32,frame=.197,depth=.21,order=2)
                anchor(g,(x,1.124,-6.659),2.11,m="bronze")
                lantern(g,(x,3.27,-6.427),scale=1.17,light=7401 if abs(x)>5 else 0,bracket=0.53)
            for s in (-1,1):
                for z in (-5.53,-1.96,1.91,5.38):
                    with g.frame((s*8.94,0,z),turn=-s*pi*.5):
                        lancet(g,(0,.77,.024),1.19,3.71,frame=.21,depth=.187,order=1)
                        anchor(g,(0,1.099,.19),1.88,m="bronze")
                        candles(g,(0,.31,.173),rng,n=4,s=1.24)
                for z in (-6.23,-2.39,2.39,6.23):
                    pier(g,(s*8.87,0,z),4.08,.39,order=1)
            rose(g,(0,4.46,-6.697),1.695,"amber",order=2)
            project(g,(-33.58,5.47,69),(1,-.51,0),(4.1,4.1),12.8,1.74,.027,"amber")
            g.box("wall",(0,6.411,10),(7.81,.57,6.44))
            ribbed_vault(g,(0,3.61,10.14),5.99,6.22,2.45,bands=2)
            with g.frame((0,-1,13.07)):
                gate_arch(g,6.11,3.93,3.46,width=.59,depth=.86,step=8,top=8.81,span=3.89)
                for sign in (-1,1):
                    lantern(g,(sign*3.48,2.82,.9),scale=1.4,light=14300,radius=7.14,bracket=0.61)
                    g.beam("bronze",(sign*3.46,2.11,.41),(sign*3.45,2.57,.89),.079)
                wheel(g,(0,8.115,.568),.77,spokes=9,order=1,light="wick")
        compass(g,(-28.5,1.009,69),3.779,points=18,order=1)
        for j in range(7):
            a=(-.47+j/6*.94)*pi
            candles(g,(-30.1-1.6*cos(a),1,69+2.01*sin(a)),rng,n=6,s=1.17)
        for s in (-1,1):
            channel(g,(-27.71,1,69+s*4.91),10.46,.27,turn=pi*.5,slots=36)
        for _ in range(75):
            z=rng.uniform(60.3,77.7)
            x=rng.choice((-33.6,-20.4))+rng.uniform(-.24,.19)
            grit(g,rng,"stone",(x,1.01,z),rng.uniform(.041,.153))
    with g.section("relic_roof"):
        for s in (-1,1):
            x=-27+s*6.37
            tower(g,(x,-3,79.8),1.95,13.16 if s>0 else 16.61,spire=6.1 if s>0 else 0,sides=8,detail=1,lit=True)
            g.beam("slate",(-27+s*8.41,7.36,69),(-27,13.83,69),.51,20.26)
            g.beam("stone",(-27+s*8.31,7.47,79.18),(-27,13.77,79.18),.566,.744)
        with g.frame((-27,7.36,69)):
            g.prism("wall",[(-7.99,0),(7.99,0),(0,6.48)],-9.85,9.76)
        rose(g,(-27,10.07,79.21),1.61,"amber",order=1)
        for x in (-30.7,-27,-23.3):
            lancet(g,(x,2.91,79.16),.94,3.94,frame=.219,depth=.18,order=2)
        for z in (62.84,74.77):
            with g.frame((-18.96,0,z),turn=pi*.5):
                lancet(g,(0,1.76,.08),1.11,4.194,frame=.33,depth=.31,order=2)


def build(g):
    rng=Random(89234)
    high(g,rng)
    reliquary(g,rng)
