"""Playable mechanisms. Every moving assembly shares the motion survey.

The lifting wedges, bell yokes, two chain eyes and stone tripods are full
geometry. Their origins remain in the world so the same mechanisms appear
in play, in close-up, and in the two different views of the last sluice.
"""
from __future__ import annotations

from math import sin,cos,tau,pi,sqrt
from random import Random

from castle.plan import GATES,MOTION,PLACES
from castle.stonework import O,Y,X,Z,add,sub,mul,offset,lerp
from castle.gothic import chain,wheel,pier,gate_arch,lancet
from castle.rigging import spar,canvas,line,lantern,bollard,barrel,crate


AMBER=(1,.52,.19)
CYAN=(.22,.71,1)


def mark(g,kind,c,r,*,m=None,ring=True):
    """The branch seal. Paired hammers are orange. A chalice is blue."""
    m=m or ("ember" if kind=="forge" else "blue")
    with g.frame(c):
        if ring:
            g.ring("bronze",O,r,.11*r,.18*r,steps=24,start=-.33*pi,end=pi*1.33)
            g.ring(m,(0,0,.088*r),r,.043*r,.023*r,steps=23,start=-.313*pi,end=1.313*pi)
        if kind=="forge":
            for s in (-1,1):
                a=(-s*.47*r,-.51*r,.106*r)
                b=(s*.43*r,.47*r,.106*r)
                g.beam(m,a,b,.107*r,.081*r)
                g.beam(m,(b[0]+s*.214*r,b[1]-.212*r,b[2]),(b[0]-s*.278*r,b[1]+.273*r,b[2]),.221*r,.121*r)
        else:
            g.prism(m,[(-.12*r,-.14*r),(.12*r,-.14*r),(.41*r,.27*r),(-.41*r,.27*r)],.05*r,.13*r)
            g.box(m,(0,.38*r,.088*r),(.99*r,.094*r,.08*r),omit="n")
            g.box(m,(0,-.34*r,.09*r),(.13*r,.49*r,.1*r),omit="n")
            g.box(m,(0,-.56*r,.109*r),(.67*r,.12*r,.1*r),omit="n")
            g.prism(m,[(0,.55*r),(.09*r,.674*r),(0,.867*r),(-.09*r,.674*r)],.05*r,.127*r)


def gate_leaf(g,width,height,*,marking=False,solid=False):
    """Through-riveted salt gates. Two lateral guild seals mark the ward gate."""
    hw=width*.5
    # Deep iron surround, ironwood lower courses, open teeth above.
    for s in (-1,1):
        g.box("iron",(s*(hw-.129),height*.5,0),(.258,height,.431))
        g.box("bronze",(s*(hw-.29),height*.5,.13),(.057,height-.05,.109))
    rows=max(8,round(width/.386))
    for j in range(rows):
        x=(j+.5)/rows*(width-.39)-hw+.195
        with g.shift(.151*j,.372*j):
            h=height-.11 if solid else height*.33+.052*sin(j*tau*.3)
            g.box("bilge",(x,h*.5+.075,-.021),((width-.39)/rows-.008,h,.239))
        g.box("iron",(x,height*.506,.093),(.095,height*.94,.135))
        if not solid:
            g.prism("iron",[(x,-.039),(x+.142,.391),(x,.631),(x-.142,.391)],-.18,.169)
        if j%2==1:
            for y in (.31,h*.91,height-.593):
                g.pole("bronze",(x,y,.11),(x,y,.234),.067,sides=7,r2=.049)
    for y,h in ((.42,.19),(height*.314,.184),(height*.77,.172),(height-.318,.383)):
        g.box("iron",(0,y,0),(width+.052,h,.36))
        g.box("bronze",(0,y,.19),(width-.21,h*.144,.06))
    for sign in (-1,1):
        for j in range(3):
            x0=sign*(width-.56)*.49*j/3
            x1=sign*(width-.56)*.49*(j+1)/3
            g.beam("bronze",(x0,height*.317,.11),(x1,height*.769,.11),.089,.077)
            g.beam("bronze",(x1,height*.317,.11),(x0,height*.769,.11),.089,.077)
        if marking:
            k="forge" if sign<0 else "cloister"
            x=sign*width*.277
            g.pole("iron",(x,height*.526,.103),(x,height*.526,.194),.817,sides=20)
            mark(g,k,(x,height*.526,.231),.681,m="bronze")
    wheel(g,(0,height*.534,.276),min(width*.147,1.35),spokes=11,order=2)


