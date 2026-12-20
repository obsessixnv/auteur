"""Orris's copper tabernacle, its stone steps and two ranks of votive lights."""

from math import atan2, cos, degrees, hypot, sin
from random import Random

from .carving import leaf, pear
from .mason import block, group, line, piece, turn

# Coordinates in the carving before the common ICON scale. The broad lower
# step follows the slanted edge of the parapet. Both lips have clipped corners.
UPPER = .439
LOWER = .166

# x, forward, wick height, radius. Stubs have a cold, charred end.
VOTIVES = [
    (-.417,.356,.072,.022), (-.329,.344,.193,.037), (-.215,.319,.351,.044),
    (-.108,.353,.282,.043), (-.008,.342,.339,.038), ( .097,.351,.188,.034),
    ( .196,.361,.081,.028), ( .286,.328,.236,.038), ( .373,.350,.152,.025),
    (-.279,.426,.108,.029), (-.168,.432,.158,.032), (-.036,.429,.106,.027),
    ( .061,.425,.228,.027), ( .242,.431,.071,.019),
]
TAPERS = [
    (-.346,.506,.122,.028), (-.257,.542,.184,.032), (-.167,.564,.071,.021),
    ( .133,.562,.107,.026), ( .232,.536,.172,.037), ( .319,.514,.064,.022),
]


def bead(m, at, r):
    return turn(m, at, [(.415*r,-.85*r),(.956*r,-.47*r),(r,.19*r),
                        (.585*r,.916*r),(.13*r,1.31*r)], 6)


def runnel(at, length, r, lean):
    # The tips have cooled into round tears. A few reach the next step
    # and disappear into the next pool.
    r = min(r,length*.337)
    return turn("wax", at, [(.18*r,-length),(.55*r,-length+r*.16),
             (.62*r,-length+r*.49),(.35*r,-length+r*1.371),(.58*r,-length*.312),
             (.86*r,-.008),(.803*r,-.002),(.618*r,.001),(.41*r,.005)], 7, rotate=(0,0,lean))


def pool(at, r, height):
    return turn("wax",at,[(r*.88,-.011),(r,-.002),(.957*r,.45*height),
         (.797*r,.817*height),(.182*r,height)],9)


def candle(x, y, z, h, r, lit, rng):
    # Each taper rests in a low pool with a translucent rim above its cold
    # shaft. The wick is curled, even where it has gone out.
    glow = "beeswax" if lit else "wax"
    rim = min(rng.uniform(.031,.063),h*.269)
    top = h-rim
    parts = [
        turn("wax", (0,0,0), [(1.438*r,-.008),(1.54*r,.003),(1.282*r,.014),
             (1.057*r,.02),(.986*r,top-.009),(.86*r,top+.011)],12),
        turn(glow,(0,top,0),[(.879*r,-.01),(.984*r,-.003),(.988*r,.001),
             (.955*r,.79*rim),(.984*r,rim),(.747*r,rim+.006),(.677*r,rim+.002),
             (.47*r,rim-.007),(.161*r,rim-.012)],12,
             rotate=(rng.uniform(-1.5,1.5),0,rng.uniform(-2,2))),
        line("shade",(0,h-.016,0),[(0,0,0),(-.002,.021,0),(.002,.03,.003)],
             .0027,5),
    ]
    if lit:
        # A draught from the steps bends the tip away from the hotter heart.
        length = rng.uniform(.048,.087)*min(1.11,r/.025)
        size = length*rng.uniform(.167,.223)
        curl = rng.uniform(-.002,.017)
        parts += [
            turn("ember",(0,h+.006,0),
                 [(.216*size,-.004),(.72*size,.004),(.771*size,.011),(.319*size,.019)],8),
            turn("flame",(0,h+.013,0),
                 [(.551*size,-.002),(.944*size,.106*length),(size,.268*length),
                  (.836*size,.428*length),(.553*size,.58*length),(.291*size,.69*length)],
                 9,rotate=(-3,0,-6)),
            line("flame",(0,h+.013,0),[(.003,.49*length,-.002),
                 (.004+curl*.242,.74*length,-.003),(.004+curl,.793*length,-.007),
                 (.004+curl*.871,length,-.012)],size*.667,6,cubic=4,end_radius=.0008),
        ]
    for _ in range(rng.randint(1,4)):
        a = rng.uniform(.218,3.124)
        w = rng.uniform(.0041,.0097)
        drop = rng.uniform(.037,h*.92)
        u,v = .956*r*cos(a),.956*r*sin(a)
        parts.append(runnel((u,h-.004,v),drop,w,rng.uniform(-2,2)))
    return group((x,y,z),parts)


