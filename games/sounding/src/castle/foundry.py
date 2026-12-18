"""Westward iron district. Two hot blast furnaces flank the ward bell."""
from math import cos,sin,pi,tau
from random import Random

from castle.stonework import O,Y,X,Z,add,sub,mul,offset
from castle.gothic import wheel,gate_arch,pier,tower,crown,chain,band,lancet
from castle.ornament import compass,channel,cascade,ribbed_vault
from castle.rigging import canvas,lantern,line,spar,barrel,crate
from castle.coast import puddle,block,grit
from castle.glass import rose,project
from castle.instruments import AMBER,CYAN,fire,mark
from castle.chapels import pennant,anchor
from castle.weathering import stain


def flywheel(g,c,r,*,m="iron",spokes=8,teeth=24):
    """Cast gear with a rim of coarse pawls and bronze through bolts."""
    with g.frame(c):
        g.ring(m,O,.912*r,.18*r,.13*r,steps=teeth)
        g.ring("bronze",(0,0,.043*r),.878*r,.052*r,.091*r,steps=teeth)
        g.pole(m,(0,0,-.077*r),(0,0,.116*r),.236*r,sides=12)
        g.pole("bronze",(0,0,.092*r),(0,0,.151*r),.14*r,sides=8)
        for j in range(teeth):
            a=tau*j/teeth
            u,v=cos(a),sin(a)
            with g.frame(axes=((u,v,0),(-v,u,0),Z)):
                g.box(m,(1.044*r,0,0),(.159*r,.429*tau*r/teeth,.141*r),omit="w")
                if j%max(1,teeth//spokes)==0:
                    g.box(m,(.519*r,0,0),(.711*r,.09*r,.11*r),omit="we")
                    g.pole("iron",(.881*r,0,.082*r),(.881*r,0,.108*r),.043*r,sides=6)


def furnace(g,p,rng):
    with g.frame(p,turn=pi*.5):
        h=2.476
        g.box("magma",(0,1.56,.11),(3.1,2.14,.097),omit="nweb")
        g.box("iron",(0,.29,.26),(4.06,.58,.74))
        g.box("bronze",(0,.613,.27),(3.87,.119,.863))
        for s in (-1,1):
            g.box("cold",(s*1.837,2.019,.037),(.73,4.0,1.01))
            g.box("iron",(s*1.858,2.21,.383),(.56,4.44,.44))
            for y in (.16,1.56,2.83,3.951):
                g.box("bronze",(s*1.823,y,.366),(.813,.184,.517))
        # Hollow, ribbed bell hood, with a workman's eye above it.
        g.box("iron",(0,2.68,.343),(3.5,.326,.679))
        g.prism("iron",[(-2.2,2.82),(2.2,2.82),(.762,5.08),(-.762,5.08)],-.17,.639)
        for sign in (-1,1):
            g.beam("bronze",(sign*2.186,2.83,.629),(sign*.761,5.07,.629),.099)
        flywheel(g,(0,3.73,.681),.631,spokes=6,teeth=18)
        g.pole("iron",(0,4.79,.138),(0,12.41,.138),.687,sides=10)
        for y in (5.21,6.17,8.94,10.96):
            g.pole("bronze",(0,y,.138),(0,y+.254,.138),.752,sides=10)
        for i in range(-4,5):
            x=i*.34
            g.beam("iron",(x,.51,.5),(x,2.61,.274),.113)
        for j in range(16):
            p1=(rng.uniform(-1.38,1.38),.667,rng.uniform(.28,.65))
            block(g,rng,"basalt",p1,(rng.uniform(.083,.29),rng.uniform(.12,.37),rng.uniform(.11,.226)),sides=5)
        for x in (-.88,0,.963):
            fire(g,(x,.812,.33),.291,.71,rng)
        g.lamp((0,1.73,.73),(1,.426,.116),145000,11.06,bulb=.048,emission=(8,2,.34))
        for j in range(19):
            x=rng.uniform(-1.44,1.46)
            y=rng.uniform(.86,2.42)
            g.pole("ember",(x,y,.645),(x+.012,y+rng.uniform(.027,.124),.652),.011,r2=.005,sides=4,cap=False)


def smith_entry(g,rng):
    with g.section("west_ward"):
        with g.frame((-13.12,4,38),turn=pi*.5):
            gate_arch(g,8,3.58,4.01,width=.61,depth=.99,step=9,top=8.89,span=5.1)
            g.box("stone",(0,8.84,0),(10.41,.37,1.17))
            for sign in (-1,1):
                g.box("wall",(sign*4.83,1.84,.041),(.58,3.7,.89))
                lantern(g,(sign*4.331,2.83,1.09),scale=1.44,light=16000,radius=8.57,bracket=0.83)
                pennant(g,rng,(sign*4.78,7.77,.981),1.25,4.08,shred=.21)
            mark(g,"forge",(0,6.243,.448),1.131)
            chain(g,(-.63,7.09,.27),(-1.014,7.932,.46),.089,sag=.044)
            chain(g,(.63,7.09,.27),(1.014,7.932,.46),.089,sag=.044)
        # A low, soot-dark shelter crowds the eye before the high furnace hall.
        with g.frame((-18.02,4,38),turn=pi*.5):
            for x in (-3.81,3.81):
                for z in (-3.86,.05,3.72):
                    g.box("oak",(x,2.37,z),(.32,4.91,.37))
                    for y in (.35,3.19):
                        g.box("iron",(x,y,z),(.37,.198,.43))
            for z in (-3.84,.05,3.71):
                g.beam("oak",(-4,4.56,z),(4,4.56,z),.38,.42)
                for s in (-1,1):
                    g.beam("oak",(s*3.84,2.91,z),(s*2.14,4.52,z),.23,.25)
            for i in range(-6,7):
                if i in (-5,-4,2):
                    continue
                g.box("bilge",(i*.649,4.872,-.61),(.642,.169,9.52+rng.uniform(-.88,.41)))
            for x in (-3.41,3.41):
                chain(g,(x,3.89,-4.04),(x,3.81,4.08),.108,sag=.59)
                lantern(g,(x,2.91,.14),scale=1.2,light=13700,radius=6.76)
        # A bridge crane silhouettes the steps.
        for x,y in ((-24,4.37),(-30.1,6.59),(-35.76,8.62)):
            for s in (-1,1):
                z=38+s*4.46
                g.box("oak",(x,y+2.01,z),(.27,4.29,.274))
                g.box("iron",(x,y+2.47,z),(.37,.21,.38))
                g.box("iron",(x,y+3.89,z),(.4,.22,.41))
            g.beam("oak",(x,y+4.09,33.23),(x,y+4.09,42.73),.23,.32,front=Y)
            g.beam("iron",(x,y+4.31,33.13),(x,y+4.31,42.8),.11,.16,front=Y)
        for z in (33.64,42.36):
            line(g,(-24,8.78,z),(-30.1,10.92,z),.062,sag=.081)
            line(g,(-30.1,10.92,z),(-35.76,13.07,z),.057,sag=.092)
            g.beam("iron",(-23.74,5.67,z),(-36,10.14,z),.13,.089,front=Z)
        for z in (33.48,42.52):
            lantern(g,(-30.1,8.76,z),scale=1.17,light=11590,radius=6.43)
        g.box("stone",(-30,1.57,38),(14,2.81,8.76),omit="bt")
        with g.frame((-37.19,9,38),turn=pi*.5):
            gate_arch(g,8.09,4.875,4.59,width=.73,depth=1.21,step=8,top=12.92,span=5.14)
            for s in (-1,1):
                pennant(g,rng,(s*5.48,9.553,.99),1.761,5.88,shred=.39)
                g.box("iron",(s*4.55,3.89,.71),(.432,2.147,.66))
                lantern(g,(s*4.54,4.61,.81),scale=1.4,light=14170,radius=7.65,bracket=0.477)
            mark(g,"forge",(0,10.566,.741),1.279)
        channel(g,(-18.12,4,35.04),9.78,.38,turn=pi*.5,slots=28)
        channel(g,(-18.12,4,40.93),9.78,.38,turn=pi*.5,slots=28)


def roof(g,rng):
    with g.section("smith_roof"):
        # A hammer-beam frame left open over the eastern bank.
        for x in (-60.21,-55.14,-49.89,-44.68,-39.55):
            g.beam("bilge",(x,20.87,25.17),(x,20.87,50.81),.413,.51,front=Y)
            g.beam("iron",(x,20.59,25.23),(x,20.59,50.79),.279,.14,front=Y)
            for sign in (-1,1):
                g.beam("oak",(x,21.04,38+sign*13.85),(x,28.67,38),.54,.48,front=X)
                g.beam("oak",(x,21,38+sign*9.52),(x,25.83,38),.29,.29,front=X)
                for h in (20.52,20.83):
                    g.box("iron",(x,h,38+sign*7.52),(.53,.19,.68))
            g.box("oak",(x,24.32,38),(.37,7.84,.39))
        g.box("iron",(-49,28.46,38),(25,.64,.59))
        for s in (-1,1):
            for i in range(10):
                x=-60.22+2.511*i
                if s<0 and i in (4,5,7):
                    continue
                a=(x,21.17,38+s*14.21)
                b=(x,28.83,38)
                g.beam("slate",a,b,.37,2.538,front=X)
            g.beam("iron",(-61.58,21.74,38+s*13.14),(-36.27,21.74,38+s*13.14),.32,.37)
        for x in (-60.73,-37.72):
            with g.frame((x,21.56,38),turn=pi*.5):
                g.prism("ashlar",[(-14,0),(14,0),(0,7.06)],-.38,.38)
        # Waiting loads and chains fall from the trusses, above weapon height.
        for x in (-55.14,-49.91,-44.67):
            for z in (30.4,45.71):
                h=rng.uniform(14.98,17.33)
                chain(g,(x,20.65,z),(x,h,z),.174,sag=.09,style=1)
                g.ring("iron",(x,h-.287,z),.29,.089,.129,steps=12)
                if z>40:
                    lantern(g,(x,h-.94,z),scale=1.31,light=10400,radius=8.14)
        chain(g,(-58.7,18.96,33.37),(-38.3,17.33,34.19),.124,sag=1.61,style=1)
        chain(g,(-58.8,17.05,42.67),(-38.3,18.82,42.33),.119,sag=1.59,style=1)


def iron_hall(g,rng):
    with g.section("furnaces"):
        for z in (33,43):
            furnace(g,(-60.99,9,z),rng)
            stain(g,"ember",(-60.98,13.39,z),(6.13,8.4),wall=True,turn=pi*.5,depth=.81,opacity=.82,gain=.39)
            stain(g,"iron",(-58.42,8.986,z),(5.8,4.13),turn=-.51,gain=.51,opacity=.66)
        with g.frame((-60.67,9,38),turn=pi*.5):
            lancet(g,(0,2.76,.04),2.21,7.94,frame=.48,depth=.36,order=2)
            rose(g,(0,8.06,.49),1.96,"amber",order=1)
            anchor(g,(0,3.01,.36),2.74,m="bronze")
            for x in (-8.73,8.73):
                flywheel(g,(x,6.71,.41),1.69,spokes=8,teeth=24)
                g.pole("iron",(x,6.71,-.24),(x,6.71,.913),.48,sides=10)
        project(g,(-60.04,17.07,38),(1,-.583,-.024),(6.71,7.6),20.31,2.35,.028,"amber")
        project(g,(-47.49,23.12,27.28),(-.17,-1,.69),(5.84,5.92),19.33,2.21,.022,"opal")
        # Work bays under the hot iron galleries.
        for s in (-1,1):
            with g.frame((-49,9,38+s*13.99),turn=pi if s>0 else 0):
                for x in (-8.83,-4.41,0,4.41,8.83):
                    lancet(g,(x,.73,.027),1.47,5.69,frame=.32,depth=.216,order=1)
                    if abs(x)<.1:
                        flywheel(g,(x,3.42,.206),1.279,teeth=28)
                    else:
                        for dx in (-.81,-.39,0,.39,.81):
                            g.box("iron",(x+dx,2.99,.179),(.078,4.42,.129))
                        g.box("bronze",(x,2.021,.239),(2.83,.168,.188))
                    for dx in (-1.64,1.64):
                        g.box("iron",(x+dx,5.321,.14),(.163,10.47,.31))
                for x in (-6.62,-2.16,2.16,6.62):
                    lantern(g,(x,3.2,.39),scale=1.21,light=14980 if x>0 else 0,radius=6.6,bracket=0.51)
                    chain(g,(x,3.88,.39),(x,6.61,.41),.067,sag=.23)
                for h in (6.24,6.78,9.43,10.08):
                    g.box("iron",(0,h,.28),(23.981,.19,.5))
                for x in (-8.86,-4.42,0,4.42,8.86):
                    g.box("oak",(x,6.61,1.09),(4.39,.17,2.63))
                    for dx in (-1.729,1.729):
                        g.beam("iron",(x+dx,4.89,.159),(x+dx,6.543,2.349),.189)
                        g.box("iron",(x+dx,7.087,2.24),(.081,1.182,.09))
                    g.box("iron",(x,7.68,2.24),(4.411,.103,.119))
                    pennant(g,rng,(x,11.56,.714),1.66,4.43,m="sail",shred=.48)
    with g.section("anvil_floor"):
        for sign in (-1,1):
            channel(g,(-49,9,38+sign*7.681),19.13,.51,turn=pi*.5,slots=71,wet=False)
            channel(g,(-49,9,38+sign*10.86),18.84,.33,turn=pi*.5,slots=44)
            g.box("iron",(-48,9.018,38+sign*4.53),(16.43,.047,.067),omit="b")
            g.box("bronze",(-48.1,9.021,38+sign*4.64),(16.62,.056,.031),omit="b")
            for j in range(6):
                x=-56+3*j
                for z in (38+sign*7.06,38+sign*8.15):
                    g.box("iron",(x,9.022,z),(.213,.055,.48),omit="b")
        compass(g,(-56,9.01,38),2.66,points=16,order=1)
        for i in range(135):
            x=rng.uniform(-59.87,-38.16)
            z=rng.choice((-1,1))*rng.uniform(11,13.8)+38
            grit(g,rng,"basalt",(x,9.014,z),rng.uniform(.056,.196))
        for z in (25.12,50.89):
            for j in range(6):
                x=rng.uniform(-56.36,-41.37)
                g.beam("iron",(x,9.057,z),(x+rng.uniform(-.9,1.32),9.077,z+rng.uniform(-.47,.62)),.079,.088)


def build(g):
    rng=Random(1706)
    smith_entry(g,rng)
    roof(g,rng)
    iron_hall(g,rng)
