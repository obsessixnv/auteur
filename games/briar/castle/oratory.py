"""An open oratory above the mill. The graft for the iron scale rests here."""

from math import cos, sin, tau
from random import Random

from . import ascent, carving, cistern, crown, figures, graft, method, objects, precinct, winter
from .mason import along, block, bond, cap, group, line, piece, radial, turn

X, Y = winter.X, ascent.HIGH
SOUTH = ascent.TOP-ascent.SIDE/2
NORTH = -52.786
WEST, EAST = ascent.RIVER, winter.E
WIDTH = EAST-WEST
ARCH = 7.436
RITUAL = (X, Y, NORTH+3.263)
CELL = (X+objects.GRAFT["at"][0], Y, RITUAL[2]+objects.GRAFT["at"][2])
COAL = (1,.462,.137)
PARCHMENT = (1,.823,.488)


def cup():
    # A shallow vessel on a fluted stem, pin held in a bed of wax.
    # The stem is set back. A hollow between the arms leaves room for
    # the Grafter's left boot when kneeling at the edge of the vessel.
    parts = [
        turn("plinth",(0,0,-.309),[(.34,-.03),(.349,.084),(.311,.108),
             (.31,.159),(.297,.182),(.24,.194),(.183,.382),(.188,.531),
             (.213,.58),(.206,.607),(.136,.622)],48,flutes=12,groove=.11),
        turn("copper",(0,.121,-.309),[(.293,0),(.337,.023),(.341,.058),(.288,.072)],12),
        turn("gilt",(0,.565,-.309),[(.208,0),(.227,.018),(.228,.041)],16),
        line("copper",(0,.589,-.317),[(0,0,0),(0,.053,.092),
              (0,.056,.266),(0,.116,.318)],.083,12,cubic=9,end_radius=.059),
        turn("iron",(0,.704,0),[(.112,-.039),(.199,.016),(.251,.078),
            (.258,.108),(.24,.123),(.216,.11),(.16,.075),(.043,.06)],28),
        turn("wax",(0,.788,0),[(.196,-.009),(.207,.002),(.184,.009),(.014,.028)],24),
        objects.torc("gilt",(0,.815,0),.253,.011,count=38),
        objects.torc("gilt",(0,.729,0),.231,.018,count=28),
    ]
    for i in range(9):
        a = i*tau/9
        y = .816
        d = .051+.041*(1+sin(a*14))
        parts += [
            line("wax",(0,y,0),[(cos(a)*r,h,sin(a)*r) for r,h in
                  ((.14,-.014),(.225,.021),(.272,.034),(.269,-d*.46),(.261,-d*.65),(.248,-d*.89),(.244,-d))],
                 .009,6,cubic=8,end_radius=.006),
            carving.pear((cos(a)*.244,y-d-.012,sin(a)*.244),"wax",.029,sides=8)]
        if i%3==0:
            parts.extend([
                group((0,0,0),[line("gilt",(0,.821,0),[(0,0,.083),
                    (0,.013,.069),(.011,.026,.038),(.007,.06,.025)],.006,6),
                    carving.leaf("gilt",(.015,.844,.069),.071,-31,.16)],i*40)])
    return parts


def altar(t, name, centre, foot):
    """Use the actual hand target to set the height and seat of the fruit."""
    x,y,z = centre
    seed = (x,foot[1]+objects.GRAFT["at"][1],z)
    root = t.hook(seed,name,foot=foot)
    t.geometry(name+"bud",graft.pear("ember"),at=seed,parent=root)
    t.light((x,seed[1]+.127,z+.109),COAL,1237,1.773,name+"_glow")
    t.geometry(name+"plinth",cup(),at=centre)
    t.box((x,y+.311,z-.309),(.477,.629,.473))
    t.box((x,y+.728,z-.064),(.342,.202,.298),"metal")
    t.light((x+.538,y+1.846,z-.714),PARCHMENT,9861,5.336)
    t.light((x-.626,y+.726,z-.227),COAL,4599,3.126)


