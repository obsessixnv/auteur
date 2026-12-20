"""The first flowers of the Crown Garden have frozen on the tree."""

from math import cos, pi, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, seed_for, sub, unit
from .carve import Surface, orthogonal, radial, stem
from .fallen import DUFF
from .massif import noise
from .pruning import COPPER, FRUIT, INK, MADDER, PITH, bind, bough, branchlets, pear
from .spurs import blade
from .thaw import THAW, cover
from .winter import folded


IVORY = Surface('thaw', .098, (1,.918,.827))


def petal(yard, p, right, axis, size, curl, phase, *, raised=False):
    """Five of these cupped, notched scales make the winter flower."""
    normal = cross(right, axis)
    if not raised:
        outline = [(0,0,0),(.223,.337,.044),(.652,.513,.046),
                   (1,.328,.115),(.937,-.013,.071),(.884,-.296,.054),
                   (.574,-.412,.071)]
        if yard.draft:
            outline = [outline[i] for i in (0,2,3,5,6)]
        rows, normals, coords = [], [], []
        for u,w,v in outline:
            step = add(mul(axis,u), mul(right,w))
            bend = curl*u*u+v
            q = add(p,mul(add(step,mul(normal,bend)),size))
            if u==0:
                # The stalk vanishes in a crease in the frost or, on bare
                # stone, reaches into the joint between uneven flags.
                q = add(p,(0,.0007 if p[1] else -.022,0))
            rows.append(yard.point(q))
            n = unit(add(normal,add(mul(axis,-1.7*curl*u),mul(right,-w*.21))))
            normals.append(yard.frame.turn(n))
            coords.append((phase+w*.447,.267-.148*u))
        yard.face(IVORY,rows,normals,coords,'fallen petal')
        if p[1]:
            a,b = rows[:2]
            c = yard.point(add(p,(0,-.002,0)))
            n = unit(cross(sub(c,a),sub(b,a)))
            uv = [coords[0],(phase,.298),coords[1]]
            yard.face(IVORY,[a,c,b],[n]*3,uv,'fallen petal')
        return
    profile = ((0,.079),(.538,.521),(1,.312)) if yard.draft else (
        (0,.081),(.298,.341),(.685,.526),(1,.337))
    rows, coords = [], []
    for t,b in profile:
        row, uv = [], []
        for s in (-1,0,1):
            u = t*(1+.132*t*s-.127*(1-abs(s))*t*t)
            w = b*(s+.13*t)
            y = curl*u*u+.184*w*w+.05*abs(s)
            off = add(mul(right,w),add(mul(axis,u),mul(normal,y)))
            row.append(add(p,mul(off,size)))
            uv.append((phase+.42*w,.261-.144*t))
        rows.append(row)
        coords.append(uv)
    yard.patch(IVORY,rows,coords,'petal',both=True)


def flower(yard, rng, at, face, size):
    """A pale five-point cup around the dark anthers. Open a few flattened
    along the ground as well as the ones left on the new spurs."""
    axis = unit(face)
    u = orthogonal(axis)
    v = cross(axis,u)
    phase = rng.uniform(0,tau)
    for k in range(5):
        direction = radial(u,v,k*tau/5+phase+rng.uniform(-.094,.18))
        right = cross(direction,axis)
        petal(yard,at,right,direction,size*rng.uniform(.784,1.14),
              rng.uniform(.199,.653),phase+k*.113,raised=True)
    throat = add(at,mul(axis,-size*.187))
    p = add(at,mul(axis,-size*.116))
    end = add(at,mul(axis,size*.297))
    stem(yard,[(*throat,.0013),(*p,size*.224),(*end,size*.248)],5,
         PITH,'flower centre',cap=True)
    if not yard.draft:
        for k in range(4):
            spread = radial(u,v,phase+.071+tau*k/4)
            tip = add(end,add(mul(axis,size*(.064+.037*k)),mul(spread,size*.21)))
            stem(yard,[(*at,size*.019),(*tip,size*.037)],3,FRUIT,'anther',cap=True)


