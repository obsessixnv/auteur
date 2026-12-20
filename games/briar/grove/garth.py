"""The winter pruning. All planting uses the existing orchard finishes.

Work in the local coordinates of the arcade. +Z points into the garden,
and +X runs north on the glazed side, south on the broken side.
"""

from math import sin, tau
from pathlib import Path
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, seed_for

from . import bank
from .carve import Yard, radial, stem
from .fallen import DUFF, FROST, HOAR, REED, soil
from .massif import noise
from .spurs import blade
from .thaw import THAW, cover, flake
from .pruning import INK, MADDER, MOSS, PITH, bough, scion, windbreak


def drift(yard, seed, line, into, height, salt, *, worn=False):
    """Width and distance to the wall at each station. Thin corners tend
    to vanish entirely, leaving wet patches between the remnants of snow."""
    m = 6 if yard.draft else 9
    rng = Random(seed)
    phase = rng.random()
    stations = []
    for (x,z,r),(u,v,w) in zip(line,line[1:]):
        n = max(2,round((u-x)/(.189 if yard.draft else .128)))
        for j in range(n):
            t = j/n
            stations.append((x+(u-x)*t,z+(v-z)*t,r+(w-r)*t))
    stations.append(line[-1])
    rows, coords = [], []
    for i in range(m+1):
        row, tex = [], []
        t = i/m
        for j,(x,z,width) in enumerate(stations):
            broken = noise(x*6.37,t*2.15,seed)
            frost = noise(x*11.11,t*5.481,seed+7)
            scale = noise(x*2.187,t*1.14,seed+61)
            along = x+.034*broken+.021*frost
            into_wall = z+(1-t)*width*(1+.171*broken+.156*scale)
            across = into_wall-into*t+.073*broken+.033*frost
            lip = .684-.958*(1-t)**1.36-.652*t**4
            crust = height*(lip+.371*broken+.238*scale+.263*frost)*min(.894,.211+width)
            crust += .003+.009*broken+.011*frost
            if worn:
                # The last traces of the gust break into dark water.
                crust -= max(0,.031-.029*scale-.16*width-.022*broken)
                crust += .012*frost-.007
            if j in (0,len(stations)-1) or i in (0,m):
                crust = -.027
            row.append((along,crust,across))
            tx = phase+along/.613+.174*across+.024*broken
            tz = salt+.439*(1-t)+.073*broken+.063*scale+.039*sin(x*11)
            tex.append((tx,tz))
        rows.append(row)
        coords.append(tex)
    yard.patch(THAW,rows,coords,'banked snow')
    return rows


def leaf(yard, rng, x, z, beds, sign, fresh, *, level=0):
    angle = rng.uniform(-1.134,1.759)+(0 if sign<0 else tau/2)
    side = radial(X,Z,angle)
    span = rng.uniform(.097,.213)
    a = max([cover(b,x,z) for b in beds]+[0])
    b = max([cover(b,x+span*side[0],z+span*side[2]) for b in beds]+[0])
    p = (x,level+.002+a*.937,z)
    axis = add(side,(0,max(-.314,min(.473,(b-a)/span+.167)),0))
    broad = add(cross(side,Y),(0,rng.uniform(-.243,.211),0))
    blade(yard,p,axis,broad,span,rng.uniform(.229,.364),rng.uniform(-.329,-.039),
          MADDER if fresh else DUFF,fine=not yard.draft and span>.137)
    anchor = add((x,level-.021,z),mul(side,-span*.221))
    seat = add(p,mul(axis,span*.114))
    stem(yard,[(*anchor,.0016),(*p,.0028),(*seat,.0017)],3,REED,'stalk')


def spent(yard, seed, x, z, length, angle, r):
    """An old fruiting spur on the flags. Only the torn end is fresh."""
    rng = Random(seed)
    run = radial(X,Z,angle)
    side = cross(run,Y)
    path = []
    for t,height,offset,scale in ((0,.59,0,1),(.11,1.03,-.038,.982),
          (.34,.279,-.089,.887),(.49,.672,.029,.681),(.593,.511,.071,.591),
          (.74,.079,.087,.491),(.852,.986,.036,.217),(1,1.978,.071,.062)):
        base = add((x,height*r,z),mul(run,length*t))
        p = add(base,mul(side,offset*length))
        path.append((*p,r*scale))
    stem(yard,path,6,INK,'fallen spur',phase=rng.random(),flutes=.733)
    root = path[0][:3]
    tip = add(root,mul(run,-.165*r))
    stem(yard,[(*add(root,mul(run,.416*r)),r*1.031),(*tip,r*.889)],
         6,PITH,'snapped end',cap=True)
    for j in (2,4,6):
        s = (-1 if j==2 else 1)*rng.uniform(.079,.219)
        p = path[j][:3]
        q = add(add(p,mul(side,s)),mul(run,rng.uniform(.043,.16)))
        u = add(q,mul(side,s*.47))
        q = add(q,(0,.38*r,0))
        stem(yard,[(*p,.37*r),(*q,.177*r),(*u,.0019)],4,INK,'broken twig')