def offering():
    # A heavy spill at the left and a few scattered remnants
    # by the low candles. Leave gaps where the edge has been scraped clean.
    rng = Random(1978)
    parts = []
    for row,y,stubs in [(VOTIVES,UPPER,(0,6,9,13)),(TAPERS,LOWER,(2,5))]:
        for i,(x,z,h,r) in enumerate(row):
            parts.append(candle(x,y,z,h,r,i not in stubs,rng))
    for x,z,r in ((-.266,.415,.081),(-.173,.422,.079),(-.116,.467,.04),
                  (-.082,.431,.071),(.062,.371,.086),(.193,.414,.056),
                  (.304,.38,.086),(.317,.422,.055)):
        parts.append(pool((x,UPPER,z),r,rng.uniform(.009,.021)))
    # x, depth, width, length. Accumulation over each edge follows the stone
    # before the pendant drops break free.
    for y,edge,row in [
        (UPPER,.493,[(-.337,.014,.025,.089),(-.319,.008,.014,.167),
           (-.29,.013,.024,.251),(-.256,.014,.018,.112),(-.235,.008,.014,.038),
           (-.213,.009,.028,.162),(-.18,.006,.014,.064),(-.143,.007,.012,.104),
           (-.076,.016,.027,.251),(-.049,.011,.014,.194),(-.027,.007,.009,.04),
           (.022,.014,.012,.104),(.058,.006,.009,.077),(.146,.008,.01,.093),
           (.233,.007,.019,.045),(.313,.011,.021,.141),(.341,.009,.014,.064)]),
        (LOWER,.618,[(-.249,.013,.019,.055),(-.236,.008,.013,.104),
           (-.218,.014,.013,.062),(-.067,.006,.017,.041),(.18,.01,.011,.104),
           (.224,.008,.015,.087),(.243,.007,.01,.036)]),
    ]:
        for x,dz,r,length in row:
            a = x+rng.uniform(-.014,.014)
            b = x+rng.uniform(-.012,.011)
            z = edge+dz
            parts += [
                line("wax",(x,y,edge),[(a-x,.001,-.082),(b-x,.012,-.037),
                     (.001,.01,dz),(0,-.042,dz)],r*.91,7,cubic=6,end_radius=r*.622),
                runnel((x,y-.018,z),length,r*.857,rng.uniform(-2,2))
            ]
            if length>.194:
                parts.append(pool((x,LOWER,z),r*1.94,.014))
    return parts


