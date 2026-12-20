"""Iron shoes for the living stock and the old grafting tools."""

from math import atan2, cos, degrees, sin, tau
from random import Random

from .mason import block, bond, group, line, piece, turn


def shoe(u,h,d,r,angle,metal):
    """The bow of the iron follows the bark. Its feet turn out to
    either side where the mason still had a clear face to drill."""
    p = [block("oak",(0,0,.002),(2*r+.323,.183,.076),.014,.21),
         piece("rim",metal,(0,0,d),orbit=r,profile=[
             (-.014,-.056),(.014,-.056),(.024,-.042),(.024,.043),
             (.013,.055),(-.014,.055)],start=0,sweep=180,segments=12,
             rotate=(90,0,0)),
         piece("rim","copper",(0,.016,d),orbit=r+.024,radius=.009,sides=5,
               start=0,sweep=180,segments=12,rotate=(90,0,0))]
    for s in (-1,1):
        p += [block(metal,(s*r,0,d/2),(.041,.107,d+.014)),
              block(metal,(s*(r+.062),0,.049),(.156,.146,.039)),
              turn("copper",(s*(r+.088),0,.068),
                   [(.033,-.006),(.031,.01),(.021,.018)],7,rotate=(90,0,0))]
    return dict(at=(u,h,.387),items=p,rotate=(0,0,angle))


def stays(west=False):
    # All measurements are from the dressed surface, in the same frame
    # as the old root in that wall. Their cambers follow individual forks.
    pins = ([(-4.583,3.111,.098,.275,61),(-3.962,1.811,.134,.297,7),
             (-2.651,2.339,.111,.175,61),(-.69,2.224,.106,.114,-18)]
            if west else [
             (-2.82,2.861,.076,.124,-31),(-1.248,2.242,.123,.193,-56),
             (1.701,2.994,.087,.229,86),(2.493,2.638,.088,.245,54),
             (4.883,1.425,.087,.203,86),(6.458,1.782,.144,.207,8),
             (.762,4.753,.069,.132,12)])
    props = ([(-2.797,2.174,.122),(-5.189,1.674,.066)] if west else
             [(-1.218,2.049,.127),(5.656,1.552,-.131)])
    bows = [shoe(*pin,"iron" if i%3 else "copper") for i,pin in enumerate(pins)]
    return bows + [shore(*prop) for prop in props]


def stud(x,y,z,r=.022):
    return turn("copper",(x,y,z),[(r,-.017),(r,.006),(.76*r,.018)],7,
                smooth=False,rotate=(90,0,0))


def slips(seed, length):
    """Pruned shoots drying upside down. Tie at the heel and again just
    above the fork, where the shoots have started to open out."""
    rng = Random(seed)
    p = []
    for i in range(10):
        u = .011*(i-4.5)
        z = rng.uniform(-.027,.023)
        h = length*rng.uniform(.78,1.07)
        x = u*2.7 + rng.uniform(-.036,.036)
        toe = (x*.822,-.64*h,z*.824)
        end = (x,-h,z+rng.uniform(-.022,.025))
        p += [line("oak" if i%4 else "rope",(0,0,0),[
                (.95*u,.047+rng.uniform(-.018,.021),z),
                (u,-.091,z),(.97*u,-.24,z),toe,end],
                   rng.uniform(.009,.021),5,end_radius=rng.uniform(.004,.008))]
        if i%3:
            p.append(line("oak",(0,0,0),[toe,
                    (x+.028,-.74*h,z+.011),(x+rng.uniform(-.079,.106),-.91*h,z+.018)],
                    .009,5,end_radius=.003))
    for y in (-.078,-.221):
        p += [turn("rope",(0,y,0),[(.064,-.027),(.072,-.021),(.068,.005),
                   (.066,.008),(.073,.021),(.069,.024)],8,rotate=(0,0,5))]
    p.append(piece("panel","copper",(.044,-.172,.067),
                   points=[(-.043,0),(-.029,.056),(.011,.074),(.051,.024),(.036,-.074),
                           (-.027,-.085)],depth=.009,rotate=(0,0,26)))
    return p


