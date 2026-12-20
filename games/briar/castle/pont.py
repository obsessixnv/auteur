"""Stonework, copper ties and cut slate at the east crossing of the Long Walk."""

from math import atan2, cos, degrees, hypot, sin, tau
from random import Random

from .mason import along, block, group, line, piece, radial, turn


def coping(width, side):
    # Keep a level seat for the standards, including the hammered cap.
    count = 10
    pitch = width/count
    post = [
        turn("courses",(0,.147,0),[(.153,-.049),(.155,.163),(.122,.218),
              (.104,.262),(.092,.562),(.161,.603),(.157,.723)],8,smooth=False),
        turn("calcite",(0,.788,0),[(.142,-.047),(.167,.001),(.147,.045)],7),
        block("plinth",(0,.33,0),(.284,.146,.339),.017),
    ]
    half = .5*pitch
    opening = [
        turn("nosing",(0,.248,0),[(.131,-.011),(.097,.068),(.069,.097),
             (.041,.373),(.081,.489),(.071,.609)],6,smooth=False)
    ]
    # Two narrow leaves below each pointed head, showing the river through
    # the stone even at the low angle from the stair.
    for sign in (-1,1):
        opening += [
            line("plinth",(0,.453,0),[(0,-.116,0),(.067*sign,.168,0),
                 (.251*sign,.198,0),(.374*sign,.373,0)],.046,6,cubic=6),
            line("nosing",(0,.432,-side*.044),[(0,-.105,0),(.234*sign,-.011,0),
                 (.194*sign,.045,0),(.236*sign,.172,0)],.028,5,cubic=6),
        ]
    return [
        nailheads(pitch,count,side),
        block("plinth",(0,.117,0),(width,.271,.362),.026),
        block("nosing",(0,.272,0),(width,.082,.314),.013),
        block("nosing",(0,.866,0),(width,.168,.363),.021),
        block("copper",(0,.956,0),(width,.022,.344),.005),
        group((-width/2,0,0),post,repeat=along(count+1,pitch)),
        group((-width/2+half,0,0),opening,repeat=along(count,pitch)),
    ]


def spandrel(width, high, slope):
    # The arch rakes with the parapet. Keep its narrow copper fastening
    # on the sheltered side, where it catches the light from the lamps.
    parts = []
    reach = width/2
    for side in (-1,1):
        x = reach*side
        h = x*slope
        parts += [
            line("nosing",(0,0,0),[(x,h-high,0),(x*.763,h*.713-high*.176,0),
                 (x*.447,h*.422-high*.328,0),(0,-.062,0)],.048,6,cubic=6),
            line("plinth",(0,.012,.051),[(x,h-high,0),(x*.742,h*.74-high*.312,0),
                 (x*.246,h*.257-high*.353,0),(0,-.079,0)],.027,6,cubic=6),
        ]
        if high>.396:
            parts.append(line("iron",(0,0,-.032),
                         [(x,h-high*.742,0),(x*.33,h*.532-high*.451,0),
                          (.052*side,-high*.491,0),(0,-.061,0)],.022,5,cubic=5))
    if high>.396:
        parts.append(turn("copper",(0,-.085,-.037),
                     [(.014,-.218),(.056,-.115),(.041,-.086),(.033,.023)],7))
    return parts