def doors(g):
    poses={"ward":((0,4,12),0,8,5.25),"shortcut":((10,4,37),-pi*.5,6,5.21),
           "arena":((0,23,-39),0,8,6.17)}
    for name,(c,yaw,w,h) in poses.items():
        i=GATES[name]["parts"][0][0]
        with g.section(name+"_door",body=i,origin=c),g.frame(c,turn=yaw):
            gate_leaf(g,w,h,marking=name=="ward")
        # A bronze relief always shows the guild. Ringing its bell pushes
        # the luminous inlay out of the iron backing and into the relief.
        if name=="ward":
            for sign,key,kind in [(-1,"fire_seal","forge"),(1,"rain_seal","cloister")]:
                centre=(sign*w*.277,c[1]+h*.526,c[2])
                with g.section(key,body=MOTION[key][0][0],origin=centre):
                    mark(g,kind,centre,.681)
    with g.section("portcullis"):
        for name,(c,yaw,w,h) in poses.items():
            with g.frame(c,turn=yaw):
                for s in (-1,1):
                    for z in (-.58,.58):
                        x=s*(w*.5-.056)
                        g.box("iron",(x,h*.5,z),(.124,h,.164),omit="b")
                    chain(g,(s*w*.342,h-.338,-.14),(s*w*.342,h+3,-.14),.138,sag=.02)
                    g.pole("bronze",(s*w*.36,h+.93,-.33),(s*w*.36,h+.93,.44),.314,sides=9)
                for j in range(11):
                    x=(j-5)*w/11
                    rise=2.8*(1-(abs(j-5)/6)**2)
                    g.beam("iron",(x,h-.24,.038),(x,h+rise,.038),.072,.125)
    with g.section("ward_lights"):
        for sign in (-1,1):
            with g.frame((sign*4.49,4,12)):
                g.beam("bronze",(0,2.41,.84),(0,2.89,1.36),.102)
                lantern(g,(0,3.21,1.36),scale=1.39,blue=sign>0,light=14860,radius=6.9)
        for sign in (-1,1):
            with g.frame((10,4,37),turn=-pi*.5):
                lantern(g,(sign*3.46,2.92,1.14),scale=1.19,light=6970,radius=6.61,bracket=0.74)


def fire(g,p,r,h,rng,*,blue=False):
    """Bent ribs of a flame: each tongue narrows as it lifts off the coal."""
    m="blue" if blue else "flame"
    with g.frame(p):
        for i in range(13):
            t=tau*i/13
            d=r*rng.uniform(.28,.92)
            k=h*rng.uniform(.38,.96)
            a=(cos(t)*d,.01,sin(t)*d)
            b=(a[0]*.85+rng.uniform(-.12,.12),k*.52,a[2]*.74)
            c=(a[0]*.57+.12*k,k,a[2]*.69-.12*k)
            radius=rng.uniform(.18,.33)*r
            g.pole("incandescent" if i%3 else "wick",a,b,radius,r2=.57*radius,sides=5,cap=False)
            g.pole("incandescent" if i%3 else "wick",b,c,radius*.59,r2=.009,sides=5,cap=False)
        g.lathe(m,O,[(0,r*.91),(.23*h,r*.72),(.72*h,r*.16)],sides=9)
        for a in range(5):
            u,v=cos(a*1.36)*r,sin(a*1.36)*r
            g.pole("wick",(u*.54,.64*h,v*.67),(u*.56,h*rng.uniform(.87,1.24),v*.57),.019,r2=.006,sides=3)


