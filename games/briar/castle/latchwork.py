"""The fixed oak head and the forged ironwork on the two hinged leaves.

The centre of each knuckle is the working axis. The leading face of a
strap is thinnest at the toe and at the head to pass the carved stone.
"""

from math import sqrt

from .carving import leaf
from .mason import along, block, group, line, piece, turn


BANDS = (.197,1.384,2.992,3.475)


def nail(at, size, metal="iron", **extra):
    return turn(metal,at,[(r*size,y*size) for r,y in
                           ((.91,-.26),(1,.19),(.72,.49),(.41,.672))],7,
                rotate=(90,0,0),**extra)


def shoot(at, s, j, h):
    """The smith splits a strap and draws out a crook with three leaves."""
    parts = [
        line("iron",(0,0,0),[(0,0,0),(.061*s,.086*j,.006),(.174*s,.102*j,.008),
             (.127*s,.273*j,.009),(.094*s,.39*j,.009),(-.088*s,.378*j,.007),
             (-.093*s,.517*j,.008)],.018,7,cubic=7,end_radius=.009),
        line("iron",(0,0,0),[(.112*s,.276*j,.009),(.236*s,.358*j,.005),
             (.19*s,.418*j,.007),(.227*s,.462*j,.006)],.012,6,cubic=5,end_radius=.008),
        leaf("iron",(-.093*s,.493*j,.008),.153,-s*9+(180 if j<0 else 0),.011),
        leaf("iron",(.212*s,.435*j,.006),.127,-s*j*41+(180 if j<0 else 0),.022),
        leaf("iron",(.084*s,.329*j,.008),.18,-s*j*13+(180 if j<0 else 0),.018),
        nail((.132*s,.206*j,.012),.019,"copper"),
    ]
    return group(at,parts,scale=h)


def knuckle(y, s):
    parts = [turn("iron",(0,0,0),
                  [(.037,-.141),(.052,-.124),(.049,-.103),(.041,-.093),
                   (.041,.104),(.053,.108),(.054,.128),(.038,.139)],14),
             turn("iron",(0,0,0),[(.032,-.156),(.033,.162),(.012,.173)],9),
             block("iron",(s*.043,0,.026),(.079,.094,.042),.011)]
    for j in (-1,1):
        parts.append(turn("copper",(0,.071*j,0),[(.04,-.011),(.047,-.008),
                     (.048,.007),(.039,.011)],12))
    return group((0,y,0),parts)


def graft(s):
    """The two sides have different pruning cuts."""
    x = s*(.719 if s<0 else .753)
    return group((0,0,.057),[
        line("iron",(0,0,0),[(.297*s,1.388,0),(.549*s,1.512,.021),
             (.369*s,1.877,.027),(.647*s,2.01,.021),(.824*s,2.107,.018),
             (.892*s,2.32,.014),(x,2.418,.013)],.024,7,cubic=9,end_radius=.009),
        line("iron",(0,0,0),[(.617*s,1.996,.022),(.88*s,2.143,.013),
             (1.123*s,1.923,.015),(1.2*s,2.119,.007)],.015,6,cubic=8,end_radius=.008),
        line("iron",(0,0,0),[(.519*s,1.815,.019),(.354*s,1.893,.018),
             (.401*s,2.084,.019),(.297*s,2.097,.009)],.014,6,cubic=6,end_radius=.008),
        leaf("iron",(x,2.411,.012),.186,29*s,.028),
        leaf("iron",(.819*s,2.307,.012),.213,-s*(22 if s<0 else 31),.039),
        leaf("iron",(1.192*s,2.088,.009),.154,-s*43,.049),
        leaf("iron",(.97*s,2.03,.01),.191,-s*18,.035),
        leaf("iron",(.301*s,2.09,.009),.175,s*21,.043),
        leaf("iron",(.397*s,1.962,.01),.139,-s*16,.051),
        nail((.618*s,2.003,.027),.022,"copper"),
        nail((.818*s,2.25,.017),.018),
    ])


def strap(y, s, length, row):
    z = (.044,.06,.053,.044)[row]
    body = [
        knuckle(y,s),
        block("iron",(s*length/2,y,z),(length-.061,.08,2*z-.057),.008,.65),
        block("iron",(s*(length-.153),y,z),(.125,.125,2*z-.056),.007,
              rotate=(0,0,45)),
        block("copper",(s*length/2,y-.019,2*z-.031),(length-.171,.006,.009)),
        nail((s*.139,y,2*z-.031),.024,repeat=along(8,s*.186)),
    ]
    for x in (.249,.621,.993,1.365):
        body.append(block("iron",(s*x,y,z),(.091,.091,2*z-.059),.011,.75,rotate=(0,0,45)))
        body.append(nail((s*x,y,2*z-.03),.013,"copper"))
        for j in (-1,1):
            body.append(piece("blade","iron",(s*x,y+j*.034,z),
                         profile=[(.018,0),(.028,.03),(.011,.051),(.003,.084)],
                         keel=.011,curl=-.007,rotate=(0,0,90*j-90)))
    if row==1:
        body.extend([graft(s),
                     shoot((.837*s,y,.061),s,1,.75),
                     shoot((.514*s,y,.057),-s,-1,.78)])
    if row==2:
        body.extend([shoot((.713*s,y,.051),s,-1,1),
                     shoot((1.106*s,y,.051),s,-1,.719)])
    return body


