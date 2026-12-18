"""Brass shell, sea-masks and the Keeper's porcelain effigy."""
from .tailor import *

def port(m,r,front=False,slats=False):
    """Weather seal, cleats and domed green glass in one local plane."""
    with m.at(scale=r):
        m.shaft('iron',(0,0,.411),(0,0,-.013),1.177,24,lip=.088)
        m.shaft('bronze',(0,0,.213),(0,0,-.109),1.116,22,lip=.062)
        m.hoop('brass',(0,0,-.104),1.044,.114,26,7,Z)
        m.hoop('soot',(0,0,-.131),.919,.089,24,6,Z)
        with m.at(r=rx(-pi/2)):
            m.loft('lens',[(.113,.864),(.147,.863),(.169,.716),(.182,.502),(.197,.203),(.198,.071)],24 if front else 14)
        for t in np.arange(10 if front else 6)*(TAU/(10 if front else 6)):
            snap(m,(1.049*sin(t),1.049*cos(t),-.197),.076,'silver' if front else 'brass',-Z)
        if slats:
            for j in range(4):
                y=j*.369-.554
                x=math.sqrt(.938**2-y*y)
                m.shaft('iron',(-x,y,-.177),(x,y,-.177),.114,7)
        else:
            for x in (-.412,0,.412):
                y=math.sqrt(.932*.932-x*x)
                m.tube('bronze',[(x,-y,-.144),(x,-.412,-.224),(x,.412,-.227),(x,y,-.132)],
                       .067 if x else .088,6,hint=X)
            for y in (-.284,.284):
                x=math.sqrt(.938**2-y*y)
                m.tube('brass',[(-x,y,-.15),(-.49,y,-.258),(.49,y,-.258),(x,y,-.15)],.058,6,hint=Y)

def bell(m):
    # The crown is taller than it is deep, with flanged cheek plates and
    # a stepped seal below the ears. Cast metal bands meet above the visor.
    profile=[(-.059,.104,.101),(-.043,.121,.113),(-.018,.126,.118),
             (.006,.13,.136),(.042,.138,.145),(.084,.141,.15),
             (.113,.137,.144),(.134,.127,.134),(.158,.108,.115),
             (.179,.084,.093),(.194,.051,.056),(.201,.024,.027)]
    m.loft('brass',profile,30,.942)
    cuff(m,'bronze',-.038,.14,.132,.029,28)
    m.hoop('brass',(0,-.026,0),(.138,.1,.132),.008,28,6)
    m.hoop('iron',(0,-.047,0),(.144,.1,.133),.009,28,6)
    nailrow(m,(0,-.036,0),(.142,0,.134),14,'silver',.0062)
    for i,a in enumerate((0,.711,1.52,2.184,pi,-2.184,-1.52,-.711)):
        path=[(sin(a)*(x+.002),y,-cos(a)*(z+.002)) for y,x,z in profile[2:]]
        m.tube('bronze' if i%2 else 'brass',path,.0065,6,hint=ARRAY([cos(a),0,sin(a)]))
        if i%2:
            for j in [3,5,7]:
                snap(m,path[j],.008,'silver',units([sin(a),.237,-cos(a)]),6)
    m.shaft('bronze',(0,.193,0),(0,.207,0),.044,16,lip=.004)
    m.hoop('brass',(0,.209,0),.033,.005,16,6)
    m.shaft('iron',(0,.204,0),(0,.214,0),.018,8)
    with m.at((0,.078,-.161),rx(.028)):
        port(m,.081,True)
    with m.at((0,.082,.161),ry(pi)):
        # Pressure relief cap, stamped with the salvage maker's mark.
        m.shaft('iron',(0,0,.032),(0,0,-.009),.069,20,lip=.008)
        m.hoop('brass',(0,0,-.006),.067,.0069,20,6,Z)
        sigil(m,(0,0,-.013),.052,'brass','iron',8,True,True)
        for s in (-1,1):
            m.shaft('bronze',(s*.047,-.034,-.012),(s*.047,.034,-.012),.005,6)
    for side in (-1,1):
        with m.at((side*.132,.086,-.041),ry(-side*1.324)):
            port(m,.048,False,True)
        with m.at((side*.122,.015,.037),ry(-side*1.826)):
            m.shaft('bronze',(0,0,.024),(0,0,-.025),.029,12,lip=.004)
            m.shaft('iron',(0,0,-.021),(0,0,-.035),.023,8)
            m.hoop('brass',(0,0,-.037),.026,.005,12,5,Z)
            for t in (0,pi/3,2*pi/3):
                a=ARRAY([sin(t),cos(t),0])*.025
                m.shaft('bronze',a-Z*.037,-a-Z*.037,.0039,5)
            snap(m,(0,0,-.039),.006,'brass')
        path=ARRAY([(side*.146,.017,.041),(side*.154,-.001,.076),(side*.126,-.019,.133),
                     (side*.091,-.025,.151),(side*.047,-.027,.149),(side*.03,-.034,.112)])
        m.tube('soot',path,.015,8,hint=Y)
        for A,B in zip(path,path[1:]):
            for k in (0,.5):
                m.shaft('bronze',A+(B-A)*k,A+(B-A)*k+units(B-A)*.006,.016,8)
    m.shaft('bronze',(0,-.032,-.123),(0,-.033,-.156),.027,12,lip=.005)
    m.hoop('brass',(0,-.033,-.157),.022,.0045,14,5,Z)
    for i in range(5):
        a=i*TAU/5
        m.shaft('iron',(.011*sin(a),-.033+.011*cos(a),-.15),(.011*sin(a),-.033+.011*cos(a),-.16),.005,6)