def hearth(g,c,rng,*,ornate=True,r=1,light=35200):
    with g.frame(c):
        s=r
        g.lathe("stone",O,[(0,.786*s),(.12*s,.78*s),(.21*s,.67*s),(.31*s,.66*s),
                            (.37*s,.55*s),(.76*s,.39*s),(.85*s,.53*s)],sides=10,smooth=False)
        g.lathe("bronze",O,[(.24*s,.68*s),(.33*s,.66*s),(.43*s,.612*s),(.52*s,.56*s)],sides=10)
        g.lathe("iron",O,[(.77*s,.37*s),(1.03*s,.63*s),(1.3*s,.748*s),(1.35*s,.751*s)],sides=12)
        g.lathe("bronze",O,[(1.18*s,.711*s),(1.236*s,.779*s),(1.31*s,.773*s)],sides=12)
        g.lathe("ember",O,[(1.33*s,.66*s),(1.369*s,.65*s)],sides=16)
        for i in range(12):
            with g.frame(turn=tau*i/12):
                g.beam("bronze",(0,.69*s,.375*s),(0,1.42*s,.737*s),.079*s,.081*s)
                g.pole("iron",(0,1.27*s,.73*s),(0,s*(1.71 if i%3==0 else 1.53),.73*s),.084*s,
                       r2=.009,sides=5,cap=False)
        if ornate:
            wheel(g,(0,1.97*s,-.62*s),.81*s,spokes=11,order=2,light="wick")
            for sign in (-1,1):
                g.beam("iron",(sign*.38*s,.91*s,-.31*s),(sign*.77*s,2.04*s,-.63*s),.076*s)
        fire(g,(0,1.341*s,0),.55*s,.95*s,rng)
        g.lamp((0,1.959*s,.12*s),AMBER,light,9.81,emission=(8,3.51,.71))


def rests(g):
    rng=Random(7390)
    with g.section("beacons"):
        for k in ("rest","high"):
            hearth(g,PLACES[k],rng)
    with g.section("relic_plinth"):
        with g.frame(PLACES["relic"],turn=pi*.5):
            g.box("stone",(0,.091,0),(1.395,.182,1.34))
            g.lathe("stone",O,[(.15,.68),(.29,.64),(.33,.51),(.77,.39),(.83,.57),(.89,.64),(1.034,.64)],
                    sides=8,smooth=False)
            g.lathe("bronze",O,[(.61,.473),(.68,.47)],sides=8)
            g.lathe("bronze",O,[(.986,.681),(1.073,.68)],sides=8)
            wheel(g,(0,1.87,-.57),.73,spokes=9,order=2)
            for s in (-1,1):
                g.beam("iron",(s*.49,.88,-.43),(s*.68,1.97,-.58),.073)
    from castle.register import HEIGHT
    p=offset(PLACES["relic"],Y,HEIGHT)
    with g.section("golden_vial",body=MOTION["relic"][0][0],origin=offset(p,Y,1.74)),g.frame(p,turn=pi*.5):
        g.lathe("wick",O,[(1.19,.114),(1.29,.194),(1.48,.21),(1.61,.094),(1.79,.083)],sides=12)
        g.lathe("bronze",O,[(1.071,.175),(1.143,.21),(1.21,.159),(1.29,.196),(1.35,.219)],sides=12)
        g.lathe("bronze",O,[(1.56,.158),(1.647,.122),(1.73,.124),(1.79,.155),(1.838,.132)],sides=12)
        g.ring("bronze",(0,1.953,0),.116,.046,.069,steps=14)
        for i in range(8):
            with g.frame(turn=i*pi/4):
                g.beam("bronze",(0,1.31,.207),(0,1.59,.18),.032)
        g.world.append(f"{MOTION['relic'][0][0]}.light 1 .63 .21 19100 6.5")
        g.counts["lamps"]+=1


