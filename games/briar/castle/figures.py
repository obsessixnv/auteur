"""Wayside garden figures, carved wax and the reliquary of Saint Orris."""

from math import cos, radians, sin
from random import Random

from .carving import leaf, pear
from .mason import block, group, line, piece, turn

from . import site

ORRIS_Z = 16.243
ORRIS = (3.958, site.ledge_at(ORRIS_Z)-.009, ORRIS_Z)
ICON = .668
BEARING = -28


def seat(rise, forward):
    x,y,z = ORRIS
    a = radians(BEARING)
    return (x+sin(a)*forward*ICON, y+rise*ICON, z+cos(a)*forward*ICON)


def reliquary_light():
    return seat(.638,.639)


def head():
    """A bowed face sheltered under the cowl, in a different stone from the veil."""
    a = [
        turn("calcite", (0,0,.022), [(.023,-.122),(.056,-.101),(.068,-.079),(.081,-.048),
                                     (.083,-.031),(.079,-.015),(.087,.004),(.089,.043),
                                     (.072,.087),(.049,.111),(.009,.122)], sides=18),
        piece("panel", "nosing", (0,-.038,.106),
              points=[(-.017,-.014),(.017,-.014),(.007,.048),(-.007,.048)],
              depth=.036, bevel=.004, rotate=(-14,0,0)),
        line("nosing", (0,0,.093), [(-.024,-.077,0),(0,-.073,.003),(.024,-.077,0)], .004, 6),
        line("calcite", (0,0,.092), [(-.023,-.08,0),(0,-.079,.004),(.023,-.08,0)], .004, 6),
        turn("nosing", (0,-.187,-.024), [(.068,0),(.059,.082),(.061,.154)], 12),
    ]
    for s in (-1, 1):
        a.extend([
            line("plinth", (0,0,.097), [(.013*s,-.022,0),(.034*s,-.019,-.002),(.056*s,-.016,-.016)],
                 .005, 6, end_radius=.002),
            line("calcite", (0,0,.103), [(0,-.011,0),(.03*s,.009,-.002),(.057*s,.002,-.018)],
                 .012, 7, end_radius=.005),
            line("nosing", (0,0,.058), [(.037*s,-.044,.033),(.072*s,-.082,.019),
                 (.052*s,-.111,.03),(.009*s,-.16,.038)], .009, 7, cubic=5, end_radius=.002),
            line("nosing", (0,0,0), [(.077*s,.045,.009),(.134*s,-.05,-.047),
                (.085*s,-.191,.036),(.166*s,-.304,.063)], .04, 8, cubic=6, end_radius=.02)])
    return dict(at=(0,.988,.046), rotate=(17,0,0), items=a)


def saint():
    # Weight settles above the left heel. The cloak falls in pinched folds
    # either side of the hands, with a much darker recess under the hood.
    parts = [
        turn("nosing", (0,0,0), [(.211,0),(.213,.043),(.19,.059),(.172,.159),(.145,.466),
                                  (.118,.548),(.127,.649),(.157,.767),(.167,.799),(.075,.856)],
             sides=54, flutes=9, groove=.154),
        turn("plinth", (0,0,-.017), [(.206,.017),(.216,.088),(.181,.412),(.154,.713),
                                     (.196,.787),(.129,.876),(.114,.921)], sides=36, flutes=9, groove=.181),
        turn("plinth", (0,.934,-.041), [(.132,-.064),(.137,.058),(.103,.158),(.012,.196)], sides=18),
        head(),
        turn("iron", (0,.61,.151), [(.092,-.069),(.128,-.016),(.121,0),(.146,.008),(.149,.034)],
             sides=16, smooth=False),
        pear((.004,.648,.169), "gilt", .168, (0,0,-6), sides=16),
        leaf("copper", (.003,.799,.162), .084, -71, .256),
        leaf("gilt", (.003,.799,.161), .111, 77, .262),
    ]
    for i, side in enumerate((-1,1)):
        sx = .177*side
        parts += [
            # A rolled edge the light can graze and folds below it.
            line("nosing", (0,0,.017),
                 [(0,1.127,.106),(.117*side,1.114,.089),(.108*side,.933,.114),
                  (.143*side,.873,.074),(.159*side,.839,.059),(.19*side,.799,.075),
                  (.201*side,.776,.096)], .021, 9, cubic=6, end_radius=.026),
            line("calcite", (0,0,.01),
                 [(.005*side,1.127,.134),(.117*side,1.076,.144),(.096*side,.96,.157),
                  (.142*side,.86,.066)], .01, 7, cubic=9),
            line("plinth", (0,0,0),[(0,1.094,.038),(.167*side,1.087,.026),
                 (.117*side,.909,.027),(.189*side,.799,-.01)], .059, 9, cubic=9, end_radius=.051),
            line("nosing", (0,0,0),[(.11*side,.757,.034),(.194*side,.741,.061),
                 (.197*side,.695,.082),(sx,.506,.122)], .073, 12, cubic=6, end_radius=.051),
            line("calcite", (0,0,0),[(sx,.527,.12),(.171*side,.554,.14),
                 (.143*side,.586,.182),(.077*side,.604,.248)], .065, 10, cubic=4, end_radius=.049),
            line("nosing",(0,0,0),[(.123*side,.537,.199),(.148*side,.575,.204),
                 (.126*side,.63,.184)], .016, 7),
            line("nosing",(0,0,0),[(.078*side,.609,.243),(.051*side,.603,.268),
                 (.033*side,.611,.269)],.031, 8),
        ]
        for k in range(4):
            parts.append(line("calcite",(0,0,0),
                [(.059*side,.607+k*.009,.268-k*.004),(.034*side,.614+k*.01,.272),
                 (.015*side,.623+k*.009,.281-k*.007)],.006,6,end_radius=.005))
        for k in range(6):
            a = radians(16+k*14)
            x, z = side*sin(a), cos(a)
            parts.append(line("calcite" if k%4==0 else "nosing", (0,0,0),
                [(.071*side+.041*x,.614,.087*z),(.157*x,.521,.092*z),(.184*x,.26,.134*z),
                 (.215*x,.025,.187*z)],.019,7,cubic=9,end_radius=.031))
    return parts