def cushion(yard, seed, x, y, z, reach, height):
    rng = Random(seed)
    for i in range(7):
        h = rng.uniform(.016,height)
        u = x+rng.uniform(-reach,reach)
        soil(yard,rng,u,z+rng.uniform(-.031,.033),rng.uniform(.056,.123),
             rng.uniform(.039,.118),h,HOAR if i%3==0 else FROST,level=y-.006)


def foot(yard, seed, hand):
    """Crusts trapped under the octagonal lip. The open face is +Z."""
    rng = Random(seed)
    m,n = (6,7) if yard.draft else (9,10)
    for angle in (0,hand*tau/8):
        x = rng.uniform(-.119,.097)
        width = rng.uniform(.119,.237)
        axis = radial(X,Z,angle)
        normal = cross(axis,Y)
        base = rng.uniform(-.014,.193)
        height = rng.uniform(.119,.321)
        rows, coords = [], []
        for i in range(m+1):
            row, tex = [], []
            t = i/m
            for j in range(n+1):
                u = 2*j/n-1
                curl = noise(u*3.84,t*9.34,seed)
                grit = noise(u*6.79,t*2.83,seed+603)
                a = x+width*(u+.155*grit-.226*t*hand)
                y = base+height*(t+.086*curl)
                h = .018*(.786+.471*curl+.857*grit-.89*u*u)
                if i in (0,m) or j in (0,n):
                    h = -.049
                face = .607+.019*min(1,y/.232)
                if y>.293:
                    face -= min(.149,(y-.293)*2.811)
                p = add(add(mul(axis,a),mul(normal,face+h)),(0,y,0))
                row.append(p)
                tex.append((a/MOSS.span,y/MOSS.span))
            rows.append(row)
            coords.append(tex)
        yard.patch(MOSS,rows,coords,'foot moss')
    cushion(yard,seed,hand*.217,0,.597,.239,.062)
    for j in range(5):
        x = hand*rng.uniform(.291,.621)
        z = rng.uniform(.422,.892)
        size = rng.uniform(.032,.143)
        if j%2==0:
            flake(yard,rng,x,z,size,.53*size,rng.uniform(.022,.048),.291)
        leaf(yard,rng,x,z,[],hand,rng.random()<.111)


def seat(yard, seed):
    """A few cuttings stuck between the arm and the feed slot."""
    rng = Random(seed_for(seed,'seat'))
    for sign, x, z in [(-1,-.344,.026), (1,.294,.133)]:
        for i in range(5):
            u,v = x+rng.uniform(-.082,.067), z+rng.uniform(-.047,.096)
            soil(yard,rng,u,v,.082,.043,.018,MOSS if i==0 else FROST,level=.528)
        for i in range(7):
            u,v = x+rng.uniform(-.089,.053), z+rng.uniform(-.073,.063)
            leaf(yard,rng,u,v,[],sign,i==3 and sign<0,level=.535)


def fan(yard, centre):
    """Light dusting along the broadening steps of the court below the
    gate. The original coating holds the older leaves and compacted silt."""
    from castle import court, site
    run = (site.COURT_FOOT-court.SOUTH)/site.COURT_STEPS
    rise = (court.Y-site.LANDING)/site.COURT_STEPS
    for side, steps in ((-1,(0,1,3,4,6)),(1,(1,2,4,5,6))):
        for i in steps:
            seed = 13480+side*7+i*327
            rng = Random(seed)
            x = 2.507+i*.108
            y = site.LANDING+rise*(i+1)
            z = site.COURT_FOOT-run*i
            yard.place(centre,(0,y,z),0,1)
            reach = rng.uniform(.473,.768)
            line = [(side*(x-.024),-.361,.167),(side*(x-.207),-.392,.247),
                    (side*(x-.416),-.379,.123),(side*(x-reach),-.346,.066)]
            rows = drift(yard,seed,sorted(line),.087,.083,.162)
            for j in range(7):
                a,b = side*(x-rng.uniform(.144,reach)),rng.uniform(-.354,-.151)
                w = rng.uniform(.026,.073)
                flake(yard,rng,a,b,w,.662*w,rng.uniform(.017,.041),.219)
                if j%4==0:
                    leaf(yard,rng,a,b,[rows],side,rng.random()<.18)