def raking_parapet():
    """The outer crest follows the span. The handrail remains level."""
    from .towerwork import pinnacle, finial

    parts = []
    west, summit, east = 24.113,35.417,46.76
    z = -12.964
    for side in (-1,1):
        a,b = (west,summit) if side<0 else (summit,east)
        rise = 1.515
        length = b-a
        height = 6.076
        lift = -side*rise/length
        tilt = degrees(atan2(-side*rise,length))
        parts += [
            block("plinth",((a+b)*.5,4.981,z-.164),(length,.464,.811),.047),
            block("courses",((a+b)*.5,4.631,z-.224),(length,.337,.921),.031),
            block("nosing",((a+b)*.5,5.163,z+.107),(length,.183,.538),.033),
            block("basalt",((a+b)*.5,5.602,z),(length,.688,.292),.016),
            block("calcite",((a+b)*.5,5.974,z),(length,.104,.371),.014),
            block("nosing",((a+b)*.5,height+rise*.5,z),(hypot(length,rise),.142,.311),
                  .019,rotate=(0,0,tilt)),
            block("copper",((a+b)*.5,height+rise*.5+.086,z),(hypot(length,rise),.057,.196),
                  .012,rotate=(0,0,tilt)),
        ]
        bays = 14
        pitch = length/bays
        for k in range(bays):
            x = a+k*pitch
            y = height+lift*((x-a) if side<0 else (x-b))
            h = y-5.73
            parts += [
                turn("nosing",(x,5.73,z),
                     [(.108,-.249),(.123,.091),(.067,.147),(.059,h-.171),
                      (.107,h-.154),(.116,h-.053),(.097,h+.017)],7,smooth=False),
            ]
            if k%3==0 or k==bays-1:
                parts += [
                    turn("courses",(x,5.341,z+.113),
                         [(.12,-.803),(.161,-.24),(.114,.077),(.122,y-5.437),
                          (.167,y-5.298),(.161,y-5.179)],6,smooth=False),
                    pinnacle((x,y+.124,z+.119),.783 if k%6==0 else .474),
                ]
            span = min(y,y+pitch*lift)-6.014
            if span>.154:
                parts.append(group((x+pitch/2,y+lift*pitch/2,z),
                             spandrel(pitch,min(span,.618),lift)))
    for x in (west,east):
        parts += [
            block("courses",(x,5.632,z-.089),(.36,1.066,.458),.04),
            turn("nosing",(x,5.7,z+.032),[(.193,.298),(.236,.377),(.159,.512)],7),
            finial((x,6.185,z+.039),.536),
        ]
    return parts


def flight(x,north,south,width,low,high):
    # Three fan arches stand under the climbing flights. The stone ribs stop
    # below the bottom tread of each flight, leaving its nosing untouched.
    pitch = (south-north)/3
    lift = (high-low)/3
    opening = pitch-.791
    half = pitch/2
    result = []
    for side in (-1,1):
        cx = x+side*(width/2-.227)
        result += [
            block("basalt",(cx,-5.452,(north+south)/2),(.494,10.994,south-north),.042),
            line("plinth",(cx,low,0),[(0,-1.653,south),(0,high-low-1.627,north)],.282,6),
        ]
        for k in range(3):
            y = low+lift*k-1.713
            rise = 2.718+.713*k
            spring = y-.538-rise
            axle = [
                piece("arch","courses",(0,spring,0),span=opening,rise=rise,
                      thickness=.362,depth=.546,stones=8,bevel=.019 if side<0 else 0,joint=.014,key=.044),
                piece("haunch","plinth",(0,spring,0),span=opening,rise=rise,
                      width=pitch,depth=.438,stones=8,offset=.362,bevel=0),
                piece("arch_rail","nosing",(0,spring,-.276*side),span=opening,
                      rise=rise,offset=.273,radius=.064,sides=6),
                piece("panel","courses",(0,y,0),points=[(-half,-.189),(half,-.189),
                      (half,.311),(-half,lift+.311)],depth=.531,bevel=.015),
                line("calcite",(0,y,-.248*side),[(-half,lift-.136,0),
                     (half,-.136,0)],.098,6),
            ]
            for flank in (-1,1):
                u = flank*(half-.172)
                axle += [
                    block("courses",(u,spring,.009),(.406,.346,.636),.019),
                    block("plinth",(u,(spring-.211)/2,0),(.387,spring+.28,.449),.025),
                ]
            result.append(group((cx,0,south-(k+.5)*pitch),axle,-90))
        for k in range(4):
            h = low+lift*k-1.597
            z = south-pitch*k
            result += [
                turn("courses",(cx+side*.267,0,z),[(.352,-6),(.36,-.233),
                     (.214,.765),(.182,h-.582),(.291,h-.424),(.265,h+.132)],7,smooth=False),
                turn("nosing",(cx,0,z),[(.473,h-.311),(.527,h-.227),(.517,h-.119)],9),
            ]
    return result


