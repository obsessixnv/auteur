"""An open cloister with a pruning dial set into the paving.

The Regent and the Grafter start seven metres apart. The pear bough
beyond them is separate from the living fruit carried by the Grafter.
"""

from math import cos, sin, tau

from . import belfry, carving, choirstalls, court, method, toll, winterrose
from .mason import along, block, bond, cap, group, line, opening, piece, turn

Y = court.Y
S = court.NORTH
N = -62.16
X = 10.539
BELFRY = -33.014
GAP = 3.369
DIAL = (0,Y,-41.6)
REGENT = DIAL
PLEDGE = (0,Y,-34.2)
KNOT = (0,Y,-53.6)
JAMB = PLEDGE[2]-.997
COAL = (1,.514,.237)
MOON = (.696,.831,1)


def ring(material, radius, width, n, top, *, lost=()):
    return piece("ring",material,(0,top-.026,0),inner=radius,width=width,
                 depth=.052,stones=n,joint=.006 if width<.075 else .013,
                 rotate=(-90,0,0),bevel=.004 if width<.075 else .008,wear=.837,omit=lost)


def petals(index):
    """Inlaid brass pears that open toward the missing gnomon."""
    parts = []

    def inlay(m, x, z, width, radius, depth, peak):
        # Wide bowl, narrow shoulder. The two sides of the leaf share
        # a point but have different coining on the rim.
        outline = [(0,-1),(.61,-.87),(.94,-.63),(1,-.28),(.83,.16),(.5,.587),
                   (0,1),(-.48,.606),(-.801,.191),(-1,-.266),(-.96,-.603),(-.61,-.897)]
        return piece("panel",m,(x,peak-depth*.5,z),depth=depth,bevel=.0022,
                     points=[(width*u,radius*v) for u,v in outline],rotate=(-90,0,0))

    # One unfinished and two damaged petals still show their dark sockets.
    full = index not in (2,7)
    if full:
        parts.append(inlay("copper",0,2.088,.235,.528,.027,.005))
        if index != 10:
            parts.append(inlay("iron" if index%3 else "basalt",0,2.087,.21,.478,.016,.008))
            parts.append(block("gilt",(0,.007,2.161),(.018,.012,.84),.003))
            for s in (-1,1):
                for i in range(3):
                    if index==4 and i==1 and s>0:
                        continue
                    length = (.098,.134,.137)[i]
                    parts.append(group((s*length*.566,0,1.966+.168*i+s*.031),[
                        inlay("gilt" if i==1 else "copper",0,0,.032,length,.011,.012)
                    ],-s*(29+9*i)))
    # Graduations in the band between the two circles. The outer track
    # preserves the count at places where the central petal is missing.
    for i in range(5):
        if (index*3+i)%19 == 3:
            continue
        length = (.18,.097,.083,.086,.099)[i]
        parts.append(group((0,0,0),[
            block("copper" if i else "gilt",(0,-.003,2.841+length*.5),
                  (.023 if i else .038,.027,length),.004)
        ],i*6))
    for s in (-1,1):
        for i in range(4):
            if (index+7*i+3*s)%13 < 2:
                continue
            z = 4.549+.258*i
            x = s*(.112+.075*i)
            arm = [inlay("iron",0,0,.076,.198,.023,.004),
                   inlay("copper" if i%2 else "gilt",0,0,.052,.168,.017,.007)]
            parts.append(group((x,0,z),arm,-s*(36+7*i)))
    # A missing arm reveals the dowel holes under its two brass heads.
    for s in (-1,1):
        for r in (3.194,5.593):
            cap = "iron" if not full else "gilt"
            parts.append(turn(cap,(s*.084,-.014,r),[(.034,0),(.035,.021),(.023,.026)],8))
    return parts


