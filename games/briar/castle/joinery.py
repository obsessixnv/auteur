"""The doors of the dropped grafts and the inhabited west arcade."""

from .carving import capital, archivolt, leaf, relief, arm
from .mason import along, block, bond, group, line, piece, turn
from .site import LEFT
from . import stonefruit

# North leaf and south leaf are independent shapes. Each origin is the centre
# of its pintle, so changing the opening angle never displaces a hinge.
DOOR_Z = 16.444
PINTLE_X = LEFT - .676
WIDTH = 1.611
HEIGHT = 3.631
BAY = 4.324
LAMPS = tuple((LEFT+1.919, 4.242, DOOR_Z+BAY*index-.087) for index in (-.5, 1.5))


def pivot(side):
    return (PINTLE_X, 0, DOOR_Z - side * WIDTH)


def half(side):
    """Build from the hinge towards the centre seam on either side."""
    s = -side
    length = WIDTH - .017
    centre = s * length/2
    parts = [block("shade", (centre, HEIGHT/2+.011, -.08), (length-.005, HEIGHT-.015, .104), .016)]
    for k in range(8):
        x = s*(k+.5)*length/8
        parts += [
            block("oak", (x, HEIGHT*.5+.013, 0), (length/8-.004, HEIGHT-.012, .089), .008, .62),
            block("oak", (x, HEIGHT*.5+.012, -.141), (length/8-.005, HEIGHT-.015, .061), .006),
            piece("orb","iron",(x,.383,.059),radius=.026,segments=8,latitudes=4,
                  repeat=along(6, y=.569)),
        ]
    for y in (.197, 1.384, 2.992, 3.495):
        parts += [
            block("iron", (centre, y, .069), (length, .104, .056), .012, .3),
            block("iron", (centre, y, -.198), (length, .131, .064), .015, .3),
            block("copper", (centre, y+.024, .093), (length-.08, .01, .018)),
            turn("iron", (0, y, .142), [(.062, -.144), (.075, -.112), (.067, -.072),
                                         (.066, .112), (.083, .136), (.059, .16)], sides=12),
            piece("orb", "iron", (s*.142, y, .094), radius=.033, segments=8, latitudes=4,
                  repeat=along(8, s*.188)),
            block("iron", (s*1.387, y, .064), (.179,.179,.062), .018, rotate=(0,0,45)),
            piece("orb", "gilt", (s*1.39, y, .104), radius=.041, segments=10, latitudes=5)
        ]
        for sign in (-1, 1):
            # Long divided strap ends turn back into the door like a graft.
            for distance, scale in ((.3, .252), (.839, .184), (1.163, .13)):
                r = sign*scale
                x = s*distance
                parts += [line("iron", (x,y,.07), [(0,0,0),(.21*s,.04*sign,0),
                            (.197*s,r*.714,0),(-.035*s,r,0)],.018,sides=7,cubic=7,end_radius=.009),
                          leaf("iron", (x+.055*s,y+r*.781,.067), .147, 90*s*sign, .128)]
    # A hammered ring on a separate staple. Keep a visible space behind it.
    grip = s*1.335
    parts.extend([
        block("iron", (grip, 1.728, .063), (.233, .236, .061), .014, rotate=(0,0,45)),
        piece("rim", "copper", (grip, 1.713, .135), orbit=.08, radius=.024, rotate=(0,90,0), segments=14),
        piece("rim", "iron", (grip, 1.527,.181), orbit=.139, radius=.029, rotate=(13,0,0), segments=20),
        block("iron", (grip, 1.023,.085), (.123,.234,.046), .018),
        piece("orb","shade",(grip,1.052,.101),radius=.035,segments=8,latitudes=4),
        block("iron", (s*1.472, 2.014, .069), (.117,2.994,.084), .013),
        block("iron", (s*.211, 2.014, .069), (.135,2.994,.079), .009),
        relief("iron", (centre, 1.688, .054), .663),
        relief("iron", (centre, 1.691, .083), .496),
        block("iron", (centre, .726,-.183), (.12,1.395,.078), .012, rotate=(0,0,s*51)),
        block("iron", (centre, 2.193,-.183), (.127,1.972,.086), .015, rotate=(0,0,-s*44)),
    ])
    return group((0,0,0), parts, 90)


