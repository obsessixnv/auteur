"""Bellfounder's black leather, stoking mask and two-hand tuning maul."""
from .tailor import *
from .coat import strap
from .steel import haft

def crucible(m):
    # A refractory hood inside a kettle cut through for the furnace door.
    m.loft('soot',[(-.135,.098,.094),(-.088,.131,.118),(.018,.144,.139),
            (.107,.129,.124),(.17,.101,.116),(.196,.054,.066)],16,.752)
    m.loft('iron',[(-.052,.152,.137),(.064,.163,.147),(.131,.156,.148),
            (.178,.134,.129),(.204,.112,.105),(.22,.072,.077),(.224,.031,.034)],20,.739)
    cuff(m,'bronze',.141,.163,.158,.039,18,p=.709)
    band(m,'silver',.16,.16,.152,.008,18,p=.71)
    m.block('iron',(0,.161,-.028),(.345,.044,.289),bevel=.014)
    m.plate('bronze',[(-.166,.149),(-.139,.183),(-.071,.194),(-.063,.232),(.063,.232),
            (.071,.194),(.139,.183),(.166,.149),(.137,.124),(-.137,.124)],-.157,.027,'brass',.006)
    m.plate('iron',[(-.039,.212),(-.029,.161),(.029,.161),(.039,.212)],-.174,.014,bevel=.006)
    for x in (-.021,0,.021):
        m.block('bronze',(x,.214,-.18),(.008,.045,.009),bevel=.002)
    face=[(-.143,.127),(-.136,.056),(-.114,-.065),(-.068,-.111),
          (.068,-.111),(.114,-.065),(.136,.056),(.143,.127)]
    m.plate('iron',face,-.146,.035,'bronze',.009)
    # The pouring-lip aperture is one piece of hot glass. Set the two heavy
    # shutters and the vertical grate in front of it with real clearance.
    window=[(-.116,.11),(-.101,.061),(-.074,-.05),(-.036,-.084),
            (.036,-.084),(.074,-.05),(.101,.061),(.116,.11)]
    m.plate('soot',window,-.169,.015,'brass',.005)
    m.plate('ember',[(x*.927,y*.894+.009) for x,y in window],-.178,.009,'bronze',.003)
    m.plate('iron',[(-.109,.087),(-.046,.048),(0,.037),(.046,.048),(.109,.087),
                    (.105,.045),(.032,.025),(0,.02),(-.032,.025),(-.105,.045)],-.191,.023,'bronze',.004)
    m.plate('bronze',[(-.116,.122),(.116,.122),(.096,.097),(0,.08),(-.096,.097)],-.183,.039,'iron',.005)
    for x in np.linspace(-.073,.073,7):
        y=-.083+.035*abs(x)/.074
        m.block('iron',(x,(y+.059)*.5,-.19),(.012,.059-y,.024),bevel=.004)
    # A charred coal chute and cheek hinges, seen in profile.
    m.block('bronze',(0,-.078,-.181),(.13,.027,.049),bevel=.007)
    for sign in (-1,1):
        m.shaft('bronze',(sign*.123,.124,-.18),(sign*.083,-.077,-.192),.013,6)
        for x,y in [(.126,.089),(.108,.012),(.087,-.061),(.063,.147)]:
            snap(m,(sign*x,y,-.195),.009,'silver')
        with m.at((sign*.144,.042,-.018),ry(-sign*pi/2)):
            m.shaft('soot',(.0,0,.028),(0,0,-.019),.073,12)
            m.shaft('bronze',(0,0,.015),(0,0,-.027),.061,12,lip=.006)
            m.hoop('iron',(0,0,-.03),.048,.009,14,5,Z)
            m.shaft('soot',(0,0,-.027),(0,0,-.036),.034,9)
            for x in [-.016,0,.016]:
                m.block('brass',(x,0,-.035),(.008,.068,.011),bevel=.002)
        m.tube('leather',[(sign*.18,.041,-.015),(sign*.189,.028,.088),
                         (sign*.143,-.04,.161),(sign*.079,-.106,.108)],
                         [.021,.024,.021,.017],7,hint=X)
    cuff(m,'soot',-.081,.138,.139,.064,16,warp=drape(4,.003,.012,.007))

