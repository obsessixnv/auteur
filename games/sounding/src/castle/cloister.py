"""The eastern route. A wet undercroft opens into the sky above the fonts."""
from math import cos,sin,pi,tau
from random import Random

from castle.stonework import O,Y,X,Z,add,sub,mul,offset
from castle.gothic import wheel,gate_arch,pier,tower,crown,chain,band,lancet
from castle.ornament import compass,channel,cascade,ribbed_vault
from castle.rigging import canvas,lantern,line,spar,barrel,crate
from castle.coast import puddle,block,grit
from castle.glass import rose,project
from castle.instruments import AMBER,CYAN,mark
from castle.chapels import pennant,anchor
from castle.weathering import stain


def passage(g,rng):
    with g.section("aqueduct"):
        with g.frame((5.72,4,19),turn=-pi*.5):
            # The fluted lamp faces the ward gate and the lower yard.
            gate_arch(g,8,2.875,3.98,width=.61,depth=1.16,top=8.66,span=5.1)
            g.box("stone",(0,8.71,0),(10.67,.24,1.54))
            for s in (-1,1):
                g.box("wall",(s*4.82,1.51,0),(.56,3.06,1.16))
                lantern(g,(s*4.43,2.66,1.06),scale=1.22,blue=True,light=14800,radius=6.38,bracket=0.892)
                g.beam("bronze",(s*4.44,2.19,.47),(s*4.42,2.4,1.06),.117)
            mark(g,"cloister",(0,5.541,.76),1.171)
            for s in (-1,1):
                chain(g,(s*.64,6.42,.73),(s*1.14,7.63,.67),.081,sag=.072)
        with g.frame((18.5,4,19),turn=pi*.5):
            g.box("ashlar",(0,4.918,0),(8.44,.55,27.29))
            ribbed_vault(g,(0,2.83,0),7.93,26.54,1.519,bands=6)
            for s in (-1,1):
                for i in range(7):
                    z=26.42*(i/6-.5)
                    g.box("cold",(s*3.93,1.423,z),(.47,2.92,.49))
                    g.box("stone",(s*3.921,2.698,z),(.64,.34,.64))
                    if i%2==1:
                        chain(g,(s*3.31,3.01,z),(s*3.33,3.69,z),.069)
                        lantern(g,(s*3.48,2.71,z),scale=.873,blue=True,light=13510,radius=6.21)
                channel(g,(s*2.503,0,0),26.91,.54,slots=76)
                for j in range(6):
                    z=(j-2.5)*4.41
                    with g.frame((s*3.94,0,z),turn=-s*pi*.5):
                        lancet(g,(0,.21,.016),1.13,2.134,frame=.207,depth=.121)
                        for x in (-.81,-.41,0,.41,.81):
                            g.box("iron",(x,1.03,.102),(.071,1.62,.11))
                        g.box("bronze",(0,.96,.138),(2.17,.094,.1))
            for j in range(7):
                z=rng.uniform(-12.4,12.41)
                puddle(g,rng,(rng.uniform(-1.81,1.61),.012+j*.0006,z),rng.uniform(.52,1.51),rng.uniform(.8,2.49))
        project(g,(20.2,7.47,15.46),(.19,-.56,1),(3.38,1.62),7.1,1.73,.014,"azure")
        for x in (11,18,26):
            stain(g,"leak",(x,3.971,18.98),(4.5,6.86),turn=.43*x,opacity=.39,gain=.36)