def fascia():
    parts = []
    for side in (-1, 1):
        x = side*1.723
        parts += [block("plinth",(x,1.827,-.024),(.241,3.669,.672),.033),
                  turn("calcite", (x,0,.276),
                       [(.136,0),(.136,.194),(.123,.248),(.11,.31),(.088,.442),
                        (.088,3.431),(.114,3.476),(.119,3.665)], sides=10, smooth=False)]
    parts.append(block("nosing", (0,3.739,-.018), (3.647,.163,.637), .026))
    parts.extend([piece("panel","basalt",(0,3.819,0),
                        points=[(-1.734,0),(1.734,0),(1.428,.946),(0,2.409),(-1.428,.946)],depth=.291),
                  group((0,3.839,.216), archivolt(3.128,2.084,7,False)),
                  relief("calcite", (0,3.842,.236), 1.397)])
    return group((PINTLE_X, 0, DOOR_Z), parts, 90)


def corbel():
    """A wrought bracket bolted through the face of the ashlar."""
    items = [
        block("plinth",(0,.79,-.193),(.418,.962,.384),.051),
        block("nosing",(0,1.235,-.147),(.478,.136,.407),.028),
        block("nosing",(0,.399,-.194),(.37,.198,.308),.036),
        turn("iron",(0,-.116,1.363),[(.038,-.119),(.031,-.081),(.062,-.026),(.026,.043)],12),
        turn("gilt",(0,-.167,1.363),[(.018,-.063),(.049,-.021),(.056,.026),(.035,.044)],9),
        line("iron",(0,0,0), [(0,1.076,.65),(0,.922,.81),(0,.889,.667),(0,.948,.666),
             (0,1.025,.662),(0,1.097,.773),(0,1.098,.878)],.019,7,cubic=9,end_radius=.011),
        line("iron",(0,0,0), [(0,1.092,1.343),(0,.946,1.237),(0,.774,1.226),
             (0,.809,1.128),(0,.83,1.077),(0,.913,1.097),(0,.875,1.154)],
             .019,7,cubic=7,end_radius=.008)]
    for s in (-1,1):
        for j in range(3):
            items.append(piece("orb","copper",(s*.068,.516+j*.211,.073),
                               radius=.018, segments=8, latitudes=5))
    return items


def porch():
    parts = [fascia()]
    for i, z in enumerate([12.12+4.324*i for i in range(4)]):
        trim = [group((0,3.771,.421),archivolt(3.55,2.43,9,i==1))]
        for sign in (-1,1):
            # The middle column carries the centrings of two adjacent bays.
            trim += [turn("plinth",(sign*1.848,0,.39),
                          [(.223,.26),(.203,.441),(.226,.542),(.196,.655),(.197,1.21),
                           (.184,1.246),(.181,2.825),(.184,2.991),(.205,3.601)],
                          sides=24, flutes=6, groove=.091),
                     group((sign*1.842,3.746,.428),capital(.534,False)),
                     block("nosing", (sign*1.872, .236, .49), (.552,.464,.511), .037),
                     block("calcite",(sign*1.87, .509, .49),(.59,.086,.519),.016)]
        if i != 1:
            trim += [bond("basalt",(0,1.379,-.844),(3.509,2.751,.271),6,4,.018),
                     block("plinth",(0,2.817,-.814),(3.59,.175,.42),.023),
                     relief("calcite",(0,1.601,-.683),.867)]
        parts.append(group((LEFT-.32,0,z),trim,90))
    for k in range(5):
        z = DOOR_Z+4.324*(k-2.5)
        parts += [
            turn("nosing",(LEFT+.165,0,z),
                 [(.304,0),(.339,.202),(.318,.446),(.262,.581),(.295,.645),(.251,.728),
                  (.223,.846),(.216,2.951),(.238,3.191),(.221,3.497)],sides=18,flutes=6,groove=.091),
            group((LEFT+.165,3.766,z),stonefruit.pear_cap() if k in (1,2,3) else capital(.787,False)),
            group((LEFT+.165,0,z),stonefruit.bands()),
            block("plinth",(LEFT+.058,5.318,z),(.685,3.108,.652),.074),
            block("calcite",(LEFT+.113,6.821,z),(.883,.228,.812),.034),
            block("nosing",(LEFT+.071,4.291,z),(.719,.135,.717),.019),
        ]
    for x, y, z in LAMPS:
        parts.append(group((x-1.363, y-.213, z), [*arm(), *corbel()], 90))
    return parts