def stiles(s, top):
    parts = []
    for x in (.157,1.454):
        parts.extend([
            block("iron",(s*x,(top+.022)/2,.043),(.073,top-.022,.036),.009),
            block("oak",(s*(x+.054),top/2,.037),(.036,top-.044,.04),.011),
            nail((s*x,.412,.059),.018,repeat=along(11,0,.292)),
        ])
    # The grooves of the taller panel continue up into the fixed head.
    parts.extend([
        block("oak",(s*.8,1.901,.036),(.074,3.418,.039),.009),
        turn("iron",(s*.8,0,.046),[(.028,.1),(.021,.392),(.014,.591),
             (.017,3.08),(.024,3.19),(.019,3.612)],9),
        block("iron",(s*.8,3.237,.043),(.077,.236,.044),.015),
        nail((s*.8,3.251,.064),.021,"copper")
    ])
    for x in (.25,1.361):
        parts.extend([
            turn("oak",(s*x,0,.036),[(.018,.123),(.03,.188),(.017,.244),
                 (.017,3.419),(.027,3.587),(.026,3.625)],8),
            nail((s*x,.185,.054),.012),
        ])
    return parts


def handle(s):
    """The loop hangs clear on its own staple above a warded lock."""
    x = s*1.286
    parts = [
        block("iron",(0,0,.047),(.203,.203,.053),.019,rotate=(0,0,45)),
        piece("rim","iron",(0,-.013,.111),orbit=.071,radius=.022,
              rotate=(0,90,0),segments=14),
        piece("rim","iron",(0,-.191,.157),orbit=.143,radius=.024,
              rotate=(11,0,0),segments=24),
        turn("copper",(0,-.329,.134),[(.018,-.042),(.029,-.039),(.028,.039),
             (.018,.043)],12,rotate=(0,0,90)),
        nail((0,.079,.075),.024,"copper"),
        block("iron",(0,-.702,.051),(.126,.223,.053),.016),
        block("iron",(0,-.737,.046),(.151,.151,.039),.014,rotate=(0,0,45)),
        piece("orb","shade",(0,-.675,.074),radius=.026,segments=8,latitudes=4),
        block("shade",(0,-.717,.078),(.019,.065,.008)),
    ]
    for j in (-1,1):
        parts += [
            leaf("iron",(.043*j,.027,.059),.191,-j*37,.024),
            nail((.083*j,.002,.071),.016,"copper"),
        ]
    return group((x,1.757,0),parts)


def shoe(s):
    """Fold two riveted sheets around the wet ends of the boards.
    Leave room for the bottom pivots and the three upright straps.
    """
    parts = []
    for side in (-1,1):
        a,b = (.194,.778) if side<0 else (.822,1.417)
        middle = s*(a+b)/2
        parts.extend([
            block("iron",(middle,.073,.043),(b-a,.095,.028),.004,.82),
            block("iron",(middle,.045,.058),(b-a-.011,.016,.009),.003,.51),
            block("copper",(middle,.097,.057),(b-a-.013,.004,.004)),
        ])
        for i in range(4):
            x=s*(a+.047+i*(b-a-.094)/3)
            parts.append(nail((x,.069,.056),.013))
            if i in (0,3):
                parts.append(block("iron",(x,.115,.049),
                                   (.046,.046,.026),.005,.34,rotate=(0,0,45)))
                parts.append(nail((x,.119,.062),.009,"copper"))
    return parts


def front(s, length, height):
    parts = [handle(s),*stiles(s,height)]
    for i,y in enumerate(BANDS):
        parts += strap(y,s,length,i)
    parts += shoe(s)
    return parts


def tracery(at, span, rise, metal, radius, sides=8):
    return piece("arch_rail",metal,at,span=span,rise=rise,segments=16,
                 radius=radius,sides=sides)

