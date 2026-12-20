"""An oil-dark press, its stone approach and the start of the Long Walk."""

from math import cos, radians, sin, tau
from random import Random

import mill
from . import carving, court, crown, figures, method, objects, pont, precinct, site, service, cooper
from .mason import along, block, bond, cap, group, line, opening, piece, turn

W, E = 16.429, 31.263
N, S = -33.491, -20.979
Y = court.Y
X, Z = (W+E)/2, (N+S)/2
HIGH = 9.813
WIDTH = E-W
ENTRY, EXIT = W+2.848,E-2.848
OPEN = 3.876
FIRST, LAST = 22.73, 46.75
DECK = 5.138
BRIDGE = -15.62
PITCH = 4.71
EDGE = PITCH/2
LAND = -13.285
WARM = (1,.654,.322)


def approach(t):
    # The pear has grown through the gallery, shrinking the two western bays.
    threshold = court.EAST
    annex = 24.983
    method.floor(t,"easthall",threshold,annex,S,-16.219,Y)
    method.stone(t,"eastreturn",threshold,W,S,Y,4.217,
                 details=method.stem((.073,1.718,.403)))
    method.stone(t,"eastback",threshold,annex,-16.04,Y,2.447,side=-1,
                 cut=True,details=method.stem((3.136,1.031,.422)))
    method.stone(t,"eastlift",S,-16.001,annex,Y,6.273,axis="z",side=-1,
                 details=[pont.winter_rose()])
    # A stone coping over the low outer wall. Behind it the bridge starts.
    t.geometry("bridgeview",[
        block("nosing",((threshold+annex)/2,Y+2.52,-16.04),(annex-threshold,.214,1.065),.035),
        group(((threshold+annex)/2,Y+2.642,-16.04),
              court.frieze(annex-threshold,0,0,12)),
    ])
    for s in (-1,1):
        p = (ENTRY+s*2.319,Y+2.416,S+.799)
        t.light(p,(1,.57,.239),14228,5.852)
        t.geometry("neck"+("w" if s<0 else "e"),[
            group((p[0],Y,S+.624),[
                turn("plinth",(0,0,0),[(.274,0),(.302,.163),(.241,.327),(.172,1.847),
                     (.29,1.964),(.277,2.105)],8,smooth=False),
                group((0,2.093,0),carving.droplight())])])
        t.box((p[0],Y+.996,S+.612),(.516,2.237,.51))
    # A high plinth and the largest unbroken buttress root.
    t.box((9.462,Y+.419,-23.766),(2.08,.839,2.951),"wood")
    t.box((8.136,Y+.201,-22.948),(1.267,.402,1.539),"wood",yaw=21)


def division(t):
    gate = OPEN + .923
    elements = []
    left, right = W, E
    for i,centre in enumerate((ENTRY,EXIT)):
        a,b = centre-OPEN/2,centre+OPEN/2
        t.wall(left,a,S-.359,S+.386,Y-.493,Y+HIGH)
        left = b
        spring,rise = 3.167,2.337
        elements.append(group((centre,0,0),
            opening(OPEN,spring,rise,gate,.411,.739,stones=9)+[
                group((0,spring,.388),carving.archivolt(OPEN,rise,9,False)),
                group((0,spring,-.397),carving.archivolt(OPEN,rise,8,False),180),
                block("nosing",(0,5.932,0),(gate,.163,.997),.028),
            ]))
    t.wall(left,right,S-.359,S+.386,Y-.493,Y+HIGH)
    middle = [W,ENTRY-gate/2,ENTRY+gate/2,EXIT-gate/2,EXIT+gate/2,E]
    for i in range(0,6,2):
        u,v = middle[i:i+2]
        elements.append(bond("plinth",((u+v)/2,2.963,0),(v-u,5.926,.74),11,max(1,round(v-u))))
    elements += [
        bond("courses",(X,(HIGH+5.88)/2,0),(WIDTH,HIGH-5.88,.749),8,15),
        block("oak",(X,5.949,.024),(WIDTH+.23,.318,.992),.024)]
    for s in (-1,1):
        for centre in (ENTRY,EXIT):
            elements.append(crown.lancet((centre+s*.798,6.376,.397),1,.737,True,"gallery"))
    t.geometry("pressscreen",elements,at=(0,Y,S))
    method.grate(t,"catchgate",(EXIT,Y,S),OPEN+.01,3.456)


