"""Upper works, the chain crossing, crane walk and processional bridge."""
from math import cos,sin,pi,tau
from random import Random

from castle.plan import (BY_NAME,BRIDGES,DAIS_PIERS,TURRET_RADIUS,dais_edge,turret,
                         bridge_posts,WALK_POSTS,WALK_BAYS,WALK_WINCH)
from castle.stonework import O,Y,X,Z,add,sub,mul,offset
from castle.gothic import wheel,gate_arch,pier,tower,crown,chain,band,lancet
from castle.ornament import compass,channel,cascade,ribbed_vault,UP
from castle.rigging import canvas,lantern,line,spar,barrel,crate,bollard
from castle.coast import puddle,block,grit
from castle.glass import rose,project
from castle.instruments import AMBER,CYAN,fire,mark
from castle.chapels import pennant,anchor,candles
from castle.weathering import stain
from castle.foundry import flywheel


def drum(g,c,turn,r=.81):
    """Bolted hoist with a deep wooden drum between iron flanges."""
    with g.frame(c,turn=turn):
        g.box("bilge",(0,.54*r,0),(2.47*r,1.08*r,1.67*r))
        for s in (-1,1):
            g.box("iron",(s*r,.97*r,0),(.23*r,1.94*r,1.79*r))
            g.box("bronze",(s*r,1.882*r,0),(.32*r,.137*r,1.834*r))
        g.pole("oak",(-1.36*r,1.438*r,0),(1.36*r,1.438*r,0),.746*r,sides=14)
        for i in range(-4,5):
            x0=(.163*i-.067)*r
            g.pole("line",(x0,1.438*r,0),(x0+.142*r,1.438*r,0),.819*r,sides=12)
        for s in (-1,1):
            with g.frame((s*1.41*r,1.438*r,0),turn=s*pi*.5):
                flywheel(g,O,.947*r,spokes=8,teeth=16)


