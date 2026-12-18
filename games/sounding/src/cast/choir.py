"""Cantor of the drowned cloister, pilgrimage veil and suspended censer."""
from .tailor import *
from .steel import haft

def bell(m,diameter=.044):
    # Small cast bells. The hollow mouth is represented by a second, dark
    # turned lip and the clapper hangs under it.
    with m.at(scale=diameter):
        m.loft('brass',[(-.64,.53),(-.56,.54),(-.447,.396),(-.23,.292),
               (.033,.271),(.159,.211),(.218,.091)],8)
        m.shaft('soot',(0,-.619,0),(0,-.667,0),.434,8)
        m.dome('bronze',(0,-.683,0),.153,6,3)

def veil(m):
    # Joined offsets from the temples to the back give the silhouette the
    # wide, pale wings of a gull. The dark cloth continues over the face.
    m.loft('teal',[(-.147,.074,.078),(-.076,.103,.119),(.033,.111,.117),
           (.121,.104,.108),(.17,.067,.068),(.183,.016,.027)],16,.826)
    m.dome('soot',(0,.017,-.097),(.096,.126,.061),16,9,.712)
    def pleat(a,t,i):
        a[:,1]+=.019*np.cos(t*2)+.016*np.sin(3*t-.17)
        return drape(10,.009,.012,.003)(a,t,i)
    profile=[(-.236,.221,.199,.067),(-.192,.191,.164,.042),(-.104,.157,.147,.021),
             (-.002,.145,.153,.004),(.091,.141,.16,.004),(.162,.168,.143,.019),
             (.226,.165,.144,.022),(.282,.117,.11,.049),(.302,.074,.073,.059)]
    folds=radial_lame(m,'pall',profile,pi,2.528,27,.013,'frieze',warp=pleat)
    for i in [0,-1]:
        corners(m,'brass',[q[i] for q in folds],X,.005)
    for i in [2,-3]:
        corners(m,'frieze',[q[i]+X*np.sign(q[i,0])*.009 for q in folds],Z,.005)
    # Inner face-cloth drawn down over the nose and fastened to a small
    # mouthpiece. Enamel drops are visible between the veil threads.
    mask=[(-.094,.109),(-.092,.009),(-.067,-.072),(-.026,-.143),(.026,-.143),
          (.067,-.072),(.092,.009),(.094,.109)]
    m.plate('teal',mask,-.154,.014,'bronze',.004)
    for s in (-1,1):
        with m.at(scale=(s,1,1)):
            m.plate('iron',[(.004,.056),(.014,.092),(.09,.091),(.082,.043),
                            (.043,.021),(.013,.029)],-.161,.017,'brass',.002)
            m.plate('glass',[(.013,.051),(.045,.065),(.081,.064),(.043,.043)],
                    -.174,.006)
            m.tube('brass',[(.073,.024,-.168),(.046,-.016,-.182),(.03,-.078,-.163),
                           (.012,-.156,-.15)],.0046,5,hint=X)
            m.plate('bronze',[(.089,.094),(.122,.144),(.127,.008),(.093,-.126),
                             (.082,-.081),(.097,.024)],-.123,.019,'brass',.003)
            m.shaft('brass',(.111,.027,-.139),(.127,-.093,-.153),.003,5)
            with m.at((.128,-.104,-.153)):bell(m,.042)
    for x in np.linspace(-.073,.073,9):
        y=-.15+.107*abs(x)/.074
        m.shaft('soot',(x,.019,-.167),(x*.926,y,-.149),.004,4)
        if abs(x)>.026:
            snap(m,(x,.011,-.173),.006,'brass')
    m.shaft('brass',(0,.093,-.176),(0,-.015,-.189),.01,6,r2=.005)
    fan=[(-.096,.09),(-.14,.122),(-.201,.135),(-.218,.222),(-.186,.269),
         (-.095,.291),(0,.322),(.095,.291),(.186,.269),(.218,.222),
         (.201,.135),(.14,.122),(.096,.09),(0,.068)]
    m.plate('brass',fan,-.082,.071,'bronze',.009)
    with m.at((0,.009,-.038),scale=(.941,.92,1)):
        m.plate('pall',fan,-.086,.042,'brass',.004)
    # A scalloped front band. The crown against the sky stays broad and low.
    crown=[(-.132,.125),(-.112,.178),(-.039,.137),(0,.121),(.039,.137),
           (.112,.178),(.132,.125),(0,.077)]
    m.plate('bronze',crown,-.157,.041,'brass',.004)
    for s in [-1,1]:
        with m.at(scale=(s,1,1)):
            for i in range(4):
                x=.037+i*.039
                y=.29-.009*i
                m.tube('frieze',[(.019+.019*i,.126,-.15),(.714*x,.207,-.152),
                     (x,y-.012,-.15)],.0042,5,hint=Z)
                snap(m,(x,y-.018,-.154),.008,'brass')
            m.shaft('brass',(.113,.14,-.143),(.198,.17,-.142),.006,5)
            m.tube('bronze',[(.18,.216,-.136),(.219,.145,-.113),(.212,.031,-.072)],
                   [.007,.005,.003],5,hint=Z)
            with m.at((.212,.019,-.072)): bell(m,.034)
    m.plate('brass',[(-.019,.15),(0,.29),(.019,.15),(0,.052)],-.182,.014,'bronze',.004)
    m.dome('glass',(0,.123,-.193),(.019,.031,.011),10,6)
    with m.at((0,.197,-.159)):
        m.hoop('brass',ORIGIN,.037,.005,16,5,Z)

