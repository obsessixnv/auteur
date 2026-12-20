"""Two heavy chains, a spoked drum and the through-car of the orchard freight lift."""

from math import cos, sin, tau

from . import carving, catwalk, court, method, objects, winter
from .mason import along, block, cap, group, line, piece, turn

HI, LO = catwalk.Y, winter.Y+.032
H = HI-LO
Z = court.PORT
EAST, WEST = catwalk.LANDING,22.079
X = (WEST+EAST)/2
W = EAST-WEST
D = 3.124
R = .622
AXLE = 4.237
PITCH = .159
WARM = (1,.562,.212)


def drum():
    pieces = [
        turn("iron",(0,0,0),[(.148,-2.047),(.148,2.047)],16,rotate=(90,0,0))]
    for s in (-1,1):
        a=[]
        for z in (-.097,.097):
            a += [objects.torc("iron",(0,0,z),R,.073,rotate=(90,0,0)),
                  objects.torc("copper",(0,0,z+.059*s),R,.027,rotate=(90,0,0))]
        a += [turn("copper",(0,0,0),[(.167,-.154),(.187,-.091),
              (.183,.091),(.194,.14)],10,rotate=(90,0,0))]
        for i in range(12):
            q=tau*i/12
            a += [
                line("oak",(0,0,0),[(cos(q)*.163,sin(q)*.163,0),(cos(q)*R,sin(q)*R,0)],
                     .068,6),
                turn("gilt",(R*cos(q),R*sin(q),0),[(.035,-.193),(.034,.191)],7,
                     rotate=(90,0,0))]
        pieces.append(group((0,0,s*(D/2-.224)),a))
    return pieces


def housing():
    from . import loft
    pieces=[]
    for s in (-1,1):
        z=s*D/2
        pieces += [
            block("oak",(0,AXLE-.247,z),(W+.513,.333,.361),.032),
            block("iron",(0,AXLE-.077,z),(.539,.661,.438),.041),
            turn("copper",(0,AXLE,z+.223*s),[(.187,-.059),(.253,.041),(.197,.113)],
                 9,rotate=(90*s,0,0)),
            block("copper",(0,AXLE+.824,z),(W+.731,.11,.364),.021),
            block("oak",(0,AXLE+.716,z),(W+.514,.274,.251),.023),
            piece("panel","oak",(0,AXLE+.837,z),points=[(-1.361,0),(1.361,0),(0,1.386)],
                 depth=.132),
            group((0,AXLE+.928,z+.105*s),
                  [carving.relief("gilt",(0,0,0),.81)],180 if s<0 else 0),
        ]
        for k in (-1,1):
            x=k*W/2
            pieces += [block("oak",(x,(AXLE-H+.626)/2,z),(.238,AXLE+H+.754,.272),.027),
                       block("iron",(x-.107*k,1.658-H/2,z-.133*s),
                             (.071,H+3.478,.091),.008),
                       line("oak",(x,AXLE-1.42,z),[(0,0,0),(-.895*k,1.166,0)],.103),
                       block("iron",(x,-H+.126,z),(.279,.206,.307),.024,
                             repeat=along(8,y=(H+3.49)/7)),
                       turn("copper",(x,-H+.125,z),[(.043,-.19),(.041,.193)],7,
                             rotate=(90,0,0),repeat=along(8,y=(H+3.49)/7))]
        # A pair of tall fixed chevrons holds the weight behind the car.
        pieces.append(line("iron",(-1.221,-H+.024,z),
                            [(0,0,0),(2.44,H*.49,0),(0,H-.04,0)],.064,7))
    pieces += cap("slate",(0,AXLE+.701,0),3.347,1.774,D+.863,.163)
    for s in (-1,1):
        pieces += cap("copper",(0,AXLE+.712,(D/2+.427)*s),3.399,1.814,.153,.192)
    pieces.extend(loft.roof())
    return pieces


