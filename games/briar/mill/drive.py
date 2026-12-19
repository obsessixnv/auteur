"""The turning parts. Four turns of the offset shaft drive 4/3 reverse
turns of the crown for each circuit of the low sweep.
"""

from math import cos, sin, tau

from castle import carving, objects
from castle.mason import block, group, line, piece, radial, turn

from .stock import ARM, BEAM, HIGH, LAMP, LOW, SPACING, annulus, bolt, brace, plate


def teeth(material, y, radius, count, thickness, internal=False):
    """Cast teeth taper from the root to the tip, leaving backlash at contact."""
    pitch = tau*radius/count
    direction = -1 if internal else 1
    foot = radius-direction*.368*pitch
    tip = radius+direction*.29*pitch
    # More relief on the outward mesh, where the 12-tooth pinion rocks
    # across a flank faster. Leave backlash through a whole tooth interval.
    heel,point = (.294,.125) if y==HIGH else (.3,.143)
    a,b = pitch*heel,pitch*point
    return piece('panel',material,(0,y,0),points=[(foot,-a),(foot,a),(tip,b),(tip,-b)],
                 depth=thickness,bevel=.005,clip=False,rotate=(90,0,0),repeat=radial(count))


def capstan():
    r = 4*SPACING/3
    ring = [
        annulus('iron',LOW,1.418,1.502,.384,count=72),
        teeth('copper',LOW,r,64,.172,internal=True),
        piece('ring','oak',(0,LOW,0),inner=1.479,width=.139,depth=.429,stones=24,
              joint=.007,bevel=.008,wear=.19,rotate=(90,0,0)),
        annulus('iron',LOW+.181,1.422,1.638,.088,count=64),
        annulus('iron',LOW-.182,1.422,1.638,.087,count=64),
        annulus('copper',LOW+.211,1.451,1.644,.016,count=64),
        annulus('copper',LOW-.211,1.451,1.644,.016,count=64),
        annulus('copper',LOW,1.614,1.628,.024,count=64),
    ]
    ends = [
        block('iron',(0,LOW,1.617),(.096,.331,.038),.008,.12),
        bolt((0,LOW-.092,1.636),.024,material='copper'),
        bolt((0,LOW+.092,1.636),.024,material='copper'),
        bolt((0,LOW+.228,1.54),.028,(0,0,0),'iron')]
    ring.append(group((0,0,0),ends,repeat=radial(24)))
    return ring


def pinion(y,radius,n,internal):
    root = radius-tau*radius/n*.34
    m = 'copper' if internal else 'iron'
    parts = [
        turn(m,(0,y,0),[(root-.016,-.095),(root,-.078),(root,.084),(root-.016,.093)],36),
        teeth('iron' if internal else 'copper',y,radius,n,.156),
        turn('iron',(0,y,0),[(.125,-.132),(.152,-.116),(.173,-.088),
                             (.171,.089),(.151,.123),(.116,.139)],16),
        bolt((.179,y+.09,0),.018,(0,0,0),'gilt',repeat=radial(6)),
    ]
    return group((0,0,0),parts,180/n)


def shaft():
    """Both pinions are keyed to the same shaft. Each starts half a tooth
    from the contact line at the base pose."""
    parts = [
        pinion(LOW,SPACING/3,16,True),
        pinion(HIGH,SPACING/4,12,False),
        turn('iron',(0,0,0),[(.089,.451),(.112,.522),(.119,.632),(.086,.731),
              (.079,2.229),(.09,2.277),(.09,5.491),(.079,5.524),
              (.081,6.76),(.123,6.794),(.108,6.873),(.071,6.891)],12,smooth=False),
        carving.pear((0,6.869,0),'copper',.248,sides=10),
        block('copper',(0,3.922,.085),(.032,3.12,.021),.003,0,repeat=radial(3)),
    ]
    for y in (1.427,1.811,3.312,4.817,5.781,6.351):
        parts += [
            turn('copper',(0,y,0),[(.091,-.065),(.126,-.043),(.126,.031),
                    (.106,.062),(.084,.069)],10,smooth=False),
            annulus('gilt',y+.014,.119,.131,.019,bevel=.003,count=15)]
    return parts


def crown():
    """The long lead screw engages the thrust shoe above the fruit."""
    y = HIGH
    parts = [
        turn('iron',(0,0,0),[(.183,3.488),(.221,3.652),(.195,3.776),(.188,7.972),
             (.21,8.059),(.222,8.157),(.14,8.303),(.055,8.431)],27),
        turn('copper',(0,y,0),[(.254,-.29),(.329,-.211),(.341,-.159),(.297,-.109),
             (.295,.123),(.349,.131),(.35,.202),(.264,.259),(.212,.279)],24,smooth=False),
        annulus('iron',y,.611,.729,.203,count=54),
        annulus('copper',y+.097,.628,.732,.039,count=54),
        annulus('copper',y-.097,.628,.732,.039,count=54),
        teeth('iron',y,SPACING*.75,36,.143),
        block('iron',(0,y,.442),(.135,.177,.419),.014,.14,repeat=radial(9)),
        bolt((0,y+.116,.679),.034,(0,0,0),'gilt',repeat=radial(18)),
        bolt((0,y-.116,.679),.034,(180,0,0),'iron',repeat=radial(18)),
        turn('iron',(0,6.823,0),[(.224,0),(.261,.079),(.243,.138),
             (.223,.164),(.267,.184),(.261,.211),(.201,.227)],21),
    ]
    # A true helix. The low edge of each ridge runs in the spindle so that
    # the root of the thread still catches shadow at a grazing angle.
    helix=[]
    for j in range(25*21+1):
        a=tau*j/21
        helix.append((.213*cos(a),3.833+j*.165/21,-.213*sin(a)))
    parts.append(piece('rail','copper',(0,0,0),path=helix,
                       profile=[(-.041,-.028),(-.019,-.054),(.016,-.048),
                                (.042,-.011),(.034,.031),(-.033,.031)]))
    parts.extend([
        turn('copper',(0,8.076,0),[(.169,-.106),(.262,-.043),(.273,.021),
             (.238,.054),(.244,.105),(.22,.136),(.105,.168)],18),
        carving.pear((0,8.182,0),'gilt',.49,sides=15),
        carving.leaf('copper',(0,8.513,.071),.263,-57,.18),
        carving.leaf('copper',(-.024,8.49,.082),.203,73,.18),
    ])
    return parts


