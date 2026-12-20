"""A cast bell and the two hollow combs that used to prune the King's trees."""

from math import sin, tau

from . import carving, objects
from .mason import block, group, line, piece, turn


def bell(t,at):
    # The cast curve runs back up the inner wall. The fork at the top
    # hangs on a separate axle, and the clapper has its own moving socket.
    x,y,z = at
    cup = t.hook(at,"judgement")
    metal = [
        turn("copper",(0,0,0),[(.095,-.272),(.233,-.286),(.447,-.342),(.52,-.401),
             (.55,-.653),(.588,-.991),(.705,-1.272),(.799,-1.371),(.777,-1.416),
             (.659,-1.418),(.624,-1.341),(.501,-1.211),(.433,-1.028),(.383,-.671),
             (.337,-.52),(.175,-.441),(.092,-.414)],40),
        turn("iron",(0,-.116,0),[(.053,-.32),(.152,-.17),(.118,0),
             (.121,.123),(.053,.21)],12),
        turn("iron",(0,0,0),[(.114,-.482),(.102,.482)],14,rotate=(0,0,90)),
        objects.torc("gilt",(0,-1.344,0),.78,.025,count=40),
        objects.torc("iron",(0,-.47,0),.533,.016,count=36),
        objects.torc("gilt",(0,-.507,0),.54,.013,count=36),
        objects.torc("gilt",(0,-1.197,0),.674,.023,count=40)]
    for j in range(10):
        metal.append(group((0,0,0),[
            carving.relief("gilt",(0,-1.067,.584),.383,False),
            line("iron",(0,-1.22,0),[(-.186,0,.652),(-.096,.09,.641),(-.167,.333,.551),
                  (0,.631,.562),(.167,.333,.551),(.096,.09,.641),(.186,0,.652)],
                  .019,6,cubic=9)
        ],j*36))
    t.geometry("castbell",metal,at=at,parent=cup)
    rod=(x,y-.403,z)
    clapper=t.hook(rod,"tongue")
    t.geometry("clapper",[
        turn("iron",(0,0,0),[(.101,-1.252),(.137,-1.224),(.154,-1.121),(.13,-1.031),
            (.041,-.954),(.046,-.074),(.065,.024)],18),
        objects.torc("copper",(0,-1.181,0),.144,.018,count=18)
    ],at=rod,parent=clapper)
    timber = [block("oak",(0,.302,0),(2.198,.248,.369),.047)]
    for s in (-1,1):
        a = s*.421
        timber += [
            block("iron",(a,.081,0),(.143,.414,.252),.024),
            block("iron",(a,.332,0),(.182,.231,.409),.017),
            turn("gilt",(s*.41,0,0),[(.172,-.113),(.164,.099)],12,rotate=(0,0,90)),
            line("iron",(0,0,0),[(s*.933,.28,0),(s*1.126,1.3,0),(s*.748,2.629,0),
                 (s*.129,3.985,0)],.067,8,cubic=14),
            block("iron",(s*.541,.721,0),(.106,1.227,.129),.021,rotate=(0,0,-s*44)),
            turn("iron",(s*.884,.284,0),[(.043,-.271),(.045,.273)],10,rotate=(90,0,0))]
    # The bracket goes back to the crown of the arch, with a stretcher
    # at the yoke to prevent the hanging legs swinging with the casting.
    timber.extend([
        block("oak",(0,3.951,1.103),(.397,.36,2.911),.051),
        block("iron",(0,3.928,.013),(.468,.436,.179),.032),
        block("iron",(0,3.894,1.636),(.477,.475,.192),.017),
        line("iron",(0,0,0),[(0,3.791,.077),(0,3.279,.339),(.0,3.438,1.233),
                             (0,3.636,2.143)],.11,9,cubic=9),
        block("iron",(0,3.949,-.368),(.273,.136,.154),.026)])
    t.geometry("belltree",timber,at=at)


def comb(t,name,mid,width,side):
    # The hooks retract into a matching iron slot in the sill.
    x,y,z = mid
    h=2.394
    at=(x+side*width/2,y+h/2,z)
    who=t.box(at,(width,h,.206),"metal")
    t.mark(name,at,body=who,travel=h+.224)
    frame=[block("iron",(0,-.821,0),(width,.233,.151),.021),
           block("copper",(0,-.805,0),(width,.057,.184),.012),
           block("iron",(0,.451,0),(width,.093,.149),.017)]
    count=11
    for j in range(count):
        u=(j+.5)/count
        a=side*width*(u-.5)
        height=.922+.351*u-.228*sin(tau*u)
        frame += [
            turn("iron",(a,0,0),[(.044,-h/2),(.063,-1.012),(.053,-.922),
                 (.025,-.685),(.034,.533),(.053,.629),(.057,height-.144)],8),
            turn("copper",(a,.444,.057),[(.086,-.041),(.081,.061),(.04,.081)],9,
                 rotate=(90,0,0)),
            line("gilt",(a,height-.244,0),[(0,0,0),(.02*side,.143,0),
                  (-.132*side,.189,0),(-.197*side,.122,0)],.045,7,cubic=8,end_radius=.006)]
        if j%2==0:
            frame.append(carving.pear((a,-.161,0),"copper",.183,sides=8))
    t.geometry(name+"bars",frame,at=at,parent=who)


def build(t,threshold,width,spring):
    x,y,z=threshold
    bell(t,(x,y+spring,z))
    for sign,key in [(-1,"comb_west"),(1,"comb_east")]:
        comb(t,key,threshold,width,sign)
    t.geometry("cuttings",[
        block("shade",(0,0,0),(width*2,.011,.259)),
        block("copper",(0,.003,.138),(width*2,.021,.037),.005),
        block("copper",(0,.003,-.138),(width*2,.021,.037),.005),
    ],at=threshold)