def apse(t):
    x,y,z = CELL
    altar(t,"east_graft",CELL,RITUAL)
    # A wheel for the dead, with nine bronze pears as its spokes. One
    # hangs back from the rim. It never received a name.
    circle = [objects.torc("iron",(0,0,-.076),1.681,.081,rotate=(90,0,0),count=52),
              objects.torc("copper",(0,0,.039),1.597,.042,rotate=(90,0,0),count=63),
              objects.torc("gilt",(0,0,.042),1.483,.015,rotate=(90,0,0),count=63),
              objects.torc("copper",(0,0,-.011),.82,.044,rotate=(90,0,0)),
              crown.bloom((0,0,.023),.624)]
    for i in range(9):
        q = tau*i/9
        inner=1.309 if i in (0,8) else 1.482
        def spoke(u,v,d=0):
            return (cos(q)*u+sin(q)*v,cos(q)*v-sin(q)*u,d)
        for s in (-1,1):
            circle += [
                line("iron",(0,0,0),[spoke(u*s,v,.012) for u,v in
                     ((0,.817),(.27,.973),(.31,1.301),(.14,1.288),(.114,1.112),
                      (.267,1.081),(.353,1.176),(.521,1.336),(.52,1.453),(.403,1.688))],.029,6,cubic=12),
                line("gilt",(0,0,0),[spoke(u*s,v,.019) for u,v in
                     ((0,.804),(.09,1.003),(.19,1.445),(.369,1.584))],.021,6)]
        circle.append(carving.pear(spoke(0,inner-.354,.042),"gilt" if i else "iron",.286,
                                   angle=(0,0,-40*i),sides=9))
    t.geometry("wheel",circle,at=(x,y+3.139,NORTH+.717))
    t.light((x,y+3.628,NORTH+1.627),COAL,21416,6.192)
    base = [
        block("basalt",(0,.22,.441),(6.375,.449,1.19),.061),
        block("calcite",(0,.515,.458),(6.457,.158,1.241),.021),
        block("copper",(0,.461,.952),(6.478,.084,.331),.014),
        group((.437,.592,.866),figures.vigil(771,14))]
    for s in (-1,1):
        u=2.394*s
        base += [turn("plinth",(u,.585,.349),[(.641,-.141),(.648,.112),(.51,.369),
                 (.39,.451),(.367,.722),(.419,.773),(.424,.877)],8,smooth=False),
                 group((u,1.443,.365),figures.saint(),s*-18),
                 group((u,.592,.911),figures.vigil(814+s,8)),
                 group((1.373*s,.592,.579),figures.vigil(921+s,6))]
    t.geometry("tier",base,at=(x,y,NORTH+.393))
    t.box((x,y+.28,NORTH+.812),(6.572,.637,1.296))
    # A blind niche catches the wheel, two pierced arches show the valley.
    centre = WIDTH-8.81
    method.stone(t,"wheelwall",WEST+4.405,EAST-4.405,NORTH,Y,7.194,
                 core="basalt",skirt=False)
    for i,s in enumerate((-1,1)):
        k="orchard"+str(i)
        u=X+s*(centre/2+2.202)
        method.portal(t,k+"end",(u,Y,NORTH),2.638,4.421,7.194,carved=True)
        method.curb(t,k+"rail",u-1.355,u+1.355,NORTH,Y)
        crownwork = [precinct.taper((0,7.309,0),4.794,1.864),
            turn("courses",(0,0,0),[(.736,-15),(.563,2.371),(.462,6.316),(.67,6.614),
                 (.671,6.757),(.592,6.862),(.744,7.267)],8,smooth=False)]
        t.geometry(k+"crest",crownwork,at=(u-1.843*s,Y,NORTH))
        t.box((u-1.843*s,Y+3.439,NORTH),(.994,7.083,1.049))
    t.geometry("endcrown",[
        block("calcite",(0,7.129,.031),(centre+.524,.387,1.146),.061),
        piece("panel","basalt",(0,7.209,0),points=[(-3.172,0),(3.172,0),(0,3.123)],depth=.674),
        *cap("calcite",(0,7.084,.078),6.866,3.445,1.261,.267),
        carving.relief("gilt",(0,7.62,.365),1.651),
        precinct.taper((0,10.36,.134),1.636,.873),
        piece("arch_rail","nosing",(0,3.023,.464),span=4.275,rise=2.641,offset=.032,radius=.109),
        piece("arch_rail","calcite",(0,3.023,.464),span=4.275,rise=2.641,offset=.256,radius=.096),
    ],at=(X,Y,NORTH))