def sundial(t):
    # The lost gnomon has left a split socket and three sheared bolts.
    # Run the lower joints under every inlay. All raised edges are <14 mm.
    parts = [ring("basalt",.174,.259,16,.003),
             ring("copper",.422,.046,22,.009,lost=(6,)),
             ring("iron",2.728,.083,64,.009),
             ring("gilt",2.828,.018,64,.012,lost=(7,8,22,48,53)),
             ring("basalt",5.768,.393,72,.007,lost=(6,7,43,66)),
             ring("copper",5.742,.044,80,.011,lost=(8,9,10,57)),
             ring("copper",6.145,.042,80,.011,lost=(7,48,49)),
             ring("nosing",8.078,.151,96,.005,lost=(11,12,16,19,32,34,90)),
             ring("slate",8.246,.239,96,.005,lost=(1,3,7,17,18,37,49,82))]
    for j in range(12):
        at = j*30
        stem = [block("copper",(0,.001,4.27),(.032,.024,2.788),.006),
                block("iron",(0,-.006,1.601),(.053,.03,2.107),.009),
                piece("panel","gilt",(0,.011,5.973),depth=.006,
                      points=[(-.182,0),(0,-.117),(.182,0),(0,.117)],
                      rotate=(-90,0,0))]
        for s in (-1,1):
            # Two narrow stems join on the small ring and fork outside it.
            stem += [line("copper",(0,.001,0),[(0,0,.446),(.267*s,0,1.079),
                       (.806*s,0,2.664),(0,0,2.749)],.012,6,cubic=17),
                     line("iron",(0,.001,0),[(.344*s,0,3.686),(.118*s,0,4.901),
                       (1.424*s,0,5.294),(1.481*s,0,5.586)],.011,6,cubic=16)]
        if j in (2,7):
            stem=stem[:1]+stem[3:5]
        for q in range(1,5):
            if (j*7+q)%13==2:
                continue
            stem += [group((0,0,0),[
                block("gilt",(0,.008,5.971),(.025,.011,.104 if q%2 else .197),.0035)
            ],q*6)]
        stem += petals(j)
        parts.append(group((0,0,0),stem,at))
    for j in range(3):
        a=tau*j/3
        parts.append(turn("iron",(.132*sin(a),-.013,.132*cos(a)),
                     [(.034,0),(.033,.019),(.021,.026)],8))
    t.geometry("dial",parts,at=DIAL,receives=True)


def dressing():
    from . import mason
    stocks = mason.masonry()
    # The wet slate in the Lower Root lies under shelter. This course is
    # exposed to hail and frost. Its cut faces hold iron and lime.
    stocks["soaked"] = mason.surface(26,"48464a",.0121,.667,"253337",3.27,
                                    kind="flagstone",wet=.744,wear=.933,res=2048,
                                    parallax=True,deposits=("b9b19b",.715))
    return stocks


def deck(t):
    # The daily walk from the oath to the root, and a pair of well-worn
    # circles where challengers have tried to escape the reach of the shears.
    mid = (S+N)*.5
    def track(r,i):
        a = i*tau/20
        return r*sin(a),mid-DIAL[2]-r*cos(a)
    traffic = [(0,mid-PLEDGE[2]-.82,0,mid-KNOT[2],1.39)]
    for radius in (2.31,5.24):
        for j in range(20):
            traffic.append((*track(radius,j),*track(radius,j+1),1.18))
    t.floor(-X,X,N,S,Y)
    t.geometry("gardenpath",[
        bond("soaked",(0,-.116,0),(X*2,S-N,.228),round((S-N)/.864),19,.019,
             rotate=(-90,0,0),flush=True,joint=.013,wear=.944,variation=.382,
             recess=.004,traffic=traffic,fracture=.382),
        block("basalt",(0,-.5815,0),(X*2-.013,.692,S-N-.013))],
        at=(0,Y,mid),receives=True)
    # The cliff is visible from both bridges and the northern cloister.
    t.geometry("gardenbed",[
        block("courses",(0,-14,0),(X*2,26.4,S-N),.073),
        block("basalt",(0,-.781,0),(X*2+.159,.719,S-N+.018),.061),
        block("plinth",(0,-.434,0),(X*2+.438,.191,S-N+.148),.027)],
        at=(0,Y,(S+N)/2))
    sundial(t)