def lamp_base(tangent):
    # At eye level the reveals fit inside the two solids forming the tower.
    # Out above the slits, a wider hood carries the lantern gallery.
    parts = [
        block("calcite",(0,1.662,tangent+.009),(.416,.142,.082),.012),
        block("basalt",(0,2.079,tangent+.011),(.112,.492,.035)),
        block("copper",(0,2.341,tangent+.023),(.127,.045,.026)),
        block("iron",(0,2.536,tangent+.021),(.109,.033,.031),
               repeat=along(2,y=.081)),
        block("nosing",(0,2.719,tangent+.011),(.219,.059,.067),.009),
        line("nosing",(0,0,tangent+.006),[(-.122,1.629,0),(-.122,2.638,0),
            (0,2.918,0),(.122,2.638,0),(.122,1.629,0)],.044,6),
        turn("copper",(0,2.946,tangent+.001),
             [(.021,-.088),(.056,-.036),(.046,.025),(.013,.146)],7),
        line("calcite",(0,3.719,tangent+.119),[(-.483,.315,0),
             (-.164,.246,0),(0,.064,0),(.164,.246,0),(.483,.315,0)],.052,6),
    ]
    for s in (-1,1):
        parts += [
            turn("nosing",(s*.234,1.764,tangent-.004),
                 [(.044,-.139),(.053,-.068),(.038,.036),(.026,.844),
                  (.055,.911),(.048,.951),(.022,.988)],6,smooth=False),
            line("plinth",(0,2.626,tangent+.004),
                 [(s*.225,-.033,0),(s*.163,.228,0),
                  (s*.038,.324,0),(0,.461,0)],.042,6),
            line("calcite",(0,3.127,tangent+.018),
                 [(0,0,0),(s*.059,.099,0),(s*.251,.234,0),
                  (s*.447,.504,.069)],.036,6,cubic=5),
        ]
    return group((0,0,0),parts,repeat=radial(8))


def ironwork(width,height,front):
    # Divided lancets, a small round light nested in the head and a pair
    # of thin lead straps holding the glass against the gorge wind.
    r = width/2
    h = height-width*.786
    z = front+.069
    parts = [
        line("iron",(0,h+.813*r,z),[(r*.361*cos(k*tau/8),r*.361*sin(k*tau/8),0)
             for k in range(9)],.041*r,5),
        block("copper",(0,-.074,z),(.842*width,.047,.297),.009),
        turn("nosing",(0,-.146,front),[(.023,-.243),(.071,-.178),(.154,-.035),
             (.159,.026)],7,smooth=False),
    ]
    for side in (-1,1):
        x = side*r
        parts += [
            line("iron",(x*.5,.027,z),[(0,0,0),(-.267*x,.172*h,0),
                (.252*x,.381*h,0),(-.266*x,.559*h,0),(.268*x,.737*h,0),
                (-.227*x,.936*h,0),(0,h+.271*r,0)],.018 if r>.22 else .012,5),
            line("copper",(0,.013,z+.013),[(x*1.228,0,0),(x*1.156,h,0),
                 (x*.817,h+.903*r,0),(x*.016,height+.106,0)],.023,5)
        ]
    return parts


