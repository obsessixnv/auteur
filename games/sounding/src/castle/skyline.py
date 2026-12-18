"""Castle elevation, read from sea to shore.

The cross-sections of the lookout, court, high bridge and chapel leave a slot
of sky for the counterweight frame above the final sluice. A belt of smaller
roofs reveals how high the ascent really is.
"""
from __future__ import annotations

from math import cos,sin,pi,tau
from random import Random

from castle.stonework import O,Y,Z,add,sub,mul,offset
from castle.gothic import tower,chain,crown,gate_arch,pier,wheel,lancet,band


def belfry(g):
    # The great counterweight and twin open capstans. Kept in their own
    # batches because the tops stand well over a hundred metres above sea level.
    with g.section("counterweight"):
        with g.frame((0,100.9,-51.5)):
            wheel(g,O,14.61,m="bronze",core="iron",spokes=19,order=2,light="wick")
            for s in (-1,1):
                g.beam("iron",(s*19,-24,-.9),(s*16,-2,-.9),1.6,1.3)
                g.beam("bronze",(s*19,-24,.66),(s*16,-2,.66),.48,.57)
                g.lathe("bronze",(s*16,0,0),[(-4,1.3),(-3.1,1.74),(3.1,1.74),(4,1.3)],sides=8)
                chain(g,(s*20,13,0),(s*12,6,0),.61,m="iron",sag=.8,style=1)
                chain(g,(s*9,-11.55,0),(s*2,-43,-1),.47,sag=2.1,style=1)
                chain(g,(s*17,-2.5,0),(s*12,-36,-4),.25,sag=1.6,style=0)
            g.lathe("iron",(0,-50,0),[(0,2.4),(31,1.3),(39,.12)],sides=8,smooth=False)
        for s in (-1,1):
            with g.frame((s*21,63.5,-54)):
                g.box("ashlar",(0,15,0),(7.7,30,10.4),omit="b")
                g.box("ashlar",(0,36,0),(6,13,8.6),omit="b")
                for t in (0,10,19,29.9,41.8):
                    w=8.6 if t<=30 else 6.8
                    g.box("stone",(0,t+.34,0),(w,.7,w+2.7),omit="b")
                    g.box("stone",(0,t-.11,0),(w-.6,.19,w+2.1),omit="b")
                for dx in (-2.67,2.67):
                    g.beam("stone",(dx,0,5.08),(dx,29.92,5.08),.56,.64)
                    g.beam("stone",(dx,30.1,4.23),(dx,41.8,4.23),.53,.6)
                for x in (-1,1):
                    lancet(g,(x,20.56,5.34),.66,6.83,frame=.28,depth=.34)
                    lancet(g,(x,31.54,4.56),.57,8.52,frame=.26,depth=.38,fill="lit_pane" if s<0 else "black")
                with g.frame((0,42,0)):
                    gate_arch(g,3.8,4.6,3,depth=4.8,width=.88,order=1,step=5)
                    g.box("stone",(0,8.59,0),(6.1,.6,6.8))
                    crown(g,(0,8.99,0),3.7,18 if s>0 else 13,filigree=True)
                    for dx in (-2.51,2.51):
                        tower(g,(dx,6.9,2.84),.61,4.3,spire=3.1,sides=6,detail=0)
    with g.section("lift_support"):
        for s in (-1,1):
            with g.frame((s*21,44,-50)):
                for dx in (-2.82,2.82):
                    g.beam("stone",(dx,0,1.97),(dx,22.72,1.96),.67,.68)
                g.beam("iron",(0,1.7,-.5),(-s*10.54,34,0),1.37,2.53)
                chain(g,(s*2,16,.47),(-s*14,.1,1.1),.31,sag=1.5,style=0)
        with g.frame((0,48,-53.5)):
            g.box("ashlar",(0,4.2,0),(39,7.2,6.7))
            gate_arch(g,16.3,11.31,9.12,width=1.13,depth=5.75,step=12,order=2)
            for x in (-10.43,10.43):
                tower(g,(x,-3,1.1),2.27,19,spire=8.14,sides=8,detail=2)
    with g.section("choir_loft"):
        # A steep, dark roof and the open gable beneath the machinery.
        with g.frame((0,42,-53)):
            g.box("wall",(0,3.14,0),(32,6.3,29))
            g.prism("ashlar",[(-16,6),(16,6),(0,21)],-14.4,14.4)
            for s in (-1,1):
                g.beam("slate",(s*17,5.6,0),(0,21.3,0),.56,30.4)
                g.beam("stone",(s*17,5.6,15.2),(0,21.3,15.2),.76,.81)
                for y in ((0,4.8,6.2) if s>0 else ()):
                    g.box("stone",(0,y,0),(34,.48,30.6))
                for i in range(1,5):
                    x=i*2.84*s
                    lancet(g,(x,3.4,14.69),.76,13-2.49*i,frame=.24,depth=.4,fill="black")
                for x,z,h in ((13.4,13.4,18),(14.6,-14,22),(8,14.4,11)):
                    tower(g,(x*s,0,z),2.05 if x>10 else 1.33,h,spire=8 if x>10 else 5,sides=8,detail=1,lit=True)
            wheel(g,(0,12,15.1),2.52,spokes=9,order=1)
    with g.section("north_piles"):
        for s in (-1,1):
            tower(g,(s*21,-5,-54),7.8,71,spire=0,sides=10,detail=2,lit=True)
            tower(g,(s*16,-5,-70),5.45,51,spire=21,sides=10,detail=1)
            tower(g,(s*16,-5,-35),4.4,52,spire=14,sides=10,detail=2,lit=True)
            tower(g,(s*32,-5,-42),5.9,43,spire=18,sides=9,detail=2)
            g.beam("ashlar",(s*21,71,-52),(s*34,32,-42),2.6,4.3)
            g.beam("ashlar",(s*21,82,-53),(s*31.5,42,-43),1.7,2.9)
            chain(g,(s*20,107.5,-51),(s*33,44,-43),.34,sag=3.21,style=0)
            chain(g,(s*22,98.5,-51),(s*32,42,-43),.31,sag=2.09,style=0)
        g.box("ashlar",(0,7,-51.9),(30,31,29),omit="tb")
        g.box("stone",(0,21.7,-51.9),(31.2,1.25,30.2))
        g.box("ashlar",(0,8.1,-28.4),(21,29,20.2),omit="tb")