def chorister(m):
    def folds(row,t,i):
        row[:,1]+=.024*np.sin(t)+.018*np.cos(t*2)
        return drape(8,.004,.014,.006)(row,t,i)
    m.loft('teal',[(-.094,.184,.131),(.017,.168,.123),(.133,.153,.119),
           (.231,.164,.126),(.292,.174,.15),(.338,.194,.147),(.392,.202,.117),
           (.436,.132,.102)],16,.879,warp=folds)
    cuff(m,'soot',.443,.093,.092,.146,14)
    # Bisected white surplice over a blue wool robe.
    for sign in (-1,1):
        def hem(row,t,i):
            row[:,1]-=.028*np.cos(t)**3
            row[:,2]+=.009*np.cos(t*4+.26*i)
            return drape(7,.006,.003,.001)(row,t,i)
        a=sign*1.627
        profile=[(-.055,.191,.147,0),(.059,.174,.143,0),(.139,.17,.141,0),
            (.261,.189,.164,0),(.324,.211,.174,0),(.39,.219,.164,0)]
        q=radial_lame(m,'pall',profile,a,1.399,16,.014,'frieze',warp=hem)
        for i in [0,-1]:
            path=ARRAY([r[i] for r in q])
            corners(m,'brass',path+units(path*ARRAY([1,0,1]))*.005,X,.0052)
    cuff(m,'leather',.058,.191,.154,.062,16,p=.821,warp=drape(2,.0014,-.01,-.007))
    band(m,'brass',.06,.193,.158,.016,16,p=.82,warp=drape(2,.0014,-.01,-.007))
    # A soft triangular yoke wraps the shoulders. The fitted upper sleeves
    # move on separate bones beneath its outer lip.
    def fall(row,t,i):
        row[:,1]-=.128*np.maximum(np.cos(t),0)**5+.04*np.cos(t)**3
        return drape(7,.006,.003,.004)(row,t,i)
    m.loft('teal',[(.306,.274,.251),(.337,.262,.241),(.403,.218,.221),
                  (.463,.157,.157)],20,.811,warp=fall)
    band(m,'frieze',.323,.276,.257,.049,20,p=.818,warp=fall)
    band(m,'brass',.305,.281,.264,.009,20,p=.822,warp=fall)
    cuff(m,'pall',.432,.234,.187,.079,18,warp=drape(6,.005,-.079,.001))
    cuff(m,'frieze',.467,.187,.167,.046,18,warp=drape(5,.004,-.043,.005))
    with m.at((.0,.206,-.247)):
        m.plate('brass',[(0,.111),(.062,.0),(0,-.091),(-.062,.0)],0,.02,'bronze',.004)
        m.plate('iron',[(0,.071),(.044,.0),(0,-.066),(-.044,.0)],-.015,.014,'brass',.003)
        m.dome('glass',(0,.0,-.031),(.021,.041,.018),10,5)
    band(m,'brass',.021,.192,.163,.011,16,p=.81)
    band(m,'leather',.011,.195,.16,.056,16,p=.815)
    with m.at((0,.024,-.183),rz(.055)):
        m.hoop('brass',ORIGIN,.048,.009,14,5,Z)
        m.plate('teal',[(0,.046),(.044,0),(0,-.046),(-.044,0)],-.004,.013,'bronze',.004)
        snap(m,(0,0,-.013),.018,'brass')
    chain(m,(-.16,.299,-.163),(.16,.299,-.163),.163,12,.0033,'brass')
    for s in [-1,1]:
        m.shaft('brass',(.162*s,.259,-.191),(.169*s,.158,-.19),.004,5)
        with m.at((.17*s,.149,-.189)):bell(m,.054)

