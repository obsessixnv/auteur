"""Two levels of the Long Walk, and the ascent between the lantern houses."""

from math import cos, sin, tau

from . import carving, court, crown, method, objects, precinct, service, towerwork, winter
from .mason import along, block, bond, cap, group, line, piece, turn

LOW, HIGH = winter.DECK, 11.76
WEST, EAST = winter.LAST, 54.45
X = (WEST+EAST)/2
SPAN = EAST-WEST
TOP = -35.6
LENGTH = 14.48
UPPER = TOP+3.3
LOWER = UPPER+LENGTH
SOUTH = -11.763
NORTH = TOP-3.764
DEEP = 7.228
MOUTH = 4.091
TREAD = .312
SPACE = (LENGTH-39*TREAD)/2
SIDE = 4.564
RIVER = 16.431
SILVER = (.711,.817,1)
HONEY = (1,.681,.294)
STANDARDS = [
    dict(at=(36.53,6.102,-17.856),yaw=64),
    dict(at=(41.842,6.102,-13.384),yaw=244),
    dict(at=(41.341,12.747,-37.768),yaw=116),
    dict(at=(41.341,12.747,-33.432),yaw=-64),
]


def end(t,high):
    y = HIGH if high else LOW
    mid = TOP if high else winter.BRIDGE
    n,s = (NORTH,UPPER) if high else (LOWER,SOUTH)
    h = DEEP if high else DEEP+.84
    d = n if high else s
    facing = 1 if high else -1
    name = "swallow" if high else "stock"
    # The opening aligns to the bridge. The extra half bay faces the
    # valley. Swinging open space remains between the two arches.
    w = min(mid-n,s-mid)*2
    if w<5.157:
        # The lower landing continues up to the first step inside the arch.
        w = 5.313
    face = [
        block("calcite",(0,6.042,.016),(w,.163,.297),.024),
        block("copper",(0,6.156,.064),(w,.089,.242),.016),
        carving.relief("gilt",(0,5.921,.276),.865),
    ]
    method.portal(t,name+"mouth",(WEST,y,mid),4.004,w,h,axis="z",side=-1,
                  front=face,carved=True)
    b = mid+w/2
    a = mid-w/2
    if s-b>.064:
        method.stone(t,name+"tail",b,s,WEST,y,h,axis="z",side=-1,skirt=False)
    if a-n>.064:
        method.stone(t,name+"tip",n,a,WEST,y,h,axis="z",side=-1,skirt=False)
    method.floor(t,name+"base",WEST,EAST,n,s,y,pitch=(1.174,.969),below=-.842 if high else -26.4)
    method.portal(t,name+"throat",(X,y,s if high else n),MOUTH,SPAN,h,side=-facing,
                  rise=2.216)
    outer = []
    for i in (-1,0,1):
        u = 2.084*i
        outer += [
            crown.lancet((u,1.563,.436),i%3,.83,True,"gallery" if high else "glass"),
            block("calcite",(u,1.486,.394),(1.857,.177,.417),.022),
            turn("courses",(u-.967,1.144,.462),[(.168,-.105),(.171,.119),
                 (.107,.252),(.108,3.966),(.172,4.059),(.182,4.176)],8)]
    method.stone(t,name+"light",WEST,EAST,d,y,h,side=facing,details=outer)
    method.stone(t,name+"back",n,s,EAST,y,h,axis="z",side=-1,
                 details=[group((0,2.526,.471),carving.arm()),
                          group((0,.963,.391),court.frieze(s-n,0,0,7))])
    t.light((EAST-1.785,y+2.854,(s+n)/2),HONEY,25812,8.157)
    t.light((X+1.984,y+3.781,d+facing*1.168),SILVER,13535,6.194)
    t.box((X,y+h,(n+s)/2),(SPAN,.428,s-n),camera_only=True)
    # A corbelled lantern. The octagon is solid above the drums,
    # leaving a room below it, with beams visible on the underside.
    r = (s-n)/2+.13
    parts = [
        block("courses",(0,h,0),(SPAN+.818,.496,s-n+.791),.046),
        block("copper",(0,h+.277,0),(SPAN+.829,.128,s-n+.816),.016),
        block("basalt",(0,h-.232,0),(SPAN+.988,.184,s-n+.899),.032),
        block("oak",(0,h-.541,-(s-n)*.391),(SPAN+.077,.39,.244),.018,
              repeat=along(6,z=(s-n)*.1564)),
        precinct.lantern(0,0,h+.256,h+2*r+2.624,r,0 if high else 1,8,rooftop=True),
    ]
    for sign in (-1,1):
        for k in (-1,1):
            u,v = sign*(SPAN/2-.186),k*((s-n)/2-.17)
            parts += [
                precinct.taper((u,h+.286,v),4.646 if high else 3.059,1.584,6),
                turn("plinth",(u,0,v),[(.400651,-1.024) if high else (.448,-19.),(.397,.362),(.37,1.492),
                     (.307,h-.739),(.482,h-.513),(.522,h-.252)],7)]
    if high:
        parts += towerwork.stair_arcade(SPAN, s-n)
    t.geometry(name+"head",parts,at=(X,y,(n+s)/2))
    # Each keeper made one alteration. The low door has twin pendant
    # lanterns. At the high one they have moved the left lamp indoors.
    for k in (-1,1):
        z = mid+k*2.351
        sign = -1 if not high or k==-1 else 1
        t.geometry(name+("left" if k<0 else "right"),
                   [group((0,0,0),carving.arm(),sign*90)],at=(WEST+sign*.437,y+3.124,z))
        t.light((WEST+sign*1.816,y+3.391,z),HONEY,16181,7.026)