def gate_frieze(x,h,z,w):
    # The windowless stair head has a convex brass boss over each shield.
    # The wall and doors stay on their original course below.
    half = .5*w
    parts = [
        block("courses",(0,h-.971,.404),(w-.193,1.15,.168),.024),
        block("nosing",(0,h-1.566,.439),(w+.013,.123,.241),.021),
        block("copper",(0,h-1.637,.462),(w+.043,.052,.223),.008),
        block("calcite",(0,h-.415,.439),(w,.132,.276),.023)
    ]
    pitch = (w-.802)/6
    emblem = [
        piece("panel","basalt",(0,-.016,.498),points=[(0,-.417),(.267,-.11),
             (.271,.322),(.005,.428),(-.271,.322),(-.267,-.11)],depth=.092,bevel=.014),
        line("copper",(0,0,.553),[(0,-.371,0),(.222,-.112,0),(.23,.275,0),
             (0,.356,0),(-.23,.275,0),(-.222,-.112,0),(0,-.371,0)],.021,5),
        turn("gilt",(0,.022,.536),[(.126,-.021),(.113,.023),(.067,.091),
             (.022,.106)],7,rotate=(90,0,0)),
    ]
    for i in range(6):
        u=(i-2.5)*pitch
        parts.append(group((u,h-.943,0),emblem))
    for k in range(7):
        u=(k-3)*pitch
        parts.append(turn("plinth",(u,h-.934,.492),
                     [(.089,-.577),(.062,-.477),(.054,.312),(.111,.438),
                      (.133,.571)],8,smooth=False))
    for s in (-1,1):
        parts += [
            turn("courses",(s*(half+.014),h,.438),[(.121,-1.944),(.243,-1.687),
                 (.24,-1.541),(.116,-1.371),(.117,-.702),(.227,-.531),
                 (.241,-.269),(.262,-.153)],8),
            line("calcite",(s*half,h,.546),[(0,-1.643,0),(.192*s,-1.302,0),
                 (.222*s,-.671,0),(.463*s,-.39,0)],.069,6),
        ]
    return group((x,0,z),parts,-90)


def return_slates(width, half, high):
    # The north pitch shows up from the landing and the service lift. Short
    # staggered rows turn under the ridge, then finish at the catch gutter.
    angle = atan2(high,half)
    rows = 12
    columns = round(width/.314)
    pitch = width/columns
    stride = hypot(half,high)/rows
    rng = Random(340)
    items = []
    for i in range(rows):
        offset = (i%2)*.5
        for j in range(columns+i%2):
            lo = max(0,(j-offset)*pitch)
            hi = min(width,(j+1-offset)*pitch)
            d = (i+.5)*stride+rng.uniform(-.008,.008)
            a = rng.uniform(.097,.109)
            y = high-d*sin(angle)+a*cos(angle)
            z = -d*cos(angle)-a*sin(angle)
            mat = "slate" if rng.random()<.071 else "lapis"
            items.append(block(mat,((lo+hi-width)/2,y,z),
                         (hi-lo-.008,.034,stride+.058),
                         rotate=(-degrees(angle)+rng.uniform(4.5,8),0,rng.uniform(-3,3))))
    for i in range(5):
        x = (width-.196)*(i-2)/4
        items.append(line("copper",(x,0,0),[(0,high+.198,0),
                     (0,.209,-half-.068),(0,-.021,-half-.138)],.054,6))
    items += [
        block("plinth",(0,-.081,-half+.002),(width,.241,.414),.021),
        block("copper",(0,.01,-half-.173),(width,.129,.19),.017),
    ]
    return items


def ridge_comb(width,height):
    from .towerwork import pinnacle
    # The ribs rise past the ridge in five short pointed horns, each capped
    # by a worn bud. Between them there is a lower cast-iron screen.
    parts = []
    pitch = (width-.214)/4
    for i in range(5):
        x = pitch*(i-2)
        parts += [
            turn("nosing",(x,height,0),[(.158,-.216),(.221,.059),(.148,.227),
                 (.157,.477)],7,smooth=False),
            pinnacle((x,height+.427,0),.713 if i in (0,4) else .539),
        ]
    dub = [
        line("iron",(0,0,0),[(0,.068,0),(.143,.273,0),
             (.127,.386,0),(0,.531,0),(-.127,.386,0),(-.143,.273,0),(0,.068,0)],.029,5)
    ]
    parts.append(group((-1.9167*pitch,height+.278,0),dub,repeat=along(24,pitch/6)))
    return parts


