"""The octagonal watch chamber and the high gallery over the Graft Stair."""

from math import atan2, cos, degrees, hypot, radians, sin

from . import towerwork
from .mason import along, block, group, line, piece, radial, turn

RADIUS = 1.256
EAVE = 2.824
OFFSET = 1.819


def roof():
    # The hips follow the kick of the slates. The eaves curl out beyond
    # the drip mould and leave the last of the leaded glass in shade.
    height = 2.812
    def hip(u):
        return 1.078*(1-u)+.352*(1-u)**7+.093

    tiles = []
    for i in range(21):
        u,v = i/21,(i+1)/21
        tiles.extend([(hip(u)+.024,height*u),(hip(v)-.018,height*v-.009)])
    seam = [(hip(i/16)+.036,height*i/16,0) for i in range(17)]
    parts = [
        turn("lapis",(0,0,0),tiles,8,smooth=False),
        turn("copper",(0,0,0),[(1.433,-.117),(1.524,-.061),(1.579,.015),
             (1.477,.072)],8,smooth=False),
        turn("iron",(0,0,0),[(1.414,-.139),(1.479,-.087),(1.465,-.048)],
             8,smooth=False),
        line("iron",(0,0,0),seam,.046,6,end_radius=.022,repeat=radial(8)),
        turn("gilt",(0,0,0),[(hip(.727)+.044,height*.727),
             (hip(.754)+.024,height*.754)],8,smooth=False),
        turn("copper",(0,height,0),[(.221,-.229),(.181,-.034),(.139,.063)],8),
        towerwork.finial((0,height+.022,0),.472),
    ]
    for u in (.155,.361,.538):
        parts.append(turn("copper",(hip(u)+.028,height*u,0),
                     [(.048,-.041),(.073,.017),(.054,.103),(.014,.141)],
                     6,repeat=radial(8)))
    return group((0,EAVE,0),parts,22.5)


def window(glass):
    span, rise, spring = .594,.637,1.569
    outline = [(-.301,0),(.301,0),(.301,1.164),(.267,1.405),
               (.178,1.611),(0,1.799),(-.178,1.611),(-.267,1.405),(-.301,1.164)]
    parts = [
        piece("panel",glass,(0,.403,-.068),points=outline,depth=.038),
        piece("arch","nosing",(0,spring,0),span=span,rise=rise,thickness=.124,
              depth=.253,stones=5,joint=.008,bevel=.014,wear=.185,key=.019),
        piece("arch_rail","calcite",(0,spring,.133),span=span,rise=rise,
              offset=.086,radius=.049,segments=8,sides=7),
        block("nosing",(0,.341,.023),(.879,.167,.402),.026,.156),
        block("iron",(0,1.011,.03),(.043,1.26,.072)),
        piece("foil","iron",(0,spring+.293,.024),outer=.142,lobes=3,
              radius=.022,segments=8,sides=6),
        block("iron",(0,.75,.029),(span+.032,.031,.048),repeat=along(2,y=.486)),
    ]
    for s in (-1,1):
        parts.extend([
            turn("courses",(.352*s,0,.011),[(.11,.399),(.093,.563),(.081,1.441),
                 (.115,1.493),(.128,1.58)],8),
            line("iron",(0,spring,.03),[(0,-.045,0),(.072*s,.073,0),
                 (.217*s,.179,0),(.295*s,-.056,0)],.029,6),
            line("iron",(0,spring,.043),[(0,.611,0),(.071*s,.452,0),
                 (.216*s,.173,0)],.023,6),
            line("copper",(0,.312,.156),[(.269*s,0,0),(.117*s,-.123,-.042),
                 (0,-.139,-.043)],.037,6),
        ])
    return parts


def lantern():
    tangent = RADIUS*cos(radians(22.5))
    corner = RADIUS*sin(radians(22.5))
    shaft = [
        turn("courses",(0,0,0),[(1.097,-.579),(1.233,-.286),(1.359,-.112),
             (1.39,.049),(1.312,.156),(1.248,.327),(1.148,.368),
             (1.148,2.273),(1.233,2.417),(1.368,2.588)],
             8,smooth=False,rotate=(0,22.5,0)),
        turn("calcite",(0,0,0),[(1.306,.019),(1.391,.079),
             (1.351,.161),(1.306,.194)],8,smooth=False,rotate=(0,22.5,0)),
        turn("courses",(0,0,0),[(1.284,2.412),(1.398,2.615),
             (1.427,2.729)],8,smooth=False,rotate=(0,22.5,0)),
        group((corner,0,tangent),[
            turn("plinth",(0,0,0),[(.162,-.017),(.204,.143),(.159,.334),
                 (.129,1.949),(.176,2.176),(.207,2.368),(.182,2.615)],
                 8,smooth=False),
            turn("calcite",(0,0,.104),[(.109,.312),(.084,2.108),(.124,2.174)],8),
            block("nosing",(0,2.419,0),(.357,.217,.375),.039,.21),
            towerwork.pinnacle((.066,2.463,.162),.546),
        ],22.5,repeat=radial(8)),
        roof(),
    ]
    for k in range(8):
        # The west two faces receive the gallery. Their masonry is left
        # whole so no glass extends down behind the deck and its parapet.
        if k in (6,7):
            continue
        glass = "sconce" if k in (0,1,3) else "ember" if k in (2,4) else "shade"
        shaft.append(group((0,0,0),[group((0,0,tangent),window(glass))],45*k))
    return shaft


