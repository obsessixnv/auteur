"""Court of Names, the hinge between the approach, the two wings and the garden."""

from math import cos, radians, sin
from random import Random

from . import carving, crown, obit, objects, site
from .mason import along, block, bond, cap, group, line, opening, piece, radial, turn

Y = site.COURT
SOUTH = site.COURT_HEAD
NORTH = -27.244
EAST = 10.539
PORT = -18.626
BAY = 4.343
WIDTH = 4.496
BRASS = (1, .641, .343)
GOLD = (1, .737, .431)
COOL = (.656, .825, 1)


def court_stair(t):
    """Continue the processional route into a broadening seven-step fan."""
    a = []
    x, z = 2.507, site.COURT_FOOT
    run = (z-SOUTH)/site.COURT_STEPS
    span = (Y-site.LANDING)/site.COURT_STEPS
    for i in range(site.COURT_STEPS):
        near = z-run*i
        level = site.LANDING+span*(i+1)
        w = x+i*.108
        t.floor(-w,w,near-run,near,level)
        a += [bond("nosing", (0, level-span/2, near-run/2), (2*w,span,run+.009),
                   1, 5, bevel=.016, joint=.009, wear=.789),
              block("basalt", (0, (level-2.7)/2, near-run/2), (2*w,level+2.344,run-.013))]
        for s in (-1,1):
            t.box((s*(w+.232),level+.091,near-run/2),(.547,1.56,run))
            a.append(group((s*(w+.237), level, near-run/2), [
                block("plinth", (0,-1.288,0),(.61,4.117,run+.007),.023),
                block("calcite", (0,.752,0),(.631,.155,run+.027),.025),
                turn("gilt",(0,.826,0),[(.086,0),(.092,.04),(.041,.114)],8)
            ]))
    # Preserve the view to the sides on the threshold. Light bleeds through
    # a strip of floor pierced by grates between the stairs and the towers.
    for s in (-1,1):
        a.extend([
            block("plinth", (s*3.371, site.LANDING-1.465, -8.817),(.639,4.249,3.271),.052),
            block("nosing", (s*3.371, site.LANDING+.688, -8.817),(.792,.235,3.369),.042),
            turn("basalt", (s*2.761, site.LANDING, z+.186),
                 [(.391,0),(.416,.133),(.332,.181),(.31,.906),(.384,.994),(.339,1.112),
                  (.275,1.184),(.295,1.28)], 8, smooth=False),
            group((s*2.761,site.LANDING+1.251,z+.186),carving.droplight()),
        ])
        t.wall(*sorted((s*2.29,s*3.722)),z,-7.421,site.LANDING-.368,site.LANDING+.911)
        t.light((s*2.781,site.LANDING+1.562,z+.282),GOLD,13638,6.42)
    t.geometry("fan", a, receives=True)


def terrace(t):
    width, length = EAST*2, SOUTH-NORTH
    mid = (SOUTH+NORTH)/2
    t.floor(-EAST-.17,EAST+.17,NORTH,SOUTH,Y)
    p = [
        bond("walk", (0,-.116,mid), (width,length,.228),19,21,.012, wear=.823,
             joint=.009, rotate=(-90,0,0), flush=True, variation=.364,
             traffic=[(-7.74,-1.67,7.82,-1.67,1.21),(-.39,-6.84,0,6.84,1.19)]),
        block("basalt", (0,-.429,mid), (width,.389,length+.027)),
    ]
    for s in (-1,1):
        p += [
            block("plinth", (s*3.421,-.024,mid),(.309,.066,length),.013),
            block("copper", (s*3.421,.012,mid),(.038,.013,length)),
            block("plinth", (0,-.023,PORT+s*1.791),(width,.069,.308),.009),
            block("copper", (0,.014,PORT+s*1.791),(width,.009,.038))
        ]
        for k in range(19):
            z = NORTH+.455+.731*k
            p.append(piece("panel","gilt",(s*3.421,.02,z),depth=.022,
                           points=[(-.089,0),(0,-.143),(.089,0),(0,.143)],rotate=(-90,0,0)))
    t.geometry("parvis",p,at=(0,Y,0),receives=True)


def cornice(width, y=6.131, offset=.112):
    return [block("plinth",(0,y,offset),(width,.256,1.278),.037),
            block("nosing",(0,y+.163,offset),(width,.156,1.398),.028),
            block("copper",(0,y+.289,offset),(width,.147,1.518),.021)]


def frieze(length, y, z, divisions):
    """An open-work crown with one iron bud between each pair of piers."""
    span = length/divisions
    result = [
        block("plinth",(0,y,z),(length,.126,.42),.023),
        block("nosing",(0,y+.931,z),(length,.141,.428),.023),
    ]
    for k in range(divisions):
        x = -length/2+(k+.5)*span
        result += [
            block("nosing",(x-span/2,y+.46,z),(.235,.92,.323),.025),
            turn("calcite",(x,y+.065,z),[(.145,0),(.128,.102),(.071,.174),
                 (.074,.626),(.117,.692),(.108,.842)],8,smooth=False),
            line("plinth",(x,y+.412,z),[(-span/2,.006,0),(-span*.37,.161,0),
                 (0,.299,0),(span*.37,.161,0),(span/2,.006,0)],.042,6),
            turn("iron",(x-span/2,y+.918,z),[(.09,-.017),(.105,.156),(.048,.258),(.009,.588)],7)
        ]
    return result


