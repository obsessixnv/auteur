"""The last gate. Nave, keeper's gallery, side sluices and a visible tide mark."""
from __future__ import annotations

from random import Random
from math import pi,tau,cos,sin
from castle.plan import BY_NAME,PLACES,MOTION
from castle.stonework import X,Y,Z,O,offset
from castle.gothic import wheel,band,chain,tower,crown,pier,gate_arch,lancet
from castle.ornament import compass,channel,cascade,ribbed_vault
from castle.glass import rose,project
from castle.rigging import lantern,spar,canvas,line
from castle.instruments import hearth,CYAN,AMBER
from castle.coast import puddle,grit


def gallery(g,rng):
    # Both high arcades use the same end frames but face different water.
    with g.section("high_glass"):
        for s in (-1,1):
            with g.frame((s*12.98,23,-52),turn=-s*pi*.5):
                for i,x in enumerate((-7,0,7)):
                    with g.frame((x,0,0)):
                        lancet(g,(0,5.71,.1),2.72,10.05,fill="black",trim="stone",frame=.4,depth=.41,order=2)
                        hue=("azure" if i!=1 else "opal") if s>0 else ("amber" if i!=1 else "lumen")
                        rose(g,(0,11.06,.4),2.24,hue,order=1)
                        for j in range(3):
                            lancet(g,((j-1)*1.13,6.42,.321),.39,2.1,fill="window",trim="iron",frame=.119,depth=.17,order=1)
                        for h in (5.42,15.92):
                            g.box("stone",(0,h,.17),(6.92,.29,.74))
                            g.box("bronze",(0,h+.191,.34),(6.89,.068,.36))
                for x in (-10.5,-3.5,3.5,10.5):
                    pier(g,(x,0,-.46),7.2,.69,order=1)
                    pier(g,(x,7.19,.06),8.83,.56,order=1)
                    g.box("stone",(x,4.24,-.41),(1.34,8.48,1.1))
                    lantern(g,(x,3.72,.26),scale=1.38,blue=s>0,light=14800 if abs(x)<6 else 0,radius=8.25,bracket=0.246)
                    g.beam("bronze",(x,3.1,-.16),(x,3.49,.27),.086)
                    chain(g,(x,4.22,.26),(x,5.4,.31),.057,sag=.014)
                for x in (-7.25,7.25):
                    lancet(g,(x,1.05,.021),1.26,3.72,fill="black",trim="stone",frame=.28,depth=.27)
                    for dx in (-.96,-.48,0,.48,.96):
                        g.box("iron",(x+dx,2.57,.087),(.099,3.05,.11))
                for y in (1.1,1.39):
                    g.box("bronze",(0,y,.019),(24,.039,.12))
        # Two long raking shafts whose apertures coincide with the side roses.
        project(g,(-12.34,34.06,-52),(1,-.735,.23),(6.8,6.8),22,2.06,.018,"lumen")
        project(g,(12.34,34.06,-45),(-1,-.78,-.34),(6.1,6.1),21,1.86,.014,"azure")
        project(g,(-12.34,34.06,-59),(1,-.72,.036),(6.2,6.2),21,1.64,.018,"amber")
    with g.section("vaulted_heart"):
        g.box("wall",(0,41.96,-52),(27,.78,27))
        for z in (-63,-52,-41):
            with g.frame((0,31.8,z)):
                band(g,"stone",11,8.76,.79,-.52,.52,steps=13)
                band(g,"bronze",10.88,8.64,.13,-.31,.31,steps=11)
        for s in (-1,1):
            with g.frame((11*s,31.8,-52),turn=pi*.5):
                band(g,"stone",11,8.49,.73,-.51,.51,steps=12)
        for sx in (-1,1):
            for sz in (-1,1):
                g.beam("stone",(11*sx,34,-52+11*sz),(0,41,-52),.58,.59)
                for y in (24.2,26.8,30.95,31.32,36.57):
                    g.lathe("bronze",(11*sx,y,-52+11*sz),[(0,1.244),(.159,1.214)],sides=8)
        # Big links carried up into the darkness above Ora's head.
        for s in (-1,1):
            chain(g,(s*9.72,38,-62.41),(s*10.51,30.24,-41.41),.18,sag=3.14)
            chain(g,(s*6,39.61,-41.4),(s*2.54,34,-52),.17,sag=.68)
            chain(g,(s*6,39.61,-62.7),(s*2.54,34,-52),.17,sag=.68)
        with g.frame((0,34.07,-52),axes=(X,(0,0,-1),Y)):
            g.ring("iron",O,2.55,.19,.34,steps=32)
            g.ring("bronze",(0,0,-.14),2.61,.12,.17,steps=32)
        for i in range(12):
            t=tau*i/12
            lantern(g,(2.56*cos(t),33.53,-52+2.56*sin(t)),scale=1.09,blue=i%4==0)
        g.lamp((0,32.71,-52),(1,.81,.56),65700,13.4,bulb=.026)
        g.lamp((0,34.02,-52),(.41,.69,.83),18300,10.72,bulb=.009)
        # Back of the arena portcullis and a restrained viewing gallery.
        with g.frame((0,23,-39.8),turn=pi):
            g.box("wall",(0,15.1,-.66),(24.5,6.21,1.4))
            for s in (-1,1):
                for j in range(2):
                    x=s*(5.6+2.31*j)
                    lancet(g,(x,1.92,.056),.79,7.19,fill="black",frame=.21,depth=.24,order=2)
                    lantern(g,(x,3.6,.41),scale=.99,blue=True,bracket=0.48)
            rose(g,(0,14.32,.19),2.77,"lumen",order=1)
            g.box("stone",(0,11.87,.074),(21,.34,.58))