def sleeve(m,d,side):
    def fold(row,t,i):
        row[:,1]-=.091*side*np.sin(t)
        return drape(6,.006,.007,.004)(row,t,i)
    with m.at((.011*side,.019,0),rz(.187*side)):
        m.loft('pall',[(-.144,.137,.144),(-.083,.13,.142),(.012,.115,.126),
                        (.078,.086,.093),(.114,.038,.061)],16,.782,warp=fold)
        band(m,'frieze',-.116,.142,.149,.047,16,p=.784,warp=fold)
        band(m,'brass',-.14,.144,.153,.009,16,p=.786,warp=fold)
        with m.at((.126*side,-.052,0),ry(-side*pi/2)):
            m.plate('brass',[(0,.096),(.053,.01),(0,-.121),(-.053,.01)],0,.023,'bronze',.005)
            m.plate('teal',[(0,.054),(.037,.0),(0,-.084),(-.037,.0)],-.017,.011)
            snap(m,(0,0,-.026),.019,'brass')
            m.shaft('brass',(0,-.098,-.013),(0,-.149,-.01),.003,5)
            with m.at((0,-.161,-.01)):bell(m,.046)

def scapular(m):
    x=np.linspace(-1,1,15)
    def row(t):
        span=.095+.068*t
        z=-.039-.04*np.sin(pi*t)+.021*x*x+.014*np.sin(9*x+2.6*t)
        y=-.742*t+(.018*np.sin(4*x-.514)+.172*x*x)*t*t
        return column(span*x,y,z)
    rows=ARRAY([row(t) for t in np.linspace(-.04,1,14)])
    panel(m,rows[::-1],'pall',.012,'frieze')
    for i in [1,-2]:
        corners(m,'frieze',rows[:,i,:]-Z*.008,X,.009)
    edge=rows[-3:][::-1]-Z*.012
    panel(m,edge,'frieze',.007,'bronze')
    for i in (0,-1):
        corners(m,'brass',rows[:,i,:]-Z*.006,X,.005)
    corners(m,'brass',edge[0]-Z*.004,Y,.0047)
    for i in range(3):
        p=rows[3+i*3,7]-Z*.022
        with m.at(p,rz(-.104)):
            m.plate('teal',[(0,.079),(.044,0),(0,-.079),(-.044,0)],0,.007,'brass',.002)
            snap(m,(0,0,-.005),.015,'brass')
    for i in [3,7,11]:
        with m.at(rows[-1,i]-Y*.013): bell(m,.039)

