"""What still comes out of the Winter Press, and what the household left behind."""

from math import cos, sin, tau, radians, atan2, degrees
from random import Random

from mill.stock import annulus, bolt, brace
from . import carving, objects
from .mason import along, block, group, line, piece, turn, radial


def vat(rng,scale,full=False,split=False):
    """Band iron, staves with battered lips, and pears in their mash."""
    count = 18
    spread = .449*scale
    height = .941*scale
    gauge = .148*scale
    rad = spread-.041
    parts = [turn("oak",(0,0,0),[(rad,.019),(rad,.146)],count,smooth=False),
             turn("sap",(0,.053,0),[(rad,0),(rad,(.849 if full else .202)*height)],26),
             turn("shade",(0,0,0),[(spread,.068),(spread,.153),(.454*scale,height*.711),
                                   (spread,height*.891)],18,smooth=False)]
    for i in range(count):
        lip = height+rng.uniform(-.021,.021)
        if split and 7<=i<=9:
            lip *= rng.uniform(.893,.942)
        parts.append(group((0,0,0),[
            block("oak",(0,lip/2,spread-.012),(gauge,lip,.059*scale),.011,.86),
            bolt((0,height*.152,spread+.035),.02),
            bolt((0,height*.815,spread+.035),.016,material="copper")],
            360*i/count+rng.uniform(-.399,.399)))
    for i,v in enumerate((.154,.813)):
        parts.append(annulus("iron",height*v,spread+.004,spread+.039,.077*scale,count=28))
        parts.append(annulus("copper",height*v+.029,spread+.024,spread+.041,.015,count=28))
    for s in (-1,1):
        parts += [
            block("iron",(.451*scale*s,.735*height,0),(.059,.212,.157),.012),
            objects.torc("iron",(.466*scale*s,.632*height,0),.074,.015,
                         count=13,sides=5,rotate=(0,0,90)),
        ]
    if full:
        for i in range(24):
            a = i*2.399
            r = rad*(i/25)**.5
            parts += [carving.pear((r*sin(a),height*(.974+(.084-.108*r/rad)),r*cos(a)),
                      rng.choice(("sap","russet","russet","rope")),.19*scale,
                      (rng.uniform(22,129),rng.uniform(-155,155),0),8)]
    else:
        bar = rad**2
        for i in range(-2,3):
            u = i*rad*.389
            width = 2*(bar-u*u)**.5
            parts += [block("oak",(0,height*.923,u),(width,.059,rad*.391),.008,.51)]
        parts.append(block("oak",(.043,height*.965,0),(.105,.037,rad*1.67),.008,.58))
    return parts


def spill(rng,radius,n):
    # Glossy tongues of syrup spreading across adjacent flags.
    parts = []
    for i in range(n):
        d = radius*rng.uniform(.09,1)
        a = rng.uniform(-.44,1.174) if i<4 else rng.uniform(0,tau)
        r = rng.uniform(.464,.984)*min(.431,radius-d+.086)
        parts.append(piece("orb","sap",(d*sin(a),-.004,d*cos(a)),radius=r,
                           height=rng.uniform(.019,.028),segments=10,latitudes=4))
    return parts