def base():
    lower = [(-.497,-.364),(.484,-.364),(.597,-.223),(.593,.291),
             (.358,.618),(-.248,.618),(-.532,.37),(-.554,-.261)]
    upper = [(-.49,-.392),(.486,-.392),(.577,-.283),(.57,.264),
             (.387,.493),(-.352,.493),(-.549,.354),(-.568,-.249)]
    parts = [
        block("courses",(.033,.043,-.021),(.922,.145,.594),.029,.882),
        block("plinth",(.012,.077,.077),(.882,.11,.629),.017),
        piece("panel","courses",(0,LOWER-.049,0), points=lower,
              depth=.098,bevel=.014,wear=.64,rotate=(90,0,0)),
        block("plinth",(0,.239,-.031),(.992,.165,.59),.027,.826),
        block("nosing",(0,.308,-.021),(.934,.106,.627),.018,.714),
        block("plinth",(0,.358,.012),(1.012,.094,.681),.023,.861),
        piece("panel","nosing",(0,UPPER-.046,0),points=upper,
              depth=.092,bevel=.014,wear=.761,rotate=(90,0,0)),
        block("plinth",(0,.462,-.067),(.919,.081,.663),.016),
        turn("courses",(0,.448,.071),[(.271,-.007),(.264,.021),(.231,.039),
                                      (.238,.058)], 12,smooth=False)
    ]
    for sign in (-1,1):
        for i in range(2):
            x = sign*(.153+.174*i)
            parts.append(line("calcite",(x,.258,.234),
                              [(0,-.071,0),(0,.012,.034),(0,.067,.152),(0,.118,.181)],
                              .046,6))
    return parts


def lantern():
    # The uninterrupted dark stone panel keeps a clear half-shadow around
    # the face. The narrow reveal in front catches the candlelight.
    width = .676
    rise = .606
    spring = 1.382
    outline = [(-.459,.428),(.459,.428),(.449,1.438),
               (.312,1.736),(.014,2.117),(-.322,1.726),(-.451,1.453)]
    well = [(-.354,.468),(.354,.468),(.354,1.402),(.281,1.659),
            (0,2.034),(-.288,1.656),(-.354,1.403)]
    result = [
        piece("panel","plinth",(0,0,-.266),points=outline,depth=.193,
              bevel=.023,wear=.817),
        piece("panel","basalt",(0,0,-.144),points=well,depth=.085,bevel=.011),
        piece("arch","nosing",(0,spring,.149),span=width,rise=rise,thickness=.089,
              depth=.249,stones=7,joint=.004,bevel=.007),
        piece("arch_rail","calcite",(0,spring,.289),span=width,rise=rise,
              offset=.014,radius=.022,sides=7),
        piece("arch_rail","plinth",(0,spring,.28),span=width,rise=rise,
              offset=.079,radius=.024,sides=7),
        piece("arch_rail","copper",(0,spring,.274),span=width,rise=rise,
              offset=.104,radius=.012,sides=6),
    ]
    for sign in (-1,1):
        x = sign*.406
        result += [
            block("plinth",(x,.946,-.074),(.161,.992,.472),.018,.862),
            turn("nosing",(x,.443,.169),
                 [(.099,-.003),(.105,.066),(.091,.091),(.077,.129),(.055,.196),
                  (.051,.768),(.068,.819),(.087,.852),(.096,.908)],
                 18,flutes=5,groove=.157),
            turn("calcite",(x,.448,.169),
                 [(.073,.774),(.081,.813),(.088,.821),(.076,.847)],9),
            block("nosing",(x,1.354,.161),(.191,.096,.257),.011,.749),
            block("calcite",(x,1.401,.179),(.217,.034,.269),.007),
            line("calcite",(x-.047*sign,.458,.238),
                 [(0,0,0),(.012*sign,.17,0),(.012*sign,.77,0),(0,.913,.022)],
                 .017,7),
        ]
    return result


def sprout(at, side, scale):
    return group(at,[
        line("copper",(0,0,0),[(0,0,0),(side*.05,.025,.014),
             (side*.064,.077,.003),(side*.044,.114,0)],.015,6,end_radius=.008),
        leaf("copper",(side*.041,.031,.004),.086,-side*65,.22),
        leaf("nosing",(side*.051,.06,.008),.071,side*23,.34),
        bead("gilt",(side*.044,.109,.002),.014),
    ],scale=scale)