def windrow(yard, seed, side, line, mark, count, h, salt):
    rows = drift(yard,seed,line,.192,h,salt)
    rng = Random(seed_for(seed,'leeward'))
    width = line[-1][0]-line[0][0]
    for j in range(count):
        x = rng.uniform(.073,.93)*width+line[0][0]
        z = mark+rng.uniform(-.163,.353)+.09*sin(2.89*x)
        if j%2==0:
            w = rng.uniform(.032,.128)
            flake(yard,rng,x,z,w,w*.633,rng.uniform(.016,.054),
                  rng.uniform(.192,.496))
        leaf(yard,rng,x,z,[rows],side,rng.random()<.207)
        if j%4==1:
            leaf(yard,rng,x+.047,z+.231,[rows],side,False)
    for j in range(max(1,count//7)):
        p = (line[0][0]+rng.uniform(.118,.896)*width,-.023,mark-.235)
        n = rng.randint(5,11)
        h = rng.uniform(.108,.343)
        for i in range(n):
            axis = radial(X,Z,tau*i/n)
            bank.blade(yard,rng,p,axis,h*rng.uniform(.431,1.351),
                       rng.uniform(.411,.971),rng.uniform(.004,.012),REED)


def sill(yard, seed, side, bay):
    if side<0:
        # A west wind carries most of the cuttings away from the glass.
        layouts = [
            ([(-2.51,.118,.185),(-2.32,.257,.831),(-1.616,.183,.514),(-.74,.178,.211)],
             .438,9,.072,.258),
            ([(-1.93,.117,.086),(-1.27,.138,.482),(-.74,.106,.521),(-.09,.176,.253),
              (.81,.209,.191),(1.834,.114,.213),(2.461,.214,.724)],.473,14,.048,.347),
            ([(-2.6,.218,.204),(-2.31,.204,.792),(-1.83,.123,.418),
              (-.926,.182,.58),(-.731,.771,.739),(.063,.832,.48),(.474,.843,.246),
              (.81,.271,.334),(1.62,.162,.52),(2.037,.139,.171)],.754,27,.119,.207),
            ([(.016,.138,.129),(.49,.151,.277),(1.211,.162,.307),
              (1.882,.19,.66),(2.471,.311,.281)],.456,11,.084,.331),
            ([(-.283,.919,.132),(.298,.952,.314),(.653,.383,.592),
              (1.214,.156,.218),(2.427,.267,.397)],.845,9,.058,.386)]
    else:
        # The broken arches have long streaks of grey ice under the lip.
        layouts = [
            ([(.617,.814,.191),(.831,.293,.916),(1.184,.21,.617),
              (1.817,.18,.194),(2.618,.342,.303)],.664,14,.079,.241),
            ([(-2.711,.397,.291),(-2.276,.249,.992),(-1.821,.203,.71),
              (-1.342,.183,.857),(-.716,.226,.312),(.036,.141,.472),
              (.721,.173,.591),(1.317,.173,.171),(2.134,.176,.28),(2.62,.341,.762)],
             .597,29,.156,.133),
            ([(-2.392,.467,.247),(-1.96,.171,.651),(-1.347,.171,.453),(-.658,.612,.462),
              (-.231,.931,.247)],.776,15,.082,.177),
            ([(-2.6,.414,.223),(-1.933,.117,.576),(-1.423,.14,.794),
              (-1.033,.128,.519),(-.42,.114,.713),(.927,.15,.167),
              (1.813,.26,.538),(2.541,.299,.927)],.626,22,.097,.192),
            ([(.311,.821,.163),(.811,.231,.637),(1.72,.181,.227),
              (2.172,.145,.519),(2.61,.408,.354)],.692,13,.077,.338)]
    windrow(yard,seed,side,*layouts[bay])
    if bay in (0,2,4):
        rng = Random(seed_for(seed,'heel'))
        cushion(yard,seed,-.418,0,1.083,.277,.057)
        cushion(yard,seed+5,.559,0,.942,.149,.061)
        for _ in range(10 if bay==2 else 5):
            leaf(yard,rng,rng.uniform(-.926,.898),rng.uniform(1.071,1.578),[],side,
                 rng.random()<.319)
    if side>0:
        if bay==1:
            spent(yard,seed,-1.98,.811,1.669,.264,.049)
            spent(yard,seed+377,.17,.754,.974,-.233,.032)
        elif bay==3:
            spent(yard,seed,.388,.882,1.16,-.284,.033)
            spent(yard,seed+237,-1.375,.657,.716,.352,.019)
    elif bay==2:
        spent(yard,seed,1.698,.899,.947,2.528,.04)
    elif bay==1:
        spent(yard,seed,.34,.649,1.251,-.132,.022)


def stock(yard, seed):
    """An old pear cut to a handspan above the ground. It grew out of the
    bed joint in the north wall, just under the red window."""
    rng = Random(seed)
    stump = [(1.116,.061,.423,.133),(1.151,.074,.569,.142),
             (1.021,.151,.616,.098),(.891,.214,.687,.093),
             (.848,.276,.721,.089),(.893,.342,.734,.073)]
    bough(yard,rng,stump,detail=4,torn=True)
    for root, trail in [
        (1,[(1.312,.118,.63,.079),(1.46,.071,.591,.05),
            (1.591,.032,.679,.033),(1.66,.018,.806,.017),(1.846,-.026,.793,.009)]),
        (2,[(1.208,.081,.779,.067),(1.173,.093,.866,.068),
            (1.131,.037,1.055,.046),(.969,.043,1.091,.028),
            (.891,.022,1.18,.019),(.673,-.019,1.172,.011)]),
        (2,[(.798,.068,.714,.061),(.658,.073,.656,.077),
            (.546,.051,.77,.048),(.389,.013,.719,.029),(.257,-.021,.777,.013)]),
        (3,[(.767,.149,.576,.043),(.667,.094,.528,.032),(.463,.048,.449,.011)])]:
        p = [(*stump[root][:3],trail[0][3]*.743),*trail]
        bough(yard,rng,p,detail=1)


def cap(yard, seed, a, b):
    """A narrow lip of frozen snow on the rail beyond the arch."""
    rng = Random(seed)
    span = b-a
    n = round(span/(.087 if yard.draft else .061))
    rows, coords = [], []
    for i in range(7):
        row, tex = [], []
        v = 2*i/6-1
        for j in range(n+1):
            u = j/n
            x = a+span*u+rng.uniform(-.021,.021)
            t = noise(x*4.29,v,seed)
            change = noise(x*9.1,2.4*v,seed+7)
            depth = .057+.034*t+.051*sin(u*tau/2)
            z = .013+.02*t-v*depth+.016*change
            h = .028+.034*t+.018*change-.047*v*v
            if j in (0,n) or i in (0,6):
                h = -.033
            row.append((x,.9745+h,z))
            tex.append((x/.413,.237+z/.638+.038*t))
        rows.append(row)
        coords.append(tex)
    yard.patch(THAW,rows,coords,'frozen rail')
    for j in range(max(1,round(span*4))):
        leaf(yard,rng,rng.uniform(a,b),rng.uniform(-.042,.059),[],1,
             rng.random()<.347,level=.975)


def seed_heads(yard, seed, x, z, height):
    """Dead grass and a few intact seed heads under the lower rail."""
    rng = Random(seed)
    p = (x,-.032,z)
    n = 13 if yard.draft else 21
    for j in range(n):
        d = radial(X,Z,rng.uniform(0,tau))
        start = add(p,mul(d,rng.uniform(0,.076)))
        bank.blade(yard,rng,start,d,height*rng.uniform(.28,1.172),
                   rng.uniform(.293,1.09),rng.uniform(.007,.018),PITH if j%5==1 else REED)
    for j in range(rng.randint(3,6)):
        base = add(p,(rng.uniform(-.057,.06),0,rng.uniform(-.061,.051)))
        h = height*rng.uniform(.682,1.071)
        dx,dz = rng.uniform(-.066,.259),rng.uniform(-.089,.096)
        mid = add(base,(dx*.213,h*.662,dz*.434))
        end = add(base,(dx,h,dz))
        stem(yard,[(*base,.0053),(*mid,.0041),(*end,.0012)],3,REED,'flowering stem')
        if j==2:
            continue
        for k in range(5):
            t = .579+k*.093
            a = add(mul(mid,1-t),mul(end,t))
            b = add(a,(rng.uniform(-.016,.031),.032,rng.uniform(-.01,.021)))
            stem(yard,[(*a,.0031),(*b,.0083),(*add(b,(.011,.023,.004)),.0013)],
                 3,PITH,'dry flower')


def gusts(yard, centre):
    """Loose snow and litter carried a little way out onto the flagstones.
    Low enough to lie under a boot, with the entire bronze circuit clear."""
    from castle import garden
    for i,(x,z,yaw,w,d,count) in enumerate((
        (-8.358,-34.532,26,1.551,.381,21),(-8.957,-38.139,77,.976,.243,12),
        (-9.464,-44.021,104,.82,.162,8),(-9.138,-49.078,67,1.054,.441,17),
        (-8.916,-56.713,125,1.213,.359,12),(-7.431,-60.204,147,1.294,.245,10),
        (7.42,-34.36,193,1.617,.219,16),(8.192,-36.245,131,1.136,.174,11),
        (9.403,-44.823,-107,1.439,.19,14),(8.312,-48.172,-73,.874,.227,14),
        (8.942,-52.991,-38,1.121,.396,23),(8.111,-57.937,72,1.51,.261,17),
        (7.678,-59.571,-58,.875,.451,12))):
        yard.place(centre,(x,garden.Y,z),yaw,1)
        seed = 12693+i*1537
        rng = Random(seed)
        rows = []
        if i not in (2,4,7,9,12):
            line = [(a*w,d*b,d*(c+rng.uniform(-.111,.128))) for a,b,c in
                    [(-1,0,.136),(-.773,.164,.731),(-.188,-.217,.518),
                     (.377,.126,.936),(.609,.089,.42),(.91,-.153,.214)]]
            rows = drift(yard,seed,line,.143,rng.uniform(.037,.073),.191,worn=True)
        for j in range(count):
            a = rng.triangular(-w,w,.242*w)
            b = d*rng.uniform(-.862,1.121)+.037*sin(4.44*a)
            if j%3==0:
                soil(yard,rng,a,b,rng.uniform(.082,.244),rng.uniform(.058,.142),
                     rng.uniform(.012,.035),HOAR if j%2 else FROST)
            if j%3==1:
                r = rng.uniform(.052,.126)
                flake(yard,rng,a,b,r,r*.733,rng.uniform(.014,.036),
                      rng.uniform(.167,.437))
            leaf(yard,rng,a,b,[rows] if rows else [],1,rng.random()<.291)
        if i in (3,10):
            spent(yard,seed,-.733,-.143,.938,.314,.017)


def cleft(yard, seed):
    """A low lateral emerging through the mortar under the west lancet."""
    rng = Random(seed)
    path = [(-1.718,.07,.372,.099),(-1.601,.073,.592,.073),
            (-1.472,.148,.614,.082),(-1.321,.188,.552,.073),
            (-1.243,.321,.536,.059),(-1.097,.43,.524,.048),
            (-1.015,.616,.538,.051),(-.918,.718,.542,.061),
            (-.686,.723,.538,.049),(-.558,.77,.514,.032),
            (-.372,.723,.512,.018),(-.277,.753,.457,.011)]
    bough(yard,rng,path,detail=4)
    for k,trail in [
        (2,[(-1.39,.113,.758,.051),(-1.211,.092,.818,.071),
            (-1.08,.068,.784,.033),(-.939,.044,.917,.029),(-.846,-.023,1.074,.013)]),
        (4,[(-1.336,.394,.57,.047),(-1.431,.412,.527,.032),
            (-1.464,.578,.511,.026),(-1.731,.71,.453,.011)]),
        (6,[(-.894,.573,.552,.026),(-.792,.642,.527,.024),
            (-.754,.703,.574,.017),(-.612,.716,.595,.013),(-.531,.673,.504,.007)]),
        (9,[(-.472,.871,.529,.019),(-.531,.968,.523,.016),
            (-.39,1.109,.534,.011),(-.366,1.169,.482,.006)])]:
        p = [(*path[k][:3],trail[0][3]*.734),*trail]
        bough(yard,rng,p,detail=1)
    seed_heads(yard,seed,-1.469,.762,.467)


def corners(yard, centre):
    """The weather breaks in from the north-east. The four returns catch
    ice at different depths according to their exposure and profiles."""
    from castle import garden
    for sign,z,yaw,line,mark,count,h in [
        (-1,garden.N,0,[(-2.39,.623,.623),(-1.879,.558,.733),(-1.31,.514,.353),
                       (-.614,.594,.197),(-.28,.577,.388),(.366,.523,.27),
                       (.796,.537,.131)],.787,17,.11),
        (1,garden.N,0,[(-1.758,.79,.491),(-1.564,.631,.682),(-1.18,.513,.541),
                      (-.511,.492,.201),(-.272,.511,.338),(.721,.522,.943),
                      (1.632,.553,.633),(2.193,.673,.919),(2.49,.592,.674)],.951,29,.173),
        (-1,garden.BELFRY,180,[(-2.079,.163,.148),(-1.723,.129,.537),(-.849,.137,.391),
                              (-.024,.103,.119),(.53,.163,.196),(1.647,.182,.128)],.363,13,.069),
        (1,garden.BELFRY,180,[(-2.302,.122,.69),(-1.461,.172,.747),(-1.064,.141,.373),
                              (-.462,.162,.543),(-.058,.167,.189),(.541,.138,.093)],.513,21,.117)]:
        seed = 937+sign*114+yaw
        at = (sign*7.717,garden.Y,z)
        yard.place(centre,at,yaw,1)
        windrow(yard,seed,sign,line,mark,count,h,.144 if sign>0 else .312)
        rng = Random(seed_for(seed,'joint'))
        for i in range(count):
            x = rng.uniform(line[0][0],line[-1][0])
            depth = mark+rng.uniform(-.18,.354)
            soil(yard,rng,x,depth,rng.uniform(.076,.224),rng.uniform(.087,.156),
                 rng.uniform(.009,.051),MOSS if i%4==0 else FROST)
        if sign>0 and not yaw:
            stock(yard,seed)
            spent(yard,seed,-1.265,.993,1.768,.142,.051)
        elif sign>0:
            spent(yard,seed,-1.811,.483,1.379,.224,.036)
        elif not yaw:
            cleft(yard,seed)
            spent(yard,seed,-.318,.872,.739,2.669,.023)


def bake(dest: Path, *, draft: bool) -> str:
    """Append to grove.build. All finishes are already in the grove."""
    from castle import garden
    from . import bloom
    yard = Yard(dest/'grove',draft)
    yard.start, yard.limit = 46_000,47_000
    pitch = (garden.BELFRY-garden.N)/5
    centre = (0,garden.Y,-48)
    for side in (-1,1):
        for i in range(5):
            z = garden.N+(i+.5)*pitch
            seed = 49_361+137*side+5_407*i
            def at(x):
                yard.place(centre,(side*(garden.X-x),garden.Y,z),-90*side,1)
            at(0)
            sill(yard,seed,side,i)
            if side<0 and i==2:
                at(.714)
                scion(yard,seed)
                seat(yard,seed)
            if side>0 and i in (1,3):
                windbreak(yard,seed,i)
            for a,b in {
                (-1,2):[(-2.167,-.716),(.921,1.621)],
                (1,0):[(.673,2.031)],(1,1):[(-1.608,-.176),(.1,.659),(1.342,2.311)],
                (1,2):[(-2.281,-.36)],(1,3):[(-1.372,.271),(1.866,2.476)]
            }.get((side,i),[]):
                at(0)
                cap(yard,seed+round(117*a),a,b)
            for j,(x,h) in enumerate({
                (-1,1):[(-1.321,.373),(-1.512,.243)],(-1,2):[(1.067,.318)],
                (-1,4):[(1.862,.421)],(1,1):[(-.169,.349),(.041,.44),(1.493,.481)],
                (1,3):[(-1.413,.333),(-.781,.272)],(1,4):[(2.077,.354)]
            }.get((side,i),[])):
                at(0)
                seed_heads(yard,seed+603*j,x,.293,h)
        for i in ((1,2,4) if side<0 else (1,3,4,5)):
            z = garden.N+i*pitch
            yard.place(centre,(side*garden.X,garden.Y,z),-90*side,1)
            foot(yard,42157+side*927+i*77,side if i%2 else -side)
    corners(yard,centre)
    gusts(yard,centre)
    fan(yard,centre)
    bloom.winters(yard,centre)
    return yard.mounts()