def bank(yard, seed, length, width, height):
    """The wind drives a low ragged shelf across the opening. It thins
    to bare stone in front, with an outlying curl behind the pier."""
    count = max(8,int(length/(.251 if yard.draft else .161)))
    rows, coords = [], []
    crosswise = 6 if yard.draft else 9
    for k in range(crosswise+1):
        u = 2*k/crosswise-1
        row, uv = [], []
        for i in range(count+1):
            t = i/count
            w = sin(t*pi)**.662
            q = noise(t*4.44, .451*u, seed)
            r = noise(t*10.83, 2.71*u, seed+741)
            g = noise(t*21.99, 5.13*u, seed+17)
            x = length*(t-.5)+.047*g+.164*(1-u*u)
            z = width*(-u*(.29+w*(.732+.391*q))+.476*q+.291*r)+.033*g
            h = height*(w*(.855+.536*q+.381*r+.327*g)-.921*abs(u+.184)**1.257)
            h += .009*g-.006
            if not 0<i<count or k in (0,crosswise):
                h = -.033
            row.append((x,h,z))
            uv.append((x/.717+.151*u,.266+.097*r+.063*g+.164*u))
        rows.append(row)
        coords.append(uv)
    yard.patch(THAW,rows,coords,'wind crust')
    return rows


def scatter(yard, seed, span, width, height, count):
    """Place a long concentration and a thinner windward tail. A buried
    petiole keeps the far tip of each twisted leaf clear of the ground."""
    rng = Random(seed)
    bed = bank(yard,seed,span,width,height)
    for j in range(count):
        f = rng.triangular(-.564,.697,.023)
        x = f*span
        z = width*(rng.triangular(-.993,1.76,.141)+.529*sin(f*6.811))
        y = cover(bed,x,z)
        a = rng.triangular(-.996,1.277,-.016)+(.5*tau if j%5==1 else 0)
        flat = radial(X,Z,a)
        size = rng.uniform(.116,.277)
        target = cover(bed,x+size*flat[0],z+size*flat[2])
        pitch = max(-.221,min(.47,(target-y)/size+.157))
        axis = unit(add(flat,(0,pitch,0)))
        broad = add(cross(flat,Y),(0,rng.uniform(-.278,.293),0))
        p = (x,y+.006,z)
        plump = rng.uniform(.199,.334)
        curl = rng.uniform(-.411,.033)
        colour = MADDER if rng.random()<.529 else DUFF
        twist = rng.uniform(-.933,1.071)
        if size<.192 and abs(twist)<.853:
            blade(yard,p,axis,broad,size,plump,curl,colour,fine=not yard.draft)
        else:
            folded(yard,p,axis,broad,size,plump,curl,colour,twist)
        toe = add(p,mul(flat,-.133*size))
        stem(yard,[(toe[0],-.024,toe[2],.0023),(*p,.0034),
                   (*add(p,mul(axis,.196*size)),.0016)],3,PITH,'buried stem')
        for i in range(rng.randint(2,5)):
            u = x + rng.uniform(-.209,.233)
            v = z + rng.uniform(-.201,.267)
            h = cover(bed,u,v)
            size = rng.uniform(.029,.086)
            direction = radial(X,Z,a+rng.uniform(-1.471,.749))
            petal(yard,(u,h,v),cross(direction,Y),direction,size,
                  rng.uniform(.036,.349),rng.random())
        if j in (0,7):
            u = x+rng.uniform(.117,.279)
            v = z+rng.uniform(-.181,.119)
            h = cover(bed,u,v)
            at = (u,h+.009,v)
            stem(yard,[(u,-.021,v,.0038),(*at,.0056)],4,INK,'fallen spur')
            flower(yard,rng,at,(.237,1,.226),rng.uniform(.043,.061))


