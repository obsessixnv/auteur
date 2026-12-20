"""Broken eastern cloister and the seats of the missing names."""

from math import cos, sin, tau

from . import carving, court, crown, figures, precinct
from .mason import block, bond, cap, group, line, piece, turn

H = 4.981
RISE = 3.78


def canopy(bay, *, ruined, closed, i):
    span = bay-1.159
    a = precinct.parapet(bay,4,join=True)
    if closed:
        a += [bond("basalt",(0,3.911,-.268),(bay,7.88,.597),12,5),
              block("nosing",(0,1.103,.012),(bay,.182,.662),.025),
              block("plinth",(0,7.393,-.14),(bay,.971,.682),.031),
              block("courses",(0,8.48,-.181),(bay,1.267,.57)),
              crown.lancet((0,1.411,.089),i,1.448,material="gallery")]
        for s in (-1,1):
            a += [crown.lancet((s*1.824,2.369,.037),i+1,.677,True,material="gallery"),
                  carving.relief("calcite",(s*1.58,1.314,.084),.564)]
    if not ruined:
        a += [
            piece("arch","plinth",(0,H,0),span=span,rise=RISE,thickness=.427,depth=.962,
                  stones=13,key=.073,joint=.013,bevel=.024,wear=.923),
            group((0,H,.506),carving.archivolt(span,RISE,11,False)),
            piece("arch_rail","basalt",(0,H,-.479),span=span,rise=RISE,
                  offset=.131,radius=.113)]
        if closed:
            a += court.cornice(bay,H+RISE+.53)
        else:
            # The far side of the open ribs carries the weather stain.
            a.append(piece("arch_rail","copper",(0,H,.486),span=span,rise=RISE,
                           offset=.414,radius=.034))
            a.append(group((0,H+RISE+.399,0),[spire(1.13)]))
    else:
        for sign,n in [(-1,4),(1,7)]:
            # Old shear faces. The falling half has dragged the cope off
            # to expose individual blocks on the spring line.
            for j in range(n):
                y=j*.369
                a.append(block("plinth",((span/2+.224-.044*j**1.39)*sign,H+.184+y,0),
                               (.492,.369,.845),.03,wear=.945,rotate=(0,0,sign*(6+j*2))))
    return a


def wheel(bay):
    """Two sight lines meet under the fruit. The iron still carries the outer ribs."""
    half = (bay-1.159)/2
    spring = H-.283
    boss = H+2.061
    rise = 1.736
    at = (0,boss,0)
    parts = [
        turn("plinth",(0,.943,0),[(.242,0),(.244,.13),(.149,.238),(.124,.414),
                    (.104,spring-1.16),(.169,spring-.996),(.219,spring-.953),
                    (.225,spring-.803),(.152,spring-.682)],10,smooth=False),
        line("nosing",(0,spring,0),[(0,0,0),(0,boss-spring-.837,0)],.132),
        piece("rim","plinth",at,orbit=.898,radius=.118,sides=8,segments=40),
        piece("rim","calcite",(0,boss,.066),orbit=.781,radius=.052,segments=40),
        piece("rim","copper",(0,boss,.134),orbit=.833,radius=.021,segments=40),
        piece("rim","iron",at,orbit=.212,radius=.059,segments=20),
        line("iron",at,[(0,.86,0),(0,RISE+H-boss+.187,0)],.07),
        line("iron",at,[(0,-.911,0),(0,.3,0)],.045),
        carving.pear((0,boss-.225,.031),"gilt",.455),
    ]
    for j in range(6):
        a = tau*j/6
        centre = (.487*sin(a),boss+.487*cos(a),0)
        parts.append(piece("rim","copper",centre,orbit=.243,radius=.041,segments=16))
    for sign in (-1,1):
        # The side windows open toward the trees behind Avel.
        x = sign*half*.5
        for m,r,z in [("plinth",.132,0),("nosing",.047,.118),("copper",.028,.137)]:
            parts.append(piece("arch_rail",m,(x,spring,z),span=half-.128,
                               rise=rise,radius=r,offset=0 if m!="copper" else .053))
        parts.extend([
            line("plinth",(0,spring,0),[(sign*(half-.063),0,0),
                            (sign*(half-.063),.419,0)],.137),
            line("iron",at,[(sign*.89,-.058,0),(sign*1.41,-.119,0),(sign*1.885,-.441,0)],.066),
            line("copper",at,[(sign*.539,.711,.024),(sign*.924,.933,.024),
                              (sign*1.034,.962,.024)],.056),
            line("iron",at,[(sign*.631,-.612,0),(x,-.636,0)],.062)])
    return parts


