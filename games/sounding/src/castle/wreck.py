"""The broken salvage ketch. Deck, hull, snapped mast and windward wreckage."""
from __future__ import annotations

from math import cos,sin,pi,tau
from random import Random

from castle.stonework import O,X,Y,Z,add,sub,mul,offset,lerp
from castle.gothic import chain,wheel
from castle.rigging import spar,canvas,line,lantern,bollard,barrel,crate
from castle.coast import puddle,block,grit


def hull(g,rng):
    for s in (-1,1):
        # The detached top strakes cant to port below the list.
        for j in range(12):
            q=j/11
            x=s*(3.52+1.31*q+.25*sin(q*pi))
            y=-1.05+q*3.01
            l=8.05-1.11*(1-q)
            z=102+rng.uniform(-.135,.145)
            g.box("oak" if j>6 else "bilge",(x,y,z),(.23,.274,2*l))
        for i in range(11):
            z=94.4+i*1.525+rng.uniform(-.08,.12)
            g.beam("bilge",(s*3.81,-.98,z),(s*4.98,1.08,z),.2,.19)
            g.beam("bilge",(s*4.98,1.08,z),(s*5.12,rng.uniform(1.81,2.92),z),.19,.18)
            if i%2==0:
                g.beam("iron",(s*4.14,-.94,z),(s*5.19,1.86,z),.079,.12)
            if i%3==2:
                g.pole("bronze",(s*4.9,1.34,z),(s*5.21,1.34,z),.16,sides=10)
        for y in (.22,1.69,1.91):
            g.box("iron",(s*(4.53+.27*y),y,102.12),(.23,.104,16.33))
        # Mismatched knees, smashed cap rail and a line taken back to the stern.
        for j in range(10):
            z=94.56+1.67*j
            ht=rng.uniform(.36,1.41)
            if j in (0,4,9):
                ht=1.46
            g.beam("oak",(s*4.68,1.95,z),(s*(4.79+ht*.12),2+ht,z),.23,.245)
            g.box("iron",(s*4.67,2.06,z),(.36,.14,.41),omit="b")
            if j in (0,4,9):
                g.lathe("bronze",(s*4.96,3.43,z),[(-.064,.197),(.042,.183),(.128,.047)],sides=7)
            if j<9 and j not in (2,6):
                g.beam("oak",(s*4.75,2.36,z),(s*4.78,2.4,z+1.67),.15,.137,front=Y)
            if j in (0,4):
                z2=94.56+(4 if j==0 else 9)*1.67
                line(g,(s*4.93,3.31,z),(s*4.93,3.31,z2),.055,sag=.57)
        for z in (95.1,100.51,108.1):
            g.box("bilge",(s*4.56,2.064,z),(.66,.121,.85),omit="b")
            bollard(g,(s*4.56,2.128,z),r=.184,h=.67)
        for i in range(14):
            z=94.05+rng.uniform(-.21,.35)
            x=s*rng.uniform(2.68,4.7)
            g.beam("bilge",(x,2,z),(x+rng.uniform(-.3,.24),rng.uniform(1.68,2.88),z-rng.uniform(.21,1.53)),rng.uniform(.09,.27),.13)
        for z in (90.24,93.93):
            y=(z-88)/3
            spar(g,(s*2.42,-.49,z),(s*2.42,y+.84,z),.149,bindings=(.23,.92))
        line(g,(s*2.42,1.54,90.24),(s*2.42,2.68,93.93),.052,sag=.28)
        line(g,(s*2.42,2.62,93.93),(s*4.88,3.31,94.56),.05,sag=.21)
        line(g,(s*2.42,1.57,90.24),(s*2.61,.15,87.89),.04,sag=.18)
        for z in ((88.25,89.33,90.43,91.49,92.55,93.64) if s>0 else ()):
            g.box("oak",(0,(z-88)/3+.038,z),(4.79,.084,.093),omit="b")
    for j in range(12):
        y=-1+j*.311
        g.box("bilge",(0,y,109.5+j*.06),(7.7+j*.17,.32,.27))
    for x in (-4.2,-2.62,-.69,.75,2.68,4.29):
        g.beam("oak",(x,-.73,109.85),(x*1.088,3.24,110.6),.31,.27)
    g.box("oak",(0,2.93,110.14),(9.9,.26,.41))
    g.box("bronze",(0,2.88,109.9),(9.64,.073,.092))
    for x in (-3.82,3.82):
        g.beam("iron",(x,2.06,110.07),(x,4.37,110.27),.13,.14)
        lantern(g,(x,4.53,110.23),scale=1.32,light=3740,radius=6.9)
    with g.frame((0,2.76,109.77),turn=pi):
        wheel(g,O,.64,spokes=9,order=1)