def window_bay(x):
    # Paired stone ribs run down past the window into the lower buttress,
    # and frame the slit ventilating the room under the vestry.
    parts = [
        turn("nosing",(0,3.319,.746),[(.03,-.206),(.099,-.044),
             (.117,.051),(.127,.26)],7,smooth=False),
        block("copper",(0,3.826,.584),(1.207,.056,.523),.013),
        block("calcite",(0,.702,.587),(.621,.132,.231),.016),
        line("plinth",(0,.688,.582),[(-.243,0,0),(-.237,1.116,0),
             (0,1.53,0),(.237,1.116,0),(.237,0,0)],.093,6),
        line("calcite",(0,.698,.642),[(-.23,0,0),(-.23,1.092,0),
             (0,1.457,0),(.23,1.092,0),(.23,0,0)],.029,5),
    ]
    for s in (-1,1):
        parts += [
            turn("nosing",(.741*s,0,.717),[(.12,-4.82),(.097,.913),
                 (.094,2.284),(.13,2.792),(.191,3.094),(.16,3.326)],6,smooth=False),
            line("plinth",(0,6.792,.701),[(s*.467,.268,0),(s*.397,.039,0),
                 (s*.113,.088,0),(0,-.008,0)],.057,6),
        ]
    return group((x,0,0),parts)


def drip_edge(width,eave):
    pieces = [
        block("nosing",(0,eave-.27,.729),(width,.13,.281),.017),
        block("copper",(0,eave-.221,.804),(width+.081,.069,.217),.011),
    ]
    for k in range(4):
        x = (k-1.5)*width/4
        pieces.append(window_bay(x))
    return pieces


def clasp():
    # The cast sprig sits out in front of both stair lintels. Bed its stem
    # in a narrow brass spine that returns all the way to the dressed wall.
    return group((0,6.271,0),[
        piece("panel","plinth",(0,0,.147),points=[(0,-.469),(.276,-.173),
             (.337,.294),(0,.57),(-.337,.294),(-.276,-.173)],depth=.192,bevel=.027),
        line("copper",(0,0,.241),[(0,-.429,0),(.241,-.158,0),(.293,.264,0),
             (0,.516,0),(-.293,.264,0),(-.241,-.158,0),(0,-.429,0)],.027,6),
        line("gilt",(0,-.318,0),[(0,-.041,.083),(0,0,.222),
             (0,.012,.292),(0,.271,.281)],.048,6,end_radius=.022),
    ])


def nailheads(pitch,count,side):
    # Narrow joint covers carry the rivets on both edges of the sheet.
    plate = [
        block("iron",(0,.956,0),(.134,.025,.355),.005),
        block("copper",(0,.941,side*.174),(.143,.086,.029),.006),
    ]
    for x in (-.033,.033):
        for z in (-.121,.121):
            plate.append(turn("copper",(x,.966,z),[(.017,-.008),(.021,.004),
                         (.011,.017)],6))
    return group(((1-count*.5)*pitch,0,0),plate,repeat=along(count-1,pitch))


