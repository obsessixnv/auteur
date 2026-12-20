"""The pear tree in the western arcade. A pendant fruit between two climbing stems."""

from .carving import pear, leaf
from .mason import block, group, line, piece, radial, turn


# The turned profile carries a trail of moss in grove.runoff.
DRUM = [(.304,0),(.339,.202),(.318,.446),(.262,.581),(.295,.645),(.251,.728),
                  (.223,.846),(.216,2.951),(.238,3.191),(.221,3.497)]
COLLAR = [(.261,.579),(.294,.601),(.308,.629),(.303,.66),
             (.265,.69),(.243,.714),(.261,.739),(.246,.757),(.231,.769)]
NECK = [(.245,.77),(.232,.804),(.238,.818),(.215,.843)]
SHAFT_SIDES = 18
FLUTES = 6
GROOVE = .091


def pendant(k):
    # The lip of the cup is undercut. The stems start in the shaft band
    # and touch the same surviving twig at the top of each pendant.
    sign = (1,-1,1,1,-1)[k]
    v = [
        pear((.022*sign,-.902,.29), "calcite", .227+(k%3)*.008, (5,0,6*sign), sides=16),
        line("calcite", (0,0,0), [(0,-.696,.305),(-.012*sign,-.611,.301),
             (-.123*sign,-.512,.335),(-.074*sign,-.449,.337)], .018, 7,
             cubic=8, end_radius=.03),
        leaf("nosing", (-.006,-.604,.29), .225, -sign*35, .223),
        leaf("calcite", (.018,-.567,.278), .203, sign*53, .298),
        line("nosing",(0,0,0), [(.04,-1.057,.211),(.215,-.85,.178),(.197,-.667,.248),
             (.091,-.543,.303),(-.045,-.384,.377),(-.21,-.475,.326),(-.19,-.318,.334)],
             .034, 7, cubic=7, end_radius=.017),
        line("calcite",(0,0,0), [(-.036,-1.038,.212),(-.205,-.911,.195),
             (-.19,-.733,.243),(-.128,-.701,.294)], .023, 7, cubic=8, end_radius=.011),
        leaf("nosing", (-.112,-.903,.179), .309, 11, .355),
        leaf("calcite", (-.155,-.812,.229), .171, -32, .316),
    ]
    for s in (-1,1):
        v.append(leaf("calcite", (.018*s,-.315,.331), .249, 159*s, .247))
        v.append(leaf("nosing", (.047*s,-.322,.337), .242, 122*s, .075))
        v.append(leaf("calcite", (.162*s,-.364,.277), .128, 132*s, .321))
    return group((0,0,0),v, k*72+4)


def pear_cap():
    layers = [
        turn("plinth",(0,0,0),[(.212,-1.063),(.213,-.97),(.234,-.787),
             (.246,-.636),(.294,-.486),(.333,-.377),(.347,-.312)],30),
        turn("calcite",(0,0,0),[(.204,-1.117),(.241,-1.106),(.25,-1.083),(.248,-1.062),
             (.217,-1.043),(.228,-1.031),(.224,-1.009)],28),
        turn("nosing",(0,0,0),[(.325,-.366),(.361,-.34),(.377,-.313),(.38,-.297),
             (.353,-.274),(.365,-.249),(.397,-.225),(.418,-.205),(.421,-.182),
             (.398,-.164),(.369,-.148),(.413,-.118),(.43,-.078)],32),
        turn("calcite",(0,0,0),[(.341,-.274),(.383,-.276),(.379,-.25),(.349,-.25)],32),
        block("calcite",(0,-.076,0),(.828,.124,.828),.038),
        block("plinth",(0,-.024,0),(.858,.068,.852),.017),
        piece("orb","nosing",(0,-.181,.402),radius=.03,
              segments=7,latitudes=4,repeat=radial(29))
    ]
    return [*layers, *(pendant(i) for i in range(5))]


def bands():
    """The ashlar drums and fine moulded neck above the square foot."""
    parts = [
        turn("calcite",(0,0,0),COLLAR,26),
        turn("plinth",(0,0,0),NECK,24),
        turn("calcite",(0,0,0),[(.238,.79),(.249,.796),(.242,.807)],24),
    ]
    for k in range(7):
        x = k*360/7
        parts.append(group((0,0,0),[turn("nosing",(0,0,.191),
                     [(.018,.783),(.042,.892),(.034,1.66),(.037,2.597),(.04,2.696)],8)],x))
    return parts