def sea_door(g,rng):
    with g.section("last_lock"):
        # A separate façade receives the great sluice leaf when raised. Its
        # lower edge clears the crest by a few centimetres when closed.
        with g.frame((0,23,-64.11)):
            g.box("wall",(0,13.24,.16),(23.1,10.35,.72))
            g.box("stone",(0,8.13,.37),(12.48,.53,.74))
            g.box("bronze",(0,7.94,.53),(12.35,.101,.48))
            for s in (-1,1):
                x=s*5.91
                g.box("wall",(x,4.07,-.32),(.68,8.17,.92))
                g.box("iron",(x,4.07,.23),(.5,8.17,.41))
                g.box("bronze",(x,4.13,.463),(.13,8.06,.118))
                for i in range(5):
                    g.box("bronze",(x,1.29+i*1.52,.312),(.821,.16,.42))
                pier(g,(s*6.66,0,-.44),8.16,.78)
                with g.frame((s*8.34,0,-.38)):
                    lancet(g,(0,1.55,0),1.01,6.07,frame=.29,depth=.53,order=2)
                    lancet(g,(0,9.24,1.05),1.25,6.11,frame=.26,depth=.41,order=2)
                    lantern(g,(0,3.17,.537),scale=1.87,blue=s<0,light=19640,radius=7.65,bracket=0.652)
            with g.frame((0,8.39,.614)):
                band(g,"stone",5.66,9.26,.59,-.34,.4,steps=10)
                band(g,"bronze",5.42,8.94,.13,-.31,.42,steps=10)
            rose(g,(0,12.702,.76),3.89,"lumen",spokes=True,order=2)
            wheel(g,(0,12.702,1.32),2.21,order=2,spokes=15,light="wick")
        # Dense backwash uncovered only when the leaf is pulled skyward.
        with g.frame((0,23,-64.84)):
            cascade(g,O,9.36,7.89,m="gate_surge",lip=.216,section=26)
            for x in (-4.74,-2.61,0,2.61,4.74):
                g.box("iron",(x,4.07,.137),(.121,8.1,.19))
            for y in (1.15,3.41,6.28):
                g.box("iron",(0,y,.15),(10.4,.14,.23))
        project(g,(0,35.6,-62.23),(0,-.76,1),(8.9,8.9),21.1,1.91,.013,"lumen")
    with g.section("gate_swell",body=10054,origin=(0,22.58,-62.96)):
        for i in range(13):
            x=-4.53+i*.76
            puddle(g,rng,(x,22.58+i*.001,-63.58),rng.uniform(.61,1.26),rng.uniform(.54,1.76),material="surf")


def vents(g,rng):
    for sign,body in ((-1,10051),(1,10052)):
        with g.section("spill_cover",body=body,origin=(12.41*sign,23,-52)):
            for z in (-47,-57):
                with g.frame((12.41*sign,23,z),turn=-sign*pi*.5):
                    g.box("iron",(0,2.09,0),(2.81,4.22,.234))
                    for y in (.16,.81,1.47,2.13,2.79,3.45,4.1):
                        g.box("bronze",(0,y,.1),(2.81,.079,.13))
                    for x in (-1.083,1.083):
                        g.box("iron",(x,2.104,.142),(.17,4.174,.161))
                    wheel(g,(0,2.41,.23),.661,spokes=9,order=1)
    with g.section("spillways"):
        for sign in (-1,1):
            for z in (-47,-57):
                with g.frame((13*sign,23,z),turn=-sign*pi*.5):
                    g.box("black",(0,2.08,.111),(2.77,4.31,.11))
                    cascade(g,(0,0,.187),2.07,3.81,m="gate_surge",lip=.137)
                    for x in (-1.51,1.51):
                        g.box("stone",(x,2.38,.21),(.28,4.76,.941))
                        g.box("iron",(x,2.17,.7),(.214,4.34,.121))
                    g.box("stone",(0,4.81,.41),(3.8,.77,1.04))
                    g.box("bronze",(0,4.43,.731),(3.58,.144,.51))
    with g.section("foaming_vents",body=10053,origin=(0,22.709,-52)):
        for sign in (-1,1):
            for z in (-47,-57):
                for i in range(5):
                    x=sign*(12.42-rng.uniform(0,.61))
                    puddle(g,rng,(x,22.697+i*.002,z+rng.uniform(-.72,.72)),rng.uniform(.63,1.274),rng.uniform(.7,1.3),material="surf")


def paving(g,rng):
    with g.section("tide_dial"):
        compass(g,(0,23.008,-52),8.136,points=36)
        for s in (-1,1):
            channel(g,(10.03*s,23,-52),18.74,.56,slots=76)
            channel(g,(0,23,-52+s*10.08),18.74,.56,turn=pi*.5,slots=76)
            for t in (-1,1):
                compass(g,(7.827*s,23.004,-52+t*7.827),1.164,points=12,order=1)
            for i in range(9):
                x=(i-4)*1.19
                g.box("bronze",(x,23.013,-52+s*11.37),(.057,.025,1.91),omit="b")
        for _ in range(130):
            x=rng.choice((-1,1))*rng.uniform(10.49,12.8)
            z=rng.uniform(-64,-40)
            grit(g,rng,"stone",(x,23.018,z),rng.uniform(.044,.17))


def build(g):
    rng=Random(5501)
    paving(g,rng)
    gallery(g,rng)
    sea_door(g,rng)
    vents(g,rng)