def pier(x, z, height, *, small=False):
    """The cut octagon is the core. The engaged pairs carry the outer orders."""
    materials = [
        turn("basalt",(0,0,0),[(.599,0),(.602,.196),(.575,.433),(.532,.527),
            (.484,.581),(.483,height-.367),(.532,height-.229),(.603,height)],8,
             smooth=False,rotate=(0,22.5,0)),
        turn("nosing",(0,0,0),[(.657,0),(.664,.157),(.68,.238),(.677,.316),(.651,.345)],
             8,smooth=False,rotate=(0,22.5,0)),
        block("plinth",(0,height-.037,.053),(1.321,.233,1.318),.04),
        block("nosing",(0,height+.083,.053),(1.393,.087,1.37),.013)]
    for s in (-1,1):
        materials += [
            turn("calcite",(s*.359,.311,.386),[(.18,0),(.191,.149),(.175,.224),
                 (.122,.31),(.101,.384),(.111,height-.832),(.149,height-.628),
                 (.158,height-.453)],10),
            group((s*.359,height-.148,.386),carving.capital(.38, carved=False))]
    if not small:
        materials += [
            carving.relief("calcite",(0,height-.968,.472),.773),
            carving.pear((0,height-1.351,.524),"nosing",.395,(-18,0,0)),
        ]
    return group((x,0,z),materials)


def portal(width, wall, h=3.201, rise=2.553):
    frame = opening(width,h,rise,wall,.39,.938,material="courses",stones=9)
    frame += [
        group((0,h,.509),carving.archivolt(width,rise,8,False)),
        piece("arch_rail","gilt",(0,h,.537),span=width,rise=rise,offset=.335,radius=.027),
        piece("arch_rail","plinth",(0,h,-.51),span=width,rise=rise,offset=.213,radius=.119),
        block("nosing",(0,h+rise+.459,.102),(wall+.019,.179,1.237),.034)]
    return frame


def sides(t):
    """A pale wax gallery on the west, red fruit in the eastern windows."""
    for s in (-1,1):
        x = s*EAST
        parts = portal(3.817,5.173)
        for end in (-1,1):
            length = abs((NORTH if end < 0 else SOUTH)-PORT)-2.5865
            z = (2.5865+length/2)*end
            # At yaw +90 west, local +X points north. At -90 east it points south.
            u = s*z
            parts += [
                bond("courses",(u,3.052,0),(length,6.104,.965),14,round(length/.83),.016),
                block("plinth",(u,.631,.19),(length,1.263,.846),.041),
                block("nosing",(u,1.248,.226),(length,.168,.886),.032)]
            count = 2 if length>4.8 else 1
            for j in range(count):
                off = u+(j-(count-1)/2)*(length/count)
                parts.append(crown.lancet((off,1.516,.487),j+(end+1),.915,plain=True,
                                          material="gallery" if s<0 else "glass"))
        for u in (-2.497,2.497):
            parts += [pier(u,.388,3.185),group((u,2.087,1.256),carving.droplight()),
                      line("iron",(u,2.054,.848),[(0,-.273,0),(0,.013,.124),(0,.061,.551)],.049)]
            t.light((x-s*1.548,Y+2.32,PORT+s*u), GOLD if s<0 else (1,.45,.196),9823,4.28)
            t.box((x-s*.537,Y+1.53,PORT+s*u),(1.124,3.209,1.118))
        parts.append(group((s*((NORTH+SOUTH)/2-PORT),0,0),
                           cornice(SOUTH-NORTH)+frieze(SOUTH-NORTH,6.451,.368,12)))
        parts.extend(obit.side(s, PORT-NORTH, SOUTH-PORT))
        t.geometry("eastwall" if s>0 else "westwall",
                   [group((x,Y,PORT),parts,-90*s)])
        t.box((x,Y+3.095,(NORTH+PORT-1.91)/2),(.965,6.22,PORT-1.91-NORTH))
        t.box((x,Y+3.095,(SOUTH+PORT+1.91)/2),(.965,6.22,SOUTH-PORT-1.91))
        # This is the visible door threshold. The wings extend the same floor.
        t.floor(x-.883,x+.883,PORT-1.931,PORT+1.931,Y)


