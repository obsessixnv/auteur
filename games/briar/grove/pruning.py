"""Living pearwood and dead scions at the edge of the Crown Garden."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, seed_for, sub, unit

from .carve import Surface, lerp, orthogonal, radial, stem
from .fallen import DUFF
from .spurs import blade


PEAR = Surface('elder', .784, (.912,.831,.779), relief=.0031)
INK = Surface('bark', .428, (.453,.368,.315))
PITH = Surface('straw', .203, (.982,.832,.577))
MADDER = Surface('crimson', .183, (1,.894,.791))
COPPER = Surface('gilt', .291, (.766,.579,.378))
FRUIT = Surface('lac', .231, (.814,.523,.417))
MOSS = Surface('lichen', .237, (.836,.799,.573))


def rind(yard, limb, salt, count):
    """Raised scales curl back to the old wood at the edge of a seam."""
    rng = Random(salt)
    segments = len(limb.skin)-1
    for j in range(count):
        start = rng.uniform(.033,.657)*segments
        end = min(segments*.976,start+rng.uniform(3.21,9.151))
        station = rng.uniform(0,1)
        arc = rng.uniform(.027,.081)
        twist = rng.uniform(-.067,.083)
        tile = MOSS if j%7==1 else (INK if j%4 else PEAR)
        rows, coords = [], []
        n = 5 if yard.draft else 8
        for i in range(n+1):
            u = i/n
            lift = sin(.5*tau*u)**.637
            t = start+(end-start)*u
            a = station+u*twist+.028*sin(u*7.7)
            radius = limb.stations[int(t)].radius
            row, tex = [], []
            for x,h in ((-1,-.113),(-.376,.138),(.109,.201),(.594,.109),(1,-.117)):
                turn = a+arc*x*(.361+lift)
                outward = h*lift-.211*(1-lift)+.027*sin(u*21.31+x)
                row.append(limb.offset(t,turn,radius*outward))
                tex.append((station+.047*x,1-.779*u))
            rows.append(row)
            coords.append(tex)
        yard.patch(tile,rows,coords,'rolled bark')


def pear(yard, origin, size, phase):
    """Withered fruit remaining after the harvest. The blossom end has
    collapsed, leaving a four-point star around the blackened pit."""
    x,y,z = origin[:3]
    def at(a,b,c):
        return x+size*a,y-size*b,z+size*c
    stem(yard,[(*origin[:3],.0058),(*at(.138,.131,.03),.0053),
               (*at(.149,.334,.106),.0042),(*at(.11,.517,.093),.0047)],
         5,INK,'fruit stem')
    shape = ((.471,.021),(.517,.073),(.644,.112),(.807,.126),
             (.939,.22),(1.144,.297),(1.286,.279),(1.338,.193),
             (1.413,.103),(1.361,.027))
    n = 9 if yard.draft else 14
    rows, coords = [], []
    for j,(height,width) in enumerate(shape):
        row, tex = [], []
        for k in range(n):
            a = k*tau/n+phase+.038*j
            cut = .081*sin(a*5+phase)-.174*cos(a+phase)
            r = width*(1+cut+.066*cos(a*3+height*4))
            row.append(at(.157-.085*height+r*cos(a),height+.061*r*sin(4*a),.094+r*sin(a)))
            tex.append((k/n,.14*height))
        tex.append((1,.14*height))
        rows.append(row)
        coords.append(tex)
    yard.patch(FRUIT,rows,coords,'dry pear',wrap=True)
    pit = at(.043,1.376,.091)
    for j in range(4):
        side = radial(X,Z,phase+j*tau/4)
        stem(yard,[(*add(pit,mul(side,.061*size)),.0047),
                   (*add(add(pit,mul(side,.096*size)),(0,-.013,0)),.0013)],
             3,INK,'spent calyx')


def rosette(yard, rng, a, b, count):
    axis = unit(sub(b,a))
    right = orthogonal(axis)
    angle = rng.uniform(0,tau)
    for i in range(count):
        root = lerp(a,b,(i+.62)/count)
        angle += rng.uniform(2.16,2.64)
        side = radial(right,cross(axis,right),angle)
        vein = unit(add(side,mul(axis,rng.uniform(.31,1.3))))
        broad = radial(right,cross(axis,right),angle+1.191)
        length = rng.uniform(.117,.228)
        foot = add(root,mul(vein,length*.13))
        stem(yard,[(*root,.0036),(*add(foot,mul(vein,.006)),.0023)],
             3,INK,'leaf stalk')
        blade(yard,foot,add(vein,(0,-.183,0)),broad,length,rng.uniform(.241,.319),
              rng.uniform(-.272,.186),MADDER if rng.random()<.814 else DUFF,
              fine=not yard.draft)


def twig(yard, rng, start, delta, radius, green):
    """Fruiting wood kinks at each spur, ending in a pair of dry points."""
    axis = unit(delta)
    side = orthogonal(axis)
    pts = [(*start[:3],radius)]
    for i in range(5):
        elbow = radial(side,cross(axis,side),rng.uniform(0,tau))
        p = add(pts[-1],mul(delta,.2))
        p = add(p,mul(elbow,rng.uniform(.018,.091)))
        pts.append((*p,max(.0039,radius*(.874,.704,.552,.372,.197)[i])))
    stem(yard,pts,4 if yard.draft else 5,INK,'pear twig',phase=rng.random())
    for j in (2,4):
        p = pts[j][:3]
        spread = mul(side,rng.uniform(.054,.21)*(-1 if j==2 else 1))
        q = add(p,add(mul(delta,.13),mul(spread,.491)))
        s = add(q,add(mul(delta,.16),spread))
        s = add(s,(-.031,rng.uniform(-.062,.137),.051))
        stem(yard,[(*p,.491*radius),(*q,.386*radius),(*s,.0029)],4,INK,'winter spur')
        if green and rng.random()<.621:
            rosette(yard,rng,q,s,rng.randint(2,4))
    if green:
        rosette(yard,rng,pts[-2],pts[-1],rng.randint(3,6))


def amputation(yard, rng, limb):
    """Split fibres round an off-centre cut. Dark bark curls up at one side."""
    end = limb.stations[-1]
    r = end.radius
    axis = end.tangent
    core = add(end.p,mul(axis,-.367*r))
    q = add(end.p,mul(axis,.048*r))
    stem(yard,[(*core,.938*r),(*q,.778*r)],11,PITH,'heartwood',cap=True)
    for j in range(6):
        side = end.spoke(tau*j/6)
        p = add(core,mul(side,r*.611))
        mid = add(q,mul(side,r*.772))
        tip = add(mid,add(mul(axis,rng.uniform(.091,.971)*r),mul(side,.211*r)))
        stem(yard,[(*p,.284*r),(*mid,.136*r),(*tip,.0016)],4,INK,'split wood')


def knot(yard, limb, rng, t, a):
    index = min(int(t*len(limb.stations)),len(limb.stations)-1)
    ring = limb.stations[index]
    spoke = ring.spoke(tau*a)
    p = add(ring.p,mul(spoke,ring.radius*.611))
    q = add(p,mul(spoke,ring.radius*.712))
    tip = add(q,mul(add(spoke,mul(ring.tangent,.583)),ring.radius*.386))
    stem(yard,[(*p,ring.radius*.411),(*q,ring.radius*.333),(*tip,ring.radius*.264)],
         6,PEAR,'graft',phase=rng.random(),cap=True)
    high = add(tip,mul(spoke,ring.radius*.044))
    stem(yard,[(*lerp(q,tip,.624),ring.radius*.233),(*high,ring.radius*.224)],
         6,PITH,'cut pin',cap=True)


def bough(yard, rng, path, *, detail=0, torn=False):
    width = max(v[3] for v in path)
    n = (10 if yard.draft else 15) if width>.074 else (6 if yard.draft else 8)
    wood = PEAR if width>.029 else INK
    limb = stem(yard,path,n,wood,'pear bough',step=.113 if yard.draft else .077,
                flutes=1.173,phase=rng.random(),twist=rng.uniform(-.653,.671),cap=True)
    for _ in range(detail):
        knot(yard,limb,rng,rng.uniform(.179,.89),rng.random())
    if detail>1:
        rind(yard,limb,seed_for(179,str(path[-1])),min(21,detail*2))
    if torn:
        amputation(yard,rng,limb)
    return limb


def bind(yard, limb, t):
    """Thin metal bands over the actual bark. The pin ends in the wood."""
    ring = limb.stations[t]
    for sign in (-1,1):
        path = []
        width = min(.318,.011/(ring.run-limb.stations[t-1].run))
        for j in range(17):
            q = limb.offset(t+sign*width*(1+.321*sin(j*.39)),.251+j/16,.004)
            path.append((*q,.0057))
        stem(yard,path,4,COPPER,'clamp')
    p = limb.offset(t,.309,-.022)
    q = limb.offset(t,.309,.014)
    stem(yard,[(*p,.009),(*q,.021)],8,COPPER,'plug',cap=True)


def branchlets(yard, seed, path, marks):
    rng = Random(seed)
    for i,dx,dy,dz,green in marks:
        radius = max(.009,min(.026,path[i][3]*.677))
        twig(yard,rng,path[i],(dx,dy,dz),radius,green)


def scion(yard, seed):
    """The surviving bough grows directly from the feeder slot in the
    western chair. Wrap the two old Beziers in a knotted sheath."""
    from castle import choirstalls
    wood = next(v for v in choirstalls.chair(2,True) if v.get('cubic'))
    rng = Random(seed_for(seed,'western seat'))
    line = wood['path']
    first = [(*line[0],.078)]
    n = wood['cubic']
    for k in range(0,len(line)-1,3):
        a,b,c,d = line[k:k+4]
        for j in range(1,n+1):
            t = j/n
            u = 1-t
            p = add(add(mul(a,u**3),mul(b,3*t*u*u)),add(mul(c,3*t*t*u),mul(d,t**3)))
            r = .083-.042*(k/3+t)*.5+.009*sin(j*1.181+k)
            first.append((*p,r))
    first += [(.646,3.319,-.797,.036),(.779,3.481,-.849,.034),
              (.733,3.677,-.662,.026),(.547,3.755,-.602,.018),
            (.569,3.982,-.51,.013),(.452,4.088,-.571,.011)]
    trunk = bough(yard,rng,first,detail=8)
    bind(yard,trunk,2)
    bind(yard,trunk,min(range(1,len(trunk.stations)-1),
                         key=lambda i: abs(trunk.stations[i].p[1]-1.033)))
    root = [(*first[2][:3],.056),(-.082,.679,.092,.068),
            (-.106,.544,.211,.059),(-.218,.558,.296,.043),
            (-.206,.471,.384,.04),(-.278,.332,.369,.027),
            (-.241,.207,.36,.017),(-.308,.179,.291,.009)]
    bough(yard,rng,root,detail=2)
    for start, run in ((1,[(-.136,.622,.067,.041),(-.229,.531,.106,.034),
                            (-.337,.559,.183,.027),(-.406,.522,.176,.014)]),
                       (3,[(-.167,.569,.32,.022),(-.123,.54,.381,.021),
                           (-.027,.466,.368,.019),(.046,.42,.337,.009),
                           (.114,.308,.294,.004)]),
                       (5,[(-.306,.251,.354,.016),(-.377,.234,.315,.012),
                           (-.412,.208,.303,.006)])):
        bough(yard,rng,[(*root[start][:3],run[0][3]*.71),*run])
    right = [(*first[1][:3],.036),(.092,.587,.136,.047),
             (.134,.56,.201,.039),(.274,.539,.251,.031),(.391,.543,.143,.024),
             (.473,.578,.133,.018),(.523,.631,.221,.009)]
    bough(yard,rng,right,detail=2)
    shoot = [(*first[5][:3],.031),(.009,1.311,.123,.048),
             (-.164,1.253,.183,.041),(-.233,1.371,.219,.032),
             (-.431,1.427,.253,.034),(-.612,1.616,.203,.021),
             (-.702,1.751,.164,.016),(-.793,1.748,.093,.013)]
    bough(yard,rng,shoot,detail=2,torn=True)
    branchlets(yard,seed+24,shoot,[(4,-.347,.199,-.227,True),(6,-.144,.37,-.13,False)])
    west = [(*first[11][:3],.051),(.228,2.415,-.167,.067),(.012,2.396,-.31,.062),
            (-.157,2.571,-.347,.052),(-.273,2.512,-.459,.049),
            (-.496,2.698,-.571,.043),(-.692,2.681,-.419,.036),
            (-.961,2.803,-.429,.032),(-1.207,2.706,-.592,.029),
            (-1.432,2.813,-.643,.017),(-1.655,2.803,-.772,.006)]
    bough(yard,rng,west,detail=3)
    pear(yard,west[6],.174,.73)
    east = [(*first[15][:3],.031),(.893,2.857,-.744,.044),
            (1.045,2.995,-.684,.036),(1.322,3.033,-.641,.029),
            (1.458,3.186,-.705,.025),(1.797,3.197,-.906,.013),
            (1.844,3.346,-1.041,.006)]
    bough(yard,rng,east,detail=2)
    pear(yard,east[4],.131,.047)
    spur = [(*first[6][:3],.031),(.297,1.591,.207,.037),
            (.518,1.718,.121,.027),(.674,1.821,.079,.026)]
    bough(yard,rng,spur,torn=True)
    branchlets(yard,seed,first,[(11,-.174,.428,.121,False),(15,.161,.614,.178,True),
                (17,-.382,.391,.174,False),(19,.573,.631,.094,True),
                (20,-.313,.559,-.115,False),(22,-.574,.311,.143,True),
                (24,-.361,.187,.217,False)])
    branchlets(yard,seed+7,west,[(2,-.311,.331,-.222,False),(3,-.25,.771,-.217,True),
                (5,-.476,-.152,-.071,False),(6,-.616,.509,.209,True),
                (8,-.491,-.273,.191,False),(9,-.382,.076,-.131,False)])
    branchlets(yard,seed+14,east,[(2,.137,.332,.347,False),(3,.365,.572,.103,True),
                (6,.136,.469,-.144,True)])


def roots(yard, rng, bole, bay):
    """Living roots drape over the rail. The oldest has already grown
    through the clear space between the first two balusters."""
    sign = -1 if bay==1 else 1
    def run(start, shape, detail):
        path = [(*start[:3],shape[0][3]*.733)]
        path += [(sign*x,y,z,r) for x,y,z,r in shape]
        bough(yard,rng,path,detail=detail)
        return path
    if bay==1:
        slot = 1.678
        mantle = [(1.116,1.244,.191,.091),(.943,1.123,.131,.079),
                  (.689,1.01,.161,.072),(.532,.958,.236,.054),
                  (.418,.783,.241,.059),(.517,.664,.223,.045),
                  (.433,.436,.234,.041),(.462,.279,.237,.039),
                  (.337,.111,.296,.027),(.216,.056,.489,.037),
                  (-.097,.043,.663,.028),(-.374,.011,.613,.016),
                  (-.697,-.021,.76,.007)]
    else:
        slot = 2.013
        mantle = [(1.727,1.177,.081,.075),(1.812,1.023,.166,.074),
                  (2.018,1.031,.127,.067),(2.143,.923,.226,.069),
                  (2.234,.756,.237,.056),(2.186,.585,.229,.053),
                  (2.264,.421,.243,.047),(2.218,.285,.232,.054),
                  (2.152,.129,.277,.041),(2.22,.051,.502,.029),
                  (2.046,.003,.721,.023),(1.937,-.018,.907,.014)]
    main = run(bole[7],mantle,3)
    foot = run(bole[3],[(slot,.655,-.141,.069),(slot,.531,.036,.059),
               (slot,.526,.18,.061),(slot-.027,.45,.251,.064),
               (slot+.095,.266,.296,.051),(slot+.046,.157,.413,.069),
               (slot-.231,.083,.466,.044),(slot-.38,.027,.575,.038),
               (slot-.62,.014,.453,.019),(slot-.926,-.041,.524,.007)],3)
    run(foot[6],[(slot+.164,.131,.441,.047),(slot+.176,.072,.583,.027),
                 (slot+.294,.012,.732,.019),(slot+.267,-.028,.831,.008)],1)
    p = abs(main[4][0])
    run(main[4],[(p-.149,.819,.201,.037),(p-.259,.674,.143,.024),
                 (p-.206,.501,.204,.023),(p-.099,.357,.141,.016),
                 (p-.046,.299,.092,.005)],1)
    if bay==1:
        run(bole[6],[(1.508,1.114,.214,.043),(1.491,.927,.254,.051),
                     (1.643,.807,.179,.037),(1.606,.623,.142,.024),
                     (1.669,.562,.098,.019)],2)
        run(main[8],[(.341,.251,.269,.032),(.21,.173,.244,.029),
                     (.041,.108,.334,.022),(.028,.057,.342,.019),
                     (.146,.029,.552,.011),(.047,.006,.669,.006)],1)
        # A younger strand has grown into the foot moulding. Its tips
        # run in and out of the joints, pale where the stone rubs them.
        joint = run(main[1],[(1.064,1.103,.179,.063),(1.187,.977,.212,.059),
                    (1.176,.892,.184,.076),(1.08,.814,.146,.054),
                    (1.109,.698,.123,.051),(1.028,.544,.113,.038),
                    (1.063,.427,.04,.031),(.994,.31,.071,.036),
                    (.886,.274,.197,.028),(.927,.193,.206,.021),
                    (.863,.149,.209,.017),(.734,.08,.157,.007)],3)
        run(joint[3],[(1.29,.89,.207,.04),(1.423,.831,.174,.031),
                      (1.393,.714,.192,.019),(1.484,.548,.161,.014),
                      (1.52,.496,.147,.008)],1)
        run(joint[8],[(1.184,.321,.131,.026),(1.233,.282,.192,.021),
                      (1.22,.192,.204,.014),(1.316,.133,.178,.006)],1)
        run(foot[5],[(1.78,.291,.222,.039),(1.93,.249,.21,.028),
                     (2.024,.134,.237,.019),(2.13,.052,.27,.021),
                     (2.218,.023,.386,.017),(2.406,-.025,.509,.007)],1)
        run(main[2],[(.877,1.111,.233,.044),(.789,1.093,.211,.039),
                     (.668,1.121,.146,.023),(.187,.976,.158,.016),
                     (.067,.958,.173,.006)],1)
    else:
        run(bole[6],[(1.307,1.036,.136,.056),(1.21,.972,.239,.047),
                     (1.171,.801,.226,.041),(1.263,.684,.171,.037),
                     (1.278,.511,.163,.044),(1.311,.331,.236,.043),
                     (1.191,.226,.241,.031),(1.214,.136,.351,.019),
                     (.987,.074,.446,.016),(.791,-.018,.584,.006)],3)
        run(main[3],[(2.212,.974,.192,.023),(2.471,.956,.218,.019),
                     (2.532,.792,.19,.014),(2.618,.738,.211,.009)],1)
        run(main[8],[(2.096,.269,.238,.023),(2.057,.184,.191,.021),
                     (1.862,.117,.211,.018),(1.813,.057,.251,.017),
                     (1.678,.022,.351,.012),(1.616,-.021,.384,.005)],1)


def windbreak(yard, seed, bay):
    """The berm is outside the eastern balustrade. Old wood swells through
    the openings and has taken the size of the surviving coping."""
    rng = Random(seed_for(seed,'eastern wind'))
    if bay==1:
        bole = [(-1.993,-.263,-.078,.166),(-1.821,.169,-.091,.161),
                (-1.746,.496,-.267,.123),(-1.649,.683,-.267,.116),
                (-1.714,.853,-.211,.162),(-1.61,1.087,-.109,.147),
                (-1.407,1.21,.081,.114),(-1.247,1.394,.104,.129),
                (-1.301,1.717,.078,.107),(-1.092,1.981,.058,.094),
                (-1.041,2.157,-.134,.109),(-1.214,2.377,-.141,.089),
                (-1.33,2.732,-.246,.092),(-1.329,2.961,-.419,.073),
                (-1.169,3.155,-.593,.067),(-1.249,3.401,-.675,.058)]
        bole = [(x+max(0,y-1.446)*.294,y,z,r) for x,y,z,r in bole]
        trunk = bough(yard,rng,bole,detail=11,torn=True)
        curl = [(*bole[8][:3],.053),(-1.063,1.721,.032,.069),
                (-.821,1.853,-.098,.056),(-.631,1.812,-.063,.059),
                (-.526,1.913,.018,.044),(-.233,1.892,.015,.037),
                (.169,1.961,-.171,.034),(.376,2.173,-.284,.031),
                (.676,2.163,-.142,.022),(.951,2.221,-.231,.011)]
        fork = [(*bole[10][:3],.063),(-.673,2.318,-.169,.087),
                (-.581,2.535,-.276,.076),(-.46,2.696,-.368,.059),
                (-.294,2.883,-.456,.061),(-.12,2.931,-.662,.046),
                (.08,3.215,-.731,.041),(.172,3.353,-.758,.035),
                (.491,3.52,-.607,.033),(.677,3.749,-.594,.021),
                (.86,3.786,-.587,.016),(1.069,3.991,-.419,.006)]
        broken = [(*bole[13][:3],.034),(-1.361,3.035,-.446,.057),(-1.63,3.182,-.419,.048),
                  (-1.72,3.341,-.529,.041),(-1.966,3.58,-.638,.036),
                  (-1.937,3.866,-.719,.023),(-2.127,3.964,-.757,.013)]
        bough(yard,rng,broken,detail=3)
        branchlets(yard,seed-5,broken,[(2,-.376,.151,-.303,True),
            (3,-.227,.631,-.024,True),(5,.211,.594,-.142,False)])
    else:
        bole = [(1.812,-.213,-.08,.177),(1.841,.193,-.111,.182),
                (1.782,.338,-.196,.139),(1.838,.557,-.207,.13),
                (1.683,.79,-.172,.146),(1.563,.951,-.161,.151),
                (1.522,1.141,-.026,.127),(1.433,1.241,.064,.109),
                (1.257,1.483,-.062,.126),(1.063,1.515,-.147,.104),
                (.897,1.786,-.22,.084),(.934,2.02,-.381,.068)]
        trunk = bough(yard,rng,bole,detail=9,torn=True)
        # Carry the end over the outer edge, clear of the low camera
        # sweeping west below the third arch.
        curl = [(*bole[7][:3],.072),(1.253,1.154,.093,.083),
                (.967,1.129,.118,.074),(.886,1.005,.051,.056),
                (.687,1.064,.04,.063),(.501,1.014,-.044,.057),
                (.263,1.075,-.141,.041),(.058,1.168,-.221,.037),
                (-.207,1.081,-.344,.024),(-.428,1.046,-.393,.011)]
        fork = [(*bole[9][:3],.059),(.861,1.576,-.298,.062),
                (.633,1.662,-.369,.054),(.385,1.61,-.441,.061),
                (.078,1.744,-.512,.044),(-.136,1.761,-.598,.042),
                (-.489,1.637,-.701,.033),(-.729,1.687,-.761,.028),
                (-1.171,1.766,-.927,.018),(-1.396,1.981,-.867,.014),
                (-1.577,1.941,-.947,.011),(-1.731,2.092,-.948,.004)]
    bind(yard,trunk,min(range(1,len(trunk.stations)-1),
                        key=lambda i: abs(trunk.stations[i].p[1]-1.401)))
    roots(yard,rng,bole,bay)
    bough(yard,rng,curl,detail=3)
    bough(yard,rng,fork,detail=5)
    if bay==1:
        pear(yard,curl[6],.174,.733)
        pear(yard,fork[9],.141,.249)
    else:
        pear(yard,fork[5],.193,.619)
    sign = 1 if bay==1 else -1
    branchlets(yard,seed+37,bole,[(8,-.318*sign,.357,-.236,False),
              (9,.476*sign,.719,-.429,True),(-2,-.219*sign,.749,-.319,False)])
    branchlets(yard,seed+41,curl,[(1,.291*sign,.28,-.143,False),
              (3,.354*sign,.347,.246,True),(5,.127*sign,.625,.102,False),
              (6,.418*sign,.443,.071,True),(8,.318*sign,.371,-.121,False),
              (9,.512*sign,.268,.095,True)])
    branchlets(yard,seed+67,fork,[(2,-.227*sign,.658,.166,True),
              (4,.401*sign,.649,-.137,False),(5,.62*sign,-.084,-.254,True),
              (6,-.461*sign,.647,.199,True),(7,.671*sign,.302,-.281,False),
              (8,-.154*sign,.677,-.114,True),(9,.722*sign,.193,-.021,True),
              (10,-.228*sign,.69,.198,False),(11,.421*sign,.491,.051,True)])
