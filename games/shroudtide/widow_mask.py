"""Porcelain portrait and living tide pool of the Widow.

The origin is level with the eyes. Dress the back of the mask separately so
the moving chin can leave the throat exposed during the summons.
"""
from math import sin as widSin, cos as widCos, pi as widPi, exp as widExp
from random import Random as widRandom
from widow_carve import (
    widCarving, widAdd, widAlong, widArc, widMix, widUnit,
)
from widow_dye import widFaceUV


# Width and front profile from the scalp to the small, pointed chin.
widContours = (
    (-.353,.016,-.143),(-.347,.045,-.176),(-.335,.068,-.193),
    (-.317,.087,-.206),(-.286,.116,-.210),(-.245,.153,-.211),
    (-.190,.187,-.220),(-.152,.206,-.220),(-.102,.227,-.220),
    (-.056,.244,-.233),(-.008,.244,-.240),(.046,.241,-.251),
    (.095,.244,-.253),(.18,.245,-.247),(.254,.220,-.222),
    (.315,.165,-.162),(.356,.096,-.090),(.376,.022,-.033),
)
widBridge = (
    (-.16,.0,.021),(-.137,.006,.020),(-.127,.027,.013),
    (-.118,.063,.023),(-.109,.081,.030),(-.095,.084,.032),
    (-.076,.071,.030),(-.041,.055,.028),(.002,.034,.028),
    (.044,.017,.031),(.096,.002,.030),(.14,.0,.021),
)


def widCurve(contours,y):
    """Catmull-Rom interpolation through the measured sections."""
    if y <= contours[0][0]:
        return contours[0][1:]
    if y >= contours[-1][0]:
        return contours[-1][1:]
    i = next(i for i,row in enumerate(contours) if row[0]>=y)
    a,b,c,d = contours[max(0,i-2)],contours[i-1],contours[i],contours[min(len(contours)-1,i+1)]
    f = (y-b[0])/(c[0]-b[0])
    def at(j):
        return b[j]+.5*f*(c[j]-a[j]+f*(2*a[j]-5*b[j]+4*c[j]-d[j]+f*(3*(b[j]-c[j])+d[j]-a[j])))
    return at(1),at(2)


def widGaussian(x,y,w,h):
    return widExp(-((x/w)**2+(y/h)**2))


def widPorcelain(x,y,socket=True):
    w,front = widCurve(widContours,y)
    ratio = min(1.,abs(x)/w)
    nose,bridge = widCurve(widBridge,y)
    side = abs(x)
    ex = side-.106
    z = .025+(front-.025)*(1-ratio*ratio)**.405
    z -= nose*widExp(-(x/bridge)**2)
    z -= .036*widGaussian(side-.035,y+.110,.018,.014)
    z += .009*widGaussian(side-.026,y+.122,.011,.006)
    z += .003*widGaussian(x,y+.146,.008,.019)
    z -= .006*widGaussian(side-.013,y+.151,.009,.020)
    # The hollow above a high cheek bone and the weight of the brow.
    z -= .022*widGaussian(ex-.036,y+.057,.062,.047)
    z += .017*widGaussian(ex-.014,y+.148,.053,.066)
    z -= .011*widGaussian(ex,y-.051+ex*.15,.078,.028)
    if socket:
        z += .039*widGaussian(ex,y-.012,.067,.039)
    z -= .017*widGaussian(x,y+.191,.090,.045)
    z += .007*widGaussian(x,y+.246,.058,.022)
    z -= .009*widGaussian(x,y+.291,.048,.03)
    return z


def widMouth(x):
    return -.188-.013*min(1.7,(x/.091)**2)+.002*widCos(x*74)


def widChinCut(x,y):
    return y+(widMouth(x)+.188)*max(0.,1.-abs(y+.188)/.062)