def field(t):
    method.floor(t,"orchard",WEST,EAST,NORTH,SOUTH,Y,pitch=(1.174,1.132),below=-26.86)
    for i,s in enumerate((-1,1)):
        x = WEST+.106 if s<0 else EAST-.106
        k = "field"+str(i)
        method.curb(t,k+"span",NORTH,SOUTH,x,Y,axis="z",side=-s)
        method.curb(t,k+"near",WEST if s<0 else X+ARCH/2,
                    X-ARCH/2 if s<0 else EAST,SOUTH,Y)
        pillars = [
            group((0,0,0),[
                turn("plinth",(0,0,0),[(.736,-15.31),(.783,.208),(.69,.329),
                     (.693,.556),(.494,.719),(.486,1.251),(.793,1.472),(.784,1.648)],
                     8,smooth=False),
                turn("copper",(0,1.581,0),[(.79,-.014),(.814,.048),(.79,.113)],8),
                turn("courses",(0,1.627,0),[(.542,0),(.441,.184),(.364,.426),
                     (.312,5.148),(.457,5.414),(.438,5.567)],32,flutes=8,groove=.101),
                group((0,5.442,0),carving.capital(.969)),
                turn("plinth",(0,5.409,0),[(.483,-.184),(.431,.314),(.349,1.061),
                     (.39,1.465),(.601,1.639),(.691,1.798)],9,smooth=False),
                precinct.taper((0,7.19,0),3.184,1.42),
            ],repeat=along(4,z=(SOUTH-NORTH)/3))]
        if s < 0:
            pillars.append(group((0,-8,0),cistern.face((SOUTH-NORTH)/3),-90))
        t.geometry(k+"pillars",pillars,at=(x,Y,NORTH))
        for j in range(4):
            z = NORTH+j*(SOUTH-NORTH)/3
            t.box((x,Y+.752,z),(1.392,1.713,1.393))
            t.box((x,Y+4.182,z),(.677,5.462,.688))
            if j<3:
                d = (SOUTH-NORTH)/3
                t.geometry(k+"rib"+str(j),[group((0,0,0),[
                    piece("arch","plinth",(0,0,0),span=d-.462,rise=2.433,thickness=.453,
                          depth=.526,stones=11,bevel=.031,joint=.018),
                    piece("arch_rail","calcite",(0,0,.247),span=d-.462,
                          rise=2.433,offset=.134,radius=.099)],-s*90)],at=(x,Y+5.33,z+d/2))
        t.geometry(k+"pole",[
            turn("plinth",(0,0,0),[(.416,-1.431),(.455,.272),(.401,.352),(.46,.473),
                 (.339,.576),(.288,1.743),(.474,1.94),(.464,2.129)],9,smooth=False),
            group((0,2.112,0),carving.droplight())],at=(X+ARCH/2*s,Y,SOUTH))
        t.box((X+ARCH/2*s,Y+.924,SOUTH),(.761,2.553,.823))
        t.light((X+ARCH/2*s,Y+2.429,SOUTH+.103),PARCHMENT,22817,8.574)


def build(t):
    field(t)
    apse(t)