def rig(g,rng):
    foot=(-4.91,.73,102.12)
    head=(-8.77,14.72,100.61)
    spar(g,foot,head,.411,r2=.26,bindings=(.094,.12,.19,.41,.69,.79,.92,.974),sides=12)
    a=(-14.6,13.27,101.33)
    b=(-2.33,10.96,101.16)
    spar(g,a,b,.194,r2=.158,bindings=(.015,.15,.46,.54,.97))
    canvas(g,rng,"sail",offset(a,Y,-.07),offset(b,Y,-.08),(-15.62,2.27,100.2),(-4.3,4.54,99.84),
           across=26,down=13,blow=1.62,scallop=.49,shred=.51,holes=.11,gust=(5,3,.196,.31))
    for j in range(13):
        t=(j+.5)/13
        clew=lerp(a,b,t)
        # Tight lashings at the sail head keep its fixed selvage on the spar.
        g.pole("line",lerp(a,b,t-.0031),lerp(a,b,t+.0031),.213-.032*t,sides=8)
        g.beam("line",add(clew,(0,0,.142)),add(clew,(0,-.353,.016)),.041)
        g.beam("line",add(clew,(0,0,-.142)),add(clew,(0,-.353,.016)),.038)
    line(g,head,a,.057,sag=.23)
    line(g,head,b,.062,sag=.33)
    line(g,head,(-4.63,2.68,95.1),.064,sag=.43)
    line(g,head,(-4.77,3.18,109.54),.073,sag=.85)
    line(g,(-5.91,4.89,101.67),(-4.62,2.61,95.1),.047,sag=.48)
    line(g,b,(-4.89,3.27,94.61),.038,sag=.7)
    line(g,b,(-3.31,6.98,100.57),.048,sag=.09)
    lantern(g,(-3.31,6.38,100.57),scale=1.19,light=3970,radius=7.6)
    for j in range(5):
        d=j*.14
        spar(g,add(head,(d-.42,-.35,d)),add(head,(d-.37,rng.uniform(.13,1.36),d-.26)),.103,r2=.017,sides=4)
    # Broken starboard mast laid across a reef.
    a,b=(4.86,1.23,105.87),(7.63,8.52,105.76)
    spar(g,a,b,.28,r2=.21,bindings=(.16,.22,.52,.76,.93))
    c,d=(4.91,3.26,104.93),(16.21,.87,94.26)
    spar(g,c,d,.278,r2=.21,bindings=(.12,.47,.74,.96))
    line(g,(4.95,3.31,94.51),b,.061,sag=.74)
    line(g,b,d,.05,sag=.72)
    line(g,b,(4.91,3.36,109.57),.071,sag=.24)
    line(g,b,(6.6,2.4,101.25),.037,sag=.48)
    canvas(g,rng,"linen",b,(14.83,1.74,95.55),(5.16,1.11,105.26),(13.51,.12,94.42),
           across=16,down=8,blow=1.13,scallop=.98,shred=.37,holes=.09,gust=(2,2,.119,3.8))
    # Ratlines below the surviving shroud.
    a,b,c=(5.28,1.39,96.32),(7.58,8.01,105.69),(5.23,1.25,100.63)
    for p in (a,c):
        spar(g,p,b,.043,m="line",sides=5)
    for j in range(14):
        t=(j+.6)*.054
        spar(g,lerp(a,b,t),lerp(c,b,t),.025,m="line",sides=4)