def spray(yard, rng, root, reach, blooms=3):
    """Whippy new wood carries the handful of buds which escaped pruning."""
    at = root[:3]
    lean = unit(reach)
    side = orthogonal(lean)
    path = []
    for k in range(6):
        joint = mul(reach,k/5)
        if k:
            twist = radial(side,cross(lean,side),1.497*k+rng.uniform(-.661,.76))
            joint = add(joint,mul(twist,rng.uniform(.016,.049)))
        path.append((*add(at,joint),(.013,.015,.011,.009,.006,.0037)[k]))
    stem(yard,path,5,INK,'yearling')
    offset = rng.uniform(-.919,1.14)
    for j in range(blooms):
        p = path[(5,3,4,2)[j]][:3]
        angle = rng.uniform(.991,1.97)*j+offset
        axis = radial(side,cross(lean,side),angle)
        face = unit(add(axis,add(mul(lean,.77),(.031,.153,.741))))
        q = add(p,mul(axis,rng.uniform(.039,.098)))
        tip = add(q,mul(face,rng.uniform(.031,.066)))
        stem(yard,[(*p,.006),(*q,.005),(*tip,.004)],4,INK,'spur')
        flower(yard,rng,tip,face,rng.uniform(.037,.068))
        if j==1:
            aim = unit(add(mul(axis,-.641),add(mul(lean,.794),(.112,.182,.097))))
            folded(yard,q,aim,cross(face,aim),.151,.333,-.16,MADDER,.54)


def peg(yard, limb, fraction, back):
    """The staple passes through a pair of wire ties into the stone."""
    n = round(fraction*(len(limb.stations)-1))
    bind(yard,limb,n)
    x,y,z = limb.stations[n].p
    r = limb.stations[n].radius
    stem(yard,[(x+.018,y+.057,back,.011),(x,y,z,.009),
               (x-.004,y-.012,z+r+.013,.008)],5,COPPER,'training nail',cap=True)


def lancet(yard, seed):
    """The oldest bough runs along the west sill. A short iron pin is
    still in the bark where the gardener bent it under the glass."""
    rng = Random(seed)
    main = [(-1.687,-.061,.102,.136),(-1.82,.129,.251,.133),
            (-1.803,.286,.232,.116),(-1.956,.541,.223,.092),
            (-1.912,.747,.232,.093),(-1.818,.916,.273,.077),
            (-1.84,1.044,.384,.093),(-1.738,1.208,.389,.112),
            (-1.531,1.321,.326,.081),(-1.274,1.284,.298,.075),
            (-1.158,1.375,.367,.061),(-.898,1.382,.422,.067),
            (-.739,1.325,.448,.048),(-.673,1.226,.423,.043),
            (-.402,1.238,.392,.046),(-.261,1.321,.429,.037),
            (-.037,1.339,.464,.036),(.056,1.294,.471,.029),
            (.279,1.309,.457,.031),(.397,1.431,.417,.024),
            (.579,1.495,.402,.018),(.812,1.493,.369,.007)]
    leader = bough(yard,rng,main,detail=6)
    peg(yard,leader,.224,.036)
    peg(yard,leader,.719,.023)
    for j,line in [
        (1,[(-1.659,.131,.311,.081),(-1.481,.071,.332,.062),
           (-1.362,.093,.463,.049),(-1.216,.061,.477,.051),
           (-1.104,.053,.619,.022),(-.871,-.031,.699,.009)]),
        (2,[(-1.991,.217,.254,.068),(-2.089,.121,.378,.051),
           (-2.199,.142,.396,.059),(-2.341,.069,.521,.048),
           (-2.343,.066,.661,.027),(-2.471,-.041,.765,.011)]),
        (4,[(-2.044,.647,.243,.047),(-2.147,.661,.211,.032),
           (-2.276,.539,.186,.028),(-2.444,.494,.212,.013),(-2.613,.379,.103,.007)]),
        (5,[(-1.626,.876,.239,.052),(-1.541,.783,.207,.051),
           (-1.445,.829,.214,.028),(-1.273,.737,.201,.026),(-1.114,.793,.129,.009)])]:
        bough(yard,rng,[(*main[j][:3],line[0][3]*.71),*line],detail=1)
    stump = [(*main[7][:3],.063),(-1.866,1.365,.298,.079),
              (-1.913,1.624,.179,.077),(-2.044,1.787,.137,.067),
              (-2.027,1.867,.128,.071),(-2.049,1.983,.137,.063)]
    bough(yard,rng,stump,detail=3,torn=True)
    second = [(*stump[4][:3],.028),(-1.908,2.01,.176,.041),
              (-1.766,2.037,.214,.027),(-1.572,2.173,.148,.029),
              (-1.333,2.206,.134,.023),(-1.278,2.317,.123,.02),
              (-1.162,2.451,.137,.009),(-1.179,2.713,.149,.004)]
    bough(yard,rng,second,detail=1)
    branchlets(yard,seed+21,second,[(3,.311,.112,.155,False),(6,-.158,.393,.077,True)])
    branchlets(yard,seed+67,main,[(8,.187,-.23,.174,False),(10,.143,.447,.113,True),
                (14,-.342,.169,.171,False),(16,.401,.161,.119,False),
                (19,.192,-.138,.216,True),(21,.497,.267,.043,False)])
    pear(yard,second[3],.222,.143)
    pear(yard,main[18],.157,.619)
    spray(yard,rng,stump[3],(-.186,.398,.076))
    spray(yard,rng,main[11],(-.171,.271,.143),2)


