"""Carved west arcade. Each bell grows from two intertwined pear trees."""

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


def frond(at, length, angle, bend=.097, stone="calcite", veined=False):
    """Raise a centre vein and two ribs over each folded leaf."""
    contour = [(.027,0),(.068,.106),(.159,.211),(.21,.342),(.23,.439),
               (.223,.524),(.191,.674),(.149,.746),(.056,.903),(.01,1)]
    parts = [piece("blade",stone,(0,0,0),keel=.14*length,curl=bend*length,
                   profile=[(r*length,y*length) for r,y in contour])]
    if veined:
        parts.append(line("nosing",(0,0,0),
                     [(0,y*length,(depth+bend*y*y)*length) for y,depth in
                      ((0,0),(.32,.13),(.44,.148),(.624,.122),(.936,.028))],
                     .036*length,5,end_radius=.013*length))
        for sign in (-1,1):
            parts.append(line("nosing",(0,0,0),
                         [(x*length*sign,y*length,(depth+bend*y*y)*length)
                          for x,y,depth in ((0,.259,.109),(.079,.347,.091),
                                             (.151,.49,.054),(.181,.587,.012))],
                         .021*length,4,end_radius=.008*length))
    return dict(at=at,rotate=(0,0,angle),items=parts)


def fruit(at, h, lean):
    shape = [(.036,.024),(.087,.009),(.14,.02),(.207,.04),(.249,.082),
             (.292,.15),(.303,.241),(.298,.326),(.27,.423),(.218,.51),
             (.153,.58),(.12,.658),(.107,.72),(.097,.797),(.072,.851),
             (.05,.889),(.036,.94),(.027,1)]
    return turn("calcite",at,[(r*h,y*h) for r,y in shape],20,flutes=5,
                groove=.068,rotate=(0,0,lean))


def pendant(k, side):
    # The outer stem curls under the cup. A smaller spur passes behind the
    # pendulous fruit to give the carving something to bear on.
    s = side
    size = (.324 if s < 0 else .267) + ((k*13)%3-1)*.008
    base = -.541 - size
    stem = (.022*s,-.571,.368)
    parts = [
        fruit((.011*s,base,.364),size,-s*3),
        turn("nosing",(.011*s,base,.364),[(.012,-.012),(.021,.002),(.012,.024)],8),
        line("nosing",(0,0,0),[(0,-.806,.218),(.02*s,-.694,.398),
             (.024*s,-.571,.368),(.027*s,-.388,.298)],.02,8,cubic=9,end_radius=.029),
        line("calcite",(0,0,0),[(.033*s,-1.124,.197),(.277*s,-.912,.21),
             (.197*s,-.714,.323),(.137*s,-.619,.335),(.081*s,-.536,.366),
             (.035*s,-.482,.344),(-.107*s,-.454,.279)],
             .036,9,cubic=8,end_radius=.018),
        line("nosing",(0,0,0),[(-.052*s,-1.126,.196),(-.202*s,-.886,.188),
             (-.164*s,-.673,.303),(-.135*s,-.592,.322)],
             .028,8,cubic=8,end_radius=.014),
        line("calcite",(0,0,0),[(-.046*s,-1.116,.201),(-.002*s,-.983,.248),
             (.159*s,-.876,.264),(.161*s,-.743,.316)],.021,7,cubic=9,end_radius=.012),
        frond((.152*s,-.771,.294),.202,-101*s,.139,"nosing"),
        frond((.151*s,-.779,.296),.24,-39*s,.164,veined=True),
        frond((.048*s,-1.043,.219),.212,-44*s,.128),
        frond((-.092*s,-.938,.207),.251,37*s,.173,veined=True),
        frond((-.131*s,-.807,.258),.228,7*s,.328),
    ]
    for j in (-1,1):
        parts.extend([
            frond(stem,.265,-j*(69+s*7),.154,veined=True),
            frond((.021*s,-.53,.349),.197,-j*(24-s*4),.214,"nosing",True),
            frond((.021*s,-.55,.338),.233,-j*(104-s*14),.08),
            frond((j*.091,-.406,.306),.211,-j*109,.368,"nosing"),
        ])
    # The near and far sides favour different approach directions.
    return group((0,0,0),parts,-42 if side<0 else 34)


def pear_cap(k):
    layers = [
        turn("nosing",(0,0,0),[(.212,-1.113),(.217,-.978),(.241,-.79),
             (.255,-.649),(.305,-.52),(.329,-.417),(.349,-.307)],26),
        turn("calcite",(0,0,0),[(.204,-1.157),(.227,-1.14),(.244,-1.132),
             (.251,-1.108),(.24,-1.091),(.218,-1.084),(.225,-1.067)],28),
        turn("calcite",(0,0,0),[(.32,-.413),(.364,-.384),(.393,-.358),(.401,-.344),
             (.386,-.332),(.391,-.29),(.401,-.258),(.388,-.233),(.349,-.221)],32),
        turn("nosing",(0,0,0),[(.342,-.262),(.37,-.215),(.404,-.195),(.408,-.179),
             (.392,-.165),(.42,-.151),(.436,-.134),(.412,-.095)],32),
        turn("calcite",(0,0,0),[(.38,-.24),(.404,-.234),(.408,-.216),(.386,-.207)],30),
        block("calcite",(0,-.091,0),(.812,.116,.807),.026),
        block("nosing",(0,-.022,0),(.848,.073,.829),.014),
    ]
    for j in range(-4,5):
        layers.append(group((0,0,0),[
            frond((-.027,-.347,.384),.127,-61,.185),
            frond((.03,-.33,.382),.115,11,.137,"nosing")],21*j))
    return [*layers, pendant(k,-1), pendant(k,1)]


