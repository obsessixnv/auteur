"""The west face of the rain cistern under the iron oratory."""

from random import Random

from . import carving
from .mason import along, block, bond, group, line, piece, turn

# The old west face lies at depth .0995. Seat the supporting ribs in it,
# eight metres below the paving, with the spring between the old pier drums.
SPRING = 2.872


def bay(width):
    span, rise = width-1.534, 3.673
    shoulders = [
        piece("haunch","plinth",(0,0,.446),span=span,rise=rise,
              offset=.353,depth=.806,width=width-.027,stones=12,bevel=.021,wear=.214),
        piece("arch","courses",(0,0,.568),span=span,rise=rise,depth=1.067,
              thickness=.459,stones=13,key=.036,bevel=.029,joint=.018,wear=.844),
        piece("arch","nosing",(0,0,1.116),span=span,rise=rise,depth=.271,
              thickness=.252,offset=.173,stones=13,key=.051,bevel=.019,joint=.016,wear=.212),
        piece("arch_rail","calcite",(0,0,1.279),span=span,rise=rise,offset=.239,
              segments=15,radius=.087),
        piece("arch_rail","plinth",(0,0,1.229),span=span,rise=rise,offset=.073,
              segments=15,radius=.148),
        piece("arch_rail","nosing",(0,0,1.119),span=span,rise=rise,offset=.489,
              segments=15,radius=.073),
    ]
    return [
        bond("plinth",(0,.442,.182),(width-.867,12.803,.294),24,4,.028,
             joint=.023,variation=.346,recess=.031,wear=.214),
        block("basalt",(0,-6.414,.167),(width-.623,.994,.248),.061),
        block("nosing",(0,-5.985,.335),(width-.568,.142,.456),.038),
        group((0,SPRING,0),shoulders),
        piece("panel","courses",(0,6.192,1.192),depth=.262,bevel=.019,
              points=[(0,-.188),(.234,.328),(.218,.787),(-.218,.787),(-.234,.328)]),
        carving.relief("calcite",(0,6.159,1.31),.679,carved=False),
        block("basalt",(0,7.172,.456),(width-.641,.657,.787),.042),
        bond("courses",(0,7.363,.624),(width-.887,.417,1.158),1,6,
             bevel=.024,joint=.015),
        block("nosing",(0,7.579,.66),(width-.682,.201,1.419),.032),
        block("copper",(0,7.661,1.346),(width+.043,.092,.146),.019),
        group((-1.456,7.172,1.036),[
            block("plinth",(0,-.183,0),(.226,.431,.323),.043,.16),
            block("courses",(0,-.071,.078),(.287,.206,.353),.029,.11),
        ],repeat=along(8,x=.416)),
    ]


def louvre(rng, gaps):
    # The stone rib takes the load above the shutters. The long leaves
    # hinge at their sides on bronze straps and close under a single rail.
    face = [
        block("shade",(0,1.165,.318),(1.108,3.319,.246)),
        piece("panel","shade",(0,2.77,.319),depth=.247,
              points=[(-.552,0),(.552,0),(.447,.651),(.264,.981),(0,1.227),
                      (-.264,.981),(-.447,.651)]),
        piece("arch","courses",(0,2.793,.436),span=1.109,rise=1.179,
              thickness=.185,depth=.317,stones=7,joint=.009,bevel=.014),
        piece("arch_rail","nosing",(0,2.793,.584),span=1.109,rise=1.179,
              offset=.123,radius=.069,segments=11),
        block("iron",(0,2.735,.531),(1.128,.134,.119),.011),
        piece("foil","copper",(0,3.153,.488),outer=.308,lobes=3,
              radius=.043,segments=8,sides=7),
        line("iron",(0,0,.469),[(0,2.732,0),(0,3.982,0)],.044,6),
    ]
    for s in (-1,1):
        face.extend([
            turn("nosing",(.628*s,0,.523),[(.144,-.597),(.106,2.562),
                 (.152,2.663),(.177,2.717),(.169,2.818)],9),
            block("iron",(.473*s,1.183,.55),(.072,3.317,.076),.009),
            line("copper",(0,0,.449),[(.553*s,2.802,0),(.255*s,3.007,.04),
                 (0,3.657,0)],.034,6),
        ])
    for i in range(13):
        if i not in gaps:
            angle = rng.uniform(-35,-29)
            face.append(block("slate",(0,-.366+i*.246,.474),
                        (1.078,.257,.117),.015,wear=.11,
                        rotate=(angle,0,rng.uniform(-1.03,1.03))))
    return face


