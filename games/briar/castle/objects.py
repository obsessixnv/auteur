"""The Grafter's field altar and the two scales of the winter balance."""

import json
from math import cos, sin, tau
from pathlib import Path
from random import Random

from . import carving, figures
from .mason import along, block, group, line, piece, radial, turn

# Props and the hands in the filmed interactions share one set of marks.
SCORE = Path(__file__).parents[1]/"duel"/"08-acts.ts"
ACTS = json.JSONDecoder().raw_decode(SCORE.read_text().split("const briarStage = ", 1)[1])[0]
DESK = ACTS["bench"]
GRAFT = ACTS["graft"]
ALTAR = -20.264
APPROACH = -17.891


def torc(m, at, radius, gauge, *, count=40, sides=6, **kw):
    return line(m,at,[(sin(tau*i/count)*radius,0,cos(tau*i/count)*radius)
                      for i in range(count)],gauge,sides,closed=True,**kw)


def link(at, twist=False, diameter=.046):
    r = diameter/2
    pts = [(sin(tau*i/16)*r,cos(tau*i/16)*r*1.728,0) for i in range(16)]
    return line("iron",at,pts,r*.276,6,rotate=(0,90 if twist else 0,0),closed=True)


def pincers():
    """Short handles bound in brass. Two slightly sprung jaws at the other end."""
    a = [turn("gilt",(0,.013,0),[(.008,-.01),(.011,.005),(.008,.009)],8)]
    for s in (-1,1):
        a += [line("iron",(0,.011,0),[(s*.024,0,.139),(s*.039,0,.058),(0,0,.039),
             (0,0,0),(-s*.026,0,-.061),(-s*.031,0,-.071),(-s*.012,0,-.126)],.006,
             8,cubic=9,end_radius=.003),
             turn("copper",(s*.029,.011,.106),[(.009,-.046),(.009,.051)],7,
                  rotate=(90,s*-11,0)),
             torc("gilt",(s*.024,.011,.148),.015,.003,count=12)]
    return a


def field_table():
    """The cut stem sits flush with a copper plate on the right of the vise."""
    h, length = DESK["top"], DESK["near"]-DESK["far"]
    width = 1.559
    t = []
    for s in (-1,1):
        t += [block("plinth",(s*.565,.108,-.07),(.377,.215,.483),.045),
              turn("calcite",(s*.565,.196,-.07),[(.156,0),(.164,.045),(.116,.083),
                   (.081,.162),(.085,.322),(.122,.398),(.166,.479)],12,
                   smooth=False,flutes=4,groove=.17),
              turn("gilt",(s*.565,.492,-.07),[(.1,0),(.111,.027),(.096,.055)]),
              block("iron",(s*.55,h-.067,0),(.107,.141,length+.015),.013),
              block("gilt",(s*.55,h-.051,length/2+.011),(.038,.113,.016),.004),
              block("copper",(s*.744,h-.084,0),(.057,.147,length+.021),.009)]
    for i in range(4):
        t.append(block("oak",(0,h-.065,length*((i+.5)/4-.5)),
                       (width,.13,length/4-.003),.011))
    t += [block("plinth",(0,.602,-.004),(1.49,.126,.586),.025),
          block("shade",(0,.605,.298),(1.193,.116,.039),.006),
          block("copper",(-.027,h+.002,-.018),(.841,.009,.359),.003),
          block("gilt",(-.027,h+.006,-.183),(.843,.006,.009),.002),
          block("gilt",(-.027,h+.006,.155),(.843,.006,.009),.002)]
    # A row of signed blanks, reduced to a notch and three initials.
    for i in range(11):
        x = (i-5)*.09
        t += [block("gilt",(x,.598,.319),(.066,.082,.011),.005),
              line("shade",(x,.587,.325),[(-.013,.018,0),(.004,.003,0),(.018,.021,0)],
                   .003,5,rotate=(0,0,(i%3)*120)),
              turn("iron",(x,.622,.324),[(.005,0),(.004,.006)],6,rotate=(90,0,0))]
    rng = Random(9664)
    t += [group((-.541,h+.009,-.046),pincers(),16),
          group((-.667,h,-.127),figures.candle(.179,.037,rng)),
          group((-.628,h,-.221),figures.candle(.251,.029,rng)),
          turn("iron",(.537,h,-.16),[(.091,0),(.091,.018),(.065,.024),
                (.067,.161),(.078,.172),(.056,.178),(.053,.081)],12),
          turn("gilt",(.537,h+.153,-.16),[(.071,0),(.076,.014)]),
          carving.pear((.551,h+.182,-.159),"ember",.086,(-6,0,-18)),
          turn("wax",(-.51,h,.185),[(.052,0),(.048,.019),(.035,.021)],11),
          line("gilt",(.069,h+.011,.047),[(0,0,0),(.123,0,-.011),(.145,0,-.044),
               (.176,0,-.096)],.003,5,cubic=9)]
    for i in range(4):
        t.append(line("iron",(.511+.014*i,h+.155,-.175),
                      [(0,-.067,0),(.024*i-.028,.14+.017*i,.026)],.006,6))
    return t