def widSculpt(m,chin):
    ys = [-.353,-.347,-.339,-.330,-.319,-.304,-.289,-.274,-.258,-.244,
          -.232,-.222,-.213,-.206,-.198,-.194] if chin else [
          -.185,-.179,-.173,-.166,-.159,-.152,-.145,-.138,-.131,-.126,
          -.122,-.119,-.116,-.113,-.110,-.107,-.104,-.101,-.098,-.095,
          -.089,-.082,-.074,-.066,-.058,-.050,-.042,-.034,-.026,-.018,
          -.010,-.002,.007,.016,.025,.034,.043,.052,.061,.071,.081,
          .091,.102,.114,.126,.138,.152,.168,.184,.201,.218,.236,
          .254,.271,.288,.305,.320,.335,.348,.360,.370,.376]
    rows = []
    for y in reversed(ys):
        width,_ = widCurve(widContours,y)
        ring = []
        # Even spacing across the nose and a closer wrap at the temples.
        for i in range(77):
            f = i/38-1
            x = width*(f+.18*f**3-.18*f**7)
            yy = widChinCut(x,y)
            ring.append((x,yy,widPorcelain(x,yy)))
        rows.append(ring)
    m.mesh("mask",rows,uv=[[widFaceUV(p) for p in row] for row in rows])
    # Dark clay follows the chipped rim into the gap where both halves meet.
    cut = rows[0 if chin else -1]
    m.mesh("hide",[cut,[widAdd(p,(0,.004 if chin else -.004,.057)) for p in cut]],
           flip=chin)
    if chin:
        m.mesh("hide",[rows[-1],[widAdd(p,(0,.006,.098)) for p in rows[-1]]],flip=True)
    for sign in (-1,1):
        wing = [row[0 if sign<0 else -1] for row in rows]
        m.mesh("hide",[wing,[widAdd(p,(-sign*.066,.002,.081)) for p in wing]],double=True)


def widLip(m,lower):
    # A thin dark slip of enamel on either side of the opening.
    rows = []
    for j in range(6):
        f = j/5
        row = []
        for i in range(41):
            x = .091*(i/20-1)
            shape = max(.004,1.-(x/.092)**2)
            ridge = .009*widExp(-((abs(x)-.023)/.018)**2)
            thickness = shape*(.025 if lower else .013+ridge)
            y = widMouth(x)+(-1 if lower else 1)*(.001+f*thickness)
            z = widPorcelain(x,y)-shape*(.008+.010*widSin(f*widPi))-.001
            row.append((x,y,z))
        rows.append(row)
    m.mesh("hide",rows,flip=not lower)
    m.wire("jet",rows[0],[.0006+.0028*widSin(i*widPi/40) for i in range(41)],4)


def widEye(side,t):
    x = side*(.106+.059*t)
    y = -.003+.008*t+.003*t*t
    z = widPorcelain(x,y,False)+.008
    return x,y,z


def widLids(m,side):
    # Separate ridges for lashes, tarsal crease and the bags below the eyes.
    for sign in (-1,1):
        rim, malar, strip, margin = [],[],[],[]
        for i in range(29):
            t = i/14-1
            x,y,z = widEye(side,t)
            h = max(.01,1-t*t)**.73
            y += sign*h*(.019 if sign>0 else .015)
            rim.append((x,y,z-.007*h))
            malar.append((x,y+sign*(.004+.005*h),z-.006*h))
            strip.append((x,y+sign*(.006+.012*h),z+.005))
            ox = x+side*.014*t
            oy = y+sign*(.009+.028*h)
            margin.append((ox,oy,widPorcelain(ox,oy)+.004))
        lids = [rim,malar,strip,margin]
        m.mesh("mask",lids,uv=[[widFaceUV(p) for p in row] for row in lids],double=True)
        m.wire("jet",rim,[.001+(.0054 if sign>0 else .0027)*widSin(i*widPi/28) for i in range(29)],5)
        if sign>0:
            end = rim[-2]
            m.thorn("jet",end,widAdd(end,(side*.021,.003,.012)),
                    widAdd(end,(side*.045,.019,.035)),.004)
            crease = [widAdd(p,(0,.003,0)) for p in strip[4:-3]]
            m.wire("hide",crease,.0018,4)
        else:
            m.wire("hide",strip[3:-3],.001,4)
    globe = []
    for j in range(7):
        f = j/3-1
        row = []
        for i in range(29):
            t = i/14-1
            x,y,z = widEye(side,t)
            h = max(.01,1-t*t)**.70
            row.append((x,y-f*h*.019,z-.004-.009*h*(1-f*f)))
        globe.append(row)
    m.mesh("jet",globe,flip=side<0)
    # Thin, broken, upswept mourning brows rise close to the nose.
    arch = []
    for i in range(24):
        t = i/23
        x = side*(.038+.152*t)
        y = .074+.007*widSin(widPi*t)-.039*t*t+.004*side
        arch.append((x,y,widPorcelain(x,y)-.003))
    m.rod("hide",[(*p,.003+.005*widSin(widPi*i/23),.003) for i,p in enumerate(arch)],
          6,guide=(0,1,0))
    m.wire("jet",[widAdd(p,(0,.004,-.001)) for p in arch[2:]],
           [.00055+.0029*widSin(widPi*i/21) for i in range(22)],4)