def thrall(m):
    # A scalloped leather sea bonnet over a chalk-encrusted grill.
    m.loft('soot',[(-.097,.087,.078),(-.027,.095,.086),(.033,.098,.101),(.082,.097,.097),
                   (.124,.072,.077),(.154,.036,.048)],18)
    m.loft('salt',[(-.061,.04,.044,0,-.041),(-.04,.063,.072,0,-.04),(.001,.068,.072,0,-.04),
                   (.027,.086,.084,0,-.032),(.061,.084,.073,0,-.023),(.087,.073,.064,0,-.021)],18,.757)
    # Pitted jaw and recessed eye sockets. Individual ribs are set over
    # a black seal and tucked into the two turned jaws at their ends.
    for sign in (-1,1):
        with m.at((sign*.041,.042,-.104),ry(-sign*.384)@rz(.214*sign)):
            m.dome('soot',ORIGIN,(.039,.021,.014),12,6)
            m.dome('glass',(0,.001,-.012),(.021,.0047,.004),10,5)
            m.tube('bronze',[(-.035,.004,-.009),(-.023,.011,-.014),
                           (.012,.016,-.016),(.034,.009,-.008)],.0051,5,hint=Z)
        with m.at((sign*.065,-.028,-.069),ry(-sign*.743)):
            m.plate('bronze',[(-.018,.031),(.021,.043),(.027,-.026),(.008,-.064),(-.019,-.041)],
                    0,.021,'brass',.004)
            snap(m,(0,.022,-.011),.008,'silver')
        m.hoop('bronze',(sign*.094,-.023,-.019),(.021,.021,.036),.005,14,5,X)
        m.tube('leather',[(sign*.05,-.021,-.11),(sign*.076,-.023,-.092),
                 (sign*.098,-.041,-.05),(sign*.11,-.081,.014)],.014,7,hint=Y)
    m.dome('soot',(0,-.025,-.104),(.054,.032,.02),12,6,.641)
    for j in range(7):
        x=(j-3)*.014
        m.shaft('bronze',(x,.004,-.125),(x*.862,-.053,-.119),.0046,6)
    for y in (.002,-.054):
        m.tube('iron',[(-.051,y,-.116),(-.024,y,-.128),(.024,y,-.128),(.051,y,-.116)],.0072,6,hint=Y)
    m.plate('bronze',[(-.01,.066),(.01,.066),(.014,.028),(.023,.011),(0,-.004),(-.023,.011),(-.014,.028)],
            -.12,.019,'silver',.003)
    # Side rolls rise into a pointed, split prow over the temple.
    def brim(row,t,i):
        row[:,1]+=.049*np.sin(t)**4+.016*np.cos(2*t+.67)+.032*np.sin(t)
        row[:,0]+=.009
        return row
    with m.at(r=rz(.057)):
        m.loft('leather',[(.078,.119,.122),(.084,.203,.169),(.097,.205,.171),(.108,.113,.121)],24,warp=brim)
        band(m,'bronze',.099,.208,.172,.008,24,warp=brim)
        m.loft('soot',[(.081,.125,.129),(.136,.117,.123),(.174,.101,.092),(.193,.047,.055)],20,.754)
        band(m,'teal',.137,.128,.134,.036,20,warp=drape(3,.004,.003,.012))
        with m.at((.016,.134,-.156),rz(.353)):
            sigil(m,ORIGIN,.034,'silver','bronze',6)
        for j in range(3):
            m.tube('salt',[(-.104,.145,.032),(-.154+.013*j,.194+.024*j,.111+.019*j),
                         (-.228+j*.049,.239+.036*j,.178+.04*j)],
                         [.015,.012,.002],7,hint=Y)
            m.shaft('bronze',(-.103,.14,.031),(-.129+.008*j,.163+.013*j,.077+.009*j),.016,6)