def front(t):
    for s in (-1,1):
        inner = 3.28
        x = s*(EAST+inner)*.5
        width = EAST-inner+.021
        parts = [bond("courses",(0,2.914,0),(width,5.828,.808),11,9),
                 block("plinth",(0,.726,.15),(width,1.453,.878),.054),
                 block("nosing",(0,1.424,.168),(width,.163,.992),.027),
                 crown.lancet((-1.489,1.589,.445),0,.87,plain=True,material="gallery"),
                 crown.lancet((1.489,1.589,.445),2,.87,plain=True,material="gallery"),
                 *cornice(width,5.778)]
        parts.append(pier(0,.347,3.666,small=True))
        t.geometry("apse"+("e" if s>0 else "w"),[group((x,Y,SOUTH+.353),parts,180)])
        t.box((x,Y+2.7,SOUTH+.265),(width,5.716,1.091))
        t.box((x,Y+1.58,SOUTH-.344),(1.05,3.556,1.256))


def north(t):
    """Paired buttresses frame the closed garden. Iron rises through the soffit."""
    h, rise = 3.561,2.996
    middle = portal(WIDTH,7.72,h,rise)
    for s in (-1,1):
        middle += [
            pier(s*3.087,.41,h),
            group((s*3.083,2.02,1.247),carving.droplight()),
            block("iron",(s*3.083,2.039,1.045),(.219,.138,.545),.028),
            turn("nosing",(s*3.074,h,.342),[(.572,0),(.544,.124),(.426,.197),
                 (.399,2.949),(.481,3.126),(.452,3.291),(.372,3.543),(.315,3.668),
                 (.103,5.177),(.015,5.627)],8,smooth=False),
            carving.relief("calcite",(s*3.074,5.682,.744),.721)]
        t.light((s*3.083,Y+2.311,NORTH+1.44),BRASS,16337,7.118)
        w = EAST-3.86
        x = s*(3.86+w/2)
        middle += [
            bond("courses",(x,3.042,0),(w,6.099,.986),12,8),
            block("plinth",(x,.729,.19),(w,1.452,.841),.047),
            block("nosing",(x,1.43,.178),(w,.168,1.03),.029),
            crown.lancet((x+s*1.033,1.67,.506),2 if s<0 else 0,.914,material="gallery"),
            pier(x-s*1.742,.135,4.211,small=True),
            turn("nosing",(x-s*1.742,4.36,.137),
                 [(.558,-.107),(.461,.019),(.412,1.538),(.506,1.717),(.082,3.519)],
                 8,smooth=False),
            group((x,0,0),cornice(w)+frieze(w,6.447,.299,6))]
        t.wall(*sorted((s*WIDTH/2,s*EAST)),NORTH-.471,NORTH+.576,Y,Y+6.093)
        t.box((s*3.087,Y+1.534,NORTH+.521),(1.203,3.486,1.13))
        t.box((x-s*1.742,Y+1.773,NORTH+.437),(1.22,4.122,.731))
    middle += [piece("panel","plinth",(0,6.93,0),
               points=[(-3.872,0),(3.872,0),(0,3.426)],depth=1.073,bevel=.031),
               block("nosing",(0,6.947,.064),(7.87,.229,1.31),.047),
               *cap("slate",(0,7.023,0),8.183,3.596,1.753,.163),
               crown.lancet((0,7.136,.573),1,.669,plain=True,material="gallery"),
               carving.relief("calcite",(0,9.85,.523),.801)]
    middle.extend(obit.north(EAST))
    t.geometry("gardenwall",middle,at=(0,Y,NORTH))
    raised = 3.69
    gate = t.box((0,Y+raised/2,NORTH),(WIDTH+.023,raised,.23),"metal")
    t.mark("garden_gate",(0,Y+raised/2,NORTH),body=gate,travel=4.125)
    grate = []
    for i in range(-10,11):
        x = i*.218
        top = h+rise-.158-.477*abs(x)-.299*x*x
        grate += [
            turn("iron",(x,-raised/2,0),[(.011,.016),(.073,.219),(.063,.286),
                 (.031,.333),(.032,top-.24),(.078,top-.201),(.043,top-.074),
                 (.009,top+.035)],6,smooth=False),
            turn("gilt",(x,2.103-raised/2,0),[(.049,-.067),(.068,-.011),
                 (.064,.067),(.04,.119)],8)]
    for height in (.521,2.016,3.25):
        grate += [block("iron",(0,height-raised/2,0),(WIDTH+.081,.115,.177),.017),
                  block("gilt",(0,height-raised/2,.087),(WIDTH,.023,.023),.006)]
    for s in (-1,1):
        for i in range(3):
            x=s*(.11+i*.662)
            grate.append(line("iron",(x,2.087-raised/2,.007),[(0,0,0),(.41*s,.145,0),
                (.52*s,.703,0),(.367*s,.894,0),(.184*s,1.043,0),(.116*s,.836,0),
                (.189*s,.776,0)],.026,7,cubic=9,end_radius=.014))
    t.geometry("vinegate",grate,at=(0,Y+raised/2,NORTH),parent=gate)


def build(t):
    court_stair(t)
    terrace(t)
    sides(t)
    front(t)
    north(t)
    objects.balance(t,Y)