def censer(m,d):
    # Cylindrical glass and cut ribs give a bright core behind moving bars.
    # The upper and lower profiles turn about the staff, local -Z.
    grip(m,d)
    haft(m,1.389,.482,.019,'iron')
    m.shaft('silver',(0,0,.481),(0,0,.588),.032,8,r2=.011)
    for i in range(9):
        z=.407-.171*i
        m.shaft('brass',(0,0,z),(0,0,z-.045),.024,8,lip=.004)
    m.shaft('teal',(0,0,-.781),(0,0,-1.159),.024,10)
    with m.at(r=rx(-pi/2)):
        m.loft('bronze',[(1.123,.042),(1.177,.074),(1.218,.053),
               (1.267,.067),(1.313,.098),(1.339,.13),(1.377,.127)],12)
        m.loft('glass',[(1.335,.039),(1.379,.063),(1.456,.09),
               (1.523,.074),(1.612,.052),(1.668,.017)],14)
        m.loft('brass',[(1.586,.117),(1.634,.112),(1.672,.082),(1.747,.049),
               (1.77,.028)],12,.957)
        m.loft('silver',[(1.718,.042),(1.809,.015),(1.88,.005)],8)
        for t in np.arange(8)*TAU/8:
            with m.at(r=ry(t)):
                m.tube('brass',[(.098,1.258,0),(.149,1.326,0),(.139,1.388,0),
                       (.124,1.509,0),(.111,1.6,0),(.069,1.672,0),(.052,1.753,0)],
                       [.008,.013,.012,.008,.01,.011,.003],5,hint=Z)
                m.plate('iron',[(.092,1.593),(.134,1.646),(.121,1.711),(.068,1.671)],
                        0,.013,'bronze',.002)
                snap(m,(.114,1.645,.008),.009,'brass')
        for y,r,t in [(1.17,.071,.008),(1.356,.132,.014),(1.406,.133,.008),
                      (1.57,.122,.009),(1.631,.114,.008)]:
            m.hoop('silver' if y==1.406 else 'brass',(0,y,0),r,t,16,5)
        for i in range(4):
            with m.at(r=ry(TAU*i/4+.37)):
                m.shaft('silver',(.146,1.324,0),(.194,1.198,0),.004,5)
                m.shaft('brass',(.194,1.198,0),(.192,1.09,0),.003,5)
                with m.at((.192,1.089,0)):bell(m,.064)

def singing_hand(m,d):
    # A flared glove with a resonating stone forward of the palm.
    with m.at(scale=.908):
        m.dome('soot',(-.004,.012,0),(.039,.065,.052),10,6,.698)
        m.dome('brass',(-.031,.02,0),(.023,.055,.051),10,5,.75)
        for j in range(4):
            z=-.034+.023*j
            y=.011*abs(j-1)
            path=[(-.014,-.018+y,z),(-.017,-.057+y,z*1.44),(-.008,-.096+y,z*1.96),
                  (.017,-.123+y,z*2.18),(.041,-.137+y,z*2.23)]
            m.tube('pall',path,[.014,.013,.012,.011,.007],5,hint=Z)
            m.shaft('brass',path[1],path[2],.013,5,r2=.011)
        m.tube('pall',[(.0,.043,-.024),(.032,.016,-.054),(.056,-.005,-.048),(.064,-.037,-.031)],
               [.028,.023,.017,.012],5,hint=Z)
        m.dome('glass',(-.058,.015,0),(.023,.034,.031),10,6)
        m.hoop('brass',(-.051,.015,0),.038,.004,12,5,X)

def piece(m,d,i):
    if i==1: chorister(m)
    elif i==2: veil(m)
    elif i==11: censer(m,d)
    elif i==14: singing_hand(m,d)
    elif i in (15,16): sleeve(m,d,1 if i==15 else -1)
    elif i==21: scapular(m)
    else: return False
    return True