def breach(g,rng):
    with g.section("burst_gate"):
        # A masonry sluice now cuts between the two remaining bridge abutments.
        g.box("wall",(7.5,3.8,-15.04),(7.7,14.4,1.39))
        g.box("stone",(7.5,11.02,-15.04),(7.473,.39,1.84))
        with g.frame((7.5,-1.03,-14.18)):
            lancet(g,(0,1.18,.027),2.73,9.37,frame=.417,depth=.27)
            g.box("bronze",(0,8.98,.216),(5.721,.235,.433))
            for x in (-2.4,-1.6,-.8,0,.8,1.6,2.4):
                g.box("iron",(x,5.27,.14),(.112,7.44,.15))
            cascade(g,(0,.07,.217),4.61,8.71,m="gate_surge",lip=1.42,section=18)
            g.lamp((0,6.83,.72),CYAN,38000,8.02)
        # One chain still trails into the water. Severed pieces point back to
        # their matching socket on the far edge. Everything stays below feet.
        for side in (-1,1):
            x=7.5+3.5*side
            with g.frame((x,10,-8),turn=-side*pi*.5):
                for i in range(13):
                    t=(i-6)*.391
                    l=rng.uniform(.36,1.091)
                    g.beam("bilge",(t,-.51,-.14),(t+rng.uniform(-.08,.114),-.31-.14*l,l),.29,.21,front=Y)
                    g.beam("oak",(t,-.33,.16),(t+rng.uniform(-.11,.12),-.31,rng.uniform(.226,.871)),.081,.117)
                for s in (-1,1):
                    g.box("iron",(s*2.91,-.781,.141),(.341,1.79,.52))
                    g.pole("bronze",(s*2.91,-.31,.193),(s*2.91,-.31,.51),.111,sides=7)
                    chain(g,(s*2.91,-.37,.491),(s*2.47,-5.34,.73),.16,sag=.38)
                    g.box("bronze",(s*2.56,.022,-.732),(.206,.059,1.46))
                g.box("iron",(0,-.093,-.159),(5.814,.219,.31))
                for i in range(17):
                    t=(i-8)*.309
                    g.pole("bronze",(t,-.043,-.163),(t,.047,-.163),.047,sides=6)
                with g.frame((0,.027,-.59),axes=UP):
                    for j in range(3):
                        for s in (-1,1):
                            v=.411*j-.521
                            g.beam("bronze",(s*.769,v,0),(0,v-.331,0),.098,.041)
            for s in (-1,1):
                g.box("cold",(x,-.21,-8+s*3.46),(.99,17.33,1.31))
                g.box("stone",(x,8.67,-8+s*3.46),(1.28,.431,1.63))
        chain(g,(3.82,9.62,-11.17),(11.09,9.51,-11.29),.13,sag=2.741,style=2)
        chain(g,(3.91,8.91,-4.73),(11.17,8.72,-4.74),.116,sag=3.78,style=2)
        # Clutch housing under the tribune is seen from the lower stair.
        with g.frame((-2,10,-17.953)):
            for x in (-2.46,2.46):
                lancet(g,(x,.713,.081),1.236,6.43,frame=.389,depth=.291,order=2)
                lantern(g,(x,3.41,.551),scale=1.32,blue=True,light=11690,radius=8.08,bracket=0.738)
                anchor(g,(x,.841,.353),1.68,m="bronze")
            flywheel(g,(0,5.87,.591),1.871)
            g.box("bronze",(0,.723,.184),(13.06,.146,.364))
        for x in (-3.81,3.81):
            line(g,(x,5.23,11.16),(x,11.141,-2.36),.047,sag=.115)
        for i in range(68):
            x=rng.choice((-1,1))*rng.uniform(1.82,2.76)
            z=rng.uniform(-10.49,-5.41)
            grit(g,rng,"basalt",(3.11+x*.171,10.031,z),rng.uniform(.046,.124))
    with g.section("landing_frame"):
        # Dormer over the drowned cloister, in view directly beyond the gap.
        with g.frame((32.142,10,-8.712),turn=-pi*.5):
            g.box("wall",(0,4.118,-.628),(6.14,8.22,.881))
            g.prism("wall",[(-3.066,8.11),(3.066,8.11),(0,11.613)],-.976,-.18)
            for s in (-1,1):
                g.beam("slate",(s*3.56,7.96,-.41),(0,11.924,-.41),.31,1.68)
                lancet(g,(s*1.261,.71,.041),.71,4.23,frame=.28,depth=.241,order=2)
            flywheel(g,(0,6.24,.104),1.174)
        for x,z,turn in ((18.23,-16.5,0),(20.42,6.591,pi)):
            with g.frame((x,10,z),turn=turn):
                drum(g,(0,0,-.941),0,r=.81)
                for s in (-1,1):
                    g.beam("oak",(s*1.49,.14,-.342),(s*1.43,5.978,-.28),.279)
                    g.box("iron",(s*1.447,5.713,-.28),(.371,.473,.389))
                g.beam("bilge",(-1.931,5.766,-.28),(1.921,5.766,-.28),.309)
                pennant(g,rng,(0,5.537,-.19),2.171,3.189,m="sail")
                lantern(g,(1.39,3.51,.048),scale=1.081,bracket=0.421)
        for z in (-10.37,-5.63):
            channel(g,(15.814,10,z),8.621,width=.193,turn=pi*.5,m="bronze",wet=False)
        for i in range(21):
            x=rng.uniform(12.311,29.845)
            z=rng.uniform(-15.114,4.147)
            if i%3==0:
                puddle(g,rng,(x,10.009+i*.00047,z),rng.uniform(.431,1.724),rng.uniform(.243,.831))
            if i%3:
                g.beam("oak",(x,10.044,z),(x+rng.uniform(-.677,.72),10.053,z+rng.uniform(.41,2.14)),.137,.079,front=Y)
        for t in range(81):
            z=rng.choice((-15.413,4.79))+rng.uniform(-.43,.489)
            x=rng.uniform(11.141,25.442)
            grit(g,rng,"stone",(x,10.017,z),rng.uniform(.058,.142))
        # Two raised points on each armature catch the red warning band.
        for x in (3.2,11.8):
            for z in (-11.55,-4.45):
                g.pole("bronze",(x,14.023,z),(x,15.383,z),.11,sides=9,r2=.049)
                line(g,(x,14.119,z),(x,15.773,-8),.044,sag=.28)
    for x,z in ((2.35,-8.37),(12.48,-7.718),(18.964,-14.773),(21.64,4.132)):
        stain(g,"iron",(x,9.986,z),(2.846,4.477),turn=.31*x,opacity=.56,gain=.46)