def bands():
    """Lower mouldings, fillets in the flutes and two dressed bed joints."""
    parts = [
        turn("calcite",(0,0,0),COLLAR,26),
        turn("nosing",(0,0,0),NECK,24),
        turn("calcite",(0,0,0),[(.238,.79),(.249,.796),(.242,.807)],24),
        turn("nosing",(0,0,0),[(.296,.087),(.322,.096),(.321,.123)],18,
             flutes=FLUTES,groove=GROOVE),
    ]
    for y,r in ((1.412,.228),(2.043,.223)):
        parts.append(turn("courses",(0,0,0),[(r-.009,y-.016),(r,y),(r,y+.008),
                          (r-.011,y+.025)],SHAFT_SIDES,flutes=FLUTES,groove=GROOVE))
    parts.append(turn("calcite",(0,0,.191),[(.018,.783),(.042,.892),(.034,1.66),
                      (.037,2.597),(.04,2.696)],8,repeat=radial(7)))
    return parts

def jamb(sign, carved, hinged):
    """The side shafts share the arcade's square foot. Moss wraps from
    the long outside face over the toe and up the flutes."""
    s = sign
    body = [
        block("courses",(s*.024,.233,.1),(.552,.472,.511),.047,.79),
        block("calcite",(s*.022,.492,.1),(.572,.074,.514),.015),
        turn("nosing",(0,0,0),[(.225,.49),(.251,.534),(.24,.56),(.214,.596),
             (.219,.633),(.225,.643),(.193,.674)],18),
        turn("calcite",(0,0,0),[(.223,.26),(.203,.441),(.226,.542),(.196,.655),
             (.197,1.21),(.184,1.246),(.181,2.825),(.184,2.991),(.205,3.601)],
             sides=24,flutes=6,groove=.091),
        turn("calcite",(0,0,0),[(.202,.571),(.223,.578),(.232,.608),(.206,.636)],20),
        turn("nosing",(0,0,0),[(.181,2.746),(.192,2.757),(.21,2.773),
              (.204,2.794),(.187,2.811),(.18,2.865)],18),
        turn("calcite",(0,0,0),[(.172,2.791),(.181,3.011),(.191,3.242),(.221,3.397),
             (.247,3.498),(.253,3.536)],20),
        turn("nosing",(0,0,0),[(.234,3.477),(.262,3.524),(.254,3.559),
             (.239,3.575),(.245,3.614),(.28,3.646),(.267,3.676)],20),
        turn("calcite",(0,0,0),[(.24,3.544),(.267,3.557),(.264,3.577),(.24,3.591)],20),
        block("calcite",(0,3.688,.018),(.55,.103,.58),.021),
        block("nosing",(0,3.748,.016),(.584,.064,.583),.016),
    ]
    for y,r in ((1.248,.19),(1.96,.187),(2.56,.185)):
        body.append(turn("courses",(0,0,0),[(r-.012,y-.02),(r,y),(r,y+.008),
                         (r-.011,y+.025)],24,flutes=6,groove=.091))
    for a in (0,30,60,90):
        body.append(group((0,0,0),[turn("calcite",(0,0,.159),
                      [(.012,.605),(.041,.673),(.033,1.17),(.024,1.31),
                       (.021,2.716),(.034,2.791)],7)],-a*s))
    # A door opens against this shaft. Turn the little carving towards
    # the walk so the tips of the leaves clear the ironwork.
    if carved:
        v = [
            fruit((-.019*s,2.993,.249),.25,-s*6),
            line("nosing",(0,0,0),[(0,3.012,.161),(.032*s,3.22,.292),
                 (-.058*s,3.278,.268),(.036*s,3.416,.193)],.017,7,cubic=9),
            line("calcite",(0,0,0),[(.049*s,2.783,.172),(.168*s,2.919,.177),
                 (.163*s,3.221,.218),(.05*s,3.368,.246)],.022,7,cubic=8),
        ]
        for j in (-1,1):
            v += [frond((.012*s,3.249,.243),.214,76*j,.212,veined=True),
                  frond((.014*s,3.297,.214),.199,36*j,.158,"nosing"),
                  frond((.034*s,3.329,.195),.203,113*j,.18),
                  frond((j*.049,2.804,.161),.267,-j*24,.157)]
        body.append(group((0,0,0),v,-s*(26 if hinged else 72)))
    return group((s*1.848,0,.39),body)


def pilaster():
    """The bell supports a clustered continuation up to the water table."""
    a = [
        block("courses",(0,5.318,-.138),(.604,3.131,.567),.042,.763),
        block("nosing",(0,6.724,-.073),(.701,.243,.741),.031),
        block("calcite",(0,6.833,-.065),(.813,.117,.79),.021),
    ]
    for x,r,z in ((0,.144,.123),(-.222,.097,.097),(.222,.097,.097)):
        a += [turn("calcite",(x,0,z),[(r*1.26,3.727),(r*1.32,3.831),
              (r*1.04,4.173),(r,5.84),(r*1.12,6.481),(r*1.34,6.728)],21,
              flutes=7,groove=.124)]
    for y in (4.356,5.115,5.859,6.54):
        a.append(block("nosing",(0,y,-.089),(.655,.043,.62),.012,.787))
    return a
