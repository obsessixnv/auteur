"""Outer works. Scuppers, capstans and pilgrim stalls under the crossing."""
from math import cos,sin,pi,tau
from random import Random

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


def shore_light(g,p,rng):
    with g.frame(p):
        g.lathe("stone",O,[(0,.439),(.17,.457),(.31,.338),(.83,.229),(.943,.391)],sides=8,smooth=False)
        g.lathe("bronze",O,[(.88,.23),(.93,.479),(1.24,.553),(1.29,.571)],sides=8)
        g.lathe("iron",O,[(1.18,.569),(1.23,.574),(1.311,.52)],sides=8)
        fire(g,(0,1.31,0),.441,.753,rng)
        g.lamp((0,1.841,0),AMBER,48200,8.4,bulb=.038,emission=(6,2,.48))


def scuppers(g,rng):
    with g.section("beach_fort"):
        for s in (-1,1):
            # Salt encrustation on the apron beneath the steaming drains.
            with g.frame((s*7.92,0,62.586)):
                lancet(g,(0,.081,.017),1.42,3.257,frame=.293,depth=.284,order=1)
                for x in (-1.13,-.71,-.24,.24,.71,1.13):
                    g.box("iron",(x,1.157,.19),(.113,2.214,.164))
                g.box("bronze",(0,1.951,.15),(2.796,.118,.181))
                cascade(g,(0,-.077,.238),2.27,1.817,m="sluice",lip=.304)
                for i in range(8):
                    puddle(g,rng,(rng.uniform(-1.11,1.13),.017+i*.0017,rng.uniform(.319,1.39)),rng.uniform(.5,1.16),.671,material="surf")
                puddle(g,rng,(0,.021,1.16),2.2,1.86)
            shore_light(g,(s*5.367,.081,63.213),rng)
            # Lamp standards and stacked ballast for the wrecked mooring.
            for j in range(4):
                x=s*rng.uniform(9.4,12.41)
                z=rng.uniform(62.61,63.58)
                block(g,rng,"basalt",(x,-.15,z),(.46,.79,.53),sides=6)
            spar(g,(s*4.452,.17,63.89),(s*4.452,2.16,63.89),.183,bindings=(.13,.77,.89))
            line(g,(s*4.437,1.896,63.89),(s*4.561,3.85,56.14),.054,sag=.34)
            l=(s*4.32,2.68,54.89)
            g.box("stone",l,(.54,4.76,.49))
            lantern(g,(s*4.31,5.336,54.91),scale=1.44,light=20700,radius=7.6)
            # Tall faded pennants hang from the outer parapet at the water gate.
            pennant(g,rng,(s*6.372,13.69,58.693),1.79,8.25,m="sail",shred=.37,gust=(1,3,.164,1.31+s*1.71))
            g.beam("bronze",(s*6.372,13.89,57.56),(s*6.372,13.69,58.793),.107)
            chain(g,(s*6.31,14.31,57.81),(s*5.63,10.07,58.12),.076,sag=.043)
            for x in (4.39,4.91):
                g.beam("iron",(s*x,4.72,53.42),(s*x,10.82,53.42),.173,.143)
        # Three of the original gate teeth have survived the initial flood.
        with g.frame((0,3.93,52.61)):
            gate_arch(g,8.03,4.737,3.231,width=.619,depth=1.44,step=9,top=9.183,span=5.8)
            for s in (-1,1):
                g.box("wall",(s*5.31,2.39,0),(1.26,4.82,1.4))
                chain(g,(s*3.63,4.237,.36),(s*3.63,8.061,.311),.096,sag=.051,style=2)
                lantern(g,(s*3.63,3.593,.37),scale=1.19,light=11700,radius=5.16)
                for j in range(3):
                    x=s*(2.49+.42*j)
                    lower=4.165-rng.uniform(.017,.84)
                    g.box("iron",(x,5.57,.087),(.12,2*(5.57-lower),.131))
                    g.pole("bronze",(x,lower,.087),(x,lower-.28,.087),.129,r2=.012,sides=4)
        # Approach has static handrails over the dry slit drains.
        for sign in (-1,1):
            x=sign*3.61
            g.beam("bronze",(x,.006,63.91),(x,3.979,52.05),.067,.052,front=X)
        for i in range(109):
            side=rng.choice((-1,1))
            x=side*rng.uniform(3.2,3.95)
            z=rng.uniform(52.26,63.816)
            y=(64-z)/3
            grit(g,rng,"basalt",(x,y+.016,z),rng.uniform(.019,.087))