def basin():
    """Eight chutes pour into a circular bed of old pear stones and ice."""
    p = [
        turn("basalt",(0,0,0),[(1.502,-.323),(1.508,.046),(1.487,.083),
              (1.451,.114),(1.407,.156),(1.404,.231),(1.382,.254)],16,smooth=False),
        turn("nosing",(0,.25,0),[(1.376,-.054),(1.421,.006),(1.434,.102),
              (1.397,.156),(1.271,.191),(1.229,.139),(1.184,.054)],16,smooth=False),
        turn("shade",(0,.294,0),[(1.196,-.064),(1.23,.035)],24),
        torc("copper",(0,.442,0),1.312,.024,count=32),
        turn("plinth",(0,.264,0),[(.85,0),(.913,.203),(.826,.248),(.792,.274),
              (.669,.662),(.769,.721),(.796,.782),(.758,.841),(.648,.863)],
              32,flutes=8,groove=.061),
        turn("calcite",(0,1.079,0),[(.756,-.101),(.928,.004),(.972,.079),
              (.968,.124),(.874,.192),(.84,.181),(.74,.138)],24),
        torc("gilt",(0,1.147,0),.97,.016),
    ]
    mouth = [
        carving.relief("calcite",(0,.561,.762),.404),
        turn("copper",(0,1.122,.927),[(.086,0),(.095,.06),(.052,.15),
             (.072,.178),(.073,.233),(.062,.259),(.051,.254),(.049,.164)],
             10,rotate=(109,0,0)),
        line("frost",(0,1.047,1.14),[(0,.013,0),(.011,-.104,.022),(.009,-.282,.038)],
             .022,7,end_radius=.002)]
    p.append(group((0,0,0),mouth,22.5,repeat=radial(8)))
    rng = Random(3123)
    for i in range(66):
        a, r = rng.random()*tau, rng.uniform(.882,1.246)
        at = (sin(a)*r,.318,cos(a)*r)
        p.append(carving.pear(at,("oak","iron","copper","frost","plinth")[i%5],
                              rng.uniform(.043,.165),(55,a*54,12),sides=6))
    return p


def cage():
    ribs = [(0,height,r) for height,r in [
        (-.062,.018),(.097,.181),(.073,.283),(.287,.312),
        (.489,.341),(.623,.109),(.823,.069)]]
    return [
        turn("copper",(0,0,0),[(.008,-.239),(.039,-.1),(.083,-.032),
              (.067,.022),(.096,.042),(.102,.063),(.088,.082)],10),
        line("copper",(0,0,0),ribs,.021,7,cubic=9,end_radius=.014,repeat=radial(8)),
        torc("gilt",(0,.297,0),.315,.019),
        torc("iron",(0,.519,0),.252,.011),
        torc("gilt",(0,.108,0),.203,.017),
        turn("gilt",(0,.764,0),[(.091,0),(.103,.031),(.068,.067),
              (.041,.081),(.046,.124)],12),
        *[link((0,.909+k*.062,0),k%2==0) for k in range(10)],
        group((0,0,0),[
            line("gilt",(0,0,0),[(0,.287,.313),(.074,.236,.3),
                 (.105,.28,.291),(.034,.371,.305),(-.015,.413,.303),(-.035,.467,.291),
                 (-.058,.48,.263)],.011,6,cubic=5,end_radius=.007),
            carving.leaf("gilt",(0,.299,.315),.196,34,.066)],repeat=radial(8))
    ]