def bell(g,kind):
    c=PLACES[kind]
    yaw=pi*.5 if kind=="forge" else 0
    hot=kind=="forge"
    colour=AMBER if hot else CYAN
    light="ember" if hot else "blue"
    other="iron" if hot else "bronze"
    with g.section(kind+"_yoke"),g.frame(c,turn=yaw):
        g.box("stone",(0,.061,0),(3.43,.122,2.49))
        for s in (-1,1):
            x=s*1.38
            g.box("stone",(x,.29,0),(.695,.54,1.95))
            g.box("iron",(x,.58,0),(.69,.14,1.81))
            g.box("oak",(x,2.93,0),(.44,4.7,.58))
            for z in (-.74,.74):
                g.beam("iron",(x,.53,z),(x,2.76,0),.16,.14)
                g.beam("bronze",(x,.64,z),(x,1.39,.159*z),.065,.104)
            for y in (.81,1.01,2.76,4.39,4.93):
                g.box("iron",(x,y,0),(.54,.185,.645))
                g.pole("bronze",(x,y,.29),(x,y,.385),.051,sides=6)
            g.pole("bronze",(x,4.83,0),(x,5.79,0),.196,r2=.018,sides=6)
            g.pole("bronze",(x,4.23,-.431),(x,4.23,.431),.22,sides=9)
            chain(g,(s*.75,5.34,.04),(x,3.35,.02),.084,sag=.25)
        g.box("oak",(0,5.081,0),(3.5,.45,.68))
        g.box("iron",(0,5.324,0),(3.64,.18,.81))
        g.box("bronze",(0,5.134,.361),(3.29,.082,.062))
        for x in (-.83,-.45,.45,.83):
            g.box("iron",(x,5.109,0),(.12,.562,.754))
        mark(g,kind,(0,5.124,.51),.61)
        g.lamp((0,2.43,.72),colour,25500,7.9,emission=(.93,3,5) if not hot else (7,2.6,.6))
        g.lamp((0,.63,0),colour,8500,4.8)
        for s in (-1,1):
            lantern(g,(s*1.424,1.37,1),scale=.81,blue=not hot,bracket=1.04)
    with g.section(kind+"_bell",body=MOTION[kind][0][0],origin=c),g.frame(c,turn=yaw):
        g.lathe("bronze",O,[(2.82,.31),(2.62,.49),(1.68,.78),(1.41,.945),(1.37,1.03),
                             (1.42,1.096),(1.53,1.091),(1.61,1.004),(1.71,.96),(1.78,.91),
                             (2.03,.857),(2.61,.713),(2.83,.682),(3.08,.617),(3.22,.445),(3.267,.237)],
                sides=24,cap=False)
        for y,r,t in ((1.498,1.115,.067),(1.714,.969,.051),(1.867,.921,.034),
                      (2.776,.719,.061),(2.862,.702,.037),(3.142,.574,.057)):
            g.lathe(other,O,[(y-t*.5,r),(y+t*.5,r-.006)],sides=24)
        g.lathe(light,O,[(1.59,1.04),(1.63,1.014)],sides=24,cap=False)
        g.lathe("iron",O,[(.61,.158),(.76,.241),(.93,.229),(1.05,.113),(2.84,.086)],sides=12)
        g.lathe(light,O,[(.715,.243),(.789,.254)],sides=12)
        for i in range(8):
            with g.frame(turn=i*pi/4):
                g.pole("iron",(0,1.895,.906),(0,2.72,.712),.049,sides=6,cap=False)
                g.pole("bronze",(0,2.61,.738),(0,2.795,.741),.071,sides=6)
        g.pole("iron",(0,2.313,.669),(0,2.313,.917),.458,sides=16)
        mark(g,kind,(0,2.318,.937),.434)
        g.ring("bronze",(0,3.483,0),.26,.14,.21,steps=12)
        g.pole("iron",(0,3.568,0),(0,5.019,0),.087,sides=9)


def eyes(g):
    with g.section("breach_rings"):
        for k in ("ring_w","ring_e"):
            with g.frame(PLACES[k],turn=(pi*.5 if k=="ring_w" else -pi*.5)):
                g.ring("bronze",O,.538,.154,.191,steps=28)
                g.ring("iron",O,.628,.047,.142,steps=28)
                g.ring("wick",O,.547,.038,.207,steps=28)
                for i in range(8):
                    a=i*pi/4
                    g.pole("iron",(.541*cos(a),.541*sin(a),-.147),(.541*cos(a),.541*sin(a),.147),.049,sides=6)
                g.pole("iron",(0,.484,0),(0,1.04,0),.154,sides=8)
                for s in (-1,1):
                    g.beam("iron",(0,.84,0),(s*1.647,2.52,0),.12)
                    chain(g,(s*.141,.85,0),(s*.659,3.18,0),.087,sag=.081,style=2)
                    g.ring("bronze",(0,.787,.154*s),.159,.063,.071,steps=10)
                g.lamp((0,.91,.29),(1,.73,.32),15800,5.36,emission=(3.91,2.301,.52))