def cistern(g,rng):
    with g.section("cistern_hall"):
        g.box("wall",(45,8.964,19.5),(26.42,.51,19.76))
        with g.frame((45,4,19.5),turn=pi*.5):
            ribbed_vault(g,(0,3.29,0),18.9,25.85,1.14,bands=4)
        # Riveted feed pipes and strapped hardwood girders gather at the well.
        for z in (13,26):
            g.beam("oak",(32.21,7.84,z),(57.98,7.84,z),.4,.51)
            for x in (37,54):
                for sign in (-1,1):
                    g.beam("bilge",(x,6.57,z),(x+sign*2,7.83,z),.191,.209)
            g.pole("iron",(33.18,7.531,z),(57.57,7.531,z),.189,sides=8)
            for j in range(9):
                x=33.11+j*2.95
                g.pole("bronze",(x,7.53,z),(x+.114,7.53,z),.234,sides=8)
            chain(g,(37,7.731,z),(54,7.731,z),.076,sag=.44)
            for x in (39.51,45.62,51.58):
                lantern(g,(x,7.26,z),scale=1.018,blue=True,light=14400 if x==45.62 else 0,radius=7.94)
        # The mineral-stained inspection port across the chamber.
        with g.frame((57.92,4,19.5),turn=-pi*.5):
            for x in (-6.22,-3.19,3.19,6.22):
                lancet(g,(x,.39,.021),1.26,3.33,frame=.215,depth=.184)
                for dx in (-.86,-.45,0,.45,.86):
                    g.box("iron",(x+dx,1.74,.19),(.084,2.69,.13))
            rose(g,(0,2.18,.196),1.647,"azure",order=1)
            g.box("stone",(0,.31,.167),(4.44,.56,.47))
            for s in (-1,1):
                lantern(g,(s*2.03,1.94,.37),scale=1.27,blue=True,light=18230,radius=7.6,bracket=0.46)
            project(g,(57.41,6.18,19.5),(-1,-.16,-.02),(4.22,4.22),17.94,1.75,.028,"azure")
        with g.frame((46,4,10.06)):
            gate_arch(g,8.01,2.68,1.19,width=.42,depth=.63,top=4.78,span=5.31,step=8,order=1)
            for s in (-1,1):
                lantern(g,(s*4.461,2.71,.711),scale=1.18,blue=True,light=16690,radius=7.08,bracket=0.548)
                mark(g,"cloister",(s*5.68,2.011,.293),.71)
            g.box("bronze",(0,4.24,.317),(9.08,.109,.171))
        with g.frame((45,4,28.92),turn=pi):
            for x in (-9.38,-4.72,0,4.72,9.38):
                lancet(g,(x,.31,.024),1.64,3.19,frame=.31,depth=.21,order=1)
                g.ring("iron",(x,1.606,.174),.839,.14,.192,steps=16)
                for dx in (-.71,-.36,0,.36,.71):
                    g.box("iron",(x+dx,1.51,.157),(.071,1.583,.104))
                if abs(x)<.1:
                    cascade(g,(x,0,.21),1.1,1.91,m="gate_surge",lip=.119)
        for z in (10.91,28.1):
            channel(g,(45,4,z),24.98,.37,turn=pi*.5,slots=63)
    with g.section("filter_floor"):
        g.quad("brine",(32,4.014,29),(58,4.014,29),(58,4.014,10),(32,4.014,10))
        for x in (34.68,39.61,44.54,49.47,54.4):
            for z in (17.445,20.54):
                g.box("damp",(x,4.014,z),(4.89,.054,3.058),omit="b")
        for x in (44.421,47.55):
            g.box("damp",(x,4.019,12.829),(3.091,.056,5.51),omit="b")
        for j in range(31):
            x=rng.uniform(33.1,56.9)
            z=rng.choice((rng.uniform(10.49,15.04),rng.uniform(22.94,28.71)))
            if 42<x<50 and z<16:
                continue
            g.box("cold" if j%3 else "stone",(x,4.01,z),(rng.uniform(.16,.81),rng.uniform(.041,.12),rng.uniform(.19,.62)),turn=rng.uniform(-.74,.29))
        for j in range(17):
            x=rng.uniform(32.4,56.71)
            z=rng.uniform(24,28.61)
            g.beam("bilge",(x,4.059,z),(x+rng.uniform(-1.61,1.44),4.047,z+rng.uniform(-.47,.64)),.146,.089,front=Y)
        for x in (37,54):
            for z in (13,26):
                puddle(g,rng,(x,4.048,z),1.36,1.169,material="surf")
            stain(g,"salt",(x,5.19,28.91),(4.11,3.71),wall=True,turn=pi,opacity=.52,gain=.16)
        # Exit stairs with a more open roof and blue catch lamps.
        for z in (-4.74,2.11,7.77):
            y=10-(z+6)*.375
            for s in (-1,1):
                lantern(g,(46+s*4.299,y+1.41,z),scale=1.16,blue=True,light=8790 if s==1 else 0)
                g.box("stone",(46+s*4.32,y+.57,z),(.59,1.131,.51))
    with g.section("cistern_roof"):
        for z in (10.32,28.63):
            g.box("wall",(46.7,9.34,z),(24.47,.74,.72))
            for i in range(11):
                x=35.31+i*2.24
                if z<15 and 41<x<51:
                    continue
                g.box("stone",(x,9.93,z),(1.2,.73,.77),omit="b")
        for x in (36.94,56.79):
            tower(g,(x,8.73,5.7),2.217,9.058,spire=6.89,sides=8,detail=2)


def cascades(g,rng):
    with g.section("fonts"):
        for s in (-1,1):
            for z in (-14.5,-23.5):
                x=46+s*13
                with g.frame((x,10,z),turn=-s*pi*.5):
                    lancet(g,(0,.41,.084),1.838,6.294,fill="black",frame=.34,depth=.31,order=2)
                    g.box("stone",(0,3.47,.413),(2.587,.51,.729))
                    g.box("bronze",(0,3.339,.481),(2.321,.14,.811))
                    cascade(g,(0,.013,.573),1.82,3.34,m="gate_surge",lip=.341)
                    for dx in (-1.68,1.68):
                        lantern(g,(dx,2.329,.41),scale=.994,blue=True,bracket=0.57)
                    g.lamp((0,2.743,.441),CYAN,21900,7.37)
                    rose(g,(0,4.81,.379),.854,"azure",order=1,spokes=False)
                    for j in range(6):
                        puddle(g,rng,(rng.uniform(-1.13,1.07),.064+.002*j,rng.uniform(.89,2.013)),.614,.64,material="surf")
                stain(g,"lime",(x-s*.021,11.86,z),(5.16,5.06),wall=True,turn=-s*pi*.5,gain=.229,opacity=.54)