def seal(tangent):
    # A thin cast device in the recess over the louvres.
    parts = [
        piece("panel","basalt",(0,3.442,tangent+.007),
             points=[(0,-.282),(.248,-.08),(.248,.229),(0,.371),
                     (-.248,.229),(-.248,-.08)],depth=.053,bevel=.011),
        line("copper",(0,3.442,tangent+.03),
             [(0,-.239,0),(.217,-.068,0),(.218,.218,0),(0,.346,0),
              (-.218,.218,0),(-.217,-.068,0),(0,-.239,0)],.012,5),
        line("copper",(0,3.34,tangent+.031),[(0,-.041,0),(.044,.046,0),
             (-.056,.116,0),(.021,.313,0)],.022,5,cubic=9),
    ]
    for s in (-1,1):
        parts += [
            piece("panel","gilt",(0,3.442,tangent+.031),points=[
                (s*.004,.099),(s*.047,.166),(s*.149,.196),
                (s*.113,.122),(s*.048,.105)],depth=.017,bevel=.004),
            line("plinth",(0,3.122,tangent+.012),[(0,-.036,0),(.01*s,.071,0),
                 (s*.152,.161,0),(.197*s,.106,0)],.024,6,cubic=6),
        ]
    return group((0,0,0),parts,repeat=radial(8))


def end_wall(width, high, half):
    # Close the east hip where the two pitches change direction. The rear
    # face is visible from the west landing on the way back.
    parts = [
        piece("panel","courses",(0,-.153,-.123),
             points=[(-half+.057,-.132),(half-.057,-.132),(0,high+.124)],
             depth=.247,bevel=.039),
        line("nosing",(0,0,-.012),[(-half+.136,-.061,0),(0,high-.149,0),
             (half-.136,-.061,0)],.134,7),
        line("copper",(0,0,-.019),[(-half-.082,.009,0),(0,high+.136,0),
             (half+.081,.009,0)],.071,6),
        block("calcite",(0,-.114,.012),(2*half+.051,.229,.326),.027),
        block("copper",(0,.049,.001),(2*half+.126,.105,.376),.018),
    ]
    for index in (-1,0,1):
        x = index*.879
        h = 2.342-.599*abs(index)
        parts += [
            piece("panel","shade",(x,.316,.012),
                  points=[(-.213,0),(.218,0),(.194,h-.403),(0,h),(-.218,h-.403)],depth=.062),
            line("calcite",(x,.316,.061),
                 [(-.249,0,0),(-.242,h-.326,0),(0,h+.029,0),
                  (.249,h-.326,0),(.253,.041,0)],.062,6),
            block("iron",(x,.457,.052),(.457,.074,.038),repeat=along(4,y=h*.193)),
            block("plinth",(x,.278,.043),(.758,.188,.328),.023)
        ]
    return group((width,0,0),parts,90)


def clerestory(width,eave):
    # Four small drip gables over the lower windows. Their shoulders catch
    # the edge of the blue roof while their tips rise over the gutter.
    parts = []
    for i in range(4):
        x = (i-1.5)*width/4
        ridge = [
            piece("panel","plinth",(0,.034,-.122),points=[(-.711,-.268),
                 (.711,-.268),(0,.479)],depth=.264,bevel=.015),
            line("calcite",(0,0,.019),[(-.769,-.231,0),(0,.59,0),
                 (.773,-.227,0)],.067,6),
            line("copper",(0,0,.021),[(-.811,-.177,0),(0,.654,0),
                 (.817,-.166,0)],.035,6),
            turn("iron",(0,.563,.015),[(.068,-.11),(.061,.044),(.137,.101),
                 (.056,.147),(.037,.278),(.009,.428)],7),
            turn("copper",(0,.705,.015),[(.069,-.022),(.081,.031),(.047,.051)],7),
            piece("panel","basalt",(0,.097,.012),points=[(-.383,-.168),
                 (.385,-.168),(0,.267)],depth=.044),
            line("nosing",(0,.05,.077),[(-.282,-.135,0),(0,.181,0),
                 (.284,-.139,0)],.038,6),
        ]
        for sign in (-1,1):
            ridge.append(line("plinth",(0,0,-.116),[(sign*.719,-.189,0),
                         (sign*.244,.429,-.248),(0,.434,-.569)],.151,6))
        parts.append(group((x,eave,.881),ridge))
    return parts