def screen(i):
    gap = [((),(9,)),((6,7),()),((),(2,))]
    rng = Random(11071+i)
    parts = [
        block("basalt",(0,-.661,.421),(3.274,.346,.619),.057),
        block("nosing",(0,-.49,.482),(3.19,.166,.708),.032),
        block("plinth",(0,-.901,.267),(2.723,.216,.446),.041),
        block("iron",(0,.236,.643),(.213,.356,.109),.041,.17),
        turn("copper",(0,.303,.659),[(.084,.008),(.076,.097),(.036,.122)],8,
             rotate=(90,0,0)),
        piece("rim","iron",(0,.137,.752),orbit=.119,radius=.027,sides=6,segments=12),
        block("copper",(0,-.593,.749),(3.273,.069,.086),.013),
        turn("shade",(0,4.716,.278),[(.684,.011),(.682,.137)],21,
             rotate=(90,0,0)),
        piece("rim","nosing",(0,4.716,.446),orbit=.633,radius=.116,segments=22),
        piece("foil","courses",(0,4.716,.474),outer=.502,lobes=5 if i==1 else 4,
              radius=.055 if i==1 else .079,segments=9,aspect=.827),
        piece("rim","verdigris",(0,4.716,.409),orbit=.211,radius=.04,segments=18),
        line("iron",(0,0,.375),[(0,4.068,0),(0,5.346,0)],.043,7),
        line("iron",(0,0,.378),[(-.622,4.716,0),(.633,4.716,0)],.043,7),
    ]
    for side in (-1,1):
        parts.extend([
            group((.691*side,0,0),louvre(rng,gap[i][int(side>0)])),
            block("courses",(1.164*side,-.93,.487),(.267,.653,.421),.057),
            block("plinth",(1.164*side,-1.272,.391),(.192,.251,.278),.037),
        ])
    return [*parts,block("copper",(0,.317,.577),(2.563,.076,.083),.013)]