def fleuron(at,scale):
    parts = [
        turn("iron",(0,0,0),[(.057,-.067),(.058,.024),(.036,.054),(.029,.197),
              (.047,.212),(.041,.236),(.022,.251),(.014,.319)],8,smooth=False),
        turn("gilt",(0,.084,0),[(.033,-.027),(.046,-.014),(.043,.007),(.032,.014)],9),
        pear((0,.242,0),"copper",.157,sides=10),
        turn("gilt",(0,.38,0),[(.022,-.043),(.041,-.008),(.023,.017),(.006,.124)],7),
    ]
    for sign in (-1,1):
        parts += [
            line("copper",(0,.126,0),[(0,0,0),(.079*sign,.014,0),
                 (.108*sign,.076,0),(.093*sign,.125,0)],.014,6,cubic=6,end_radius=.01),
            leaf("gilt",(.088*sign,.182,0),.082,sign*26,.379),
            leaf("copper",(.032*sign,.174,0),.075,-sign*39,.216),
        ]
    return group(at,parts,scale=scale)


def standard(sign):
    # The iron stanchions brace the roof. Their two hammered lilies sit
    # a little out of true. The right-hand lily has lost one long curl.
    drop = .042 if sign==1 else 0
    z = .157
    y = 2.273-drop
    stem = .507*sign
    parts = [
        turn("iron",(stem,y,z),[(.044,-.915),(.057,-.872),(.042,-.701),(.027,-.68),
              (.023,-.302),(.031,-.287),(.028,-.269),(.026,-.197),
              (.037,-.175),(.036,-.149),(.023,-.131),(.024,.037)],9),
        turn("copper",(stem,y-.149,z),[(.028,-.046),(.054,-.031),
              (.051,.01),(.032,.029)],9,smooth=False),
        line("iron",(0,2.218,.169),[(0,0,0),(.339*sign,-.066,-.007),
             (stem,-.121-drop,-.012),(.537*sign,-.127-drop,-.018)],.019,7),
        line("copper",(0,2.186,.163),[(.293*sign,-.024,-.002),(.401*sign,-.087,-.008),
             (.482*sign,-.337-drop,-.014),(stem,-.547,-.014)],.014,7,cubic=9),
        line("copper",(0,1.778,z),[(stem,-.004,0),(.476*sign,.101,.001),
             (.392*sign,.138,.007),(.341*sign,.11,.015)],.011,6,cubic=8),
        bead("gilt",(stem,y-.162,z+.053),.018),
        turn("copper",(stem,y,z),[(.031,-.03),(.041,-.027),(.042,-.009),
             (.037,.003),(.031,.088),(.047,.128),(.038,.152),(.012,.221),(.002,.311)],8,
             smooth=False),
        turn("gilt",(stem,y,z),[(.03,-.01),(.038,.027),(.029,.049)],7)
    ]
    for s in (-1,1):
        curl = .081 if s*sign==1 else .099
        tip = .044 if s==1 and sign==1 else .019
        parts += [
            line("iron",(stem,y,z),[(0,.018,0),(.015*s,.112,.017),
                  (s*curl,.141,-.002),(s*curl,tip,-.003)],.016,7,cubic=7,end_radius=.009),
            leaf("copper",(stem+.017*s,y+.028,z+.008),.086,-s*44,.143),
        ]
    return parts


def plaque(sign):
    # A pear tree on each flank. One copper leaf is missing on
    # the face turned to the wind above the river.
    parts = [
        piece("panel","courses",(0,0,-.013),points=[(-.157,-.334),(.154,-.334),
              (.154,.207),(.01,.383),(-.157,.213)],depth=.079,bevel=.014,wear=.758),
        piece("panel","basalt",(0,0,.026),points=[(-.114,-.283),(.113,-.283),
              (.114,.164),(.001,.327),(-.113,.171)],depth=.028,bevel=.008,wear=.652),
        block("calcite",(0,-.316,.026),(.309,.046,.078),.008,.736),
        turn("nosing",(0,-.273,.043),[(.044,0),(.043,.029),(.013,.083),
              (.019,.191),(.014,.336)],8),
        pear((.001,.018,.046),"copper",.192,(-2,0,-5),sides=11),
    ]
    for s in (-1,1):
        parts += [
            line("nosing",(0,.166,.019),[(s*.132,-.445,0),(s*.133,.021,0),
                 (s*.021,.176,0),(.002,.193,0)],.017,7),
            line("calcite",(0,-.177,.037),[(0,.013,.004),(.113*s,.127,.013),
                 (.129*s,.247,.003),(.06*s,.297,.006)],.022,7,cubic=9,end_radius=.014),
            leaf("calcite",(s*.072,.107,.041),.107,s*19,.113),
            leaf("nosing",(s*.021,-.207,.032),.112,-s*44,.159),
        ]
        if s==1 or sign==1:
            parts.append(leaf("copper",(s*.039,.006,.034),.09,-s*36,.188))
    return group((sign*.484,.953,-.092),parts,sign*90)