def winch(g):
    with g.section("sluice_winch"):
        with g.frame(PLACES["shortcut"],turn=pi*.5):
            g.box("stone",(0,.163,0),(1.45,.327,1.113))
            for s in (-1,1):
                g.box("oak",(.502*s,.68,0),(.2,.82,.59))
                g.box("iron",(.502*s,1.085,0),(.26,.17,.652))
            g.pole("oak",(-.546,.742,0),(.545,.742,0),.309,sides=12)
            for i in range(-4,5):
                g.pole("line",(i*.085-.039,.752,0),(i*.085+.039,.752,0),.335,sides=12)
            for s in (-1,1):
                with g.frame((.65*s,.752,0),turn=pi*.5):
                    wheel(g,O,.42,spokes=7,order=1)
            g.beam("bronze",(0,.739,.03),(0,1.47,.37),.089)
            g.pole("wick",(-.235,1.47,.37),(.235,1.47,.37),.074,sides=8)
            g.lamp((0,1.61,.4),AMBER,9300,5.22,emission=(2,1.15,.36))
        for x in (11,18,24.5):
            y=(x-10)*.375+4
            for z in (33.54,40.46):
                g.pole("iron",(x,y+.83,z),(x,y+1.261,z),.14,sides=7)
        for z in (33.54,40.46):
            chain(g,(10.19,5.38,z),(26.53,11.19,z),.077,sag=.08)


def controls(g):
    with g.section("decisions"):
        for key in ("quench","break"):
            cool=key=="quench"
            light="blue" if cool else "ember"
            with g.frame(PLACES[key]):
                g.box("stone",(0,.133,0),(1.45,.27,1.35))
                g.box("iron",(0,.392,0),(1.22,.25,1.04))
                g.box("bronze",(0,.533,0),(1.24,.104,1.09))
                g.box("iron",(0,.781,0),(1.09,.517,.88))
                g.box(light,(0,.84,.454),(.818,.061,.092))
                g.box("iron",(0,1.047,0),(1.141,.088,.939))
                for s in (-1,1):
                    g.box("bronze",(s*.47,.88,.41),(.069,.631,.126))
                name="blue_handle" if cool else "gold_handle"
                # The glove grasps the slim bronze waist between the lit sleeves.
                # All three pieces share the axle at the foot of the rods.
                with g.joint(name,MOTION[name][0][0],g.point((0,1.07,0))):
                    def bar(x):
                        return x,1.69,.27
                    for s in (-1,1):
                        g.pole("grip_cold" if cool else "grip_hot",bar(s*.16),bar(s*.45),.096,sides=10)
                    g.pole("bronze",bar(-.102),bar(.102),.0175,sides=10,cap=False)
                    for s in (-1,1):
                        g.pole("bronze",bar(s*.101),bar(s*.153),.0175,r2=.096,sides=10,cap=False)
                        for u,v in ((.151,.18),(.248,.265),(.304,.333),(.422,.458)):
                            g.pole("bronze",bar(s*u),bar(s*v),.103,sides=10)
                        g.pole("bronze",(s*.313,1.07,0),(s*.313,1.671,.26),.072,sides=7)
                wheel(g,(0,1.97,-.451),.55,m="bronze",core="iron",spokes=9,order=2,light=light)
                g.ring(light,(0,1.97,-.391),.401,.037,.081,steps=20,start=-.28*pi,end=pi*1.28)
                for s in (-1,1):
                    g.beam("iron",(s*.32,.88,-.42),(s*.46,1.891,-.45),.074)
                g.lamp((0,1.97,-.302),CYAN if cool else AMBER,23100,7.11)
    p=(0,23,-64.23)
    with g.section("sea_door",body=MOTION["break"][0][0],origin=p),g.frame(p):
        gate_leaf(g,11.11,8.18,solid=True)
        for s in (-1,1):
            for h in (1,3.7,6.3):
                g.beam("iron",(s*.436,h-.37,.21),(s*5.25,h+1.36,.21),.34,.278)
        g.pole("iron",(0,3.93,.11),(0,3.93,.47),1.76,sides=24)
        wheel(g,(0,3.942,.55),1.74,spokes=17,order=2,light="wick")
    with g.section("floodwater",body=MOTION["flood"][0][0],origin=(0,22.64,-52)):
        g.quad("brine",(-13,22.64,-39),(13,22.64,-39),(13,22.64,-65),(-13,22.64,-65))


def build(g):
    doors(g)
    rests(g)
    bell(g,"forge")
    bell(g,"cloister")
    eyes(g)
    winch(g)
    controls(g)