def cloister_sign(g):
    # A second marker faces down the yard. The big emblem over the east
    # entrance is almost edge-on when seen at the foot of the west steps.
    with g.frame((5.261,7.128,25.9),turn=-.51):
        g.pole("iron",(0,0,-.17),(0,0,.147),.869,sides=20)
        mark(g,"cloister",(0,0,.163),.687)
        g.ring("bronze",(0,0,.059),.884,.091,.229,steps=24)
        for z in (-.18,.161):
            g.beam("bronze",(-.511,.571,z),(-.511,1.55,z),.063)
            g.beam("bronze",(.511,.571,z),(.511,1.55,z),.063)
        g.box("bilge",(0,1.71,0),(2.31,.284,.426))
        g.beam("iron",(-1.037,1.71,0),(.981,1.72,-2.14),.144)


def stalls(g,rng):
    with g.section("guild_yard"):
        # Inverted corbels and buttresses on the salt shed. A frame for each
        # of the three doors, with enough air above the blade at the exits.
        for x in (-11.81,-7.43,7.76):
            rise=8.24
            with g.frame((x,4,26.091)):
                lancet(g,(0,.813,.012),1.091,5.231,frame=.236,depth=.164,order=1)
                for j in range(4):
                    g.box("iron",((j-1.5)*.49,2.913,.096),(.073,4.17,.094))
                g.box("bronze",(0,2.088,.146),(2.23,.087,.119))
                g.box("oak",(0,6.737,.41),(2.807,.114,1.191))
                for s in (-1,1):
                    g.beam("iron",(s*.915,5.83,.087),(s*.915,6.716,.9),.088)
        cloister_sign(g)
        # The lower brazier stood here when the crews used the yard.
        for x in (-10.76,-7.696,-5.24):
            with g.frame((x,4,51.871),turn=pi):
                lancet(g,(0,.443,.026),1.097,5.158,frame=.218,depth=.201,order=2)
                anchor(g,(0,.976,.218),1.74,m="bronze")
                if x<-6:
                    lantern(g,(0,3.741,.347),scale=1.181,light=9920,radius=6.91,bracket=0.43)
        for x in (5.714,8.336):
            with g.frame((x,4,51.819),turn=pi):
                lancet(g,(0,.981,.037),.922,4.437,frame=.204,depth=.153)
                for k in (-.66,-.332,0,.332,.66):
                    g.box("iron",(k,2.626,.111),(.081,3.561,.117))
        for x,z,h in ((-12.941,46.419,1),(-12.941,30.29,1),(9.928,46.31,-1),(9.928,30.49,-1)):
            with g.frame((x,4,z),turn=h*pi*.5):
                for i in (-1,1):
                    dx=i*1.764
                    lancet(g,(dx,.541,.014),1.117,4.549,frame=.246,depth=.176)
                    g.box("bronze",(dx,2.018,.193),(2.194,.127,.148))
                    for k in (-.81,-.41,0,.41,.81):
                        g.box("oak",(dx+k,2.319,.113),(.127,3.591,.131))
                pier(g,(0,0,-.23),5.436,.477,order=1)
                for i in range(6):
                    a=i*1.156-2.89
                    g.beam("bilge",(a,6.97,.027),(a,5.659,1.41),.154,1.144,front=X)
                g.beam("oak",(-3.496,5.56,1.382),(3.496,5.56,1.382),.194,.218)
                for i in (-1,0,1):
                    g.beam("oak",(i*2.83,4.28,.071),(i*2.83,5.56,1.399),.164,.157)
                lantern(g,(0,3.776,.531),scale=1.2,light=8840,radius=6.347,bracket=0.68)
        # Work harnesses, chains and a partially furled awning.
        for z in (29.117,45.66):
            a=(-12.52,10.74,z)
            b=(9.681,10.412,z+1.251)
            line(g,a,b,.044,sag=2.1,segments=12)
            line(g,offset(a,Y,.56),offset(b,Y,.39),.057,sag=1.24,segments=13)
            for j in range(7):
                t=.052+j*.1324
                p=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t-8.4*t*(1-t),z+1.251*t)
                if z>40 and j%2==0:
                    g.beam("line",p,offset(p,Y,-.29),.032)
                    lantern(g,offset(p,Y,-.62),scale=.611)
                else:
                    canvas(g,rng,"linen" if j%3 else "sail",p,add(p,(.64,-.061,.031)),
                           add(p,(.22,-1.62,.28)),add(p,(.8,-1.396,.29)),
                           across=5,down=4,blow=.214,scallop=.059,shred=.381)
        # The ward gate winch drums have channels, cross-bridges and a shaft.
        with g.frame((0,4,12.472)):
            g.box("iron",(0,6.391,-.29),(7.22,.261,.271))
            for s in (-1,1):
                flywheel(g,(s*2.871,6.267,.049),.563,spokes=6,teeth=18)
                chain(g,(s*2.862,6.01,.012),(s*2.848,7.39,.109),.072,sag=.019)
        with g.frame((9.62,4,37),turn=-pi*.5):
            g.box("iron",(0,6.238,-.224),(5.76,.291,.361))
            for s in (-1,1):
                flywheel(g,(s*2.14,6.182,.13),.52,spokes=6,teeth=18)
        # Visible lantern niche and the far side of the eastern arcade.
        with g.frame((-4.918,4,18.783),turn=pi*.5):
            for x in (-4.221,-.13,3.92):
                lancet(g,(x,.917,.036),1.351,5.62,frame=.288,depth=.208,order=2)
                g.box("iron",(x,2.011,.168),(2.611,.139,.161))
                for k in (-1.02,-.51,0,.51,1.02):
                    g.box("iron",(x+k,2.52,.131),(.083,3.13,.108))
            pennant(g,rng,(-.13,6.1,.333),1.58,4.073,m="sail",shred=.46)
    with g.section("yard_paving"):
        # Rain has washed out the walking line where both route gutters meet.
        for x in (-3.11,3.11):
            channel(g,(x,4,31.983),39.48,.239,slots=104)
            g.box("bronze",(x+.214,4.014,32),(.063,.028,39.53),omit="b")
        for z in (34.765,41.232):
            channel(g,(-8.04,4,z),9.319,.229,turn=pi*.5,slots=22)
        channel(g,(4,4,22.64),1.87,.31,turn=pi*.5,slots=7)
        for i in range(17):
            x=rng.choice((-1,1))*rng.uniform(4.09,9.3)
            z=rng.uniform(26.491,51.162)
            puddle(g,rng,(x,4.009+i*.00039,z),rng.uniform(.36,1.47),rng.uniform(.266,.989))
        with g.frame((-8,4.011,46),axes=UP):
            for j,(r,w) in enumerate(((1.179,.191),(1.352,.083),(1.59,.102),(2.149,.074))):
                g.ring("bronze" if j%2 else "cold",O,r,w,.021,steps=22,start=-pi*.44,end=pi*1.44)
        for i in range(8):
            a=i*pi/7
            candles(g,(-8-1.74*cos(a),4.022,46.381+1.764*sin(a)),rng,n=4,s=.72)
        for k in range(210):
            z=rng.uniform(26.43,51.8)
            x=rng.choice((-1,1))*rng.uniform(7.84,9.81)
            if x<0:
                x-=2.76
            if (34<z<42 and x<0) or (34<z<40 and x>0):
                continue
            grit(g,rng,"stone" if k%4 else "basalt",(x,4.01,z),rng.uniform(.03,.151))
        for x,z in ((-11.947,47.79),(-11.49,32.19),(8.56,48.67),(7.492,27.23)):
            for j in range(4):
                a=(x+rng.uniform(-.347,.6),4.061,z+rng.uniform(-.91,.73))
                b=add(a,(rng.uniform(-.814,.76),rng.uniform(-.04,.023),rng.uniform(.62,2.01)))
                g.beam("bilge",a,b,rng.uniform(.094,.273),.064,front=Y)
    for x,z,tag in ((-9.78,46,"black"),(5.013,32.61,"tide"),(-1,37.34,"wet"),(-1.321,16.3,"kelp")):
        stain(g,tag,(x,3.978,z),(3.14,4.411),turn=.61,opacity=.71,gain=.28)


def build(g):
    rng=Random(344143)
    scuppers(g,rng)
    stalls(g,rng)
