"""The long lead roof crosses the older stone gate at an angle.

The pointed surround stands proud of the eaves. Dimensions are local to
the landing. The water runs to a lead box at each end of the south pitch.
"""

from math import cos, radians, sin

from . import dripstone, site, towerwork
from .carving import leaf, pear, relief
from .mason import along, block, bond, cap, group, line, piece, turn


def long_roof():
    width, length, rake = 11.382, 8.29, 3.281
    half = length/2
    face = half - .204
    angle = 20.7
    base = 7.286
    roof = [group((0,0,0),cap("slate",(0,0,0),length,rake,width,.162),90)]
    for s in (-1, 1):
        # The gable at each end follows the roof all the way to the ridge.
        roof += [
            piece("panel", "courses", (s*(width/2-.399),0,0),
                  points=[(-face,0.), (face,0.), (0.,rake)], rotate=(0,s*90,0),
                  depth=.524, bevel=.016, wear=.733),
            block("nosing", (s*(width/2-.372),-.128,0), (.721,.298,length),.038),
            bond("courses",(0,-.508,s*(face-.287)),(width-.869,1.05,.744),3,13),
            block("calcite", (0,-.114,s*face), (width-.301,.195,.474),.032),
            block("plinth", (0,-.293,s*face), (width-.421,.163,.327),.028),
            block("copper", (0,.018,s*(face+.283)), (width-.037,.175,.273),.033),
            block("nosing",(-width/2+.427,-.466,s*face),(.108,.301,.348),.027,
                  repeat=along(34,x=(width-.854)/33)),
        ]
    roof += towerwork.cap_tiles(width,half,rake)
    roof += dripstone.folded(width,rake)
    return group((-sin(radians(angle))*half,base,.277-cos(radians(angle))*half),
                 roof,angle)


def surround():
    """A second arch of carved ribs under the crown of the water table."""
    h = site.PORTAL_HEIGHT
    span, rise = 5.803, 4.172
    parts = [
        piece("arch", "courses", (0,h,1.039), span=span, rise=rise,
              thickness=.271, depth=.606, stones=14, joint=.012, bevel=.021, wear=.773),
        piece("arch_rail","calcite", (0,h,1.332),span=span, rise=rise, offset=.266, radius=.088),
        piece("arch_rail","nosing", (0,h,1.328),span=span, rise=rise, offset=.053, radius=.117),
        piece("arch_rail","plinth", (0,h,1.318),span=span, rise=rise, offset=.156, radius=.047),
        piece("arch_rail","shade", (0,h,1.273),span=span, rise=rise, offset=.013, radius=.041),
        # Repeat about the spring. Each bud turns with the radius of the arch.
        group((0,h,1.347),[
            group((0,0,0),[
                leaf("calcite",(0,-.067,0),.315,7,.139),
                pear((0,.068,.015),"nosing",.144,(0,0,-12),sides=6)
            ],repeat=dict(count=28, arch=dict(span=span, rise=rise, offset=.33)))
        ]),
        turn("plinth", (0,h+rise+.196,1.303), [(.211,0),(.217,.147),(.148,.211),
             (.153,.283),(.181,.312),(.116,.431)],8),
        towerwork.finial((0,h+rise+.599,1.303),.948),
    ]
    for side in (-1,1):
        parts += [
            group((side*3.377,6.807,1.124),[
                block("nosing",(0,.424,0),(.755,.856,.743),.034),
                block("calcite",(0,.962,0),(.949,.231,.983),.039),
                turn("plinth",(0,1.058,0),[(.671,0),(.52,.201),(.371,.456),
                     (.249,1.291),(.079,1.733)],4,rotate=(0,45,0),smooth=False),
                towerwork.finial((0,2.73,0),.783),
                relief("calcite",(0,.032,.386),.881),
            ]),
            turn("nosing",(side*3.151,.66,1.383),[
                (.169,0),(.228,.132),(.139,.264),(.103,.408),(.12,2.011),
                (.154,2.19),(.107,2.291),(.102,4.987),(.163,5.133),(.199,5.247),
                (.126,5.464),(.041,5.781)],9),
            turn("calcite",(side*3.59,.195,1.334),[
                (.187,0),(.19,.254),(.109,.475),(.112,4.94),
                (.164,5.07),(.16,5.163),(.093,5.298),(.092,6.52)],9),
            group((side*3.377,5.493,1.462), [
                relief("nosing",(0,0,0),.648),
                block("plinth",(0,.362,-.018),(.436,.807,.118),.046),
            ]),
        ]
    return [*parts, *dripstone.surround(h, span, rise)]