def salvage(g,rng):
    # Flush gratings and spalled deck planks guide the eye to the shore.
    for x,z,w,d in ((1.51,98.4,1.99,2.01),(-2.51,106.27,1.87,1.61)):
        g.box("bilge",(x,2.016,z),(w,.042,d),omit="b")
        for s in (-1,1):
            g.box("iron",(x+s*w*.5,2.062,z),(.099,.082,d+.051),omit="b")
            g.box("iron",(x,2.064,z+s*d*.5),(w,.091,.11),omit="b")
        for j in range(10):
            g.box("iron",(x+w*((j+.5)/10-.5),2.053,z),(.047,.063,d),omit="b")
        for j in range(4):
            g.box("oak",(x,2.058,z+d*((j+.5)/4-.5)),(w,.051,.041),omit="b")
    chain(g,(-4.58,2.66,100.34),(-3.88,2.13,101.12),.111,style=2,sag=.082)
    chain(g,(-3.88,2.13,101.12),(-2.3,2.12,102.04),.117,style=2,sag=.01)
    chain(g,(-2.3,2.12,102.04),(-1.72,2.12,103.14),.117,style=2,sag=.01)
    for i in range(4):
        t=i*.044
        with g.frame((3.72,2.038+i*.022,102.68),axes=(X,(0,0,-1),Y)):
            g.ring("line",(t,.04*sin(i),0),.64-.068*i,.062,.047,steps=17)
    for i in range(49):
        x=rng.choice((-1,1))*rng.uniform(2.36,4.61)
        z=rng.uniform(94.6,109.44)
        w=rng.uniform(.03,.111)
        g.beam(rng.choice(("bilge","oak")),(x,2.03,z),(x+rng.uniform(-.22,.28),2.041,z+rng.uniform(.13,1.15)),w,.048,front=Y)
    for s in (-1,1):
        for j in range(7):
            z=95.3+j*2.31
            for k in range(6):
                x=s*(2.45+k*.33)
                g.pole("iron",(x,2,z),(x,2.029,z),.024,sides=5)
    for x,z in ((-5.31,98.27),(-4.89,97.72),(5.01,106.71),(5.05,107.82)):
        barrel(g,(x,1.98,z),r=.39,h=.95)
    crate(g,(-4.23,2,109.53),.97,turn=.18)
    crate(g,(-3.15,2,109.56),.78,turn=-.23)
    barrel(g,(-4.14,2.95,109.44),h=.73,r=.31)
    for x in (-3.91,3.89):
        g.box("oak",(x,2.12,94.37),(.45,.24,.46))
        lantern(g,(x,2.58,94.37),scale=.99,light=3820,radius=6.71)


def flotsam(g,rng):
    # Part of the other half of the ketch lies between the tidemarks, with
    # fish-bone ribs and a torn banner visible both from the beach and above.
    for sign in (-1,1):
        with g.frame((sign*17.82,.38,84.33 if sign<0 else 81.51),turn=-sign*.31):
            g.beam("bilge",(0,-1.3,-7),(0,.14,6),.47,.36)
            for i in range(8):
                z=i*1.33-4.5
                dx=rng.uniform(.61,1.81)*sign
                h=rng.uniform(1.43,4.6)
                g.beam("bilge",(0,-.8,z),(dx,.57,z-.26),.37,.32)
                g.beam("oak",(dx,.57,z-.26),(dx*1.2,h,z-.14),.31,.28)
                g.beam("iron",(dx*1.14,h-.51,z-.09),(dx*1.2,h-.22,z-.09),.33,.34)
            for i in range(5):
                g.beam("oak",(1.48*sign,.44+i*.27,-5.1),(1.72*sign,1.03+i*.27,rng.uniform(2.1,5.77)),.2,.28,front=X)
            spar(g,(0,-.48,-1),(sign*2.33,7.37,2),.21,bindings=(.18,.71,.93))
            canvas(g,rng,"linen",(sign*2.2,6.81,1.88),(sign*.14,2.64,-5.48),(sign*1.67,.43,2),
                   (sign*1.62,1.23,-4),blow=.72,shred=.47,holes=.14)
            line(g,(sign*2.25,7.32,2),(sign*.16,2.42,-5.52),.051,sag=.56)
    for x,z,k in ((-14.59,82.31,.73),(-14.61,81.27,.87),(14.64,71.34,.83),(14.41,70.54,.79),
                  (11.54,63.21,.77),(-8.14,63.21,.81)):
        crate(g,(x,-.13,z),k,turn=rng.uniform(-.7,.76))
    for x,z in ((-14.44,80.34),(14.11,72.22),(-11.74,63.41),(-11.03,63.42)):
        barrel(g,(x,-.24,z),r=.39,h=1.02)
    for s in (-1,1):
        for j in range(7):
            z=rng.uniform(90.12,106.4)
            x=s*rng.uniform(6.7,18.3)
            g.beam("bilge",(x,-.45,z),(x+rng.uniform(-1.8,1.5),-.42,z+rng.uniform(.38,2.69)),.26,.21,front=Y)


def build(g):
    rng=Random(344800)
    with g.section("ketch"):
        hull(g,rng)
        rig(g,rng)
        salvage(g,rng)
        flotsam(g,rng)