def cloister(g,rng):
    with g.section("drowned_walk"):
        # The open court is ringed by a covered ambulatory on each flank.
        for side in (-1,1):
            x=46+side*9.5
            for z in (-23.5,-14.5):
                with g.frame((x,16.04,z),turn=pi*.5):
                    band(g,"stone",4.191,4.58,.611,-.416,.416,steps=10)
                    band(g,"cold",4.07,4.45,.182,-.22,.22,steps=10)
                    band(g,"bronze",4.489,4.889,.076,-.456,.456,steps=8)
            for z in (-28,-19,-10):
                g.box("stone",(x,18.242,z),(.61,4.419,.67))
                g.beam("stone",(x,16.12,z),(x+side*3.48,18.81,z),.473,.51)
                g.beam("bronze",(x,16.17,z),(x+side*3.38,17.92,z),.14,.144)
                g.beam("iron",(x,15.012,z),(x,15.012,z-side*.791),.103)
                lantern(g,(x,15.381,z-side*.71),scale=1.04,blue=True,light=7320,radius=6.3)
            g.box("stone",(x,20.893,-19),(.82,.59,26.31))
            g.box("bronze",(x,21.227,-19),(.729,.115,26.48))
            g.beam("slate",(x,21.49,-19),(x+side*4.661,19.181,-19),.39,26.5)
            for j in range(8):
                z=-31.03+3.51*j
                g.beam("stone",(x,21.656,z),(x+side*4.631,19.251,z),.29,.29)
            for z in (-28,-10):
                crown(g,(x,21.173,z),.74,3.11)
        # The dry gable above the ward bell shines toward the entry.
        g.box("wall",(46,22.731,-32.28),(20.22,6.54,1.45))
        with g.frame((46,25.91,-32.31)):
            g.prism("wall",[(-10.05,0),(10.05,0),(0,6.471)],-.73,.7)
        for s in (-1,1):
            g.beam("slate",(46+10.91*s,25.51,-34),(46,32.72,-34),.37,6.29)
            g.beam("stone",(46+10.79*s,25.636,-31.06),(46,32.68,-31.06),.51,.57)
            tower(g,(46+10.53*s,12,-34.42),1.82,14.131,spire=8.74,sides=8,detail=1,lit=True)
            lancet(g,(46+s*7.28,12.04,-31.713),1.432,10.877,frame=.318,depth=.44,order=2)
            lancet(g,(46+s*3.49,10.9,-31.72),1.4,4.789,frame=.23,depth=.208,order=1)
            pier(g,(46+s*5.472,10,-31.91),15.908,.458,order=2)
            pennant(g,rng,(46+s*5.62,23.41,-31.16),1.688,7.501,m="linen",shred=.29)
            lantern(g,(46+s*3.51,14.33,-31.341),scale=1.418,blue=True,light=16270,radius=7.43,bracket=0.781)
        rose(g,(46,20.648,-31.26),4.193,"azure",order=2)
        with g.frame((46,14.737,-31.143)):
            band(g,"stone",4.952,11.17,.512,-.31,.21,steps=13)
        project(g,(46,20.59,-30.37),(0,-.669,1),(8.77,8.77),21,1.741,.021,"azure")
        # A partial west gallery rakes its own turquoise reflection over the font.
        project(g,(33.67,15.12,-23.5),(1,-.438,.168),(4.2,4.71),14.36,1.374,.014,"lumen")
        with g.frame((46,10,-6.46),turn=pi):
            gate_arch(g,8.02,4.11,4.54,width=.54,depth=.761,step=8,top=9.69,span=5.73)
            for s in (-1,1):
                lancet(g,(s*7.51,1.07,.171),1.483,6.82,order=2,frame=.311,depth=.173)
                mark(g,"cloister",(s*6.19,3.61,.381),.69)
    with g.section("tidal_court"):
        # Narrow paths of slightly proud slabs break up the reflective water skin.
        g.quad("brine",(33,10.041,-6),(59,10.041,-6),(59,10.041,-32),(33,10.041,-32))
        for i in range(7):
            x=46+2.6*(i-3)
            for j in range(8):
                z=-30.25+3.15*j
                if i not in (2,3,4) and j not in (2,3,4):
                    continue
                if rng.random()<.25 and i!=3:
                    continue
                g.box("damp",(x,10.027,z),(2.517,.091,3.075),omit="b")
        compass(g,(46,10.078,-26),3.12,points=18,order=1,metal="bronze",dark="stone")
        for s in (-1,1):
            for z in (-14.43,-23.49):
                for i in range(28):
                    x=46+s*rng.uniform(9.4,12.46)
                    grit(g,rng,"basalt",(x,10.047,z+rng.uniform(-2.141,2.631)),rng.uniform(.045,.147))
        for j in range(80):
            x=rng.uniform(34.56,57.47)
            z=rng.uniform(-31.23,-7.12)
            g.beam("kelp",(x,10.063,z),(x+rng.uniform(-.278,.293),10.055,z+rng.uniform(.17,.57)),.042,.016,front=Y)


def build(g):
    rng=Random(55019)
    passage(g,rng)
    cistern(g,rng)
    cascades(g,rng)
    cloister(g,rng)