def buttress(join=False):
    body = [
        # The shafts of the open loggia and each of the iron pipe shoes
        # bear on the same splayed footing extending down to the valley.
        turn("basalt",(0,0,.077),[(1.202,-18.845),(1.132,-8.029),
             (1.147,-7.861),(.951,-7.177),(.949,-4.077),(.892,-3.676),
             (.892,1.951),(.774,2.918)],10,smooth=False),
        turn("plinth",(0,0,.821),[(.891,-18.846),(.778,-7.726),
             (.797,-7.617),(.801,-6.123),(.744,-5.619),(.728,-3.056),
             (.592,-2.641),(.582,1.914),(.698,2.326)],8,smooth=False),
        block("plinth",(0,-5.932,.695),(1.822,.441,1.943),.063),
        block("nosing",(0,-5.695,.893),(1.894,.194,1.884),.046),
        bond("courses",(0,-.309,.819),(1.093,5.549,1.204),9,1,
             bevel=.029,joint=.021),
        turn("plinth",(0,0,1.288),[(.433,-3.782),(.449,-3.394),(.482,-3.312),
             (.428,-2.899),(.373,-2.687),(.367,1.994),(.483,2.264),
             (.519,2.492)],10,smooth=False),
        turn("calcite",(0,2.247,1.277),[(.446,-.091),(.501,.014),
             (.529,.096),(.491,.177)],10),
        block("courses",(0,2.531,.777),(1.691,.457,2.088),.071),
        block("nosing",(0,2.801,.865),(1.919,.213,2.214),.044),
        block("plinth",(0,4.963,.695),(.617,4.297,1.227),.062),
        turn("plinth",(0,0,1.114),[(.551,2.794),(.531,3.257),
             (.401,3.585),(.364,5.995),(.428,6.543),(.517,6.794)],8),
        block("courses",(0,6.945,.764),(1.141,.674,1.69),.087),
        block("nosing",(0,7.223,.856),(1.306,.263,1.828),.056),
        block("plinth",(0,7.521,.729),(1.544,.488,1.649),.041),
    ]
    # The last drum is engaged in the first pier of the high viaduct.
    # Return the moulding into its north face and omit the buried shafts.
    for side in ((-1,) if join else (-1,1)):
        body += [
            turn("courses",(.646*side,0,.891),[(.277,-6.201),(.286,-3.881),
                 (.233,-3.564),(.237,-3.389),(.193,-3.216),(.154,1.82),
                 (.184,1.978),(.247,2.318),(.262,2.483)],10),
            turn("nosing",(.528*side,0,1.241),[(.166,-3.613),(.174,-3.388),
                 (.148,-3.224),(.121,1.728),(.167,1.877),(.172,2.378)],10),
            turn("calcite",(.581*side,0,1.179),[(.186,1.918),(.231,2.164),
                 (.236,2.271),(.267,2.328)],10),
            turn("courses",(.312*side,0,1.227),[(.153,2.847),(.119,3.381),
                 (.083,6.241),(.171,6.681)],8),
            carving.leaf("nosing",(.325*side,6.279,1.238),.518,-side*21,.361),
        ]
    return body


def pipe():
    depth = 2.024
    parts = [
        turn("verdigris",(0,0,depth),[(.138,-2.61),(.151,6.446),
             (.291,6.528),(.332,6.847),(.462,7.213),(.488,7.294)],12),
        turn("copper",(0,0,depth),[(.167,.334),(.161,2.552)],12),
        turn("copper",(0,0,depth),[(.336,6.813),(.374,6.949),
             (.411,6.992),(.434,7.104),(.442,7.249)],12),
        turn("verdigris",(0,0,depth),[(.481,7.164),(.546,7.221),
             (.534,7.346),(.497,7.383)],12),
        turn("shade",(0,0,depth),[(.446,7.359),(.462,7.388)],12),
        block("copper",(0,7.413,1.576),(.42,.222,.917),.049,
              rotate=(13,0,0)),
        turn("copper",(0,0,depth),[(.183,6.379),(.251,6.427),
             (.298,6.488),(.304,6.611)],12),
        line("copper",(0,0,depth),[(0,-2.566,0),(0,-2.946,0),
             (0,-3.268,.294),(0,-3.377,.518)],.172,10,cubic=9,end_radius=.218),
        turn("verdigris",(0,-3.377,depth+.518),[(.246,-.089),(.272,-.062),
             (.254,.084),(.238,.099)],10,rotate=(116,0,0)),
        turn("shade",(0,-3.377,depth+.518),[(.191,.062),(.197,.105)],10,
             rotate=(116,0,0)),
    ]
    for y in (-2.103,.372,2.526,4.466,6.054):
        parts.extend([
            turn("iron",(0,y,depth),[(.192,-.087),(.199,.083)],10),
            turn("copper",(0,y,depth),[(.181,.088),(.188,.143)],10),
            block("iron",(0,y,1.598),(.366,.121,.702),.019),
            turn("copper",(0,y,depth+.179),[(.069,.002),(.062,.066),(.035,.089)],
                 7,rotate=(90,0,0)),
        ])
    return parts


def face(width):
    items = [
        group((0,0,0),buttress(),repeat=along(3,x=width)),
        group((3*width,0,0),buttress(join=True)),
        group((width,0,0),pipe(),repeat=along(2,x=width)),
    ]
    for i in range(3):
        items.append(group(((i+.5)*width,0,0),[*bay(width),*screen(i)]))
    return items