def elbow(yard, seed):
    """A pollard in the mortar of the south return, trained in the
    direction of the bell. One spray curls back toward the chair."""
    rng = Random(seed)
    leg = [(1.722,-.076,.071,.106),(1.593,.136,.184,.128),
           (1.517,.288,.178,.099),(1.331,.364,.191,.081),
           (1.261,.509,.182,.094),(1.317,.693,.148,.083),
           (1.248,.787,.085,.081),(1.271,1.007,.061,.094),
           (1.146,1.167,.104,.082),(1.112,1.408,.063,.071),
           (.947,1.487,.062,.071),(.829,1.481,.064,.057),
           (.603,1.327,.13,.051),(.326,1.336,.08,.063),
           (.162,1.429,.088,.051),(-.024,1.392,.057,.047),
           (-.257,1.557,.047,.044),(-.378,1.717,.118,.049),
           (-.618,1.684,.086,.041),(-.872,1.728,.096,.033),
           (-1.054,1.651,.099,.031),(-1.128,1.493,.076,.027),
           (-1.361,1.479,.127,.019),(-1.497,1.362,.128,.016),
           (-1.659,1.39,.084,.008)]
    lateral = bough(yard,rng,leg,detail=5)
    peg(yard,lateral,.443,-.089)
    peg(yard,lateral,.732,-.076)
    for j,line in [
        (1,[(1.743,.152,.206,.091),(1.924,.119,.23,.076),
            (2.077,.191,.208,.052),(2.251,.084,.301,.041),(2.412,-.044,.419,.015)]),
        (3,[(1.169,.234,.196,.067),(.933,.201,.192,.051),
            (.901,.148,.184,.036),(.744,.109,.264,.039),(.563,.047,.398,.027),
            (.399,-.021,.44,.009)]),
        (4,[(1.086,.468,.179,.049),(.912,.376,.212,.032),
            (.856,.207,.231,.036),(.773,.11,.271,.027),(.757,-.013,.493,.011)])]:
        bough(yard,rng,[(*leg[j][:3],line[0][3]*.73),*line],detail=2)
    rise = [(*leg[8][:3],.041),(1.318,1.298,.122,.061),
          (1.326,1.552,.128,.056),(1.284,1.697,.147,.05),
          (1.139,1.803,.121,.047),(1.091,2.041,.096,.031),
          (.877,2.206,.083,.027),(.751,2.407,.111,.022),
          (.727,2.523,.123,.017),(.826,2.77,.091,.007)]
    bough(yard,rng,rise,detail=2)
    cut = [(*leg[14][:3],.039),(.157,1.601,.094,.048),
           (.301,1.708,.092,.057),(.328,1.833,.123,.042)]
    bough(yard,rng,cut,detail=1,torn=True)
    branchlets(yard,seed+77,rise,[(2,.334,-.201,.12,True),(4,.251,.133,.037,False),
                (5,-.137,.31,.162,True),(6,-.552,.318,.113,False),(8,-.211,.396,.059,True)])
    branchlets(yard,seed+73,leg,[(9,-.31,.398,.109,False),(13,.038,-.413,.094,True),
                (18,-.099,.451,.092,False),(19,-.431,.221,.067,True),
                (21,-.073,-.427,.217,False),(24,-.307,.073,.12,True)])
    bearing = [(*rise[6][:3],.021),(.711,2.171,.159,.024),(.581,2.089,.166,.019),
               (.431,2.109,.147,.014),(.347,2.182,.154,.006)]
    bough(yard,rng,bearing)
    pear(yard,bearing[3],.171,.476)
    pear(yard,leg[19],.227,.731)
    spray(yard,rng,leg[16],(-.176,.287,.223),3)
    spray(yard,rng,bearing[4],(-.164,.147,.078),2)