def winter_rose():
    """Vent on the approach side of the windlass chamber, above the landing."""
    # Read as a seed rosette in the dark. The louvres are behind the crossed
    # stone petals, with copper stitches around the central boss.
    parts = [
        turn("plinth",(0,0,.001),[(1.063,-.061),(1.112,.014),(1.082,.04),
             (.962,.059),(.871,.073)],16,smooth=False,rotate=(90,0,0)),
        turn("shade",(0,0,.054),[(.896,-.036),(.891,.033)],20,rotate=(90,0,0)),
        turn("copper",(0,0,.119),[(.246,-.076),(.291,-.006),(.207,.031),
             (.118,.052)],10,rotate=(90,0,0)),
        turn("gilt",(0,0,.17),[(.082,-.034),(.112,.007),(.034,.051)],8,rotate=(90,0,0)),
    ]
    for m,r,size,z in [("nosing",1.01,.066,.059),("copper",.944,.034,.08),
                        ("calcite",.866,.043,.098),("nosing",.248,.064,.136)]:
        parts.append(line(m,(0,0,z),[(r*cos(k*tau/32),r*sin(k*tau/32),0) for k in range(33)],
                          size,6))
    for k in range(-4,5):
        d = max(.13,.74-(.151*k)**2)**.5
        parts.append(block("iron",(0,k*.151,.092),(2*d,.079,.053),rotate=(-23,0,0)))
    for k in range(8):
        angle = k*tau/8
        parts.append(turn("copper",(1.002*cos(angle),1.002*sin(angle),.114),
                     [(.064,-.037),(.092,.014),(.056,.05)],7,rotate=(90,0,0)))
        for s in (-1,1):
            parts.append(line("calcite",(0,0,.143),
                         [(0,.179,0),(.212*s,.423,.031),(.192*s,.663,0),
                          (.017*s,.906,-.039)],.049,7,cubic=9,rotate=(0,0,k*45)))
    for side in (-1,1):
        x = side*1.248
        parts += [
            turn("nosing",(x,0,.026),[(.093,-1.167),(.14,-1.079),
                 (.081,-.853),(.059,.574),(.088,.947),(.124,1.123)],9),
            line("plinth",(0,-1.143,.031),[(x,.031,0),(.969*side,.041,.013),
                 (.58*side,.225,0),(.368*side,.16,.017)],.079,6,cubic=7),
            line("copper",(0,.956,.041),[(x,.082,0),(.974*side,.171,.011),
                 (.627*side,.316,.012),(.053*side,.716,0)],.046,6,cubic=8),
        ]
    # Both jambs finish above the deep shelf flanking the stair.
    return group((-.564,3.441,-.384),parts,180,scale=.908)


def frost(tile, rng):
    # Wind has combed frost into the foot of a few slates. Each cap turns
    # with its own tile and tucks just under the lip of the course above.
    if rng.random()>.417:
        return tile
    w,_,d = tile["size"]
    strip = rng.uniform(.423,.947)*w
    length = d*rng.uniform(.053,.184)
    ice = block("frost",(rng.uniform(-1,1)*(w-strip)*.5,.015,d*.386),
                (strip,.012,length),rotate=(0,rng.uniform(-5,5),0))
    return dict(at=tile["at"],rotate=tile["rotate"],
                items=[{**tile,"at":(0,0,0),"rotate":(0,0,0)},ice])


def sill(corner,tangent,h):
    parts = [
        turn("calcite",(corner,0,tangent),[(.113,-.066),(.156,.021),(.121,.174),
             (.091,.407),(.096,h-.317),(.158,h-.227),(.144,h-.113)],8,smooth=False),
        line("nosing",(corner,.136,tangent+.068),[(.041,0,0),(.026,.271,.023),
             (.017,h-.492,.049),(.081,h-.168,.028)],.042,6),
        turn("copper",(corner,.117,tangent),[(.166,-.05),(.179,-.019),
             (.157,.043)],8,smooth=False),
    ]
    return group((0,0,0),parts,repeat=radial(8))