def warden(m):
    # The barred visor and tall crown repeat the arches of the floodgate.
    m.loft('iron',[(-.09,.105,.094),(-.046,.134,.117),(.017,.148,.137),(.096,.14,.135),
                  (.163,.137,.124),(.193,.116,.108),(.228,.086,.071)],20,.617)
    for j in range(3):
        cuff(m,'bronze',-.059+.038*j,.149,.143,.029,18,p=.738)
    m.dome('soot',(0,.072,-.125),(.133,.061,.041),18,7,.58)
    m.dome('glass',(0,.076,-.154),(.109,.011,.016),18,5,.637)
    for j in range(11):
        x=(j-5)*.021
        m.shaft('iron',(x,.001,-.17),(x*.91,.127,-.159),.0071,6)
    m.plate('bronze',[(-.142,.149),(-.108,.158),(0,.123),(.108,.158),(.142,.149),(.118,.1),
                      (.024,.093),(0,-.046),(-.024,.093),(-.118,.1)],-.169,.021,'brass',.004)
    m.plate('iron',[(-.12,.01),(-.077,.033),(0,.008),(.077,.033),(.12,.01),(.102,-.019),
                    (0,-.059),(-.102,-.019)],-.163,.019,'bronze',.004)
    cuff(m,'bronze',.141,.163,.15,.046,20,p=.729)
    band(m,'brass',.158,.165,.155,.011,20,p=.736)
    m.loft('iron',[(.151,.153,.149),(.179,.154,.14),(.233,.133,.107),(.267,.068,.069),(.276,.052,.044)],18,.739)
    for j in range(7):
        t=(j-3)*.576
        h=.076+(.089 if j==3 else .039 if j%2 else 0)
        with m.at((.119*sin(t),.163,-.137*cos(t)),ry(-t)@rx(-.051)):
            m.plate('bronze',[(-.027,0),(-.028,.051),(-.017,h-.007),(0,h+.016),
                      (.017,h-.007),(.028,.051),(.027,0)],0,.036,'brass',.005)
            m.plate('iron',[(-.007,.019),(0,.084),(.007,.019)],-.019,.005)
            snap(m,(0,.009,-.021),.009,'brass')
    for s in (-1,1):
        with m.at((s*.139,.068,-.011),ry(-s*pi/2)):
            sigil(m,ORIGIN,.06,'brass','iron',6)
        m.hoop('brass',(s*.173,.006,0),.034,.006,14,5,X)
        for x in [.034,.076,.109]:
            snap(m,(x*s,.126,-.181),.006,'brass')