def crossing(g):
    with g.section("high_arcade"):
        # Four enormous transverse ribs carry the walkway through the keep.
        for x,z,base,span,spring,rise,top,depth in (
            (-1,55.25,-3,11.4,13.4,6.9,22.07,4.48),
            (-1,25.12,-4,12.6,15.3,6.31,23.98,1.65),
            (-1,9.21,-4,12.6,15.55,6.32,24.07,1.55),
            (-2,-16.2,-4,10.4,16.9,6.19,25.91,2.85),
        ):
            with g.frame((x,base,z)):
                gate_arch(g,span,spring,rise,width=1.21,depth=depth,step=11,
                          top=top,span=span*.5+1.6,order=2)
                for s in (-1,1):
                    g.box("ashlar",(s*(span*.5+1.38),spring*.5,0),(.46,spring,depth+.26))
        # Two long arches on either flank are the unusually high underside
        # of the coastal procession path. They do not occupy the lower yard.
        for x in (-4.65,.65):
            with g.frame((x,10.5,38.95),turn=pi*.5):
                with g.frame((0,1.805,0)):
                    band(g,"stone",12.741,6.081,.75,-.38,.38,steps=14)
                for j in range(-5,6):
                    a=j*2.43
                    top=18.41-a*.045
                    low=18.07-(abs(a)/12.741)**1.39*6.92
                    if top-low>.13:
                        g.box("stone",(a,(top+low)*.5-10.5,0),(.43,top-low,.41))
            with g.frame((x,12,-3.44),turn=pi*.5):
                band(g,"stone",12.3,7.73,.67,-.39,.39,steps=12)
        # Deck fascia, projecting dripstones and supporting brackets.
        for x in (-4.98,1.03):
            for z0,z1,y0,y1 in ((28,46,21,20),(-19,10,23,21)):
                g.beam("wall",(x,y0-.93,z0),(x,y1-.93,z1),1.3,.57,front=(1,0,0))
                for j in range(1,int((z1-z0)/2)):
                    t=j*2/(z1-z0)
                    z=z0+t*(z1-z0)
                    y=y0+t*(y1-y0)-1.29
                    g.box("stone",(x,y,z),(.81,.8,.39),omit="t")
        # Ramp and shortcut arches sit below their respective flights.
        with g.frame((18,-3,37)):
            g.box("ashlar",(0,3.5,0),(16,7,6.4),omit="bt")
            g.prism("ashlar",[(-8,7.02),(8,7.02),(8,12.69)],-3,3)
        with g.frame((15,-3,50)):
            g.box("ashlar",(5,6.3,0),(12,12.6,8.4),omit="bt")
            g.prism("ashlar",[(-11,12.65),(11,12.65),(-11,22.54)],-4,4)
        g.box("ashlar",(30,3.6,41.8),(8,12.2,24.5),omit="bt")
        g.box("ashlar",(21,2.58,-4.89),(20,13.81,21.68),omit="tb")
        g.box("ashlar",(-3,2.58,-8),(14,13.84,12),omit="tb")
        g.box("ashlar",(0,.1,5),(8,7.18,13.98),omit="bt")
        with g.frame((0,3.7,5),turn=pi*.5):
            g.prism("ashlar",[(-7,0),(7,0),(7,5.85)],-4,4)