def smock(m):
    m.loft('soot',[(-.086,.199,.139),(.032,.214,.156),(.143,.232,.169),
           (.203,.236,.181),(.312,.248,.18),(.397,.246,.156),(.46,.131,.108)],
           16,.798,warp=drape(6,.004,.006,.007))
    cuff(m,'mail',.439,.149,.136,.169,14)
    # The bib fastens high on the collar bone. Distinct rows around the
    # belly carry a narrow black wear strip and iron studs.
    def fold(row,a,i):
        row[:,1]+=.019*np.cos(a*2)+.012*np.sin(a)
        row[:,2]+=.004*np.sin(7*a+.23*i)
        return row
    profile=[(-.078,.217,.168,0),(.051,.238,.189,0),(.192,.254,.215,0),
             (.291,.252,.214,0),(.363,.211,.192,0),(.392,.176,.175,0)]
    bib=radial_lame(m,'leather',profile,0,1.173,17,.018,'soot',.796,fold)
    corners(m,'soot',bib[-1]-Z*.008,Y,.012)
    for i in [0,-1]:
        pts=ARRAY([r[i] for r in bib])
        corners(m,'soot',pts-Z*.007,Z,.013)
    radial_lame(m,'soot',[(.054,.251,.201,0),(.13,.263,.218,0)],0,1.201,15,
                .016,'bronze',.782,fold)
    for i in [2,5,8,11,14]:
        for row in [1,4]:
            p=bib[row][i]
            n=units([p[0],0,p[2]])
            snap(m,p+n*.011,.009,'brass',n)
    for sign in [-1,1]:
        with m.at((sign*.156,.336,-.147),ry(-sign*.445)):
            m.block('soot',ORIGIN,(.047,.17,.047),bevel=.009)
            fasten(m,(0,.022,-.032),'bronze',.029)
        path=[(.169*sign,.394,.071),(.171*sign,.326,.153),(.098*sign,.249,.193),
              (-.015*sign,.156,.191),(-.161*sign,.012,.148)]
        strap(m,'leather',path,.064,.014,'bronze')
    with m.at((0,.199,.19),ry(pi)):
        m.hoop('iron',ORIGIN,.06,.008,15,5,Z)
        for j in (-1,1):
            m.shaft('bronze',(j*.062,.031,-.007),(-j*.058,-.031,-.009),.007,5)
    # Bell's yoke and a maker's stamp, worn to a warm copper colour.
    with m.at((-.021,.233,-.222),rz(.055)):
        m.plate('soot',[(-.059,.061),(.059,.061),(.052,-.026),(0,-.069),(-.052,-.026)],
                0,.012,'iron',.004)
        _mark(m,.74)
    cuff(m,'soot',.411,.245,.199,.104,16,warp=drape(7,.006,.032,.011))
    cuff(m,'leather',.439,.216,.188,.056,16,warp=drape(4,.003,.031,-.009))
    band(m,'bronze',.462,.197,.167,.012,16,warp=drape(4,.001,.031,-.009))

def _mark(m,r):
    with m.at((0,.0,-.014),scale=r):
        m.plate('bronze',[(-.052,-.027),(-.031,-.001),(-.024,.033),(0,.052),
                  (.024,.033),(.031,-.001),(.052,-.027),(.052,-.038),(-.052,-.038)],
                0,.01,'brass',.003)
        m.shaft('brass',(0,.036,-.009),(0,.069,-.009),.007,5)
        m.dome('brass',(0,-.045,-.009),.013,7,4)