def salve(hue,seal):
    """Unguent pot with the lip turned in and a line of boiled sap."""
    p = [
        turn(hue,(0,0,0),[(.067,-.007),(.072,.014),(.079,.029),(.096,.126),
            (.094,.165),(.058,.216),(.052,.227),(.059,.25),(.049,.252),
            (.044,.238),(.043,.212)],12),
        turn("copper",(0,.032,0),[(.082,-.007),(.084,.012)],12),
        turn("sap",(0,.232,0),[(.041,-.015),(.046,-.006)],10),
        piece("rim",hue,(.083,.165,0),orbit=.041,radius=.01,
              segments=9,sides=5,start=-95,sweep=202)]
    if seal:
        p += [turn("oak",(0,.242,0),[(.045,-.019),(.046,.025),(.041,.032)],9),
              turn("wax",(0,.255,0),[(.057,-.014),(.065,.007),(.051,.02)],10)]
        for a,b in [(-.02,.087),(.011,.061)]:
            p.append(line("wax",(a,.261,.048),[(0,0,0),(.002,-.032,.003),
                          (.007,-b,.037)],.012,6,end_radius=.004))
    return p


def knife(hooked):
    """A wide curved bill next to the thin clefting iron."""
    p = [turn("oak",(0,0,0),[(.029,-.311),(.034,-.267),(.024,-.212),
                              (.028,-.069),(.031,.003)],9),
         turn("copper",(0,-.303,0),[(.034,-.026),(.035,.036)],8),
         piece("rim","iron",(0,.011,0),orbit=.041,radius=.009,sides=5,segments=12)]
    if not hooked:
        p += [piece("panel","iron",(0,-.294,0),
                   points=[(-.024,.012),(.021,.017),(.054,-.371),(.017,-.451),
                           (-.023,-.418)],depth=.021),
              line("nosing",(0,-.294,.004),[(.017,-.451,0),(.054,-.371,0),
                       (.021,.017,0)],.005,5)]
        return p
    p += [piece("rail","iron",(0,-.31,0),path=[
                     (0,.021,0),(-.029,-.147,0),(.031,-.283,0),(.127,-.307,0),
                     (.214,-.283,0),(.303,-.155,0),(.281,-.014,0)],
                 profile=[(-.039,0),(-.024,-.011),(.009,-.012),(.064,0),(.014,.014),(-.027,.012)]),
          line("nosing",(0,-.309,.011),[(.021,-.024,0),(.023,-.134,0),(.067,-.218,0),
               (.127,-.252,0),(.18,-.226,0),(.251,-.133,0),(.244,-.022,0)],.006,5),
          piece("panel","iron",(.274,-.30,0),points=[(-.076,.05),(.043,-.043),
                       (.017,-.107)],depth=.009)]
    return p


def rack():
    """A drying rail hung from a pair of angle irons."""
    p = [block("oak",(0,0,.048),(3.409,.163,.093),.017,.77),
         block("iron",(0,-.054,.088),(3.396,.026,.031)),
         block("oak",(0,-.477,.024),(3.283,.094,.069),.014,.18),
         turn("copper",(0,.601,.063),[(.038,-.172),(.072,-.094),(.106,.011),
              (.097,.053),(.024,.166),(.021,.213)],9,flutes=3,groove=.213)]
    for sign in (-1,1):
        a = 1.531*sign
        p += [block("oak",(a,-.162,.014),(.123,.941,.086),.012,.21),
              block("iron",(a,.013,.087),(.096,.39,.042)),
              line("iron",(0,0,.057),[(a,.021,0),(sign*1.182,.372,0),
                     (sign*.459,.218,0),(0,.516,0)],.032,8,cubic=9),
              line("copper",(0,0,.071),[(a,.121,0),(sign*1.28,.511,0),
                     (sign*.398,.238,0),(0,.729,0)],.015,6,cubic=9),
              stud(a,.138,.101,.027),stud(a,-.117,.106,.024),
              stud(a,-.475,.058,.022)]
    for i,(u,tilt) in enumerate([(-1.237,4),(-.886,-10),(-.49,-4),
                    (-.232,3),(.378,-7),(.812,9),(1.205,-7)]):
        p.append(turn("iron",(u,0,.077),[(.015,-.021),(.016,.099),
                 (.025,.11),(.019,.121)],7,rotate=(90,0,0)))
        if i==4:
            continue
        gear = knife(i==3) if i in (2,3) else slips(i+673,[.836,.726,0,0,0,.769,.945][i])
        p.append(dict(at=(u,0,.148),rotate=(0,0,tilt),items=gear))
    wall = [group((-.439,2.429,.387),p)]
    for i,(u,f,hue) in enumerate([(-1.069,1.032,"verdigris"),(-.823,.857,"copper"),
                     (-.576,1.241,"iron"),(.107,.997,"copper"),(.318,.688,"verdigris")]):
        wall.append(group((u,1.138,.513),salve(hue,i in (0,3)),18*i-29,scale=f))
    return wall