def pollard(yard, seed):
    """The other tree in the pair is dead. Wire holds one dry fork
    in place, the rest has been cut back, leaving a row of dark spurs."""
    rng = Random(seed)
    base = [(-.29,-.079,.177,.167),(-.398,.138,.191,.167),
            (-.493,.36,.171,.111),(-.634,.498,.175,.094),
            (-.747,.61,.151,.117),(-.701,.808,.105,.094),
            (-.754,.937,.069,.081),(-.71,1.148,.111,.111),
            (-.516,1.236,.084,.093),(-.49,1.35,.107,.081)]
    limb = bough(yard,rng,base,detail=5,torn=True)
    peg(yard,limb,.696,-.056)
    for j,line in [
        (1,[(-.587,.133,.277,.104),(-.738,.149,.246,.076),
            (-.843,.101,.194,.058),(-.973,.072,.258,.044),(-1.237,-.019,.395,.022)]),
        (2,[(-.296,.317,.223,.094),(-.211,.179,.267,.078),
            (-.128,.137,.229,.077),(.044,.109,.33,.041),(.281,-.017,.454,.017)]),
        (3,[(-.71,.318,.271,.068),(-.703,.121,.382,.053),(-.476,.046,.483,.021),
            (-.464,-.017,.497,.008)])]:
        bough(yard,rng,[(*base[j][:3],line[0][3]*.71),*line],detail=2)
    reach = [(*base[6][:3],.046),(-.571,1.074,.146,.069),
             (-.406,1.086,.131,.054),(-.201,.977,.083,.057),
             (-.117,1.01,.138,.067),(.104,1.174,.132,.047),
             (.309,1.162,.097,.038),(.447,1.198,.099,.029),
             (.528,1.348,.127,.034),(.609,1.382,.13,.024),
             (.716,1.341,.158,.016),(.88,1.411,.094,.007)]
    arm = bough(yard,rng,reach,detail=3)
    peg(yard,arm,.628,-.077)
    branchlets(yard,seed+966,reach,[(3,.288,-.169,.173,False),(6,.22,.307,.14,False),
               (8,-.127,.211,.119,True),(10,.164,-.131,.114,False)])
    fork = [(*base[7][:3],.052),(-.757,1.36,.129,.072),
            (-.841,1.536,.142,.054),(-1.033,1.574,.11,.056),
            (-1.179,1.513,.139,.043),(-1.244,1.557,.109,.032),
            (-1.229,1.747,.133,.029),(-1.132,1.857,.095,.023),
            (-1.044,1.906,.089,.016),(-1.012,2.171,.131,.006)]
    bough(yard,rng,fork,detail=3)
    branchlets(yard,seed+7,fork,[(2,-.032,.382,.082,False),(4,-.381,-.154,.171,True),
            (5,-.443,.044,.127,False),(7,.294,.312,.127,False),
            (8,.128,.454,.077,True),(9,.294,.147,.089,False)])
    pear(yard,fork[4],.211,.547)