def transom(width, height):
    """Continue all sixteen boards to a shallow point in the stone arch.

    Only the recessed oak sill gives away where the fixed boards start.
    The two small trefoils are carved through the ribs above the stiles.
    """
    base = height+.029
    rise = 2.233
    half = width+.032
    centre = (half*half-rise*rise)/(2*half)
    def crown(u):
        return sqrt((half-centre)**2-(u-centre)**2)
    outline = [(-half,0),(half,0)]
    outline += [(u,crown(abs(u))) for u in (half*i/12 for i in range(11,-12,-1))]
    a = [
        piece("panel","shade",(0,0,-.116),points=outline,depth=.193),
        block("oak",(0,.05,-.077),(3.471,.116,.237),.014),
        tracery((0,0,.048),2*half,rise,"iron",.043),
        tracery((0,0,.07),2*half-.073,rise-.051,"copper",.014,6),
    ]
    plank = (width-.017)/8
    for s in (-1,1):
        for i in range(8):
            x = width-(i+.5)*plank
            l,r = x-plank*.488,x+plank*.488
            a.append(piece("panel","oak",(s*x,.002,0),points=[
                (s*(l-x),0),(s*(r-x),0),(s*(r-x),crown(r)),
                (0,crown(x)),(s*(l-x),crown(l))],depth=.078,bevel=.004,wear=.541))
        x = s*(width-.8)
        a += [
            tracery((x,0,.044),1.296,1.505,"iron",.041),
            tracery((x,0,.059),1.116,1.366,"oak",.031),
            piece("foil","iron",(x,1.037,.048),outer=.333,lobes=3,
                  radius=.029,sides=7,segments=12),
            piece("rim","iron",(x,1.037,.042),orbit=.349,radius=.022,
                  sides=6,segments=24),
            nail((x,1.054,.043),.047,"copper"),
            turn("iron",(x,0,.045),[(.023,.002),(.016,.626),(.034,.719)],10),
            nail((x,.68,.069),.027,"copper"),
        ]
        for j in (-1,1):
            a += [
                tracery((x+.281*j,0,.048),.547,.717,"iron",.023,6),
                leaf("iron",(x+.552*j,.221,.053),.18,26*j,.018),
                piece("rim","iron",(x+.422*j,.326,.047),orbit=.099,
                      radius=.017,sides=7,segments=14),
            ]
        a += [
            turn("oak",(s*.101,0,.036),[(.056,0),(.032,.907),(.052,1.644),
                 (.029,1.995)],9),
            line("iron",(0,0,.053),[(s*.587,1.49,0),(s*.342,1.107,0),
                 (s*.109,1.121,0),(s*.148,1.679,0)],.017,7,cubic=9),
        ]
    a.append(piece("foil","iron",(0,1.74,.043),outer=.275,lobes=4,radius=.027,
                   sides=7,segments=12))
    return group((0,base,0),a)


def bearings(width, side):
    # The insertion of each fixed arm into its knuckle is approximately
    # two millimetres. They stay in contact through the full swing.
    rows = []
    for y in BANDS:
        x = side*(width+.112)
        rows.append(group((x,y-.116,0),[
            block("iron",(0,0,0),(.126,.031,.038),.004),
            block("iron",(side*.041,0,.068),(.051,.125,.186),.009),
            block("iron",(side*.042,.031,.158),(.054,.137,.033),.009),
            nail((side*.042,.052,.171),.014,"copper"),
        ]))
    return rows


def jambs():
    a = []
    for side in (-1,1):
        # The stepped reveal leaves room for the open knuckles. The stop
        # laps the door by 24 mm on the inside, behind the iron braces.
        a += [
            block("nosing",(side*1.731,1.842,-.341),(.288,3.686,.177),.017),
            block("nosing",(side*1.852,1.824,.129),(.167,3.668,.789),.023),
            turn("calcite",(side*1.748,0,.508),[(.082,0),(.086,.202),(.101,.214),
                 (.098,.271),(.071,.359),(.062,.443),(.062,3.467),
                 (.088,3.527),(.091,3.674)],16,flutes=4,groove=.186),
            turn("courses",(side*1.763,0,.383),
                 [(.068,0),(.066,3.469),(.082,3.676)],12),
            turn("oak",(side*1.689,0,-.074),
                 [(.023,0),(.022,3.481),(.034,3.673)],9),
            block("oak",(side*1.714,1.841,-.143),(.103,3.688,.153),.014),
            block("calcite",(side*1.759,3.639,.392),(.186,.064,.378),.012),
            turn("calcite",(side*1.79,0,.231),[(.107,0),(.111,.244),(.123,.306),
                 (.114,.373),(.102,.479),(.101,3.186),(.113,3.387),(.121,3.61),
                 (.115,3.686)],18,flutes=6,groove=.166),
            turn("calcite",(side*1.768,0,.092),[(.052,0),(.061,.381),(.057,.447),
                 (.046,3.41),(.065,3.526),(.063,3.687)],12,flutes=4,groove=.167),
        ]
    return a


def frame(width, height):
    span,rise = 3.343,2.279
    parts = [
        piece("arch","nosing",(0,0,.198),span=span,rise=rise,depth=.653,
              thickness=.186,stones=11,bevel=.014,joint=.007,wear=.807),
        tracery((0,0,.176),3.327,2.258,"calcite",.048),
        tracery((0,0,.39),3.531,2.382,"courses",.073),
        tracery((0,0,.509),3.504,2.389,"calcite",.079),
    ]
    return [*jambs(),transom(width,height),group((0,height+.029,0),parts),
            *bearings(width,1),*bearings(width,-1)]