def shore(u,height,tilt):
    """The carpenter's prop sits in a dovetailed shoe on the folded ledge."""
    h = height-1.138
    p = [block("oak",(tilt/2,h/2,0),(.108,h,.092),.012,.21,
               rotate=(0,0,-degrees(atan2(tilt,h)))),
         block("iron",(0,.021,0),(.243,.081,.162),.012,.21),
         block("verdigris",(0,.093,0),(.132,.073,.117)),
         block("copper",(tilt,h-.121,0),(.137,.099,.108)),
         stud(0,.086,.055,.017),stud(tilt,h-.12,.056,.021)]
    for s in (-1,1):
        p += [line("iron",(tilt,h,0),[(0,-.213,0),(s*.093,-.061,0),
                     (s*.223,-.064,0),(s*.277,.121,0)],.029,6,cubic=6),
              line("copper",(0,.013,.047),[(s*.108,0,0),(.28*tilt,.242,0)],.018,5)]
    return dict(at=(u,1.138,.513),items=p)


def back():
    """The long nails of the drying rail are clenched over plates on the
    chapel side of the partition. Pressed bronze vines hold the tags."""
    p = [bond("plinth",(0,.54,.381),(5.642,1.079,.136),1,5,.018,
              variation=.31,wear=.253),
         block("iron",(0,1.035,.436),(5.637,.083,.061),.013,.217)]
    for x,w in [(-1.06,1.117),(.45,1.628),(1.899,.854)]:
        p += [block("basalt",(x,1.594,.36),(w,.964,.109),.022,.234),
              piece("arch_rail","plinth",(x,2.035,.407),span=w-.126,rise=w*.676,
                    radius=.043,sides=7,segments=8),
              block("nosing",(x,1.138,.416),(w,.121,.092),.013,.231)]
        for s in (-1,1):
            p.append(block("plinth",(x+s*(w/2-.063),1.565,.41),(.088,.926,.096),
                           .013,.218))
            q = s*w
            p += [line("copper",(x,1.303,.442),[(0,0,0),(q*.067,.213,0),
                     (q*.412,.22,0),(q*.213,.466,0)],.014,5,cubic=9),
                  piece("blade","verdigris",(x+q*.196,1.541,.447),
                        profile=[(.004,0),(.046,.124),(.002,.25)],
                        keel=.015,rotate=(0,0,-s*44)),
                  stud(x+s*(w/2-.063),1.241,.452,.019)]
        for i in (-1,0,1):
            u = x+i*w*.207
            h = 2.163-.209*abs(i)
            p += [block("iron",(u,1.724,.421),(.041,.952,.036)),
                  piece("blade","copper",(u,h-.29,.436),profile=[(.01,0),(.065,.195),
                        (.053,.261),(.002,.377)],keel=.017),
                  stud(u,h-.258,.441,.019)]
    return [group((0,0,0),p,180)]


def spare(length,seed):
    """Spare bars lean in the bays. The farther rail catches the points,
    and a bowed strap on the lower one keeps them off the walking line."""
    rng = Random(seed)
    w = length/2
    p = [block("oak",(0,1.387,.432),(length,.121,.143),.014,.216),
         block("oak",(.043,2.433,.414),(length-.113,.153,.143),.018,.216)]
    for x in (-w+.142,w-.177):
        p += [block("iron",(x,1.908,.424),(.094,1.492,.096)),
              line("iron",(x,1.418,.486),[(0,-.093,-.076),(0,-.093,.082),
                     (0,.05,.083),(0,.064,.11)],.024,6)]
    for i in range(7):
        x = (i-3)*length*.114
        h = rng.uniform(1.48,2.388)
        q = [turn("iron",(0,0,0),[(.045,-.012),(.053,.042),(.038,.177),(.034,h),
                            (.059,h+.027),(.052,h+.063),(.028,h+.103)],6,smooth=False),
             turn("copper",(0,h+.053,0),[(.057,-.027),(.057,.009)],7),
             piece("blade","slate",(0,h+.046,0),profile=[(.021,0),(.057,.124),
                   (.003,.379)],keel=.042)]
        p.append(dict(at=(x,1.146,.529),rotate=(0,0,rng.uniform(-4,-2)),items=q))
    p.append(block("copper",(-.018,1.374,.598),(length-.291,.061,.041)))
    return p