def broken(yard, seed, *, empty=False):
    """Crushed on the bloom end, the same six ribs as the hanging pears.
    A thorn of gilded sheet has sprung out of the empty one."""
    rng = Random(seed)
    tilt = rng.uniform(-.041,.039)
    def point(t,r=0,a=0):
        x = t-.792+.019*r*sin(a)
        y = .119+(.255+tilt)*t+r*cos(a)
        z = r*sin(a)+.082*sin(3.21*t)
        return x, y*.31 if y<0 else y, z
    def cap(section,name,finish):
        stem(yard,[(*point(t),r) for t,r in section],10 if yard.draft else 13,
             finish,name,cap=True)
    cap([(-.038,.017),(.016,.09),(.084,.079),(.119,.176),(.181,.153)],
        'bearing',COPPER)
    cap([(1.351,.205),(1.392,.256),(1.479,.103),(1.533,.09),(1.607,.019)],
        'finial',COPPER)
    profile = [(.126,.143),(.241,.192),(.397,.166),(.517,.224),(.734,.324),
               (.877,.458),(1.022,.5),(1.124,.512),(1.233,.451),(1.337,.37),(1.399,.216)]
    for j in range(6):
        path = []
        for i,(t,r) in enumerate(profile):
            angle = tau*j/6+.214*sin(4.79*t)+.079
            r *= rng.uniform(.907,1.056)
            if j in (0,1):
                r += (.07 if j else -.198)*sin(t*pi/1.39)
            if j==2 and i>6:
                angle += .167
            if i>=6 and j==1:
                r += (i-5)*(.067 if empty else .038)
                angle += .121*(i-5)
            if i==10:
                r = .211
            path.append((*point(t,r,angle),.021+.006*sin(7*t)))
        n = 4 if yard.draft else 5
        if j==1:
            path = path[:9]
        if j==0 and empty:
            path = path[:5]
        stem(yard,path,n,COPPER,'crumpled rib',cap=True)
    for t,r in ((.194,.181),(1.328,.369)):
        n = 13 if yard.draft else 18
        hoop = []
        for k in range(n+1):
            a = tau*k/n
            draw = .054*sin(a*3+seed)
            hoop.append((*point(t+.026*cos(a),r+draw,a),.031))
        if t>1:
            for k in (n//3+1,n*3//4):
                p = hoop[k][:3]
                stem(yard,[(*add(p,(-.047,-.014,0)),.019),(*p,.051),
                            (*add(p,(.047,-.029,0)),.016)],6,COPPER,'rose pin',cap=True)
            if empty:
                hoop = hoop[4:]
                hoop[0] = (*point(t-.219,r+.237,tau*4/n),.016)
        stem(yard,hoop,5,COPPER,'broken band',cap=True)
    if not empty:
        # A bruised fruit lies loose against the ribs. It is cold.
        shape = [(.343,.029),(.436,.121),(.686,.158),(.934,.279),
                 (1.095,.346),(1.198,.319),(1.321,.111),(1.339,.02)]
        rows, tex = [], []
        for i,(t,r) in enumerate(shape):
            n = 10 if yard.draft else 15
            row = []
            for j in range(n):
                a = tau*j/n+t*.427
                p = point(t+r*.033*sin(5*a),r*(1+.144*sin(a*5-.12)),a)
                row.append(add(p,(0,-.139,.072)))
            rows.append(row)
            tex.append([(j/n,i*.082) for j in range(n+1)])
        yard.patch(FRUIT,rows,tex,'bruised pear',wrap=True)
    for j in (-1,0,1):
        path = []
        for i,(t,r) in enumerate(((1.48,.064),(1.346,.291),(1.282,.397),
                (1.26,.438),(1.217,.469),(1.136,.473),(1.093,.501))):
            a = j*.945+.111*sin(7.9*t)
            if empty and j==1:
                r += i*.061
                t += i*.021
            path.append((*point(t,r,a),(.01,.024,.044,.061,.043,.024,.005)[i]))
        stem(yard,path,5,COPPER,'pressed calyx')
    root = point(-.014)
    eye = []
    for k in range(11):
        a = tau*k/10
        eye.append((*add(root,(.087*cos(a)-.071,.048*sin(a),.019*sin(a))),.018))
    stem(yard,eye,5,COPPER,'hanger')
    # A little of the chain comes down with the cup. Alternate the planes
    # of the eyes. Flatten the last ones where they hit the pavement.
    for k in range(2 if empty else 4):
        cx = root[0]-.218-k*.137
        h = (.067,.048,.035,.017)[k]
        dx = .037*k*k
        crossbar = (0,.863,-.29) if k%2 else (0,.174,.973)
        link = []
        for i in range(9):
            a = tau*i/8
            p = (cx+.091*cos(a),h+.011*cos(2*a),dx-.049*k*cos(a))
            link.append((*add(p,mul(crossbar,.061*sin(a))),.018))
        stem(yard,link,4,COPPER,'chain')


def walltrees(yard, centre):
    from castle import garden
    pitch = (garden.BELFRY-garden.N)/5
    def at(side,bay,z=0):
        x = side*(garden.X-z)
        yard.place(centre,(x,garden.Y,garden.N+pitch*(bay+.5)),-90*side,1)
    at(-1,3)
    lancet(yard,18713)
    yard.place(centre,(-7.717,garden.Y,garden.BELFRY),180,1)
    elbow(yard,63471)
    yard.place(centre,(7.717,garden.Y,garden.BELFRY),180,1)
    pollard(yard,38411)
    # New shoots from last season's cuts, well behind the balustrade.
    rng = Random(13769)
    at(-1,2,.714)
    spray(yard,rng,(-.702,1.751,.164),(-.181,.101,.144),3)
    spray(yard,rng,(.518,1.718,.121),(.128,.269,.154),4)
    spray(yard,rng,(-.273,2.512,-.459),(-.474,.018,.116),3)
    spray(yard,rng,(1.322,3.033,-.641),(.156,.341,-.092),3)
    spray(yard,rng,(-.218,.558,.296),(-.101,.103,-.021),3)
    for p in ((.292,.541,.067),(.356,.546,.003),(-.333,.548,.046)):
        stem(yard,[(p[0],.503,p[2],.004),(*p,.0046)],4,INK,'fallen spur')
        flower(yard,rng,p,(.23,.498,.217),rng.uniform(.043,.066))
    at(1,1)
    spray(yard,rng,(-.526,1.913,.018),(.181,.251,.114),2)
    spray(yard,rng,(-.46,2.696,-.368),(-.224,.376,.103),3)
    at(1,3)
    spray(yard,rng,(1.063,1.515,-.147),(.187,.392,.137),4)
    spray(yard,rng,(.385,1.61,-.441),(.211,.224,.174),3)
    for j,(x,z,turn,scale) in enumerate((
            (-9.103,-43.274,68,.298),(-8.617,-46.953,151,.244),
            (9.13,-50.831,-51,.285))):
        yard.place(centre,(x,garden.Y,z),turn,scale)
        broken(yard,487+j*17,empty=j!=1)


def winters(yard, centre):
    from castle import garden
    # Gales drive the fallen flowers against the sheltered west windows.
    # The far end catches a broader wash at the back of the empty bays.
    heaps = [
        (-8.153,-34.961,27,2.127,.441,.093,21),
        (-9.257,-37.72,54,1.573,.361,.114,17),
        (-9.628,-40.86,94,2.106,.227,.098,23),
        (-9.624,-43.961,112,1.421,.218,.153,13),
        (-9.384,-46.297,71,2.351,.418,.113,22),
        (-8.412,-49.822,27,2.972,.359,.081,34),
        (-9.172,-51.891,101,2.239,.393,.176,22),
        (-9.02,-55.713,76,3.519,.487,.103,29),
        (-9.077,-58.179,29,1.302,.237,.179,14),
        (-6.42,-59.913,-32,2.772,.349,.127,18),
        (7.168,-60.241,133,2.903,.449,.163,28),
        (8.168,-58.74,86,1.953,.523,.092,22),
        (9.087,-55.765,-75,2.542,.406,.147,24),
        (9.124,-52.243,-63,2.547,.509,.126,22),
        (8.959,-48.461,-107,2.673,.337,.089,31),
        (9.427,-43.987,-111,1.216,.223,.171,15),
        (9.617,-39.843,-92,2.146,.318,.138,23),
        (8.996,-37.541,-124,2.772,.258,.107,18),
        (7.871,-34.617,-163,2.985,.407,.116,31),
    ]
    for j,(x,z,yaw,w,d,h,n) in enumerate(heaps):
        yard.place(centre,(x,garden.Y,z),yaw,1)
        scatter(yard,seed_for(683,'blossoms'+str(j)),w,d,h,n)
    walltrees(yard,centre)