def hood(m):
    # The narrow vertical outline is reserved for the long-hafted guard.
    m.loft('wool',[(-.112,.105,.112),(-.058,.114,.117),(.038,.109,.119),
                  (.112,.082,.091),(.15,.024,.038)],18)
    m.dome('soot',(0,.053,-.091),(.094,.084,.056),18,9,.83)
    for sign in (-1,1):
        with m.at((sign*.034,.069,-.136),ry(-sign*.27)@rz(sign*.205)):
            m.dome('iron',ORIGIN,(.041,.018,.012),12,6)
            m.dome('glass',(0,0,-.01),(.024,.005,.006),12,5)
            m.tube('bronze',[(-.033,.009,-.009),(.007,.018,-.015),(.041,.012,-.008)],
                    .004,5,hint=Z)
    m.plate('silver',[(-.012,.133),(.012,.133),(.011,.05),(.022,.017),(0,-.065),
                         (-.022,.017),(-.011,.051)],-.154,.018,'bronze',.003)
    for sign in (-1,1):
        with m.at(scale=(sign,1,1)):
            with m.at((.05,.0,-.127),ry(-.493)):
                m.plate('iron',[(-.036,.025),(.041,.048),(.037,-.047),(-.034,-.087)],
                        0,.032,'silver',.005)
                for j in range(3):
                    m.shaft('bronze',(-.023,.008-.014*j,-.017),(.016,.017-.014*j,-.017),.0032,5)
                snap(m,(.033,.014,-.017),.006,'silver')
    def bias(row,t,i):
        row[:,1]+=.034*np.cos(t)**3+.015*np.sin(t*2)
        return drape(4,.005,.009,.006)(row,t,i)
    profile=[(-.128,.162,.148,.057),(.011,.148,.147,.027),(.124,.134,.135,.009),
             (.202,.107,.116,.022),(.284,.067,.079,.03),(.356,.024,.033,.068),(.399,.008,.013,.082)]
    rows=radial_lame(m,'teal',profile,pi,2.476,26,.022,'iron',warp=bias)
    for i in [0,-1]:
        corners(m,'silver',[q[i] for q in rows],X,.0061)
    # The two sides overlap above the eyes.
    m.loft('teal',[(.117,.134,.153),(.157,.129,.15),(.224,.105,.124),
                   (.283,.084,.093,0,.029),(.339,.051,.061,0,.067),(.418,.009,.017,0,.081)],
                  24,warp=drape(5,.0039,.021,.007))
    cuff(m,'bronze',.148,.147,.168,.049,24,warp=drape(4,.002,.013,.006))
    for j in range(2):
        band(m,'silver',.134+j*.028,.148,.17,.005,24,warp=drape(4,.002,.013,.006))
    sigil(m,(0,.151,-.178),.043,'silver','iron',6)
    for s in (-1,1):
        m.tube('bronze',[(s*.074,.15,-.149),(s*.067,.21,-.126),(s*.055,.246,-.115),
                         (s*.044,.301,-.059),(s*.031,.359,.013),(s*.007,.419,.067)],
                        [.005,.0045,.0045,.004,.003,.0022],5,hint=X)

def ora(m):
    m.loft('mail',[(-.154,.063,.057),(-.076,.054,.062),(-.035,.057,.063),(.082,.069,.071)],16)
    # Pleated funeral veil, held clear of the face by the two combs.
    def cut(row,t,i):
        row[:,1]+=.019*np.sin(3*t-.2)+.016*np.sin(t)
        return drape(9,.004,.004,.004)(row,t,i)
    rows=radial_lame(m,'pall',[(-.287,.181,.164,.079),(-.204,.157,.153,.064),
                    (-.116,.143,.126,.041),(.018,.127,.121,.026),(.094,.112,.104,.016),
                    (.14,.085,.094,.016)],pi,2.273,32,.012,'silver',warp=cut)
    for edge in [0,-1]:m.tube('silver',[r[edge] for r in rows],.0042,6,hint=X)
    m.dome('wool',(0,.095,.037),(.108,.113,.119),24,12)
    # Swept temple locks. The smaller filaments drift across each other,
    # leaving negative space and a silhouette around the pearl earrings.
    for sign in (-1,1):
        with m.at(scale=(sign,1,1)):
            for j in range(7):
                path=ARRAY([(.035+.006*j,.151,-.087+.007*j),
                      (.064+.005*j,.114,-.079+.009*j),(.08+.006*j,.077,-.063+.008*j),
                      (.084+.006*j,.041,-.052+.005*j),(.082+.009*j,.006,-.049+.008*j),
                      (.081+.01*j,-.021,-.054+.01*j),(.089+.008*j,-.053,-.067+.012*j),
                      (.104+.007*j,-.094,-.074+.014*j),(.121+.005*j,-.141,-.073+.016*j),
                      (.114+.011*j,-.195-.003*j,-.038+.014*j)])
                radii=ARRAY([.012,.013,.012,.011,.012,.013,.011,.014,.011,.003])
                m.tube('pall' if j%3!=1 else 'silver',path,radii,9,hint=Z)
                for q in (-1,1):
                    a=np.arange(len(path))*.8+1.8*j
                    offset=column(.007*np.sin(a*q),.006*np.cos(a),-.008-.003*np.cos(a))
                    m.tube('salt' if q>0 else 'silver',path+offset,.0023,5,hint=X)
            m.tube('silver',[(.106,.02,-.066),(.111,.015,-.09),(.114,-.002,-.092)],.0044,6,hint=X)
            m.hoop('brass',(.114,-.024,-.092),(.015,.021,.021),.0032,16,6,Z)
            m.dome('salt',(.114,-.044,-.092),(.009,.017,.009),10,6)
            m.dome('silver',(.114,-.032,-.092),(.008,.006,.008),8,4)
            m.shaft('silver',(.103,.116,-.052),(.118,.026,-.074),.005,6)
    # Openwork headdress of pointed arches and hand-pierced fish scales.
    cuff(m,'iron',.138,.118,.128,.037,28,warp=drape(3,.002,-.011,.003))
    band(m,'frieze',.144,.122,.129,.026,28)
    for h in (.129,.159):
        m.hoop('silver',(0,h,0),(.121,.126,.131),.004,28,5)
    for j in range(12):
        t=TAU*j/12
        h=.102+.038*(j%2==0)+.072*(j==0)
        with m.at((.098*sin(t),.142,-.108*cos(t)),ry(-t)@rx(-.213)):
            m.plate('iron',[(-.029,.0),(-.009,h*.69),(0,h),(.009,h*.69),(.029,0)],
                    0,.016,'silver',.003)
            m.shaft('silver',(0,0,-.009),(0,h,-.007),.0045,5,r2=.002)
            snap(m,(0,.021,-.012),.009,'brass')
        with m.at((.122*sin(t),.143,-.131*cos(t)),ry(-t)):
            snap(m,ORIGIN,.0066,'silver')
            m.shaft('silver',(-.027,.023,0),(0,h*.68,.022),.0049,5,r2=.002)
            m.shaft('silver',(.027,.023,0),(0,h*.68,.022),.0049,5,r2=.002)
    m.plate('silver',[(-.021,.132),(0,.171),(.021,.132),(0,.093)],-.128,.013,'bronze',.003)
    m.dome('glass',(0,.137,-.138),(.009,.015,.007),10,6)