def crane(g,c,turn,rng):
    """An exterior loading derrick. Local +Z points over the water."""
    with g.frame(c,turn=turn):
        for s in (-1,1):
            spar(g,(s*.55,0,0),(s*.55,6.812,.31),.211,r2=.176,bindings=(.22,.51,.931),sides=7)
            g.beam("bilge",(s*1.617,.23,.09),(s*.55,3.182,.23),.236)
            g.beam("oak",(s*.551,4.131,.36),(s*.13,7.66,5.342),.21,.243,front=X)
            g.pole("iron",(s*.551,6.04,.04),(s*.553,6.984,.104),.093,sides=8)
        g.beam("oak",(0,5.92,-1.401),(0,8.49,7.421),.362,.416,front=X)
        g.pole("iron",(-.91,6.48,.29),(.91,6.48,.29),.166,sides=8)
        for z in (-1.107,6.812):
            y=6.063+(z+1.107)*.287
            g.pole("bronze",(-.348,y,z),(.348,y,z),.393,sides=10)
        line(g,(0,2.21,.764),(0,6.831,-1.082),.058,sag=.041)
        line(g,(0,6.574,-1.092),(0,8.721,6.991),.067,sag=.222)
        chain(g,(0,8.373,6.81),(0,3.52,6.795),.162,sag=.063,style=2)
        crate(g,(0,1.416,6.796),1.482,turn=.263)
        for s in (-1,1):
            line(g,(0,3.68,6.791),(s*.727,2.572,6.311),.054,sag=.053)
            line(g,(0,3.68,6.791),(s*.57,2.572,7.413),.054,sag=.023)
        drum(g,(0,.023,.82),0,r=.673)
        pennant(g,rng,(0,5.614,-.013),1.084,2.471,m="sail",turn=pi,shred=.31)