def seaward(g):
    with g.section("water_gate"):
        # Defended arch at the beach, its shorter turret collapsed on one side.
        for s in (-1,1):
            x=s*11.39
            tower(g,(x,-3.8,59.14),4.33,26.82 if s<0 else 22.31,
                  spire=11.2 if s<0 else 0,sides=10,detail=2,lit=True)
            tower(g,(s*15.25,-3.3,55.7),2.16,22.74 if s<0 else 17,
                  spire=7.1,sides=8,detail=1)
            for h in (1,5.2,12.51):
                g.lathe("stone",(x,h,59.14),[(0,4.56),(.32,4.48)],sides=10,spin=pi/10,smooth=False)
            # Flared retaining walls meeting the rock shelf at the stairs.
            g.box("wall",(s*8.01,.92,57.39),(7.1,6.12,10.1),omit="b")
            g.box("stone",(s*8.01,4.04,57.39),(7.55,.37,10.48),omit="b")
        with g.frame((-1,15.77,57.67)):
            wheel(g,(0,.24,.14),1.73,spokes=11,order=2,light="wick")
        # Supporting face under the lookout follows its real surveyed width.
        g.box("wall",(-1.5,18.75,55.9),(11.3,.99,4),omit="bt")
        g.box("stone",(-1.5,19.22,55.9),(11.71,.19,4.41),omit="b")
        for j in range(-4,5):
            g.beam("stone",(-1.5+j*1.14,17.74,57.42),(-1.5+j*1.14,19.12,57.99),.57,.48)
    with g.section("forge_stack"):
        tower(g,(-39,-5,58.8),5.98,33,spire=13.7,sides=10,detail=2,lit=True)
        tower(g,(-60.21,-5,57.8),4.62,38,spire=9.14,sides=9,detail=1)
        tower(g,(-60.21,-5,19.1),4.04,31,sides=8,detail=1)
        tower(g,(-36.27,-5,18.3),5.14,45,spire=14.44,sides=8,detail=2)
        tower(g,(-24,-5,28),4.42,28,spire=13.1,sides=8,detail=1)
        for i,(x,z) in enumerate(((-51,22.1),(-44.1,22.2),(-63,35.8),(-63,41.1),(-49.12,54.26))):
            h=(26,31,23,29,24)[i]
            g.lathe("ashlar",(x,12,z),[(0,2.01),(h*.41,1.63),(h-.85,1.25),(h-.69,1.47),(h,1.47)],
                    sides=8,smooth=False)
            for j in range(3):
                g.lathe("iron",(x,12+h*.29*(j+1),z),[(0,1.93-j*.19),(.4,1.93-j*.19)],
                        sides=8,smooth=False)
        g.box("ashlar",(-49,1,38),(24,15,28),omit="tb")
        g.box("ashlar",(-30,.1,38),(14,7.1,8.35),omit="tb")
        with g.frame((-30,3.62,38)):
            g.prism("ashlar",[(-7,0),(7,0),(-7,4.96)],-4,4)
    with g.section("seaward_watch"):
        tower(g,(40.7,-4.12,51.25),5.66,31.72,spire=14.82,sides=10,detail=2,lit=True)
        tower(g,(38.81,-4.12,34.4),3.95,21.71,sides=8,detail=1)
        tower(g,(52,-3.85,35.65),5.47,23.55,spire=8.71,sides=10,detail=1)
        tower(g,(63.65,-4.71,12.54),4.36,26.1,spire=11.33,sides=9,detail=1)
    with g.section("cloister_roofs"):
        tower(g,(63.94,-4.3,-36.92),5.53,32.42,spire=19.63,sides=10,detail=1)
        tower(g,(33.4,-4.43,-38.03),4.94,34.05,spire=12.72,sides=10,detail=2)
        g.box("ashlar",(46,1.82,-19),(26,15,26),omit="tb")
        g.box("ashlar",(46,.04,2),(8,7.1,16),omit="tb")
        with g.frame((46,3.55,2),turn=pi*.5):
            g.prism("ashlar",[(-8,0),(8,0),(8,5.95)],-4,4)


def architecture(g):
    belfry(g)
    crossing(g)
    seaward(g)