def widLens():
    m = widCarving()
    for side in (-1,1):
        x,y,z = widEye(side,-.076)
        p = x,y,z-.015
        m.oval("glass",p,(.011,.013,.005),14,8)
        m.oval("jet",widAdd(p,(0,0,-.005)),(.0042,.010,.002),10,6)
        m.oval("salt",widAdd(p,(-.004,.003,-.006)),.00265,7,5)
    return m


def widFilter(m,lower):
    # The long outside plates slide past one another in the closed mask.
    # At full cry the short central row leaves an opening above the tongue.
    sign = 1 if lower else -1
    gum = []
    for i in range(33):
        x = (i-16)*.00712
        y = widMouth(x)
        z = widPorcelain(x,y)+(.031 if lower else .017)
        edge = abs(x)/.114
        length = (.041 if lower else .034)+.079*edge**1.8
        length *= .99+.24*widSin(i*3.4+sign)+.13*widSin(i*1.65)
        gum.append((x,y-sign*.005,z+.004))
        a = (x,y-sign*.016,z+.001)
        b = (x,y+sign*.007,z-.001)
        c = (x*.969,y+sign*length*.571,z+.008+.009*edge)
        d = (x*(.901-.183*edge)+.002*widSin(i*1.71),y+sign*length,z+.029+.022*edge)
        m.rod("bone" if i%3==0 else "salt",[
            (*a,.0039,.0038),(*b,.0035,.0031),
            (*c,.0028,.0023),(*d,.0005,.0008)],4,smooth=False)
    m.wire("gill",gum,[.007+.005*abs(i/16-1) for i in range(33)],6)
    for side in (-1,1):
        for i in range(6):
            x = side*(.106+i*.009)
            y = widMouth(x)
            z = widPorcelain(x,y)+(.024 if lower else .015)
            p = (x,y-sign*.023,z+.017)
            q = (x*(.958 if lower else .886),y+sign*.031,z+.014)
            r = (x*(.864 if lower else .647),y+sign*(.104-.009*i),z+.031)
            m.rod("gill" if i%2 else "hide",
                  [(*p,.009,.011),(*q,.007,.008),(*r,.003,.004)],5)


def widMask():
    m = widCarving()
    widSculpt(m,False)
    widLip(m,False)
    for s in (-1,1):
        widLids(m,s)
        # Recessed paired nostrils below the alar wings.
        points = []
        for i in range(11):
            a = i/10
            x = s*(.015+.028*a)
            y = -.124+.008*widSin(a*widPi)+.002*a
            points.append((x,y,widPorcelain(x,y)-.0025))
        m.wire("jet",points,[.0007+.0038*widSin(i*widPi/10) for i in range(11)],5)
    widFilter(m,False)
    m.oval("jet",(0,.050,.054),(.25,.312,.238),22,14)
    m.oval("jet",(0,-.167,-.060),(.175,.129,.117),16,10)
    # Curved rugae stop inside the mouth. The deep cavity remains black.
    for j in range(3):
        arch=[]
        for i in range(15):
            theta = widPi*i/14
            arch.append((.109*widCos(theta),-.214+.055*widSin(theta),
                         -.161-.009*j+.041*widCos(theta)**2))
        m.wire("hide" if j%2==0 else "gill",arch,.0055,5)
    return m


def widJaw():
    m = widCarving()
    widSculpt(m,True)
    widLip(m,True)
    widFilter(m,True)
    m.oval("jet",(0,-.256,-.068),(.13,.089,.129),18,9)
    m.oval("gill",(0,-.219,-.139),(.085,.044,.036),13,7)
    for s in (-1,1):
        for i in range(5):
            p = (s*(.011+.017*i),-.191,-.166+.004*i)
            q = widAdd(p,(s*.014,.031,.023))
            r = widAdd(p,(-s*.013,.059-.004*i,.079))
            m.thorn("gill" if i%2==0 else "hide",p,q,r,.009,5)
    for s in (-1,1):
        m.rod("shell",[(s*.026,-.326,-.158,.006,.008),
                       (s*.074,-.298,-.134,.028,.034),
                       (s*.137,-.262,-.082,.041,.045),
                       (s*.171,-.209,.011,.032,.048),(s*.182,-.104,.026,.057,.044)],9)
        for i in range(6):
            p = (s*(.092+.015*i),-.270+i*.012,-.122+i*.016)
            m.thorn("bone" if i%3==0 else "hide",p,widAdd(p,(s*.016,-.107,.018)),
                    widAdd(p,(s*.022,-.214+.076*widSin(i*2.4),.065)),.017,5,ratio=.44)
    return m