def wall_walk(g,rng):
    with g.section("derricks"):
        crane(g,(34.62,10,16.33),pi*.5,rng)
        crane(g,(25.37,10,29.1),-pi*.5,rng)
        crane(g,(34.6,10,43.941),pi*.5,rng)
        for x,sign in WALK_POSTS:
            for z in WALK_BAYS:
                with g.frame((x,BY_NAME["east_wall"].y0,z),turn=sign*pi*.5):
                    g.box("stone",(0,.886,0),(.723,1.776,.674))
                    g.box("stone",(0,1.779,0),(.891,.197,.816))
                    spar(g,(0,1.84,0),(0,4.43,0),.103,bindings=(.03,.89,.967),sides=8)
                    lantern(g,(0,2.091,.39),scale=.943,light=7960 if z in WALK_BAYS[::2] else 0,radius=6.46,bracket=0.389)
                    canvas(g,rng,"sail" if x<30 else "linen",(0,4.34,0),(-2.127,3.847,.33),
                           (0,3.22,.04),(-1.721,2.819,.259),across=9,down=4,blow=.232,shred=.38)
            chain(g,(x,1.51+10,8.13),(x,11.58,22.74),.099,sag=.62)
            chain(g,(x,11.57,22.74),(x,11.551,31.43),.095,sag=.56)
        # The winch carries its own lamp and steel guide wheel, directly in
        # the southern path of the player descending from the crossing.
        with g.frame(WALK_WINCH,turn=pi*.5):
            g.box("stone",(0,1.143,0),(.717,2.286,.536))
            g.box("iron",(0,2.265,0),(.741,.181,.651))
            flywheel(g,(0,1.688,.431),.619,spokes=6,teeth=18)
            lantern(g,(0,2.718,0),scale=1.314,light=16750,radius=6.735)
        for x in (27.06,32.94):
            channel(g,(x,10,20.411),25.31,.189,slots=51)
        for i in range(66):
            z=rng.uniform(6.626,53.35)
            x=rng.choice((26.81,33.19))+rng.uniform(-.55,.61)
            if x<28 and (33.4<z<40.9 or z>45.7):
                continue
            if i%3==0:
                g.beam("bilge",(x,10.061,z),(x+rng.uniform(-.38,.33),10.047,z+rng.uniform(.21,1.63)),.113,.086,front=Y)
            else:
                grit(g,rng,"basalt",(x,10.016,z),rng.uniform(.073,.158))
    with g.section("rising_walk"):
        # Shadow and daylight marks on the conspicuously long ascent.
        for z in (45.681,54.32):
            for x in (6.49,12.81,19.05,25.42):
                y=BY_NAME["watch_steps"].height(x,z)
                g.box("stone",(x,y+.924,z),(.69,1.824,.649))
                g.box("stone",(x,y+1.873,z),(.81,.196,.751))
                lantern(g,(x,y+2.35,z),scale=1.144,light=7780 if z<50 else 0)
        for z in (46.41,53.59):
            g.beam("bronze",(4.02,20.028,z),(26,10.037,z),.082,.071,front=Z)
        for j in range(97):
            x=rng.uniform(4.041,25.935)
            z=rng.choice((46.361,53.639))+rng.uniform(-.176,.192)
            y=BY_NAME["watch_steps"].height(x,z)
            grit(g,rng,"basalt",(x,y+.014,z),rng.uniform(.037,.089))
        # A copper steering rose at the landing points down onto the wreck.
        for x in (-4.246,2.591):
            y,z=20.96,58.271
            bollard(g,(x,y,z),r=.193,h=.72)
            end=-6.619 if x<0 else 3.672
            bollard(g,(end,y,z),r=.154,h=.58)
            line(g,(x,21.491,z),(end,21.331,z),.076,sag=.24)
        with g.frame((-1.5,20.016,54.13),axes=UP):
            g.ring("bronze",O,2.477,.11,.041,steps=32,flush=True)
            g.ring("iron",O,2.681,.149,.034,steps=32,flush=True)
            for j in range(16):
                u=cos(tau*j/16)
                v=sin(tau*j/16)
                with g.frame(axes=((u,v,0),(-v,u,0),Z)):
                    g.prism("bronze",[(1.721,0),(2.319,-.083),(2.471,0),(2.319,.083)],0,.037)
        for x in (-6.671,3.683):
            z=56.69
            chain(g,(x,20.05,z),(x+.46,20.12,z-2.481),.14,sag=.056,style=1)