def steps(t):
    x = X
    n,s = UPPER,LOWER
    speed = (HIGH-LOW)/3
    for i in range(3):
        at = LOW+speed*i
        a = f"ascent{i}"
        b = s-i*(13*TREAD+SPACE)
        _,last = method.steps(t,a,x,b,at,at+speed,13,MOUTH,sign=-1,run=TREAD,base=1.617)
        if i==2:
            if abs(last-UPPER)>.0001: raise ValueError("Check upper lip")
            break
        method.floor(t,a+"middle",X-MOUTH/2,X+MOUTH/2,last-SPACE,last,at+speed)
        for k in (-1,1):
            u = X+(MOUTH/2+.198)*k
            method.stone(t,a+("turn" if k==1 else "bay"),last-SPACE,last,u,at+speed,1.192,
                         axis="z",side=-k,thick=.451,cut=True,skirt=False)
            t.geometry(a+("wick" if k==1 else "cup"),[
                group((0,1.293,0),carving.droplight()),
                turn("basalt",(0,1.169,0),[(.161,-.036),(.25,.07),(.239,.15)],10)
            ],at=(u,at+speed,last-SPACE/2))
            t.light((u-.239*k,at+speed+1.546,last-SPACE/2),HONEY,11434,5.174)
    # Deep abutment over open water. The running centre is inset copper.
    base = []
    span = MOUTH+.841
    for k in (-1,1):
        base += [
            block("basalt",(X+k*(span/2-.227),LOW-8.732,(n+s)/2),(.494,14.712,LENGTH),.042),
            line("plinth",(X+k*(span/2-.239),LOW,0),[(0,-1.653,s),(0,HIGH-LOW-1.627,n)],.282,6)]
    for i in range(4):
        z = s-(s-n)*i/3
        h = LOW+(HIGH-LOW)*i/3
        base += [block("courses",(X,(h-18.617)/2,z),(span+.164,h+18.182,.516),.033)]
    t.geometry("carriage",base)


def guard(t):
    # The bridge passes the press high on its east side. Leave a gap
    # in the south balustrade where the return gallery meets it.
    a,b = RIVER,WEST
    edge = SIDE*.475
    y = HIGH
    method.floor(t,"longupper",a,b,TOP-SIDE/2,TOP+SIDE/2,y,below=-.582,
                 pitch=(1.347,1.079),wear=.894)
    # The north rail continues around the raised oratory.
    method.curb(t,"northwalk",winter.E,b,TOP-edge,y)
    from . import catwalk
    method.curb(t,"southplate",a,catwalk.WEST,TOP+edge,y,side=-1)
    method.curb(t,"southwalk",catwalk.EAST,b,TOP+edge,y,side=-1)
    method.stone(t,"walkcap",TOP-edge,TOP+edge,a,y,1.162,axis="z",cut=True)


def build(t):
    end(t,False)
    steps(t)
    end(t,True)
    guard(t)