def lamp():
    # A small guarded oil glass. The bent prongs clear the top of the globe.
    return [
        turn('iron',(0,0,0),[(.093,-.206),(.148,-.169),(.169,-.121),
             (.146,-.092),(.112,-.071)],18),
        turn('gilt',(0,0,0),[(.162,-.152),(.168,-.139),(.171,-.115),(.148,-.104)],18),
        turn('sconce',(0,0,0),[(.073,-.105),(.11,-.066),(.129,.017),
             (.109,.086),(.063,.15),(.042,.181)],18),
        line('iron',(0,0,0),[(.117,-.147,0),(.178,-.036,0),(.176,.079,0),(.061,.192,0)],
             .012,6,cubic=9,repeat=radial(8)),
        objects.torc('copper',(0,.048,0),.157,.012,count=19),
        turn('iron',(0,.16,0),[(.088,-.029),(.117,-.014),(.112,.017),
              (.079,.043),(.081,.082),(.043,.092),(.032,.119)],14),
        objects.torc('gilt',(0,.316,0),.052,.008,count=15,rotate=(90,0,0)),
    ]


def beam():
    """A split oak baulk in a forged shoe, with the old lever wraps still
    on the haft. Amber insets show its travel from either side of the press."""
    x,y,_=ARM
    span=BEAM[0]
    parts = [
        block('oak',(x-.036,y,0),(.393,span-.075,.452),.023,.58,rotate=(0,0,-90)),
        block('iron',(1.784,y,0),(.406,.448,.509),.033,.23),
        block('copper',(1.71,y,0),(.084,.46,.531),.009,.12),
        block('iron',(4.49,y,0),(.398,.448,.516),.033,.24),
        block('copper',(4.552,y,0),(.061,.456,.536),.008,.16),
        block('iron',(4.653,y,0),(.084,.309,.381),.019,.13),
        group(LAMP,lamp()),
    ]
    for centre,w in ((2.032,.094),(2.537,.064),(3.081,.084),(3.891,.134),(4.257,.092)):
        parts+= [
            block('iron',(centre,y,0),(w,.436,.498),.012,.23),
            bolt((centre,y+.21,0),min(.034,.37*w),(0,0,0),'copper')]
        for sign in (-1,1):
            parts.append(bolt((centre,y,sign*.248),min(.036,.4*w),
                              (90*sign,0,0),'gilt'))
    for s in (-1,1):
        # The pear stem stamped through the cheeks points to the shaft.
        outside = [
            plate('iron',[(1.914,.143),(2.25,.093),(2.418,.018),(2.256,-.076),
                           (1.914,-.154)],.236,.031),
            plate('iron',[(3.347,-.015),(3.632,.096),(3.96,.155),
                           (3.96,-.163),(3.721,-.121)],.236,.033),
            bolt((2.198,.011,.247),.035,material='copper'),
            bolt((3.739,-.012,.247),.038,material='copper'),
            block('copper',(4.137,-.017,.237),(.305,.17,.034),.013,.16),
            block('ember',(4.142,-.015,.255),(.228,.091,.012),.005,0),
            block('iron',(4.14,-.016,.263),(.012,.098,.014)),
            line('gilt',(0,0,.252),[(3.549,0,0),(3.831,.105,0),(3.946,.107,0)],
                 .008,5),
            line('gilt',(0,0,.252),[(3.549,0,0),(3.831,-.105,0),(3.946,-.107,0)],
                 .008,5),
        ]
        for j in range(6):
            at=2.132+j*.267
            outside.append(line('shade',(at,.149,.226),[(0,0,0),(.105,-.003*j,.001),
                      (.182,.005-.006*j,.001),(.364,-.006*j,0)],.004,5,end_radius=.001))
        parts.append(dict(at=(0,y,0),rotate=(180 if s<0 else 0,0,0),items=outside))
        parts+= [
            brace('iron',(1.457,y,.305*s),(2.071,y,.195*s),.125,.063,.012,.12),
            bolt((1.848,y,.254*s),.026,(90*s,0,0),'gilt'),
        ]
    # Four windings, turning under the handle at each pass.
    path=[]
    for i in range(4*8+1):
        a,b=((.232,.189),(.201,.207),(-.204,.207),(-.231,.177),
             (-.231,-.187),(-.201,-.21),(.204,-.21),(.232,-.179))[i%8]
        path.append((2.641+i*.0094,y+b,a))
    parts.append(line('copper',(0,0,0),path,.014,6))
    return parts