def apron(m):
    # A thick hide drops to the knees. Both side seams are pierced by hand,
    # one corner folded back around the iron piping.
    x=np.linspace(-1,1,17)
    def row(t):
        span=.195+.038*t+.008*np.sin(4.1*t)
        z=-.032-.027*np.sin(pi*t)+.079*x*x+.014*np.sin(11*x+.6*t)
        y=-.554*t+(.023*np.sin(4*x-.514)+.084*x**4)*t*t
        return column(span*x,y,z)
    rows=ARRAY([row(t) for t in np.linspace(-.017,1,10)])
    panel(m,rows[::-1],'leather',.018,'soot')
    edge=rows[-3:][::-1]-Z*.014
    panel(m,edge,'soot',.008,'bronze')
    for i in (0,-1):
        corners(m,'soot',rows[:,i,:]-Z*.006,X,.011)
    corners(m,'bronze',edge[0]-Z*.004,Y,.0067)
    for p in edge[1][1::2]: snap(m,p-Z*.007,.008,'iron')
    for s in [-1,1]:
        a=rows[1][8+6*s]
        b=rows[6][8+7*s]
        m.shaft('soot',a-Z*.009,b-Z*.009,.009,5)
        for t in np.linspace(.08,.89,5):
            p=a*(1-t)+b*t-Z*.02
            m.shaft('bronze',p,p+Y*.018,.0032,4)
    # Two pieces of reinforcement hide overlap at the mouths of the tool
    # pockets. The fasteners pass through both leather and iron.
    for sign in (-1,1):
        a,b=(1,6) if sign<0 else (11,16)
        piece=rows[1:6,a:b,:].copy()-Z*.018
        piece[-1,:,1]+=.018*sign*np.linspace(-1,1,b-a)
        panel(m,piece[::-1],'soot',.011,'leather')
        corners(m,'bronze',piece[0]-Z*.008,Y,.0042)
        for corner in [0,-1]:
            for n in [0,-1]:
                snap(m,piece[corner,n]-Z*.009,.008,'brass')
        for p,q in zip(piece[-1],piece[-2]):
            m.shaft('leather',p-Z*.007,(p+q)*.5-Z*.007,.003,4)
    with m.at((-.025,-.264,-.079),rz(-.104)):
        m.block('soot',ORIGIN,(.145,.125,.014),bevel=.009)
        _mark(m,.94)

def shackle(m,d,side):
    # A discarded wedge or a hot plate can hit the moving side. The two
    # shoulders therefore have different guards and visibly square borders.
    with m.at((side*.037,0,.012),rz(.137*side),scale=1.083 if side<0 else .927):
        m.loft('soot',[(-.102,.154,.149),(-.077,.165,.161),(.042,.164,.153),
                    (.098,.124,.133),(.118,.067,.083)],12,.586,warp=drape(3,.003,.011,.016*side))
        if side<0:
            m.loft('iron',[(-.071,.168,.17),(-.037,.174,.179),(.051,.162,.169),
                 (.099,.117,.127),(.135,.068,.093)],12,.495)
            band(m,'bronze',-.064,.175,.177,.024,12,p=.464)
            m.block('bronze',(0,.092,0),(.193,.038,.227),bevel=.011)
            m.block('iron',(0,.111,0),(.133,.042,.185),bevel=.009)
        else:
            cuff(m,'leather',-.054,.171,.169,.066,12,p=.515)
            band(m,'iron',.057,.162,.159,.024,12,p=.6)
        with m.at((side*.164,-.017,0),ry(-side*pi/2)):
            m.plate('iron',[(-.103,.054),(-.111,-.093),(-.069,-.146),
                            (.073,-.146),(.11,-.092),(.107,.054)],
                     0,.029,'bronze',.008)
            m.block('bronze',(0,-.062,-.017),(.216,.024,.021),bevel=.006)
            for x in (-.077,.077):
                for y in (.026,-.074): snap(m,(x,y,-.014 if y>0 else -.022),.014,'brass')
        for x in (-.087,0,.087):
            snap(m,(x,-.053,-.175 if side<0 else -.158),.012,'bronze')

