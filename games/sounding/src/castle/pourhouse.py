"""Westward smelting platforms, trunnion furnaces and three gangways."""
from math import cos,sin,pi,tau
from castle.plan import BY_NAME,FEATURES
from castle.stonework import O,Y,X,Z,add
from castle.gothic import chain
from castle.ornament import compass,channel
from castle.rigging import spar,lantern,line
from castle.coast import grit,block,puddle
from castle.weathering import stain


def flow(g,m,lip,r,fall):
    """Falling iron arcs away from the mouth, narrowing as it accelerates."""
    with g.frame(lip):
        def p(j,angle):
            t=j/9
            a=r*(1-.31*t+.024*cos(angle*4+t*8))
            return .91*t+a*cos(angle),-t*t*fall, a*sin(angle)+.086*sin(t*4.4)
        for k in range(7):
            a=k*tau/7
            b=(k+1)*tau/7
            for j in range(9):
                g.quad(m,p(j,a),p(j,b),p(j+1,b),p(j+1,a),
                       uv=((.2*k,-j*.41),(.2*k+.2,-j*.41),(.2*k+.2,-j*.41-.41),(.2*k,-j*.41-.41)))


def lip(g,p,sign):
    """Heavy riveted guards enclose each side of a five metre furnace well."""
    x,y,z=p
    d=BY_NAME["forge_centre"]
    for s in (-1,1):
        a,b=z+s*2.35,z+s*2.43
        g.beam("iron",(-50,11.07,a),(-45,8.97,a),.19,.33,front=Z)
        g.beam("bronze",(-50,11.99,b),(-45,9.89,b),.082,.141,front=Z)
        g.beam("iron",(-50,11.92,b),(-45,9.82,b),.131,.16,front=Z)
        for j in range(11):
            u=-49.89+j*.478
            h=d.height(u,z)
            if j%5==0:
                g.box("iron",(u,h+.437,a),(.238,1.091,.262))
                g.box("bronze",(u,h+.956,a),(.271,.105,.3))
                g.pole("bronze",(u,h+.999,a),(u,h+1.092,a),.061,sides=6)
            else:
                g.box("iron",(u,h+.446,b),(.069,.946,.072))
        u,h=(-49.83,11.1) if s<0 else (-45.18,9)
        for t in (0,.652,.879):
            g.box("bronze" if t>.7 else "iron",(u,h+t,z),(.176,.13,4.811),omit="b")
        for j in range(9):
            g.box("iron",(u,h+.411,z+.5*j-2),(.087,.867,.091),omit="tb")
    # Charred supports for the broken east lip.
    for s in (-1,1):
        g.box("cold",(-49.82,9.59,z+1.12*s),(.31,2.77,.52))
        g.box("bronze",(-49.59,10.36,z+1.12*s),(.41,.148,.57))
    # A shallow physical trench. The reflective film remains below every step.
    g.box("magma",(x,8.636,z),(4.798,.046,4.81),omit="bnsew")
    for j in range(6):
        g.box("iron",(x,8.712,z-2.16+j*.869),(4.86,.125,.061))
    g.lamp((x+1.74,9.49,z),(1,.344,.105),47910,5.81,bulb=.021)


def kilderkin(g,p,sign,rng):
    """An oversized crucible on bronze axles, under a fixed charging hood."""
    with g.frame(p):
        for s in (-1,1):
            # Cast-iron posts and outer trunnion bearings.
            z=s*1.215
            g.box("iron",(-.394,5.67,z),(.721,12.33,.291),omit="bt")
            g.box("bronze",(-.142,5.67,z+s*.165),(.083,12.01,.087),omit="bt")
            for h in (.113,1.332,3.966,5.141,7.991,10.76):
                g.box("bronze",(-.394,h,z),(.83,.156,.392),omit="b")
            g.beam("iron",(-.411,1.027,z),(.591,3.154,z),.232,.244)
            g.beam("iron",(-.411,5.364,z),(.591,3.154,z),.196,.231)
            g.pole("bronze",(.011,3.144,z*.71),(.011,3.144,z*1.31),.413,sides=10)
            g.pole("iron",(.011,3.144,z*1.03),(.011,3.144,z*1.36),.221,sides=8)
        # Tilt both lips toward the lower platform. Their exhaust pipes meet
        # the timber trusses overhead, leaving a broad slit of orange light.
        a=-.69 if sign>0 else -.42
        axes=((cos(a),sin(a),0),(-sin(a),cos(a),0),Z)
        with g.frame((0,3.14,0),axes=axes):
            g.lathe("iron",O,[(-1.449,.583),(-1.26,.854),(-.49,1.131),(.59,1.172),
                             (.78,1.322),(.98,1.322),(1.04,1.263),(1.034,1.021),(.41,.937)],
                    sides=12,cap=False,smooth=False)
            for h,r in ((-1.23,.83),(-.64,1.12),(.42,1.197),(.88,1.35)):
                g.lathe("bronze",O,[(h-.063,r),(h+.058,r+.024)],sides=12,cap=False)
            for i in range(10):
                with g.frame(turn=i*.2*pi):
                    g.beam("iron",(0,-1.176,.843),(0,-.441,1.116),.073,.099)
                    g.beam("iron",(0,-.441,1.129),(0,.728,1.178),.073,.099)
                    for h in (-.611,.445):
                        g.pole("bronze",(0,h,1.07),(0,h,1.243),.073,sides=6)
            g.lathe("incandescent",O,[(.829,.995),(1.028,1.077)],sides=12)
            g.box("incandescent",(1.041,1.036,0),(.71,.218,.44))
        # Splashed slag and the neck of falling molten iron.
        p0=(1.295*cos(a)-1.04*sin(a),3.14+1.295*sin(a)+1.04*cos(a),0)
        flow(g,"incandescent",p0,.182 if sign>0 else .146,p0[1]+.51)
        g.lamp((1.7,2.47,.081),(1,.386,.088),65400,8.1,bulb=.032,emission=(5.4,1.16,.19))
        for i in range(22):
            q=(rng.uniform(1.81,2.438),rng.uniform(-.31,-.17),rng.uniform(-.634,.61))
            block(g,rng,"basalt",q,(rng.uniform(.057,.134),rng.uniform(.076,.224),rng.uniform(.106,.212)),sides=5)
        # Smoke-black hood, crown bands and the long hollow stack.
        g.lathe("iron",(-.21,0,0),[(4.793,1.533),(5.16,1.533),(6.679,.789),(11.87,.635)],sides=10,smooth=False)
        for h,r in ((4.87,1.573),(5.23,1.55),(6.64,.869),(8.64,.808),(10.787,.74)):
            g.lathe("bronze",(-.21,h,0),[(0,r),(.156,r)],sides=10,cap=False)
        for i in range(6):
            with g.frame((-.21,0,0),turn=i*tau/6):
                g.beam("iron",(0,5.091,1.522),(0,6.821,.799),.117)
        g.box("iron",(-.427,10.218,0),(.61,.43,3.41))
        for s in (-1,1):
            chain(g,(-.38,10.167,s*1.598),(.064,3.461,s*1.54),.127,sag=.081)