def drain(top, drop, offset=.479):
    """Folded sheet metal, joined in lengths between the hewn anchor stones."""
    stock = [
        block("plinth",(0,-.413,.156),(.454,.827,.382),.028),
        turn("verdigris",(0,0,offset),[
             (.122,-drop),(.125,-.622),(.134,-.564),(.237,-.422),
             (.257,-.397),(.264,-.279),(.319,-.232),(.322,-.178),(.278,-.134),
             (.317,-.106),(.323,.021)],14),
        relief("copper",(0,-.517,offset+.254),.386),
        line("verdigris",(0,-drop,offset),[(0,.079,0),(0,-.27,0),
             (0,-.378,.285),(0,-.463,.627)],.124,10,cubic=9,end_radius=.14),
        turn("copper",(0,-drop-.451,offset+.617),[(.15,-.113),(.174,.011),
             (.155,.042)],14,rotate=(103,0,0)),
        turn("shade",(0,-drop-.461,offset+.656),[(.127,0),(.129,.009)],14,
             rotate=(103,0,0)),
    ]
    n=max(2,round(drop/1.49))
    for k in range(n):
        y = -.793 - k*(drop-.956)/(n-1)
        stock += [
            turn("verdigris",(0,y,offset),[(.121,-.111),(.154,-.076),(.154,-.043),
                 (.149,-.021),(.158,.059),(.16,.094),(.137,.133)],12),
            turn("iron",(0,y,offset),[(.168,-.037),(.167,.041)],12),
            block("iron",(0,y,offset*.493),(.077,.067,offset+.087),.008),
            block("copper",(0,y,.048),(.416,.136,.092),.017),
            turn("copper",(0,y,offset+.151),[(.041,0),(.044,.018),(.031,.052)],
                 sides=6,rotate=(90,0,0)),
        ]
    return group(top, stock)

def upper_walk():
    """Roof and walk along the western return of the stair, facing east."""
    from . import crown
    width, eave, rake, half = 11.181, 9.753, 3.176, 2.996
    wall = [
        bond("courses",(0,9.087,-.512),(width,1.14,1.015),3,14),
        block("plinth",(0,eave-.238,.067),(width+.08,.319,.447),.047),
        block("calcite",(0,eave-.102,.041),(width+.089,.083,.614),.018),
        block("verdigris",(0,eave+.059,.318),(width+.18,.176,.288),.026),
        block("nosing",(-width/2+.24,eave-.52,.129),(.217,.374,.337),.038,
              repeat=along(27,x=(width-.48)/26)),
        group((0,eave,-half+.213),
              cap("slate",(0,0,0),2*half,rake,width+.158,.147),90),
        group((0,eave,-half+.213),towerwork.cap_tiles(width+.158,half,rake)),
        drain((-1.221,eave,.019),6.268),
        drain((3.956,eave,.012),5.584),
    ]
    for s in (-1,1):
        wall.append(piece("panel","courses",(s*(width/2-.304),eave,-half+.213),
                    points=[(-half,0),(half,0),(0,rake)],depth=.445,rotate=(0,s*90,0),
                    bevel=.021,wear=.739))
    for x in (-3.931,-.478,3.126):
        wall.extend([
            turn("nosing",(x,4.728,.107),[(.217,0),(.239,.084),(.203,.17),
                 (.15,.387),(.162,3.961),(.228,4.108),(.211,4.201)],10),
            block("plinth",(x,8.969,.113),(.527,.327,.519),.034),
            towerwork.pinnacle((x,9.052,.171),.968),
        ])
    # The upper vestry window rises through its own saddle.
    x = 1.608
    wall.extend([
        block("courses",(x,9.609,.153),(1.927,2.658,.652),.037),
        piece("panel","courses",(x,10.899,.152),
              points=[(-.973,0.),(.973,0.),(0,1.323)],depth=.646,bevel=.014),
        crown.lancet((x,8.547,.509),0,.746,plain=True),
        towerwork.finial((x,12.181,.419),.662),
    ])
    wall += cap("slate",(x,10.841,-.751),2.132,1.428,2.719,.135,.11)
    wall += cap("calcite",(x,10.858,.541),2.146,1.419,.242,.088,.183)
    return group((site.LEFT+.018,0,4.894),wall,90)