def wing(m,part,side):
    # A cast socket, long curved hook and open halo sector. Each hook hinge
    # follows the Keeper's spine independently before and after the tide.
    with m.at(scale=(side,1,1)):
        m.shaft('iron',(0,-.241,0),(0,.229,0),.037,9,r2=.029)
        for h in (-.187,-.139,-.089):
            band(m,'glass',h,.039,.039,.027,10)
        m.shaft('bronze',(0,-.011,0),(0,.066,0),.05,10,lip=.009)
        m.shaft('silver',(0,.093,0),(0,.203,0),.035,9,lip=.006)
        a=np.linspace(-.358,.358,10)
        for r in [.601,.691]:
            q=column(r*np.sin(a),r*np.cos(a)-.226,0)
            m.tube('silver' if r>.65 else 'bronze',q,.016,6,hint=Z)
        for t in [-.326,-.172,0,.172,.326]:
            v=ARRAY([sin(t),cos(t),0])
            m.shaft('silver',v*.597-Y*.226,v*.695-Y*.226,.009,5)
        height=.786-.047*part
        m.plate('iron',[(-.036,.184),(-.044,.374),(-.069,.447),(-.03,.568),
                (.022,height),(.086,height+.048),(.058,height-.018),(.064,.544),
                (.099,.488),(.047,.368),(.036,.183)],0,.049,'silver',.009)
        m.plate('silver',[(-.011,.252),(0,.489),(.045,height-.024),(.031,.507),(.017,.38)],-.025,.006)
        with m.at((0,.418,-.038)):
            sigil(m,ORIGIN,.074,'brass','iron',7)
            m.dome('glass',(0,0,-.019),(.032,.032,.011),9,5)
        m.hoop('bronze',(0,.418,.051),.043,.009,12,6,X)
        # Barbed feelers rising between the wheel's spokes.
        m.shaft('silver',(.015,.291,0),(.19,.587,.04),.026,7,r2=.004)
        m.shaft('bronze',(-.008,.302,0),(-.158,.552,-.026),.019,7,r2=.004)

def crown(m,d):
    with m.at((0,.017,-.015) if d.key=='ora' else ORIGIN):
        {'diver':bell,'thrall':thrall,'warden':warden,'pike':hood,'ora':ora}[d.key](m)