def platforms(g,rng):
    with g.section("smelting_pits"):
        # The bell stands on the upper bank. Stepped bridges cross two
        # incandescent wells, each supported by its own inclined stone bed.
        g.box("wall",(-55.5,9.573,38),(11,2.62,28),omit="tb")
        for key in ("forge_north","forge_centre","forge_south"):
            d=BY_NAME[key]
            mid=(d.z0+d.z1)*.5
            with g.frame((0,0,mid)):
                g.prism("cold",[(-50,8.336),(-45,8.336),(-45,8.85),(-50,10.931)],-2.957,2.957)
            for z in (d.z0+.171,d.z1-.171):
                g.beam("bronze",(-50,11.183,z),(-45,9.083,z),.08,.157,front=Z)
            for x,h in ((-50,11.1),(-45,9)):
                g.box("iron",(x,h+.012,mid),(.299,.052,5.947),omit="b")
                for i in range(15):
                    g.pole("bronze",(x,h+.026,mid+(i-7)*.4),(x,h+.051,mid+(i-7)*.4),.051,sides=6)
        for p in FEATURES["pourers"]:
            sign=1 if p[2]>38 else -1
            lip(g,p,sign)
            kilderkin(g,p,sign,rng)
            stain(g,"ember",(-44.1,8.96,p[2]),(3.21,6.42),gain=.53,opacity=.68)
            stain(g,"rust",(-50.67,11.06,p[2]),(3.04,5.8),gain=.39,opacity=.68)
    with g.section("anvil_floor"):
        compass(g,(-56,11.11,38),2.66,points=16,order=1)
        for x,y,z,w in ((-43.75,9,38,22.87),(-51.27,11.1,38,23.1)):
            for offset in (-.16,.16):
                channel(g,(x+offset,y,z),w,.169,turn=0,slots=36,wet=offset>0)
        for sign in (-1,1):
            for x,y,l in ((-54.636,11.1,8.49),(-41.19,9,7.11)):
                channel(g,(x,y,38+sign*7.68),l,.436,turn=pi*.5,slots=26,wet=False)
                g.box("bronze",(x,y+.024,38+sign*3.09),(l,.046,.09),omit="b")
            for j in range(64):
                x=rng.choice((-1,1))
                x=rng.uniform(-59.72,-50.42) if x<0 else rng.uniform(-44.763,-37.32)
                y=11.1 if x<-50 else 9
                z=38+sign*rng.uniform(11,13.8)
                grit(g,rng,"basalt",(x,y+.012,z),rng.uniform(.047,.171))
            for j in range(7):
                x=rng.uniform(-58.39,-52)
                z=38+sign*rng.uniform(12.61,13.71)
                g.beam("iron",(x,11.161,z),(x+rng.uniform(-.9,1.32),11.17,z+rng.uniform(-.47,.62)),.079,.088)
        for i in range(36):
            x=rng.uniform(-44.86,-37.71)
            z=rng.uniform(24.67,51.47)
            if i%4==0:
                puddle(g,rng,(x,9.011+i*.00028,z),rng.uniform(.531,1.226),rng.uniform(.339,.781))
            else:
                grit(g,rng,"basalt",(x,9.017,z),rng.uniform(.061,.128))