def scale():
    """Both arms were cast from the same pear branch. A graft fills each empty scale."""
    p = [
        turn("calcite",(0,1.119,0),[(.788,0),(.722,.163),(.464,.303),(.31,.53),
             (.282,.948),(.323,1.117),(.227,1.464),(.394,1.79),(.207,2.214),
             (.239,2.522),(.124,3.026)],48,flutes=12,groove=.091),
        turn("copper",(0,1.938,0),[(.284,0),(.331,.036),(.317,.092),(.299,.118),
             (.349,.196),(.352,.221),(.329,.3),(.348,.326),(.342,.378),(.289,.395)],24),
        torc("gilt",(0,1.979,0),.334,.022),
        torc("gilt",(0,2.282,0),.348,.016),
        group((0,1.23,0),[
            line("nosing",(0,0,0),[(0,-.076,.814),(.152,.374,.223),
                 (.007,.438,.364),(-.143,.717,.238)],.102,8,cubic=7,end_radius=.042),
            carving.leaf("calcite",(0,.227,.491),.464,-22,-.434)],repeat=radial(11)),
        turn("gilt",(0,4.049,0),[(.14,0),(.192,.071),(.207,.099),(.084,.243),
             (.128,.391),(.096,.523),(.032,.606),(.009,1.197)],12),
        group((0,2.035,0),[carving.pear((0,.019,.342),"gilt",.219,(-12,0,0),9)],repeat=radial(10)),
        group((0,2.599,0),[carving.relief("gilt",(0,0,.364),1.097)],repeat=radial(2)),
    ]
    for s in (-1,1):
        p += [
            line("calcite",(0,0,0),[(s*.062,2.343,0),(s*.322,2.817,.036),
                  (s*1.014,2.847,-.128),(s*1.283,3.438,.016),
                  (s*1.498,3.792,.074),(s*1.807,3.644,.016),(s*2.013,3.938,-.029)],
                 .223,14,cubic=14,end_radius=.077),
            line("copper",(0,0,0),[(s*.17,2.733,.1),(s*.398,2.867,.038),
                 (s*.751,3.492,.236),(s*1.341,3.417,.133),(s*1.672,3.68,.036),
                 (s*2.354,3.744,.016),(s*2.331,3.438,.018),
                 (s*2.341,3.185,.018),(s*2.087,3.209,.018),(s*2.096,3.359,.018)],
                 .079,10,cubic=10,end_radius=.029),
            line("gilt",(0,0,0),[(s*1.212,3.368,.148),(s*1.903,3.568,.092),
                 (s*1.493,4.035,.152),(s*1.091,4.152,.152)],.036,7,cubic=10,end_radius=.009),
            line("calcite",(0,0,0),[(s*.098,2.992,0),(s*.747,3.077,-.111),
                  (s*.64,3.724,-.126),(s*.53,4.036,.016),(s*.41,4.283,-.072),
                  (s*.881,4.437,-.044),(s*.881,4.789,-.011)],.14,10,cubic=10,end_radius=.018),
            line("copper",(0,0,0),[(s*.589,3.665,.036),(s*.916,3.935,.016),
                  (s*.943,4.077,.012),(s*1.283,4.377,0)],.076,9,cubic=10,end_radius=.016),
            carving.pear((s*.986,3.641,-.038),"sconce",.361,(0,0,-13*s)),
            turn("gilt",(s*2.104,3.351,.018),[(.048,-.068),(.051,.047),(.031,.158)],8),
            group((s*2.107,1.828,.018),cage(),s*12),
            group((s*1.283,3.439,.016),[torc("gilt",(0,0,0),.169,.022,
                  rotate=(0,0,s*-27))]),
        ]
        for i,(x,y,a,l) in enumerate(((.515,4.147,16,.545),(.7,4.381,-42,.421),
                        (.786,3.781,-61,.428),(.354,3.112,-11,.414),
                        (1.138,4.201,7,.329),(1.593,3.705,-37,.553),
                        (1.899,3.81,-79,.456),(1.863,3.756,-112,.417),
                        (1.961,3.888,-36,.403),(1.097,3.209,-137,.328))):
            p.append(carving.leaf("gilt" if i%4==0 else "copper",
                                  (s*x,y,.019),l,.998*s*a,.172))
    return p


def balance(t, y):
    side = (DESK["near"]+DESK["far"])/2
    z = APPROACH+side
    t.mark("bench",(0,y,APPROACH))
    t.geometry("altar",basin()+scale(),at=(0,y,ALTAR))
    t.geometry("desk",field_table(),at=(0,y,z))
    for angle in (0,45):
        t.box((0,y+.513,ALTAR),(2.121,1.117,2.121),yaw=angle)
    t.box((0,y+2.436,ALTAR),(.511,3.491,.521),"wood")
    t.box((0,y+.41,z),(1.589,.812,.654),"wood")
    t.light((-.556,y+1.168,z+.109),(1,.64,.325),9134,3.463)
    for s, name in ((-1,"wax"),(1,"press")):
        x = s*2.107
        t.box((x,y+2.171,ALTAR),(.495,.875,.486),"metal")
        at = (x,y+1.894,ALTAR+.018)
        # Raise this from below the floor as the wing is completed.
        buried = (x,y-6,at[2])
        root = t.hook(buried)
        t.mark(name+"_scale",at,body=root,depth=buried[1])
        t.geometry(name+"gem",[
            carving.pear((0,0,0),"sconce",.673,(0,0,0),20),
            torc("gilt",(0,.19,0),.227,.012),
        ],at=buried,parent=root)
        t.light((s*.962,y+3.848,ALTAR+.103),(1,.678,.317),17332,6.53)
        t.light((x,y-6,ALTAR+.018),(1,.58,.21),22361,5.118,name+"_light")