def sides(t):
    method.floor(t,"crushbed",W,E,N,S,Y,pitch=(1.143,.846),wear=.966,below=-9.507)
    for s in (-1,1):
        x = X+s*WIDTH/2
        count = 4
        gap = (S-N)/count
        parts = []
        for i in range(count):
            u = (i-1.5)*gap
            parts += [
                crown.lancet((u,3.732,.371),i,.999,True,
                              material="gallery" if s>0 or i%2 else "glass"),
                block("basalt",(u,1.842,.167),(gap-.026,3.769,.664),.026),
                block("nosing",(u,3.516,.189),(gap,.227,.824),.019)]
        method.stone(t,"crushright" if s>0 else "crushleft",N,S,x,Y,HIGH,
                     side=-s,axis="z",details=parts)
    back = [block("oak",(0,1.077,.415),(WIDTH,.377,.264),.029)]
    for i in range(5):
        u = (i-2)*2.734
        back += [crown.lancet((u,4.039,.396),i,.949,False,"gallery"),
                 block("plinth",(u,3.263,.358),(2.523,.189,.445),.037)]
    method.stone(t,"presswall",W,E,N,Y,HIGH,details=back)
    # Spaced out from the moving parts. Broken chains lie in the older drain.
    metal = [objects.torc(m,(0,.006,0),r,w,count=84,sides=7) for m,r,w in [
        ("copper",1.969,.021),("iron",2.231,.031),("copper",4.643,.017),
        ("iron",4.749,.031),("iron",4.863,.027)]]
    for i in range(48):
        a = i*tau/48
        u,v = sin(a),cos(a)
        metal += [block("iron",(4.805*u,.012,4.805*v),(.137,.041,.332),.007,
                       rotate=(0,i*7.5,0)),
                  turn("gilt",(4.803*u,.028,4.803*v),[(.035,-.017),(.036,.012),(.021,.017)],7)]
    t.geometry("track",metal,at=(X,Y,Z))
    mill.install(t,(X,Y,Z))
    service.catch(t,X,Y,N)
    cooper.lay(t,X,Y,Z,WIDTH,S-N)
    service.roof(t,X,Y,Z,WIDTH,S-N,HIGH)
    for i in range(4):
        s = 1 if i&1 else -1
        z = Z+(3.167 if i&2 else -3.167)
        x = X+6.258*s
        at=(x,Y+2.448,z)
        t.geometry("kiln"+str(i),[
            group((0,0,0),carving.droplight()),
            line("iron",(0,0,0),[(.946*s,-.694,0),(.803*s,-.162,0),(.61*s,.004,0),(0,0,0)],
                 .041,7,cubic=9),
        ],at=at)
        t.light((x-.027*s,Y+2.721,z),WARM,18129,7.77)


def bridgehead(t):
    # Eight short risers open onto a low bridge, visible from the first stair.
    w, e = EXIT-1.981,EXIT+1.981
    _, top = method.steps(t,"oilstair",EXIT,S,Y,DECK,8,3.963)
    annex = 24.98
    t.wall(annex,w,S+.271,top,Y-.597,Y+1.962)
    t.geometry("underlift",[
        block("plinth",((w+annex)/2,Y+.707,(top+S)/2),(w-annex,2.396,top-S)),
        block("nosing",((w+annex)/2,Y+1.987,(top+S)/2),(w-annex+.143,.198,top-S),.036)])
    method.floor(t,"farshore",FIRST,E,top,LAND,DECK)
    method.stone(t,"outerreturn",FIRST,E,LAND,DECK,1.147,side=-1)
    method.stone(t,"watchreturn",top,LAND,FIRST,DECK,1.653,axis="z")
    for x in (E-.48,E-4.414):
        t.geometry("lampway"+("e" if x>E-2 else "w"),[
            group((x,DECK+1.184,LAND-.193),carving.droplight())])
        t.light((x,DECK+1.481,LAND-.366),WARM,11296,5.487)
    method.floor(t,"longlower",E,LAST,BRIDGE-EDGE,BRIDGE+EDGE,DECK,below=-.576,
                 pitch=(1.34,.863),wear=.922)
    for s in (-1,1):
        z = BRIDGE+s*EDGE*.95
        t.wall(E,LAST,z-.16,z+.16,DECK-.454,DECK+.947)
    t.box((E,Y+.171,S+1.636),(.71,2.132,3.459))
    for angle in (0,45):
        t.box((24.068,DECK+3.468,-14.324),(2.866,7.401,2.866),yaw=angle)


def build(t):
    approach(t)
    division(t)
    sides(t)
    bridgehead(t)