def hip(sign, x, height, rise):
    rng = Random(21+sign)
    parts = []
    for z in (-.328,-.142,.018,.193):
        # The rain runs under the bent edge of the metal fold and leaves a
        # dark, broken fillet on the stone beneath it.
        ledge = rise+.016
        root = x+sign*.043
        parts += [
            line("copper",(root,ledge,z),[(0,.016,0),(.009*sign,-.027,0),
                 (-.021*sign,-.052,0),(-.094*sign,-.064,0)],.016,6,end_radius=.009),
            bead("gilt",(root+.011*sign,ledge-.013,z),.012),
        ]
        for k in range(3):
            t = (k+rng.uniform(.31,.56))/3.07
            parts.append(bead("gilt",(x*(1-t)+.027*sign,rise+height*t+.043,z),
                              rng.uniform(.009,.013)))
    parts.append(line("copper",(0,rise,.128),[(sign*.527,-.012,-.413),
        (sign*.543,-.024,-.337),(sign*.534,-.013,-.113),
        (sign*.541,-.046,.094)],.014,7,cubic=7))
    return parts


def key():
    parts = [
        turn("nosing",(0,1.937,.265),[(.027,-.064),(.037,-.017),(.058,.034),
             (.047,.055),(.045,.127)],7,smooth=False),
        turn("copper",(0,1.968,.309),[(.031,-.018),(.057,.018),(.048,.039),
             (.046,.056)],9),
        pear((0,1.915,.316),"gilt",.087,sides=8)
    ]
    for s in (-1,1):
        parts += [
            leaf("copper",(s*.019,1.958,.318),.084,-s*47,.163),
            line("nosing",(0,1.919,.213),[(s*.004,0,.008),(s*.028,.012,.018),
                 (s*.065,.028,.023),(s*.071,.099,0)],.014,6,cubic=5),
        ]
    return parts


def crown():
    # Folded sheets overlap the flank walls. Hammered ribs run over their
    # seams and turn back under the eaves. The outer leaves vary in age.
    height = .742
    reach = .514
    pitch = degrees(atan2(reach,height))
    length = hypot(reach,height)
    rise = 1.398
    rng = Random(169)
    result = []
    for sign in (-1,1):
        x = reach*sign
        offset = (x*.5,rise+height*.5,-.029)
        slope = (0,0,pitch*sign)
        result += [
            block("basalt",offset,(.066,length+.065,.619),.009,.741,rotate=slope),
            block("copper",(x*.5+.023*sign,rise+height*.5+.021,-.015),
                  (.029,length+.101,.636),.006,.879,rotate=slope),
            block("nosing",(x*.5,rise+height*.5,.236),
                  (.094,length+.024,.092),.011,.682,rotate=slope),
            block("copper",(x*.5+.032*sign,rise+height*.5+.013,.279),
                  (.039,length+.066,.067),.006,.584,rotate=slope),
            turn("plinth",(x*.927,1.138,.102),
                 [(.057,-.617),(.078,-.555),(.048,-.071),(.064,.217),(.089,.236),
                  (.082,.317),(.046,.403)],7,smooth=False),
            *standard(sign),
            plaque(sign),
            *hip(sign,x,height,rise),
        ]
        for z in (-.34,-.142,.018,.193,.267):
            result.append(line("copper",(0,rise,z),
                          [(x*1.064,.019,0),(x+.018*sign,.075,0),(x*.489,height*.59,0),
                           (.012*sign,height+.056,0)],.018,6))
        for i in range(7):
            t = (i+.288)/7
            result.append(bead("gilt",(x*(1-t)+.031*sign,rise+height*t+.014,.311),
                               rng.uniform(.009,.014)))
        for i in range(4):
            t = (i+.443)/4
            result.append(sprout((x*(1-t)+.019*sign,rise+height*t+.018,.162),
                                 sign,rng.uniform(.72,1.139)))
    result += [
        line("copper",(0,rise+height+.043,0),[(0,0,-.36),(0,0,.329)],.047,8),
        line("gilt",(0,rise+height+.063,0),[(0,0,-.361),(0,0,.346)],.017,6),
        fleuron((0,rise+height+.044,.188),.644),
        *key(),
    ]
    return result