def maul(m,d):
    grip(m,d)
    haft(m,.846,.319,.028,'oak',12)
    m.shaft('soot',(0,0,.307),(0,0,-.248),.03,10)
    for i in range(13):
        z=.295-i*.046
        m.shaft('leather',(0,0,z),(0,0,z-.029),.032,8)
    m.shaft('iron',(0,0,.31),(0,0,.383),.043,9,lip=.011)
    for i in range(4):
        z=-.247-.119*i
        m.shaft('bronze',(0,0,z),(0,0,z-.04),.038,10,lip=.006)
    for s in (-1,1):
        m.block('iron',(s*.027,0,-.611),(.024,.043,.343),bevel=.006)
    # The tang is folded into the forward face. It defines the exact reach
    # of the thrust and the centre of the transverse hammer head.
    m.block('iron',(0,0,-.825),(.234,.387,.229),bevel=.021)
    m.block('bronze',(0,0,-.873),(.259,.209,.242),bevel=.012)
    m.shaft('iron',(0,0,-.956),(0,0,-1.025),.081,12,lip=.014)
    m.hoop('brass',(0,0,-1.011),.067,.006,12,5,Z)
    for s in (-1,1):
        with m.at((0,0,-.845),scale=(1,s,1)):
            m.loft('iron',[(.082,.129,.128),(.13,.12,.127),(.183,.132,.137),
                        (.233,.149,.153),(.263,.145,.151)],12,.458)
            band(m,'ember',.172,.132,.139,.011,12,p=.468)
            band(m,'bronze',.227,.153,.157,.048,12,p=.441)
            cuff(m,'silver',.261,.146,.15,.035,12,p=.452)
        with m.at((s*.128,0,-.866),ry(-s*pi/2)):
            m.block('soot',ORIGIN,(.18,.175,.018),bevel=.011)
            m.block('iron',ORIGIN,(.156,.16,.038),bevel=.009)
            m.plate('ember',[(0,.068),(.051,0),(0,-.068),(-.051,0)],-.022,.009)
            m.block('bronze',(0,0,-.029),(.037,.067,.015),bevel=.006)
            for x in [-.056,.056]:
                for y in [-.053,.053]:
                    snap(m,(x,y,-.023),.012,'brass')

def beltwork(m,d):
    belt(m,d)
    with m.at((.207,.021,-.078),ry(-1.141)@rz(.031)):
        m.hoop('iron',ORIGIN,.055,.009,12,5,Z)
        with m.at((-.005,-.032,-.039),rz(-.268)):
            for s in (-1,1):
                m.tube('iron',[(s*.028,-.197,0),(s*.014,-.072,0),
                   (-s*.016,.01,0),(-s*.018,.056,0),(-s*.006,.071,0)],.008,6,hint=Z)
            snap(m,(0,-.011,-.011),.013,'brass')

def forging_glove(m,d,side):
    armguard(m,d,side)
    with m.at(scale=(d.weight,1,d.weight)):
        # Over gauntlet, three shingled bands and brass-sided leather cuffs.
        for j in range(3):
            y=-.245+j*.049
            r=.067+.004*j
            rows=radial_lame(m,'soot',[(y,r,r+.006,0),(y+.047,r+.002,r+.009,0),
                        (y+.068,r-.004,r+.003,0)],side*1.57,2.067,10,.012,'leather',
                        warp=drape(3,.002,.006,.003))
            corners(m,'bronze',rows[0],Y,.0041)
            for i in [2,-3]:
                p=rows[1][i]
                n=units([p[0],0,p[2]])
                snap(m,p+n*.008,.006,'brass',n)
        cuff(m,'bronze',-.069,.081,.082,.031,10)
        band(m,'soot',-.067,.084,.085,.011,10)

def piece(m,d,i):
    if i==0: beltwork(m,d)
    elif i==1: smock(m)
    elif i==2: crucible(m)
    elif i in (10,13): forging_glove(m,d,1 if i==10 else -1)
    elif i==11: maul(m,d)
    elif i==14: grip(m,d,-1)
    elif i in (15,16): shackle(m,d,1 if i==15 else -1)
    elif i==21: apron(m)
    else: return False
    return True