def hoist(t,x,y,z):
    # The north-west corner, open towards the press.
    rng = Random(85982)
    sprig = spill(rng,1.281,14)
    for i in range(13):
        a,b = rng.uniform(-.488,2.673),rng.uniform(.734,1.986)
        if .473<a<1.594 and b<1.157:
            b+=.5
        sprig.append(carving.pear((a,.04,b),rng.choice(("sap","russet")),.161,
                          (rng.uniform(27,98),rng.uniform(-170,170),rng.uniform(-41,64)),sides=8))
    sprig += [group((0,0,0),vat(rng,1.29,True,True),-173),
              group((1.217,0,.033),vat(rng,1.04,True),-23),
              group((2.124,0,-.153),vat(rng,.783),-44)]
    # Discarded staves are down by the spill, out of the intact casks.
    for i in range(6):
        sprig.append(block("oak",(2.177,i*.011+.033,.941+i*.103),
            (1.491+i*.161,.052,.169),.014,.89,rotate=(2,-13+4*i,.79)))
    eave = []
    for s in (-1,1):
        u = 1.174*s
        eave += [block("oak",(u,1.976,0),(.18,3.98,.202),.021),
                 block("iron",(u,3.844,0),(.231,.224,.247),.012),
                 brace("oak",(u,3.179,0),(.421*s,3.959,0),.138,.144),
                 turn("basalt",(u,0,0),[(.212,0),(.196,.16),(.161,.234),(.169,.429)],8),
                 bolt((u,3.844,.131),.046,material="copper")]
    eave += [block("oak",(0,3.921,-.073),(2.866,.229,.233),.023,.681),
             line("iron",(0,0,0),[(0,3.331,.089),(0,3.907,.113),(0,3.927,-.138),
                  (0,3.328,-.189)],.031,6),
             turn("oak",(0,3.436,0),[(.217,-.113),(.206,-.08),(.153,-.046),
                    (.153,.054),(.216,.084),(.213,.121)],19,rotate=(90,0,0)),
             bolt((0,3.436,.132),.039,material="gilt")]
    for s in (-1,1):
        eave += [line("rope",(0,0,0),[(s*.172,3.426,0),(s*.152,1.553,.448),
                 (s*.475,1.392,.734),(s*.464,.346,.852)],.017,6)]
    t.geometry("pomace",sprig+[group((1.211,0,-.806),eave)],at=(x,y,z))
    t.box((x+1.018,y+.644,z),(3.251,1.288,1.227),"wood")


def siphon(t,x,y,z):
    twist = Random(331)
    barrels = [
        group((0,0,0),vat(twist,1.458),-16),
        group((-1.221,0,.042),vat(twist,1.071),-91),
        group((-.174,0,1.318),vat(twist,1.368,True),117),
    ]
    for s in (-1,1):
        barrels += [
            line("copper",(s*.131,0,0),[(.381,6.148,-.196),(.381,4.217,-.196),
             (.319,3.613,.063),(.289,3.224,1.119),(.122,2.838,1.196),
             (-.123,2.243,1.211),(-.123,1.937,1.211)],.074,9,cubic=9),
            turn("iron",(-.123+s*.131,1.938,1.211),[(.104,-.041),(.101,.051),(.081,.102)],10),
            turn("sap",(-.123+s*.131,1.893,1.211),[(.006,-.193),(.019,-.162),
                 (.008,-.146),(.005,-.05),(.022,.016)],7),
        ]
    for i in range(6):
        barrels.append(turn("iron",(.373,4.326+i*.311,-.194),
                       [(.232,0),(.239,.031),(.224,.077)],9))
    barrels += [line("iron",(0,0,0),[(.469,4.542,-.527),(.322,4.524,-.253),
                (.277,4.453,.054)],.061,6)]
    t.geometry("siphon",barrels,at=(x,y,z))
    t.box((x-.343,y+.701,z),(2.269,1.402,1.403),"wood")
    t.box((x-.168,y+.711,z+1.318),(1.256,1.422,1.278),"wood")


def lay(t,x,y,z,width,length):
    hoist(t,x-width/2+1.331,y,z-length/2+1.251)
    siphon(t,x+width/2-1.304,y,z-length/2+1.329)
    pieces = []
    rng = Random(134)
    # The grate lies below the turning arm. The threads point back to the
    # well, under the sloping metal tongue on the bed of the screw.
    for a in (28,109,245):
        grate = [
            block("shade",(0,.008,3.361),(.454,.024,2.386),.008),
            block("iron",(0,.029,2.244),(.404,.024,.044),.008,repeat=along(23,z=.102)),
            block("copper",(-.219,.024,3.361),(.047,.031,2.398),.012,repeat=along(2,.438)),
            bolt((-.219,.041,2.224),.017,angle=(0,0,0)),
        ]
        for j in range(15):
            b = rng.uniform(-.529,.646)
            h = rng.uniform(1.71,4.445)
            grate.append(piece("orb","sap",(b,.004,h),radius=rng.uniform(.041,.168),
                               height=rng.uniform(.01,.024),segments=8,latitudes=4))
        pieces.append(group((0,0,0),grate,a))
    t.geometry("oildrain",pieces,at=(x,y,z))