def candle(h, radius, rng):
    melted = []
    for i in range(rng.randint(2,5)):
        a = rng.uniform(-3.14, 3.14)
        length = rng.uniform(.042,h*.714+.03)
        melted.append(turn("wax", (radius*cos(a), h, radius*sin(a)),
                           [(.002,-length),(.006,-length+.005),(.005,-length+.016),
                            (.008,.001)], sides=6))
    return [
        turn("wax", (0,0,0), [(radius*1.374, -.006), (radius*1.29,.013),
                               (radius,.024), (.957*radius,h-.009), (.993*radius,h),
                               (.671*radius,h+.005), (.543*radius,h-.008), (.118*radius,h-.014)],
             sides=13, smooth=False),
        turn("shade", (0,h-.006,0), [(.003,0),(.003,.026)], sides=5),
        turn("flame", (0,h+.012,0), [(.006,0),(.013,.015),(.012,.026),(.001,.067)], 9,
             rotate=(1,3,-rng.uniform(1,11))),
    ] + melted


def vigil(seed, count):
    rng = Random(seed)
    cluster = []
    for k in range(count):
        radius = rng.uniform(.021,.036)
        height = rng.uniform(.071,.248)
        cluster.append(group(((k-(count-1)*.5)*.084,0,rng.uniform(-.041,.051)),
                             candle(height,radius,rng),rng.uniform(-180,180)))
    return cluster


def shrine():
    parts = [
        block("courses", (0, .154, 0), (1.14,.36,.755), .041, .836),
        block("nosing",(0,.381,0),(1.239,.136,.853),.028),
        block("plinth",(0,.466,-.063),(.982,.118,.616),.025),
        block("plinth",(0,1.102,-.281),(.979,1.394,.223),.048),
        block("basalt",(0,1.086,-.14),(.766,1.192,.134),.027),
        piece("panel","basalt",(0,1.513,-.181),points=[(-.491,0),(.491,0),(0,.728)],
              depth=.398,bevel=.021),
        piece("arch","nosing",(0,1.479,.192),span=.806,rise=.648,
              thickness=.119,depth=.238,stones=6,joint=.004,bevel=.011),
        piece("arch_rail","calcite",(0,1.479,.31),span=.806,rise=.648,
              offset=.019,radius=.027),
        piece("arch_rail","plinth",(0,1.479,.263),span=.806,rise=.648,
              offset=.126,radius=.043),
        line("calcite",(0,0,.247),[(-.622,1.4,0),(0,2.351,0),(.622,1.4,0)],.04,7),
        line("plinth",(0,0,.188),[(-.623,1.387,0),(0,2.304,0),(.623,1.387,0)],.057,7),
        turn("iron", (0,2.324,.188),[(.078,-.031),(.089,.05),(.051,.09),(.049,.167),(.029,.244),(.006,.439)],9),
        group((0,.501,.071),saint()),
        group((-.409,.452,.381),vigil(367,5)),
        group((.45,.452,.381),vigil(362,3)),
        group((-.034,.533,.207),vigil(1309,4)),
    ]
    for s in (-1, 1):
        parts.extend([
            block("copper", (s*.291,1.883,-.017), (.121,1.153,.707), .014,
                  rotate=(0,0,s*32)),
            block("plinth", (s*.476,1.042,-.067),(.149,1.136,.473), .019),
            turn("nosing",(s*.474,.498,.215),[(.107,0),(.111,.087),(.091,.118),(.066,.229),
                    (.049,.331),(.053,.851),(.092,.937),(.116,1.012)], 20, flutes=5, groove=.17),
            block("calcite",(s*.478,1.485,.192),(.24,.094,.251),.016),
            turn("plinth",(s*.574,1.436,.161),[(.103,0),(.098,.199),(.113,.225),
                    (.091,.259),(.082,.343),(.019,.628)],8,smooth=False),
            pear((s*.574,2.064,.162),"copper",.147),
        ])
        for i in range(5):
            parts.append(leaf("nosing", (s*(.481-.092*i),1.649+.144*i,.18), .164,-s*47,.38))
    return [group(ORRIS,parts,BEARING,scale=ICON)]