def spire(h):
    return turn("nosing",(0,0,0),[(.217,-.159),(.297,.041),(.284,.184),(.223,.217),
                (.159,h*.56),(.189,h*.61),(.149,h*.65),(.021,h)],8,smooth=False)


def chair(i,empty):
    # A name station has a slot through which the pearwood was fed.
    parts=[block("oak",(0,.227,0),(1.134,.436,.628),.041),
           block("oak",(0,.49,.013),(1.167,.089,.701),.026),
           block("copper",(0,.443,.319),(1.133,.044,.023),.006),
           block("shade",(0,.521,.02),(.316,.029,.094),.009),
           block("oak",(0,1.147,-.273),(1.104,1.618,.183),.037),
           block("iron",(0,1.343,-.178),(.811,.671,.059),.017),
           carving.relief("copper",(0,1.143,-.131),.395),
           block("gilt",(0,.942,-.141),(.51,.058,.032),.007),
           block("nosing",(0,1.984,-.284),(1.316,.11,.527),.017)]
    for s in (-1,1):
        parts += [
            turn("oak",(s*.519,0,.261),[(.055,.518),(.071,.556),(.059,.712),
                 (.081,.771),(.086,.924),(.062,.971)],10),
            block("oak",(s*.519,.902,.074),(.134,.127,.638),.031),
            carving.pear((s*.519,.949,.252),"gilt",.228,sides=8),
            turn("oak",(s*.52,0,-.214),[(.087,.824),(.091,1.087),(.061,1.112),
                 (.061,1.794),(.091,1.842),(.083,1.938)],8)]
    if not empty:
        parts.append(group((0,.537,.053),figures.vigil(993+i,4+i%3)))
    else:
        parts.append(line("oak",(0,0,0),[(0,.528,.041),(.05,1.039,-.04),(.21,1.558,.185),
            (.295,1.989,.231),(.443,2.615,-.353),(.603,2.559,-.687),
            (.713,3.16,-.744)],.056,8,cubic=9,end_radius=.016))
    return parts


def arcade(t,side,x,y,n,s):
    code = "fallow" if side<0 else "wild"
    yaw = -90*side
    length = s-n
    pitch = length/5
    t.wall(x-.167,x+.167,n,s,y-.35,y+.981)
    for i in range(6):
        z=n+i*pitch
        high = 2.81 if side>0 and i==3 else 3.168 if i==4 else 4.817
        pieces = [court.pier(0,0,H),block("plinth",(0,H+.39,-.018),(1.364,.764,1.276),.063),
                  turn("basalt",(0,H+.636,0),[(.649,-.038),(.53,.171),(.472,high-.629),
                           (.59,high-.489),(.48,high-.353),(.49,high)],8,smooth=False),
                  group((0,H+high,0),[spire(1.821)]),
                  block("iron",(0,2.362,.743),(.172,.127,.879),.016),
                  group((0,2.115,1.132),carving.droplight())]
        t.geometry(code+"crown"+str(i),[group((0,0,0),pieces,yaw)],at=(x,y,z))
        t.box((x-side*.101,y+H/2,z),(1.49,H,1.261))
        t.light((x-1.257*side,y+2.357,z),court.BRASS,14262,6.428)
        if i==5:
            continue
        mid=z+pitch/2
        closed = side<0 and i in (0,1,3,4) or side>0 and i==4
        profile=canopy(pitch,ruined=side>0 and i in (1,3),closed=closed,i=i)
        if side > 0 and i == 0:
            profile += wheel(pitch)
        t.geometry(code+"arch"+str(i),[group((0,0,0),profile,yaw)],at=(x,y,mid))
        if closed:
            t.wall(x-.251,x+.251,z,z+pitch,y+.981,y+H+RISE)
            t.light((x-1.527*side,y+3.777,mid),(.933,.533,.327) if i%2 else (.514,.632,1),
                    17017,7.136)
        if i in (0,2,4):
            empty = i==2 and side<0
            t.geometry(code+"seat"+str(i),[group((0,0,0),chair(i,empty),yaw)],
                       at=(x-side*.714,y,mid))
            t.box((x-side*.691,y+1.013,mid),(.793,2.026,1.23),"wood")
            if not empty:
                t.light((x-side*.91,y+.891,mid),court.GOLD,831,2.61)