def hurdle():
    """Untrimmed stock is laid flat in the eastern bay, out of the way
    of the stairs. Keep the two layers behind the bowed strap."""
    rng = Random(541)
    p = []
    for u in (-2.74,-1.59,1.231,2.074):
        p += [block("oak",(u,2.341,.407),(.127,1.362,.126),.017,.192),
              line("iron",(u,1.947,.424),[(0,0,-.074),(0,0,.131),
                (0,.056,.169),(.013,.669,.169),(0,.814,.142),(0,.829,-.054)],
                .028,6),
              stud(u,2.037,.613),stud(u,2.629,.608),
              block("copper",(u,2.761,.461),(.169,.146,.119))]
    for j in range(7):
        a,b = rng.uniform(-4.121,-2.861),rng.uniform(2.352,4.369)
        y = 2.013+j*.111
        r = rng.uniform(.033,.055)
        path = [(a,y+rng.uniform(-.041,.123),.531),(-1.36,y,.52),
                (.256,y+rng.uniform(-.05,.076),.507),(2.071,y,.523),
                (b,y+rng.uniform(-.126,.196),.511)]
        p += [line("oak" if j%3 else "rope",(0,0,0),path,r,7,end_radius=.023),
              turn("rope",path[0],[(.91*r,-.008),(.91*r,.017)],7,rotate=(0,0,90))]
        if j%2==0:
            x,h,z = path[-2]
            p.append(line("oak",(x,h,z),[(0,0,0),(.497,.161,.013),
                      (.668,.277,0),(.823,.346,-.055)],.03,5,end_radius=.009))
    for k,u in enumerate((-1.625,1.206,2.082)):
        p.append(dict(at=(u,1.942,.52),items=slips(932+k,.62),rotate=(0,0,4-3*k)))
    for i,(u,f) in enumerate([(-2.307,.87),(-2.089,.897),(2.802,1.097)]):
        p.append(group((u,1.138,.513),salve("iron",i==2),180,scale=f))
    return p


def sweep(seed, count):
    """Pruned ends and wood chips caught against a wall or pier."""
    rng = Random(seed)
    p = []
    for j in range(count):
        x,z = rng.triangular(-1.111,1.132,-.095),rng.random()**2*.612
        yaw = rng.uniform(-180,180)
        if j%5==1:
            h,d = rng.uniform(.16,.378),rng.uniform(-.061,.026)
            p.append(line("oak",(x,-.004,z),[(-h*.4,0,d),(.041,.003,0),
                            (h*.62,.004,.046)],.014,5,rotate=(0,yaw,0),end_radius=.006))
        else:
            h,w = rng.uniform(.063,.194),rng.uniform(.019,.059)
            material = rng.choice(("oak","oak","plinth","oak","rope","russet","oak","slate"))
            p.append(piece("blade",material,(x,-.013,z),
                     profile=[(.003,0),(w,.34*h),(.81*w,.669*h),(.004,h)],
                     keel=rng.uniform(.023,.028),curl=rng.uniform(-.003,.006),
                     rotate=(-90,yaw,0)))
    return p


def coil(x,y,turns,height,hemp):
    """Slack line hangs from a short round cleat. The last turn
    comes forward over the coil, takes a hitch and trails away."""
    p = [turn("oak",(x,y,.368),[(.045,-.012),(.039,.178),(.058,.209),
        (.057,.236)],8,rotate=(90,0,0)),stud(x,y,.609,.026)]
    path = []
    for i in range(16*turns+1):
        a = i*tau/16
        b = height*(1-.017*sin(i*.563))
        path.append(((.177+.013*cos(a)) * sin(a) + .044*(1-cos(a)),
                     .062+b*(cos(a)-1)+.018*cos(.35*i),
                     .461+.105*i/(16*turns)+.012*sin(.46*i)))
    p.append(line(hemp,(x,y,0),path,.021,6))
    p.append(line("rope",(x,y,.568),[(.014,.06,-.003),(-.132,-.277,.021),
             (-.243,-.497,-.005),(.139,-.651,-.11)],.014,5,cubic=9))
    return p


def locker():
    """Hang the lengths of rope at eye height opposite the metalwork."""
    p = [block("oak",(0,2.374,.397),(3.477,.232,.085),.027,.239),
         block("iron",(0,2.286,.427),(3.452,.035,.068))]
    for u in (-1.453,-.206,1.428):
        p += [block("iron",(u,2.385,.413),(.159,.512,.083),.027,.186),
              stud(u,2.558,.451,.026),stud(u,2.198,.452,.024)]
    p += coil(-1.053,2.369,5,.439,"rope")
    p += coil(-.529,2.369,3,.364,"oak")
    p += coil(.853,2.369,4,.486,"rope")
    p += [group((.328,1.138,.524),salve("iron",False),155,scale=.97),
          group((.622,1.138,.524),salve("verdigris",True),-55,scale=.791)]
    return [group((-.373,0,0),p)]
