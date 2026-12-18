"""An original tidal bell drawn as five rigid groups in the architecture vocabulary."""
from math import cos, degrees, pi, sin, sqrt, tau

from .dimensions import BALL, DROP, LENGTH, PIN, SECTION, SHAFT, SIDES, WHEEL, WHEEL_X


class Part:
    def __init__(self):
        self.items = []

    def cut(self, op, name, metal, at=(0,0,0), rot=(0,0,0), **params):
        self.items.append(dict(name=name, op=op, material=metal, at=at, rotate=rot, **params))

    def block(self, name, metal, at, size, bevel=.006, rot=(0,0,0)):
        self.cut("block", name, metal, at, rot, size=size, bevel=bevel, wear=.37)

    def bar(self, name, metal, path, r, sides=6, **params):
        self.cut("rail", name, metal, path=path, radius=r, sides=sides, **params)

    def rim(self, name, metal, at, orbit, r, rot=(0,0,0), segments=24, sides=6, **params):
        self.cut("rim", name, metal, at, rot, radius=r, sides=sides, orbit=orbit,
                 segments=segments, **params)

    def lathe(self, name, metal, at, profile, sides=12, rot=(0,0,0), **params):
        self.cut("lathe", name, metal, at, rot, profile=profile, sides=sides, **params)

    def gem(self, name, metal, at, radius, height=None, n=10):
        self.cut("orb", name, metal, at, radius=radius, height=height, segments=n, latitudes=n//2)


def cantilevers():
    p = Part()
    for side, s in (("l",-1), ("r",1)):
        x = s*1.318
        # The tails enter the masonry, with an iron cramp over each seat.
        p.block(side+"_post", "oak", (x,-.734,-1.858), (.316,2.369,.298), .027)
        p.block(side+"_seat", "oak", (x,-.317,-.59), (.271,.272,2.719), .024)
        p.block(side+"_knee", "oak", (x,-1.003,-.987), (.187,.188,2.02), .016, (-41.1,0,0))
        p.block(side+"_plate", "iron", (x,-.161,.036), (.342,.098,.647), .013)
        p.block(side+"_shoe", "iron", (x,-.306,.565), (.31,.324,.131), .01)
        p.block(side+"_heel", "gold", (x,-.303,.614), (.315,.33,.041))
        p.block(side+"_face", "iron", (x,-.314,.774), (.239,.251,.061), .009)
        p.rim(side+"_circlet","gold",(x,-.31,.805),.078,.009,segments=16)
        p.cut("foil", side+"_sign","gold",(x,-.31,.813),outer=.061,lobes=4,
              radius=.008,sides=5,segments=4)
        p.gem(side+"_stud","green",(x,-.31,.81),.027)
        for i, z in enumerate((-1.524,-.519,.241)):
            p.block(side+"_strap"+str(i),"iron",(x,-.317,z),(.297,.309,.122),.009)
            p.bar(side+"_bolt"+str(i),"gold",[(x-.167,-.319,z),(x+.167,-.319,z)],.028)
        p.cut("rail", side+"_arch", "iron",
              path=[(x,-1.793,-1.7),(x,-.619,-1.48),(x,-.575,-.53),(x,-.455,.38)],
              profile=[(-.046,-.036),(.046,-.036),(.046,.036),(-.046,.036)], cubic=12)
        p.bar(side+"_vine","gold",[(x+s*.051,-1.793,-1.68),(x+s*.051,-.619,-1.46),
                                    (x+s*.051,-.573,-.52),(x+s*.051,-.449,.39)],.012,cubic=12)
        for i, y in enumerate((-1.705, .322)):
            p.block(side+"_fitting"+str(i), "iron", (x,y,-1.857), (.369,.191,.351), .018)
            p.lathe(side+"_peg"+str(i), "gold", (x,y,-1.701),
                    [(.056,0),(.056,.067),(.041,.078)], 8, (90,0,0), smooth=False)
        # Trunnion caps, fixed around the turning shaft.
        p.lathe(side+"_saddle","iron",(x,0,0),[(.151,-.123),(.164,-.114),(.166,-.077),
                (.154,-.056),(.154,.056),(.166,.077),(.166,.114),(.151,.123)],24,(0,0,90))
        for i in (-1,1):
            suffix = side+("_a" if i<0 else "_b")
            p.rim(suffix+"_race", "gold", (x+i*.124,0,0), .119,.016,(0,90,0))
            p.lathe(suffix+"_pin", "iron", (x,-.217,.211*i),
                    [(.035,0),(.035,.156),(.048,.159),(.048,.186)], 8)
            p.block(suffix+"_nut", "gold", (x,-.064,.211*i), (.087,.045,.086), .006)
        # A check strap hangs clear of the tilted stock.
        p.bar(side+"_cap", "iron", [(x,-.152,-.211),(x,.263,-.212),
                                   (x,.263,.212),(x,-.152,.211)],.025,8,cubic=12)
        p.rim(side+"_loop", "gold", (x,-.507,.586), .067,.014,segments=16)
        p.cut("chain", side+"_links","iron",(x,-.632,.584),(0,0,-90),
              span=.237,sag=.01,links=4,gauge=.007,sides=5)
        p.lathe(side+"_weight","gold",(x,-.967,.587),
                [(0.,0),(.046,.054),(.059,.102),(.042,.166),(.018,.19),(.018,.225)],10)
    # A quiet, fixed curve seats the free end in the pulley groove.
    wrap = []
    for i in range(39):
        r = WHEEL-.055*max(0., (i-31)/7)**2
        wrap.append((WHEEL_X,r*sin(i*pi/32),r*cos(i*pi/32)))
    p.bar("winding","hemp",wrap,.023,8)
    return p


def yoke(p):
    p.block("stock","oak",(0,.013,0),(2.302,.342,.314),.032)
    p.block("shoe","iron",(0,-.157,0),(1.618,.048,.337),.007)
    p.block("spine","iron",(0,.184,0),(1.774,.079,.311),.009)
    p.bar("axle","iron",[(-1.532,0,0),(1.797,0,0)],.088,20)
    for i, x in enumerate((-1.076,-.891,-.444,-.269,.269,.444,.891,1.076)):
        n = f"binding_{i}"
        p.block(n,"iron",(x,.012,0),(.097,.405,.351),.009)
        p.block(n+"_reed","gold",(x-.026,.012,0),(.014,.411,.356),.003)
        p.lathe(n+"_bolt","gold",(x,.191,0),[(.026,0),(.026,.05),(.038,.05),(.038,.079)],
                6, smooth=False)
        p.bar(n+"_pin","gold",[(x,0,-.195),(x,0,.195)],.034,8)
    for i in range(6):
        a = i*tau/6
        chain = [(0.064,-.401),(.037,-.33),(.058,-.256),(.133,-.231),
                 (.212,-.246),(.253,-.307),(.243,-.407)]
        p.bar(f"canon_{i}", "bronze", [(r*cos(a),y,r*sin(a)) for r,y in chain],
              .035, 8, cubic=6)
    p.lathe("crown", "iron", (0,0,0),[(.106,-.389),(.091,-.36),(.058,-.326),
            (.058,-.225),(.114,-.208),(.118,-.159)], 16)
    p.bar("key", "iron", [(-.361,-.272,0),(.361,-.272,0)], .039,12)
    for i,x in enumerate((-.344,.344)):
        p.block(f"tenon_{i}", "iron", (x,-.208,0), (.073,.263,.127),.009)
        p.bar(f"lock_{i}", "gold", [(x,-.271,-.078),(x,-.271,.078)], .032,8)
    p.block("nameplate","bronze",(0,.017,.155),(.438,.221,.051),.015)
    p.rim("roundel", "gold", (0,.018,.185),.089,.009,segments=24)
    p.cut("foil","drop","gold",(0,.018,.185),outer=.071,lobes=5,radius=.008,sides=6,segments=5)
    p.gem("pearl","green",(0,.018,.183),.038,.052,12)
    for i,x in enumerate((-.162,.162)):
        p.gem(f"cap_{i}","gold",(x,.017,.184),.024)
    for i, x in enumerate((-.081,.081)):
        p.block(f"clevis_{i}","iron",(x,-PIN+.052,0),(.044,.158,.131),.012)
        p.rim(f"bush_{i}","gold",(x-.025 if i else x+.025,-PIN,0),
              .042,.008,(0,90,0),16,5)
    p.bar("staple", "gold", [(-.11,-PIN,0),(.11,-PIN,0)], .036,12)


def winding_wheel(p):
    x = WHEEL_X
    p.rim("hoop","oak",(x,0,0),WHEEL-.065,.046,(0,90,0),56,8)
    for i,s in enumerate((-1,1)):
        p.rim(f"tire_{i}","steel",(x+s*.041,0,0),WHEEL-.035,.027,(0,90,0),64,8)
        p.rim(f"wire_{i}","gold",(x+s*.066,0,0),WHEEL-.036,.006,(0,90,0),56,5)
    for i in range(10):
        a = i*tau/10
        p.block(f"spoke_{i}", "oak", (x,.29*cos(a),.29*sin(a)), (.059,.407,.054),
                .006,(degrees(a),0,0))
        p.bar(f"wheel_pin_{i}", "gold",
              [(x+s*.074,.496*cos(a),.496*sin(a)) for s in (-1,1)], .017)
    p.lathe("hub","iron",(x,0,0),[(.099,-.145),(.113,-.136),(.123,-.108),(.132,-.063),
            (.148,-.055),(.148,.055),(.119,.069),(.113,.118),(.089,.136)],24,(0,0,90))
    p.rim("hub_ring","gold",(x+.126,0,0),.099,.013,(0,90,0))
    p.lathe("hub_pin","gold",(x+.135,0,0),[(.071,0),(.071,.04),(.042,.058)],8,
            (0,0,-90),smooth=False)

def rim_radius(y):
    # Evaluate a stamp on the outside of the mould. At a reed with
    # multiple radii the relief rides the highest point.
    return max(a+(b-a)*(y-h)/(k-h)
               for (a,h), (b,k) in zip(SECTION, SECTION[1:]) if h <= y <= k and k > h)


def stamp(arc, y, height=.006):
    return polar(arc, y, rim_radius(y)+height)


def polar(arc, y, r):
    return (r*sin(arc),y,r*cos(arc))


def scrolls(p):
    # The lower chain of waves is cut as pairs of tapered scrolls. A
    # smaller returning snout crosses the main curl above each breaker.
    for i in range(18):
        a = i*tau/18
        outer = [(a-.181,-1.469), (a-.06,-1.469), (a-.03,-1.393),
                 (a+.083,-1.398), (a+.182,-1.41), (a+.131,-1.459),
                 (a+.079,-1.438)]
        p.bar(f"breaker_{i}","gold",[stamp(t,y,.01) for t,y in outer],.011,
              5, cubic=6, end_radius=.006)
        p.gem(f"foam_{i}", "green", stamp(a-.109,-1.408,.008), .015,.021,8)
    for i in range(16):
        a = i*tau/16
        p.bar(f"chain_{i}", "gold",[stamp(a+s,-.631+.019*sin(s*32),.004)
              for s in ((j-3)*tau/96 for j in range(7))], .009,5)
        p.gem(f"bead_{i}", "gold", stamp(a,-.632,.007), .019, .026,8)
    for i in range(8):
        a = (i+.5)*tau/8
        p.bar(f"reed_{i}", "gold", [stamp(a,y,.004)
              for y in (-.708,-.73,-.758,-.801,-.835)], .021,6,end_radius=.002)
    for i in range(32):
        a = (i+.5)*tau/32
        p.gem(f"punch_{i}","bronze", stamp(a,-1.557,.005), .011,.014,8)
    # A continuous polished line around the lower striking edge.
    for i,(r,y) in enumerate(((.799,-1.535),(.818,-1.575),(.728,-1.612),(.652,-1.539))):
        p.rim(f"lip_{i}", "gold" if i != 3 else "bronze", (0,y,0),r,.006,(90,0,0),72,5)


def figure(p, crest, main):
    # A split-beard mask modelled directly against the curved mould.
    # A second, smaller device faces the wall on the return swing.
    n = "flood" if main else "ebb"
    def point(dx, y, z):
        return stamp(crest+dx/.457,y,z)

    def wire(label, metal, shape, r, depth, tip=None, count=6):
        params = dict(cubic=count)
        if tip:
            params["end_radius"] = tip
        def offset(dx,y):
            # Taper the strike of the relief die into the mould outside
            # the mask. Keep the end of each curl attached to the casting.
            fade = max(0.,1-(dx/.186)**2-((y+.953)/.211)**2)
            return min(depth,.002+.117*sqrt(fade))
        p.bar(n+"_"+label, metal, [point(dx,y,offset(dx,y)) for dx,y in shape],r,8,**params)

    if not main:
        wire("crescent","gold",[(-.128,-.82),(-.17,-1.21),(.17,-1.21),(.128,-.82)],
             .031,.019,.008,18)
        p.gem(n+"_moon","green",point(0,-.896,.005),.052,.074,14)
        return
    # Turn flattened bosses towards +Z. Their back surfaces stay well
    # outside the hollow even where the shoulder is only 8 cm thick.
    for name,y,lift,r,h in (("face",-.957,.008,.163,.043),
                            ("brow",-.918,.041,.119,.06),
                            ("chin",-1.024,.033,.091,.054)):
        p.cut("orb", name, "bronze",point(0,y,lift),(90,0,0),
              radius=r,height=h,segments=28,latitudes=14)
    # A thin cast rim supports the enamel teardrop and frames the brows.
    p.rim("crown_bezel","gold",point(0,-.836,.074),.036,.009,segments=24)
    p.gem("crown_seat","bronze",point(0,-.837,.057),.039,.061,14)
    p.rim("beard_bezel","gold",point(0,-1.103,.04),.028,.007,segments=18)
    p.gem("beard_seat","bronze",point(0,-1.103,.021),.033,.043,12)
    p.gem("shark","gold",point(0,-.965,.083),.032,.087,12)
    p.gem("nose","gold",point(0,-1.024,.078),.049,.033,12)
    p.gem("tears","green",point(0,-1.102,.045),.024,.033,12)
    p.gem("forehead","green",point(0,-.843,.089),.028,.051,12)
    for s, side in ((1,"sun"),(-1,"moon")):
        def curve(label, metal, shape, radius, depth, tip=None, steps=6):
            wire(label+"_"+side, metal, [(s*x,y) for x,y in shape],radius,depth,tip,steps)
        p.gem("eye_"+side,"green",point(.053*s,-.942,.083),.026,.018,12)
        p.gem("pupil_"+side,"gold",point(.053*s,-.943,.104),.009,.013,8)
        curve("furrow","gold",[(.002,-.941),(.055,-.899),(.081,-.916),(.127,-.892)],
              .021,.099,.009,7)
        curve("socket","gold",[(.023,-.94),(.055,-.976),(.074,-.968),(.096,-.927)],
              .008,.088,.005)
        curve("fin","bronze",[(.048,-.99),(.129,-.964),(.163,-.887),(.213,-.888)],
              .036,.056,.003)
        curve("horn","gold",[(.024,-.855),(.063,-.759),(.196,-.847),(.222,-.73)],
              .028,.047,.003,8)
        curve("hornbase","bronze",[(.028,-.883),(.079,-.776),(.236,-.894),(.242,-.754)],
              .033,.027,.002,8)
        curve("lip","gold",[(.001,-1.056),(.056,-1.043),(.073,-1.096),(.121,-1.052)],
              .011,.08,.005)
        curve("mustache","bronze",[(.025,-1.033),(.151,-1.005),(.126,-1.167),(.205,-1.128),
                                   (.234,-1.114),(.213,-1.062),(.19,-1.091)],.024,.054,.005)
        curve("cheek","gold",[(.054,-.995),(.195,-.992),(.167,-.927),(.274,-.909)],.014,.038,.004)
        for k in range(3):
            off = .028*k
            curve("beard"+str(k), "gold" if k==1 else "bronze",
                  [(.019+off,-1.065),(.029+off,-1.119),(.138+off,-1.141),(.044+off,-1.196)],
                  .014,.044-.008*k,.003)
        for k in range(3):
            h = .033*k
            curve("wake"+str(k), "bronze" if k==1 else "gold",
                  [(.262,-.949-h),(.381,-.915-h),(.487,-1.111-h),(.571,-1.014-h)],
                  .011,.011,.003,9)
            p.gem("drop_"+side+str(k),"green",point((.308+.081*k)*s,-.896+.02*k,.004),
                  .012,.022,8)


def moving_bell():
    p = Part()
    p.lathe("mould", "cast", (0,0,0), SECTION, SIDES, turns=1)
    scrolls(p)
    figure(p, 0., True)
    figure(p, pi, False)
    yoke(p)
    winding_wheel(p)
    return p


def hammer():
    p = Part()
    p.rim("swivel","iron",(0,0,0),.057,.018,(0,90,0),18)
    p.lathe("rod","iron",(0,0,0),[(.04,-LENGTH),(.039,-LENGTH+.148),(.047,-LENGTH+.157),
            (.047,-LENGTH+.181),(SHAFT,-LENGTH+.203),(SHAFT,-.124),(.041,-.105),(.041,-.061)],
            14,flutes=4,groove=.11)
    p.lathe("flight","iron",(0,-LENGTH,0),[(.028,-.321),(.036,-.311),(.036,-.297),
            (.03,-.289),(.041,-.127),(.056,-.099),(.055,-.058)],14)
    p.gem("ball","steel",(0,-LENGTH,0),BALL,n=48)
    p.rim("wear","gold",(0,-LENGTH+.167,0),.047,.005,(90,0,0),24)
    p.rim("flight_end","gold",(0,-LENGTH-.318,0),.035,.007,(90,0,0),14,5)
    return p


def braid():
    p = Part()
    # Spans are modelled along local −Z. The grip takes the same end slide.
    p.bar("core","hemp",[(0,0,0),(0,0,-1)], .019)
    for j in range(3):
        path = []
        for i in range(193):
            a = tau*(i/8+j/3)
            path.append((.017*cos(a),.017*sin(a),-i/192))
        p.bar(f"strand_{j}", "hemp" if j else "wax", path, .009, 5)
    return p


def handle():
    p = Part()
    p.lathe("oak","oak",(0,0,0),[(.037,-.162),(.042,-.138),(.032,-.122),
            (.032,.12),(.039,.126),(.038,.157),(.025,.176)],18)
    for i in range(2):
        s = 2*i-1
        p.rim(f"cap_{i}","gold",(0,.14*s,0),.039,.009,(90,0,0),20)
        p.rim(f"stop_{i}","iron",(0,.162*s,0),.031,.011,(90,0,0),18)
    p.rim("grip","bronze",(0,-.227,0),.079,.016,(0,0,0),40,12)
    p.rim("incision","gold",(0,-.227,.015),.079,.0027,segments=40,sides=5)
    # Both cut ends tuck into the ferrules instead of stopping in mid-turn.
    path = []
    for i in range(289):
        r = .017+.015*min(1.,i/13,(288-i)/13)
        path.append((r*sin(tau*i/16), .254*i/288-.127, r*cos(tau*i/16)))
    p.bar("whipping", "wax",path,.0078,8)
    for i,y in enumerate((-.119,.118)):
        p.rim(f"bound_{i}", "wax",(0,y,0),.035,.006,(90,0,0),32)
        p.rim(f"closure_{i}", "gold",(0,y,0),.041,.0025,(90,0,0),32,5)
    for i in range(5):
        a = i*tau/5
        p.bar(f"strand_{i}", "wax" if i%2 else "hemp",[(.022*cos(a),-.141,.022*sin(a)),
              (.032*cos(a),-.169,.03*sin(a)),(.053*cos(a),-.216,.073*sin(a)),
              (.061*cos(a+.42),-.344+.021*i,.048*sin(a))],.005,6,cubic=11,end_radius=.0017)
    return p

def materials():
    def metal(slot, base, patina, roughness, wear, span=.72):
        return dict(slot=slot, kind="metal", span=span, resolution=512,
                    base=base, patina=patina, roughness=roughness, wear=wear, depth=.0017)
    return dict(
        iron=metal(0, "796c66", "26302f", .439, .72),
        steel=metal(8, "ad9e8b", "5c5148", .327, .48, .57),
        gold=metal(1, "e6ad58", "477268", .316, .31, .45),
        bronze=metal(2, "c08049", "376c62", .35, .59, .54),
        cast=metal(3, "aa714a", "347269", .368, .79, .84),
        oak=dict(slot=4, kind="timber", span=.736, base="99633a", patina="352821",
                 wear=.56, roughness=.633, resolution=256, depth=.0024),
        green=dict(slot=5, kind="enamel", span=.19, base="2a8b81", patina="277677",
                   roughness=.179, wear=.28, resolution=128, depth=.00054),
        hemp=dict(slot=6, kind="timber", span=.27, base="bb8d53", patina="593b22",
                  roughness=.764, wear=.79, resolution=128, depth=.0013),
        wax=dict(slot=7, kind="timber", span=.22, base="9d3932", patina="4d2427",
                 roughness=.474, wear=.619, resolution=128, depth=.00084),
    )


def drawing(anchor, base, seed):
    groups = []
    for i, (name, make) in enumerate((
        ("frame", cantilevers), ("shell", moving_bell), ("clapper", hammer),
        ("line", braid), ("grip", handle)
    )):
        groups.append(dict(name=name, id=base+160*i, material="iron", at=anchor, items=make().items))
    return dict(name="belfry", seed=seed, version=1, budget=100_000, materials=materials(),
                assemblies=groups)