def high_bridge(g,rng):
    with g.section("duel_dais"):
        for s in (-1,1):
            x=dais_edge(s)
            # Overhanging bartizans, set high enough to leave the salt yard
            # completely open. Their inverted corbels key into the four sides.
            for t in (-1,1):
                u,z=turret(s,t)
                g.beam("ashlar",(u-s*1.97,19.71,z-t*1.97),(u,18.022,z),1.61,1.98)
                g.lathe("stone",(u,17.386,z),[(-.887,.091),(-.21,.381),(-.11,.638),(.36,.984),
                        (.69,1.421),(.77,1.57),(.89,1.57)],sides=8,spin=pi/8,smooth=False)
                tower(g,(u,18.167,z),TURRET_RADIUS,5.84,spire=4.9,sides=8,detail=1,lit=True)
                g.box("bronze",(u-s*1.15,23.521,z),(.671,.141,.491))
                lantern(g,(u-s*1.375,23.928,z),scale=1.197,light=8310,radius=7.21)
                line(g,(u,24.51,z),(x,25.742,19+t*4.55),.066,sag=.469)
            for z in DAIS_PIERS:
                pier(g,(x,21,z),4.916,.487,order=1)
                crown(g,(x,25.896,z),.612,2.113)
            with g.frame((x,25.916,19),turn=-s*pi*.5):
                band(g,"stone",4.4,4.914,.383,-.248,.248,steps=8)
                band(g,"bronze",4.391,4.887,.077,-.29,.29,steps=8)
                chain(g,(-4.46,-.623,.12),(4.46,-.613,.12),.096,sag=.871,style=1)
                for k in (-2.963,2.963):
                    pennant(g,rng,(k,-1.192,.134),1.003,2.273,m="sail",shred=.27,gust=(1,2,.291,k*.32+s))
        # A broad copper cruciform in the wind-worn stone.
        with g.frame((-2,21.016,19),axes=UP):
            for i in range(4):
                u=cos(pi*.5*i)
                v=sin(pi*.5*i)
                with g.frame(axes=((u,v,0),(-v,u,0),Z)):
                    g.prism("cold",[(.62,0),(4.45,-1.03),(7.152,0),(4.45,1.03)],-.022,.003)
                    g.prism("bronze",[(.941,0),(4.45,-.293),(6.909,0),(4.45,.293)],.004,.016)
                    g.box("bronze",(7.763,0,.009),(.081,14.441,.029),omit="n")
                    g.box("iron",(8.173,0,.003),(.16,14.669,.029),omit="n")
            g.ring("bronze",O,2.01,.161,.037,steps=32,flush=True)
            g.ring("bronze",O,5.894,.113,.034,steps=42,flush=True)
            g.ring("cold",O,5.696,.232,.033,steps=42,flush=True)
        for i in range(71):
            x=rng.choice((-10.393,6.37))+rng.uniform(-.234,.29)
            z=rng.uniform(11.78,26.26)
            grit(g,rng,"stone",(x,21.009,z),rng.uniform(.056,.136))
    with g.section("admiralty_walk"):
        for name in BRIDGES:
            d=BY_NAME[name]
            for s in (-1,1):
                x,zz=bridge_posts(d,s)
                for j,z in enumerate(zz):
                    y=d.height(x,z)
                    g.box("stone",(x,y+1.039,z),(.611,1.61,.64))
                    g.box("stone",(x,y+1.84,z),(.806,.18,.81))
                    if j%2==1:
                        lantern(g,(x,y+2.346,z),scale=1.14,light=6230 if s==1 else 0)
                    else:
                        g.pole("bronze",(x,y+1.91,z),(x,y+2.586,z),.124,r2=.011,sides=6)
                    if j:
                        chain(g,(x,d.height(x,zz[j-1])+1.719,zz[j-1]),(x,y+1.719,z),.068,sag=.325)
                for dx in (2.35,2.49):
                    u=-2+dx*s
                    g.beam("bronze",(u,d.y0+.014,d.z0),(u,d.y1+.014,d.z1),.061,.043,front=Y)
            for i in range(26):
                x=rng.choice((-4.764,.664))+rng.uniform(-.127,.211)
                z=rng.uniform(d.z0+.36,d.z1-.379)
                grit(g,rng,"basalt",(x,d.height(x,z)+.011,z),rng.uniform(.071,.186))
    for z in (12.36,25.81):
        stain(g,"worn",(-1.974,20.981,z),(6.31,3.96),turn=.29*z,gain=.421,opacity=.68)


def build(g):
    rng=Random(9029)
    breach(g,rng)
    wall_walk(g,rng)
    high_bridge(g,rng)