def widReef():
    """A colony escaping through the fracture at her left eye."""
    m = widCarving()
    rng = widRandom(131)
    def cheek(x,y):
        return x,y,widPorcelain(x,y)-.003
    # A broken spiral shell by the ear. Its last chamber opens on living flesh.
    axis = widUnit((.53,.1,-.84))
    a,b = (.846,0,.534),(0,1,0)
    shell = (.213,.042,-.13)
    spiral = []
    for i in range(57):
        t = i/56
        theta = 13.95*t+2.6
        size = .009+.081*t*t
        p = widAlong(widAlong(shell,a,widCos(theta)*size),b,widSin(theta)*size)
        p = widAlong(p,axis,.063-.056*t)
        r = .006+.029*t*t
        spiral.append((*p,r*(1+.064*widCos(i*2.7)),r*.98))
    m.rod("bone",spiral,10,guide=axis)
    for i in range(21,56,2):
        root = spiral[i]
        m.thorn("salt",root[:3],widAlong(root,axis,root[-1]*1.18),
                widAlong(spiral[i-1],axis,root[-1]*1.58),root[-1]*.28,5)
    mouth = spiral[-1][:3]
    m.limpet(mouth,(.04,.71,-.53),.031,9,"shell","gill")
    # Stalks growing down through the lower eyelid. Each one follows
    # the cheek surface until it reaches its feeding tube.
    for j in range(6):
        x = .080+.018*j
        y = -.026-.004*widCos(3*j)
        path = [cheek(x,y)]
        for k in range(1,6):
            t = k*.2
            path.append(cheek(x+t**2*(.044-.006*j)+.007*widSin(1.62*k+j),
                              y-t*(.045+.032*widSin(j*2.1)+.004*j)))
        m.wire("shell" if j%2==0 else "hide",path,[.002,.003,.004,.004,.005,.006],5)
        m.limpet(path[-1],(.31,-.34,-.88),.008+.0011*j,6)
    # Clustered barnacles, a few continuing over the brow.
    sites=[(.069,.022,.010),(.101,.031,.009),(.145,.038,.016),(.165,.049,.022),
           (.160,.022,.013),(.162,-.013,.018),(.180,-.046,.028),(.151,-.048,.013),
           (.184,-.085,.020),(.170,-.115,.010),(.192,.089,.017),(.182,.117,.012),
           (.156,.093,.013),(.131,.081,.009),(.118,.115,.011),(.126,.130,.007),
           (.109,.136,.006),(.086,.048,.005),(.122,-.031,.006),(.184,-.140,.009)]
    for i,(x,y,r) in enumerate(sites):
        p = cheek(x,y)
        d = widUnit((x*2+rng.random()*.32,rng.uniform(-.42,.51),-.92))
        m.limpet(p,d,r,rng.choice((6,7,9)),"bone" if i%3==2 else "salt","gill" if i%5==1 else "jet")
        if i%3==1:
            m.limpet(widAdd(p,(-r*.64,r*.8,-r*.45)),d,r*.56,6)
    # A small brittle star rooted in the brow. Thin jointed arms wander
    # independently over the surface and avoid the central pupil.
    anchor = (.105,.073)
    for j in range(5):
        sections = []
        for i in range(9):
            t = i/8
            theta = -.99+2*widPi*j/5+.33*widSin(t*6+j)
            length = t*(.042 if j in (0,4) else .076)
            x = anchor[0]+length*widCos(theta)
            y = anchor[1]+length*widSin(theta)
            p = widAdd(cheek(x,y),(0,0,-.013+.011*t))
            r = .001+.011*(1-t)**1.5
            sections.append((*p,r*.64,r))
            if i in (2,4,6):
                m.oval("bone",widAdd(p,(0,0,-r*.58)),r*.39,6,4)
        m.rod("gill",sections,6,guide=(0,0,1))
    m.oval("gill",(.105,.073,widPorcelain(.105,.073)-.014),(.017,.015,.007),10,5)
    # Mussel valves under the temple become a skirt of dark, nacred blades.
    for j in range(9):
        x = .205+.028*widSin(.82*j)
        y = .019-.016*j
        z = -.033+.022*widCos(.91*j)
        d = widUnit((.39+.32*widSin(j),-.42-j*.064,-.76))
        base = (x,y,z)
        tip = widAlong(base,d,.11+.025*widCos(2*j))
        m.rod("shell",[(*base,.008,.012),(*widMix(base,tip,.42),.019,.025),
                       (*widMix(base,tip,.77),.022,.031),(*tip,.013,.022)],8)
        m.wire("bone",[widAdd(base,(0,0,-.008)),
                       widAdd(widMix(base,tip,.64),(.017,0,-.018)),
                       widAdd(tip,(.009,0,-.012))],.0025,4)
    for s in (-1,1):
        for j in range(3 if s>0 else 1):
            p = (s*(.214+.017*j),-.012+.025*j,-.086)
            strand = []
            for i in range(13):
                t = i/12
                strand.append((p[0]+s*(.081*widSin(t*4.8+.51*j)+.043*t),
                               p[1]-.343*t-.064*j*t,p[2]+.051*widSin(t*3+j)))
            m.wire("hide",strand,[.008-.007*i/12 for i in range(13)],5)
            m.oval("salt",strand[-1],(.005,.011,.005),6,4)
    return m