def deck():
    parts=[
        block("oak",(0,-.106,-D/2+D/18),(W-.026,.214,D/9-.007),.021,
              repeat=along(9,z=D/9)),
        block("iron",(0,-.261,0),(W-.168,.116,D-.139),.027),
        objects.torc("iron",(0,.007,0),.874,.022,count=49),
        objects.torc("copper",(0,.006,0),.807,.017,count=49),
        objects.torc("iron",(0,.006,0),.319,.026,count=36),
    ]
    for s in (-1,1):
        z=s*(D/2-.246)
        parts += [
            block("oak",(0,-.247,z),(W+.15,.241,.287),.019),
            block("iron",(0,.147,z),(W-.129,.294,.147),.017),
            block("oak",(0,1.014,z),(W-.127,.144,.173),.018),
            block("copper",(0,1.088,z),(W-.118,.058,.182),.013),
            block("iron",(0,-.006,.572*s),(.091,.022,.527),.007),
            turn("iron",(-1.039,0,z),[(.024,.24),(.026,.437),(.043,.585),(.028,.677),
                (.027,.966)],7,repeat=along(10,x=2.078/9)),
            block("oak",(s*(W/2-.174),1.436,z),(.159,3.126,.196),.017,
                  repeat=along(2,x=-s*(W-.348))),
            block("oak",(0,2.932,z),(W+.135,.2,.208),.019),
            line("iron",(0,0,z),[(-1.111,2.253,0),(-.508,2.926,0)],.064,
                 repeat=along(2,x=1.617)),
            turn("copper",(0,2.964,z),[(.115,-.074),(.162,.168),(.103,.264)],8),
            block("iron",(s*R,2.947,z),(.136,.281,.182),.019),
            turn("gilt",(s*R,2.956,z),[(.051,-.114),(.05,.113)],8,rotate=(90,0,0)),
            block("iron",(s*(W/2-.111),-.124,0),(.129,.337,D),.024)]
        for i in range(5):
            parts.append(turn("copper",(s*(W/2-.389),0,i*.53-1.06),
                    [(.056,-.017),(.054,.019),(.031,.033)],7))
    parts.extend([
        block("oak",(0,2.919,0),(.247,.209,D-.305),.018),
        group((0,2.365,0),carving.droplight()),
        objects.link((0,2.817,0),True,.118)])
    return parts


def garlands(t):
    # The window onto the opposite landing changes sides at the top.
    for i,(side,low,hi) in enumerate(((WEST,LO+2.611,HI+2.987),(EAST,LO+6.283,HI))):
        mid = (hi+low)/2
        h=hi-low
        t.box((side,mid,Z),(.185,h,D),"wood")
        t.geometry("frameback"+str(i),[
            block("oak",(0,0,0),(.181,h,D-.194),.021),
            block("iron",(.084,0,-1.318),(.073,h,.073),.014,
                  repeat=along(9,z=.327))],at=(side,mid,Z))
    for k in (-1,1):
        c = Z+k*D/2
        t.box((X,LO+H/2+1.228,c),(W+.241,H+2.688,.226),"wood")
        for u in (WEST,EAST):
            t.box((u,HI+1.381,c),(.287,4.234,.279),"wood")
    # Open at the top on arrival. Mark the closed position of the moving leaf.
    for i,(x,y) in enumerate(((WEST,LO),(EAST,HI))):
        lift = 2.664 if i else 0
        at=(x,y+1.121+lift,Z)
        name="lo_bar" if not i else "hi_bar"
        who=t.box(at,(.108,2.241,D-.181),"metal")
        t.mark(name,(x,y+1.121,Z),body=who)
        bars=[
            turn("iron",(0,0,-1.321),[(.033,-1.151),(.03,.744),(.041,1.174)],7,
                 repeat=along(12,z=2.642/11)),
            block("iron",(0,-1.063,0),(.144,.143,D-.08),.017,repeat=along(3,y=1.076)),
            block("copper",(0,.024,0),(.158,.047,D-.082),.008)]
        for j in range(11):
            a=-1.321+(j+.5)*2.642/11
            bars.append(line("copper",(0,0,a),[(0,.251,-.121),(0,.311,.014),
                         (0,.677,.003),(0,.756,.116)],.019,6,cubic=9))
        t.geometry(name+"door",bars,at=at,parent=who)


def build(t):
    t.geometry("liftframe",housing(),at=(X,HI,Z))
    axle=(X,HI+AXLE,Z)
    spin=t.hook(axle,"lift_axle",radius=R)
    t.geometry("liftspool",drum(),at=axle,parent=spin)
    garlands(t)
    at=(X,HI,Z)
    car=t.box((X,HI-.122,Z),(W,.186,D),"wood",camera_only=True)
    t.mark("lift",at,body=car,width=W,depth=D,low=LO)
    t.geometry("car",deck(),at=at,parent=car)
    t.light((X,HI+2.443,Z),WARM,11561,5.571,"car_light")
    # Opposite sides of the sprocket. Alternating chain links form
    # a repeating pair with pitch .159. The ends run into the housing.
    for s in (-1,1):
        key="chainup" if s==1 else "chaindown"
        base=(X+s*R,LO-.333,Z)
        pin=t.hook(base,key,period=PITCH*2)
        pieces=[]
        for sign in (-1,1):
            for i in range(2):
                loop=objects.link((0,i*PITCH,sign*(D/2-.224)),bool(i),.113)
                loop["repeat"]=along(41,y=PITCH*2)
                pieces.append(loop)
        t.geometry(key+"fall",pieces,at=base,parent=pin)
    t.box((X,HI+4.766,Z),(W+.716,.652,D+.492),camera_only=True)