def throat(t):
    t.mark("pledge",PLEDGE)
    # A low retaining wall on each side keeps the open edge of the
    # comb inside the passage. The bell hangs directly over its sill.
    toll.build(t,(0,Y,JAMB),GAP,4.717)
    for sign,name in [(-1,"ebb"),(1,"flow")]:
        depth=BELFRY-JAMB
        xx=sign*(GAP+.323)
        t.wall(xx-.323,xx+.323,JAMB-.192,BELFRY,Y-.117,Y+1.62)
        t.geometry(name,[bond("basalt",(0,.698,0),(.641,1.417,depth+.381),4,1),
                         *belfry.saddle(depth),
                         block("copper",(0,1.564,0),(.641,.128,depth+.349),.017),
                         *belfry.guide(sign,depth)],
                   at=(xx,Y,(JAMB+BELFRY)/2))
    width = court.WIDTH
    depth = S-BELFRY
    # The old western tower stands inside this return. The court's
    # original grille closes behind the player after the challenge.
    for sign,title in [(-1,"dusk"),(1,"dawn")]:
        a,b = sorted((sign*GAP,sign*X))
        t.wall(a,b,BELFRY,S,Y-.471,Y+5.774)
        u=(a+b)/2
        t.geometry(title+"return",[
            bond("courses",(0,2.957,0),(b-a,5.938,depth-.08),10,7,.021),
            block("plinth",(0,.312,-depth/2), (b-a+.021,.714,.269),.047),
            block("slate",(0,5.992,0),(b-a+.356,.199,depth+.103),.068),
            group((0,0,-depth/2),court.cornice(b-a),180),
            group((0,0,-depth/2-.078),court.frieze(b-a,6.441,.298,8),180),
            belfry.elevation(sign,abs(u),depth),
            belfry.passage(sign,(b-a)/2)
        ],at=(u,Y,(S+BELFRY)/2))
        t.box((sign*(GAP+.405),Y+1.755,BELFRY-.25),(1.3,3.611,1.373))
        t.geometry(title+"post",[
            group((0,0,0),[court.pier(0,0,4.683)],180),
            turn("nosing",(0,4.699,0),[(.688,0),(.683,.227),(.501,.371),
                (.361,1.932),(.453,2.143),(.081,4.36),(.013,4.7)],8,smooth=False),
            *belfry.pier(sign)
        ],at=(sign*(GAP+.411),Y,BELFRY-.256))
        t.wall(*sorted((sign*width/2,sign*GAP)),S-2.072,S-.427,Y-.45,Y+3.696)
        t.geometry(title+"bench",[
            group((0,0,0),[court.pier(0,0,3.428)],-90*sign),
            group((-.422*sign,1.886,-.996),carving.droplight(),-90*sign),
            *belfry.bracket(sign), *belfry.straps(sign)],
            at=((width/2+GAP)/2*sign,Y,S-.986))
        t.light(((width/2-.065)*sign,Y+2.142,S-1.998),COAL,20010,6.131)
    t.geometry("call",[
        piece("arch","basalt",(0,4.683,0),span=2*GAP,rise=3.882,depth=.888,
              thickness=.643,stones=16,key=.06,bevel=.023,wear=.743),
        group((0,4.683,.437),carving.archivolt(2*GAP,3.882)),
        group((0,4.683,-.438),carving.archivolt(2*GAP,3.882,9,False),180),
        piece("arch_rail","gilt",(0,4.683,-.514),span=2*GAP,rise=3.882,
              offset=.337,radius=.027),
        belfry.yoke(JAMB-BELFRY)],at=(0,Y,BELFRY))


def build(t):
    deck(t)
    throat(t)
    for side in (-1,1):
        choirstalls.arcade(t,side,side*X,Y,N,BELFRY)
    winterrose.gallery(t,X,Y,N)