def widCowl():
    """A head wrap folded back over the clay. The inner seam makes the widow's peak."""
    m = widCarving()
    curve = [(0,.143,-.283),(.078,.191,-.260),(.148,.193,-.225),
             (.201,.151,-.182),(.228,.083,-.126),(.243,-.030,-.060),
             (.216,-.165,-.035),(.188,-.291,.006),(.201,-.393,.066)]
    steps = 5
    def seam(i):
        # Soft mitres at the forehead pleats.
        t = min(len(curve)-1.00001,i/steps)
        j = int(t)
        a,b = curve[max(0,j-1)],curve[j]
        c,d = curve[j+1],curve[min(len(curve)-1,j+2)]
        f = t-j
        return tuple(b[k]+.5*f*(c[k]-a[k]+f*(2*a[k]-5*b[k]+4*c[k]-d[k]+
                     f*(3*(b[k]-c[k])+d[k]-a[k]))) for k in range(3))
    for side in (-1,1):
        rows = []
        for j in range(13):
            r = j/12
            profile = []
            for i in range(8*steps+1):
                x,y,z = seam(i)
                t = i/(8*steps)
                twist = t*2.84
                gathers = .016*widSin(39*t+2*r)+.010*widSin(74*t-4*r)
                fullness = widSin(r*widPi)**.64
                width = .068+.114*max(0,t-.27)+gathers
                xx = x+fullness*(width*widSin(twist)+t*.11)
                yy = y-.114*r*r+fullness*(.239*max(0,widCos(twist))+.061+gathers)
                zz = z+r*(.364-z)+t*.014*widSin(23*t+2*r)
                profile.append((side*xx,yy,zz))
            rows.append(profile)
        m.mesh("sail",rows[2:],double=True)
        # A scalloped and doubled selvedge peeks out just above the metal.
        m.mesh("lace",[rows[0],rows[1],rows[2]],double=True)
        m.wire("jet",rows[0],.024,7)
        trim = [widAdd(p,(-side*.006,.004,-.021)) for p in rows[0]]
        m.wire("bronze",trim,.0058,6)
        for i in range(2,len(rows[0])-3,3):
            p,q=trim[i],trim[i+3]
            middle=widAdd(widMix(p,q,.5),(-side*.006,-.013,-.009))
            m.wire("bone",widArc(p,middle,q,4),.0025,4)
            m.oval("salt",p,.0058,6,4)
        # Side locks take the silhouette from chin to collar.
        for j in range(7):
            strand = []
            for i in range(12):
                t=i/11
                strand.append((side*(.205+.038*widSin(4.2*t+.45*j)+.028*t+.005*j),
                               .136-(.562+.084*widCos(j*1.7))*t,
                               -.095+.009*j+.085*widSin(3*t+j*.72)+.104*t))
            m.wire("jet" if j%3!=1 else "shell",strand,
                   [.003+.014*widSin(.11+widPi*i/12)**.7 for i in range(12)],6)
        # A fan of baleen directly behind each ear.
        for j in range(6):
            p = (side*(.214+.007*j),-.055,.051+.018*j)
            q = widAdd(p,(side*(.022+.02*j),-.184,.029*j))
            r = widAdd(p,(side*(.027+.025*j),-.49+.022*j,.043*j+.106))
            m.thorn("hide" if j%2 else "bone",p,q,r,.021,5,ratio=.51)
    # The folds join behind the head where the separate train is hung.
    m.oval("jet",(0,.028,.115),(.295,.377,.28),20,12)
    return m