def votive_face():
    # An inclined neck emerges from the back fold. The cheeks turn with the
    # eyelids towards the visiting Grafter, under a narrow stone wimple.
    parts = [
        turn("wax",(0,0,.024),[(.017,-.119),(.029,-.112),(.041,-.101),
             (.059,-.079),(.074,-.052),(.081,-.031),(.079,-.012),(.087,.009),
             (.088,.043),(.074,.078),(.053,.098),(.009,.111)],28),
        turn("wax",(0,-.035,.109),[(.006,-.019),(.011,-.012),(.009,-.006),
             (.007,.033),(.009,.05),(.005,.056)],9,rotate=(-13,0,0)),
        turn("nosing",(0,-.163,-.021),[(.076,-.023),(.061,.076),(.06,.148)],13),
        turn("calcite",(0,.048,.019),[(.095,-.014),(.099,-.009),(.101,.021),
             (.096,.039),(.086,.056),(.062,.066),(.013,.076)],23,rotate=(-10,0,0)),
        line("nosing",(0,-.068,.091),[(-.019,.003,0),(-.009,.003,.003),
             (0,0,.006),(.009,.003,.003),(.019,.003,0)],.0016,7),
        line("wax",(0,-.071,.09),[(-.017,.003,0),(-.009,-.002,.005),
             (.009,-.002,.005),(.017,.003,0)],.0037,7,cubic=5),
    ]
    for s in (-1,1):
        parts += [
            line("plinth",(0,-.022,.104),[(.014*s,.002,.001),(.026*s,-.002,.001),
                 (.044*s,-.006,-.007),(.057*s,.002,-.018)],.0027,6,cubic=5,end_radius=.0017),
            line("wax",(0,-.02,.101),[(.012*s,.004,.002),(.023*s,.003,.003),
                 (.044*s,.001,-.003),(.059*s,.004,-.016)],.0068,6,cubic=5,end_radius=.003),
            line("wax",(0,-.004,.101),[(.003*s,.002,.005),(.032*s,.017,.007),
                 (.053*s,.012,-.003),(.066*s,.001,-.021)],.009,8,cubic=5,end_radius=.003),
            line("nosing",(0,0,0),[(.066*s,.061,.041),(.142*s,.002,-.008),
                 (.089*s,-.186,.024),(.169*s,-.253,.038)],.038,9,cubic=8,end_radius=.024),
            line("calcite",(0,-.122,.027),[(.102*s,.087,.015),(.089*s,-.007,.014),
                 (.054*s,-.012,.037),(0,-.066,.045)],.023,8,cubic=8,end_radius=.034),
            line("calcite",(0,-.114,.033),[(.096*s,.089,.03),(.083*s,-.009,.024),
                 (.049*s,-.016,.053),(.001*s,-.063,.089)],.013,8,cubic=7,end_radius=.021)
        ]
    return dict(at=(0,.988,.047),rotate=(19,-14,0),items=parts)


def shrine():
    return [*base(),*lantern(),*crown(),*offering()]