def crossing(east, west, deck):
    # The gallery is set square to the two old stair drums. The lantern
    # sits above its east spring. Two squinches carry it over the shaft.
    dx,dz = east[0]-west[0],west[1]-east[1]
    angle = degrees(atan2(dz,dx))
    distance = hypot(dx,dz)
    parts = [
        turn("slate",(0,0,0),[(2.232,-.029),(2.21,.091),(1.634,.226),
             (1.157,.374),(.089,.603)],8,smooth=False,rotate=(0,22.5-angle,0)),
        turn("copper",(0,0,0),[(2.219,-.061),(2.268,.038),(2.192,.076)],
             8,smooth=False,rotate=(0,22.5-angle,0)),
        group((0,0,0),[
            line("copper",(0,0,0),[(2.233,.073,0),(1.177,.406,0),
                 (.072,.627,0)],.044,6,end_radius=.017,repeat=radial(8))
        ],22.5-angle),
        turn("nosing",(-OFFSET,0,0),[(.41,-2.967),(.63,-2.346),
             (.771,-1.287),(1.171,-.537),(1.269,-.129)],8,
             smooth=False,rotate=(0,22.5,0)),
        group((-OFFSET,.175,0),lantern(),-angle-4),
    ]
    haunch = [(-1.27,-3.636),(-2.532,-1.876),(-3.201,-.508),
              (-3.201,.037),(-1.27,.037)]
    for s in (-1,1):
        parts.extend([
            piece("panel","plinth",(0,0,.532*s),points=haunch,
                  depth=.44,bevel=.038,wear=.253),
            line("nosing",(0,0,.667*s),[(-1.36,-3.319,0),(-2.584,-1.861,0),
                 (-3.199,-.572,0),(-3.203,-.229,0)],.151,7),
        ])
    left,right = -distance+1.238,-OFFSET-1.046
    span = right-left-.578
    spring = -.969
    rise = 2.329
    centre = (left+right)/2
    length = right-left+.351
    walk = [
        piece("arch","courses",(0,spring,0),span=span,rise=rise,thickness=.296,
              depth=1.177,stones=10,bevel=.023,joint=.014,key=.044),
        piece("haunch","plinth",(0,spring,0),span=span,rise=rise,width=length,
              depth=1.044,offset=.269,stones=10,bevel=.019,wear=.136),
        block("courses",(0,1.646,0),(length,.24,1.241),.027),
        block("nosing",(0,1.786,0),(length,.128,1.413),.021),
        block("copper",(0,1.841,0),(length,.052,1.459),.016),
    ]
    rail = length-.564
    pitch = rail/8
    for s in (-1,1):
        walk.extend([
            piece("arch_rail","calcite",(0,spring,.589*s),span=span,rise=rise,
                  offset=.096,radius=.063,segments=13),
            piece("arch_rail","plinth",(0,spring,.54*s),span=span,rise=rise,
                  offset=.236,radius=.092,segments=13),
            block("calcite",(.282,2.631,.579*s),(rail,.139,.243),.024,.167),
            block("copper",(.282,2.718,.579*s),(rail,.086,.292),.012,.11),
            turn("nosing",(.282-rail/2,1.843,.579*s),[(.112,0),(.106,.092),
                 (.072,.141),(.061,.307),(.105,.373),(.102,.428)],8,
                 repeat=along(9,x=pitch)),
            group((.282+(-rail+pitch)/2,2.243,.579*s),[
                piece("arch","courses",(0,0,0),span=pitch-.123,rise=.322,
                      thickness=.087,depth=.194,stones=3,joint=.006,bevel=.012,wear=.118),
                piece("arch_rail","nosing",(0,0,s*.086),span=pitch-.123,rise=.322,
                      offset=.047,radius=.035,segments=6,sides=6),
            ],repeat=along(8,x=pitch)),
            turn("plinth",((span/2+.188)*s,0,0),[(.341,-1.48),(.397,-1.299),
                 (.426,-1.088),(.422,.252),(.282,.597)],9),
            block("calcite",((span/2+.188)*s,-1.088,0),(.816,.283,1.464),.039),
            # The west drum is wider at the eaves. Stop the upper
            # handrail short and take the last return on a stepped shoe.
            block("plinth",(.102-rail/2,2.184,.562*s),(.438,.698,.373),.038,.242),
            block("nosing",(.116-rail/2,2.439,.568*s),(.428,.218,.406),.038),
            turn("courses",(.281-rail/2,2.376,.579*s),[(.144,-.338),(.148,.173),
                 (.17,.211),(.183,.344),(.128,.402)],7),
            towerwork.pinnacle((s*(length/2-.636),2.709,.582),.693),
        ])
    parts.append(group((centre,0,0),walk))
    return group((0,deck,0),parts,angle)