def widDiadem():
    """The opened jaws of a whale make a high, pierced funeral comb."""
    m = widCarving()
    for side in (-1,1):
        # The central pointed arch holds the little sounding weight.
        half = [(side*x,y,z,rx,rz) for x,y,z,rx,rz in (
            (.011,.154,-.307,.014,.014),(.073,.25,-.271,.023,.019),
            (.119,.364,-.196,.040,.026),(.131,.476,-.111,.036,.031),
            (.109,.607,-.008,.029,.024),(.068,.736,.110,.021,.022),
            (.027,.850,.169,.012,.014),(.003,.945,.183,.002,.003))]
        m.rod("shell",half,9)
        m.wire("bone",[(x,y,z-rz) for x,y,z,rx,rz in half],
               [.006,.009,.011,.010,.008,.006,.003,.001],6)
        for i in range(2,6):
            x,y,z,rx,rz = half[i]
            p = (x,y,z-rz)
            m.limpet(widAdd(p,(side*.011,0,.002)),(side*.21,.64,-.84),.011 if i!=3 else .018)
        # A bone comb, held by black wire, with two tines snapped off.
        tips = []
        for j in range(7):
            a = .28+.163*j
            root = (side*(.071+.046*j),.293-.027*j,-.199+.047*j)
            middle = (side*(.119+.074*j),.53-.031*j,.041+.042*j)
            h = .95 if j%2==0 else .78
            if (j==4 and side>0) or (j==3 and side<0):
                h = .62
            tip = (side*(.102+h*.65*widSin(a)),.067+h*.914*widCos(a),.31+.077*widCos(2*j))
            sections = []
            for i,p in enumerate(widArc(root,middle,tip,8)):
                t = i/8
                radius = .003+.032*widSin((.29+.70*t)*widPi)**.82
                sections.append((*p,radius,.52*radius))
            m.rod("bone" if j%3!=1 else "shell",sections,7)
            m.wire("iron" if j%3==1 else "hide",
                   [widAdd(p,(0,0,-p[4])) for p in sections],[p[3]*.27 for p in sections],5)
            tips.append(sections[3][:3])
            if j in (0,2,5):
                p = sections[4][:3]
                m.thorn("bone",p,widAdd(p,(side*.027,.082,.041)),
                        widAdd(p,(side*.041,.117,.127)),.011,5)
        for j in range(6):
            p,q = tips[j:j+2]
            line = widArc(p,widAdd(widMix(p,q,.5),(0,-.071,-.046)),q,6)
            m.wire("bronze",line,.004,4)
            m.oval("salt",line[3],(.008,.015,.008),6,4)
        # The side shanks descend in front of the mantle.
        m.rod("shell",[(side*.155,.304,-.218,.026,.016),
                       (side*.233,.209,-.163,.044,.031),
                       (side*.306,.093,-.061,.043,.028),
                       (side*.334,-.057,.001,.030,.023),
                       (side*.341,-.163,.107,.002,.004)],9)
        for j in range(3):
            p = (side*(.179+.052*j),.257-.071*j,-.213+.079*j)
            m.limpet(p,(side*.48,.18,-.82),.024-j*.002,9,"bronze","jet")
    m.rod("iron",[(0,.098,-.289,.001,.001),(0,.164,-.311,.038,.019),
                  (0,.225,-.262,.022,.015),(0,.364,-.201,.017,.013),
                  (0,.442,-.131,.037,.019),(0,.542,-.063,.002,.003)],8,smooth=False)
    m.oval("salt",(0,.166,-.324),(.014,.028,.012),9,7)
    m.wire("iron",[(0,.911,.164),(0,.698,.132)],.004,5)
    m.rod("bone",[(0,.522,.127,.002,.002),(0,.611,.126,.024,.021),
                  (0,.671,.128,.021,.017),(0,.702,.131,.006,.006)],7,smooth=False)
    return m
