"""The doors of the dropped grafts and the inhabited west arcade."""

from .carving import capital, relief
from .mason import along, block, bond, group, piece, turn
from .site import LEFT
from . import bracket, latchwork, stonefruit

# North leaf and south leaf are independent shapes. Each origin is the centre
# of its pintle, so changing the opening angle never displaces a hinge.
DOOR_Z = 16.444
PINTLE_X = LEFT - .676
WIDTH = 1.611
HEIGHT = 3.631
BAY = 4.324
LAMPS = tuple((LEFT+1.919, 4.242, DOOR_Z+BAY*index-.087) for index in (-.5, 1.5))


def drum(k):
    return LEFT+.165, 0, DOOR_Z+BAY*(k-2.5)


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
            block("oak", (x, HEIGHT*.5+.013, -.01), (length/8-.004, HEIGHT-.012, .089), .008, .62),
            block("oak", (x, HEIGHT*.5+.012, -.127), (length/8-.005, HEIGHT-.015, .061), .006),
            piece("orb","iron",(x,.383,.041),radius=.019,segments=8,latitudes=4,
                  repeat=along(6, y=.569)),
        ]
    # The return side has less than a hand's breadth behind the drawbar.
    # Sink the braces into the boards inside the moving box.
    for y in latchwork.BANDS:
        parts.append(block("iron", (centre,y,-.163), (length,.131,.031), .009,.3))
        parts.append(turn("iron",(s*.101,y,-.174),[(.017,0),(.02,.003),(.014,.007)],
                          7,rotate=(-90,0,0),repeat=along(8,s*.199)))
    parts.extend([
        block("iron", (centre,.726,-.161), (.12,1.395,.036), .008, rotate=(0,0,s*51)),
        block("iron", (centre,2.193,-.161), (.127,1.972,.036), .009, rotate=(0,0,-s*44)),
    ])
    parts.extend(latchwork.front(s,length,HEIGHT))
    return group((0,0,0), parts, 90)


def fascia():
    return group((PINTLE_X,0,DOOR_Z),latchwork.frame(WIDTH,HEIGHT),90)


def hood(index):
    """Continue the two shallow colonnettes across each bay at the same
    projection as the outer abacus, including its fine shadow beneath."""
    span,rise = 3.55,2.43
    parts = [
        piece("arch","nosing",(0,0,.089),span=span,rise=rise,thickness=.324,
              stones=13 if index==1 else 10,depth=.431,joint=.009,bevel=.014,wear=.916),
        piece("arch_rail","calcite",(0,0,.284),span=span,rise=rise,offset=.042,
              radius=.048,segments=22,sides=8),
        piece("arch_rail","nosing",(0,0,.248),span=span,rise=rise,offset=.144,
              radius=.091,segments=22,sides=10),
        piece("arch_rail","calcite",(0,0,.306),span=span,rise=rise,offset=.208,
              radius=.044,segments=22,sides=8),
        piece("arch_rail","calcite",(0,0,.287),span=span,rise=rise,offset=.301,
              radius=.031,segments=22,sides=8),
    ]
    return group((0,3.763,.421),parts)


def chantry(index):
    """Three infilled bays carry a pair of blind arches over each altar."""
    parts = [
        bond("basalt",(0,1.379,-.844),(3.568,2.773,.294),6,4,.018),
        block("plinth",(0,2.817,-.814),(3.614,.175,.42),.023),
        block("nosing",(0,2.899,-.816),(3.628,.063,.523),.014),
        block("nosing",(0,1.997,-.686),(.869,1.251,.125),.042,.711),
        relief("calcite",(0,1.601,-.621),.867),
        # Paired arches in the filled bay. The rear ribs disappear into the wall.
        piece("arch_rail","courses",(0,3.713,-1.013),span=2.92,rise=2.067,
              radius=.091,segments=13),
        turn("nosing",(0,0,-.979),[(.12,2.839),(.109,3.041),(.067,3.53),
             (.101,3.683),(.093,3.74)],12),
        piece("foil","nosing",(0,5.096,-1.019),outer=.417,lobes=(3,3,4,5)[index],
              radius=.053,sides=6,segments=8),
    ]
    for s in (-1,1):
        # The short returns tie the old infill to the ashlar piers.
        parts.extend([
            bond("courses",(s*1.795,1.881,-.664),(.367,3.782,.935),8,1,.019),
            piece("arch_rail","plinth",(s*.693,3.719,-1.014),span=1.38,
                  rise=1.187,radius=.063,segments=13),
            turn("nosing",(s*1.403,0,-.968),[(.106,2.853),(.067,3.328),
                 (.107,3.721)],12),
            turn("calcite",(s*1.723,0,.141),[(.11,0),(.103,.536),(.074,.608),
                 (.078,3.39),(.111,3.573),(.12,3.758)],
                 15,flutes=5,groove=.214),
            turn("nosing",(s*1.731,0,-.076),[(.109,0),(.115,.339),(.088,.624),
                 (.079,3.379),(.123,3.507),(.117,3.769)],15,flutes=5,groove=.133),
            turn("nosing",(s*1.587,0,-.394),[(.148,0),(.148,.173),(.136,.281),
                 (.099,.384),(.083,3.213),(.134,3.495),(.167,3.668)],14),
            turn("calcite",(s*1.587,0,-.394),[(.123,3.488),(.156,3.535),
                 (.168,3.549),(.15,3.566),(.149,3.671)],12),
            block("nosing",(s*1.625,3.722,-.472),(.368,.145,.548),.023),
        ])
    parts.append(piece("arch_rail","calcite",(0,3.76,-.382),span=3.173,rise=2.153,
                       radius=.094,segments=21,sides=9))
    for j in (-1,0,1):
        x=j*.93
        parts.append(piece("arch_rail","nosing",(x,1.856,-.642),span=.924,rise=.837,
                           radius=.071,segments=10))
        if j:
            parts.extend([
                piece("foil","courses",(x,2.071,-.669),outer=.248,lobes=3,
                      radius=.046,sides=7,segments=8),
                turn("nosing",(x,0,-.666),[(.053,1.08),(.024,1.596),(.047,1.899)],8),
            ])
    for x in (-1.393,-.464,.464,1.393):
        parts.append(turn("nosing",(x,0,-.648),[(.097,.912),(.086,1.184),(.065,1.241),
                         (.061,1.793),(.082,1.814),(.091,1.867)],12))
    return parts


def porch():
    parts = [fascia()]
    for i, z in enumerate([12.12+BAY*i for i in range(4)]):
        trim = [hood(i)]
        for sign in (-1,1):
            # The middle column carries the centrings of two adjacent bays.
            trim.append(stonefruit.jamb(sign,i<3,i==1))
        if i != 1:
            trim += chantry(i)
        parts.append(group((LEFT-.32,0,z),trim,90))
    for k in range(5):
        x, _, z = drum(k)
        parts += [
            turn("calcite",(x,0,z),stonefruit.DRUM,sides=stonefruit.SHAFT_SIDES,
                 flutes=stonefruit.FLUTES,groove=stonefruit.GROOVE),
            group((x,3.766,z),stonefruit.pear_cap(k) if k in (1,2,3) else capital(.787,False),90),
            group((x,0,z),stonefruit.bands()),
            group((x,0,z),stonefruit.pilaster(),90),
        ]
    for side,(x,y,z) in zip((-1,1),LAMPS):
        parts.append(group((x-bracket.DROP,y-.213,z),bracket.hanger(side),90))
    return parts
