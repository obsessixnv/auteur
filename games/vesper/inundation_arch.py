"""Roofless chapel courts. Freestanding ribs, tide-stained piers and a ruined apse."""
from math import cos, pi, sin, tau

from keep_mesh import Mason, pointed, radial, fleche, lancet


SPRING=8.521


def pier(ruin=False):
    """Four clustered shafts rise from the salt-stained octagonal shoe."""
    m=Mason()
    m.lathe(0,0,[(-4.633,1.581,'shadow'),(-.134,1.581,'moss'),
            (.356,1.581,'moss'),(.437,1.637,'shadow'),(.651,1.591,'stone'),
            (.834,1.378,'shadow'),(1.194,1.284,'moss'),(1.273,1.382,'stone'),
            (1.423,1.246,'moss'),(2.121,1.152,'moss'),(2.334,1.085,'shadow'),
            (7.313,1.071,'stone'),(7.397,1.193,'ivory'),(7.541,1.183,'stone'),
            (7.877,1.352,'shadow'),(8.061,1.409,'stone'),(8.239,1.49,'ivory'),
            (8.313,1.597,'shadow'),(8.589,1.611,'stone')])
    for i in range(4):
        with m.at(0,0,0,i*pi/2):
            m.lathe(.754,.798,[(1.099,.418,'moss'),(1.576,.429,'stone'),
                    (1.723,.344,'ivory'),(1.807,.244,'shadow'),(6.51,.231,'stone'),
                    (6.661,.328,'stone'),(6.772,.233,'shadow'),(7.299,.226,'stone'),
                    (7.576,.412,'stone'),(7.821,.491,'ivory'),(8.31,.426,'shadow')],6)
            # Deep niche under a lead hood.
            lancet(m,0,1.009,2.685,.347,3.719,'black',False)
            for x in (-.426,.426):
                m.box((x,4.484,1.028),(.119,4.216,.201),'shadow')
            m.lathe(0,1.109,[(2.397,.182,'shadow'),(2.593,.314,'stone'),
                    (2.751,.269,'ivory'),(2.976,.105,'shadow')],6)
            if ruin:
                x=.582 if i%2 else 1.073
                m.box((x,8.763,.137),(.684,.391,.923),'moss')
                m.box((.381,8.914,.383),(.627,.734,.622),'stone')
    if not ruin:
        m.lathe(0,0,[(8.127,1.159,'shadow'),(9.776,1.084,'stone'),
                (10.128,1.219,'ivory'),(10.451,1.146,'shadow'),(11.733,.938,'stone')])
        fleche(m,0,11.603,0,1.324,6.426,'slate')
    return m


def rib(half,broken=False):
    """A pair of stone arcs. Where the crown fell the core is exposed in section."""
    m=Mason()
    n=14
    foot=SPRING
    tip=foot+half*1.241
    bands=((0,-.542,'stone'),(0,.542,'shadow'),(.081,.743,'stone'),
           (.26,.747,'ivory'),(.354,.682,'stone'),(.473,.814,'shadow'),
           (.814,.824,'stone'),(.961,.681,'shadow'),(1.072,.844,'ivory'),
           (1.272,.763,'stone'),(1.33,.429,'lead'),(1.33,-.429,'lead'),
           (1.272,-.763,'stone'),(1.072,-.844,'ivory'),(.961,-.681,'shadow'),
           (.814,-.824,'stone'),(.473,-.814,'stone'),(.354,-.682,'shadow'),
           (.26,-.747,'stone'),(.081,-.743,'stone'),(0,-.542,'shadow'))
    for sign in (-1,1):
        count=9 if broken and sign==-1 else (5 if broken else n)
        prev=None
        cap=[]
        for spread,z,mat in bands:
            arc=pointed(half,foot,tip,spread,n)[:count+1]
            cap.append((sign*arc[-1][0],arc[-1][1],z))
            edge=[(sign*u,h,z) for u,h in arc][::-sign]
            if prev:
                for i in range(len(edge)-1):
                    face=mat
                    if spread==.814 and i%3==1:
                        face='moss'
                    m.face([prev[i],prev[i+1],edge[i+1],edge[i]],face)
            prev=edge
        if broken:
            centre=tuple(sum(p[i] for p in cap[:-1])/(len(cap)-1) for i in range(3))
            for j in range(len(cap)-1):
                m.face([centre,cap[j],cap[j+1]][::sign],'shadow')
            x,h,_=centre
            for z in (-.317,.356):
                m.span((x,h,z),(x-.867*sign,h+.477+z,z-.116),.106,.094,'iron')
        for q,(u,h) in enumerate(pointed(half,foot,tip,.674,n)[:count]):
            if q%2:
                for side in (-1,1):
                    m.disk(sign*u,h,.831*side,.089,'gold',6)
        for k in (3,7,10):
            if k>=count:
                continue
            x,y=pointed(half,foot,tip,1.291,n)[k]
            m.lathe(sign*x,0,[(y-.171,.199,'stone'),(y+.137,.241,'stone'),
                    (y+.371,.134,'shadow'),(y+1.179,.013,'iron')],6)
    if not broken:
        m.lathe(0,0,[(tip-.811,.054,'gold'),(tip-.316,.313,'ivory'),
                (tip-.127,.439,'shadow'),(tip+.403,.604,'stone'),
                (tip+1.472,.356,'moss'),(tip+1.673,.412,'lead')],8)
        fleche(m,0,tip+1.626,0,.574,4.167,'slate',6)
    return m


def lantern():
    """A storm lantern on a hawser, with a bronze drip cap."""
    m=Mason()
    m.pipe((0,.389,0),(0,4.193,0),.036,'iron',6)
    m.lathe(0,0,[(-.896,.017,'gold'),(-.662,.123,'lead'),(-.469,.141,'iron'),
            (-.327,.294,'gold'),(-.251,.328,'iron'),(.194,.337,'ember'),
            (.278,.411,'gold'),(.382,.423,'iron'),(.658,.161,'lead'),
            (.719,.083,'iron'),(.826,.089,'gold')],8)
    for k in range(8):
        a=tau*(k+.5)/8
        m.span(radial(0,0,-.327,.314,a),radial(0,0,.317,.352,a),.04,.037,'iron')
    return m


def door():
    """The lower portal of the apse. An open passage 5 m wide, 8 m high."""
    m=Mason(True)
    arc=[(2.5,-4.717)]+pointed(2.5,4,8)
    for sign in (-1,1):
        for (u,y),(v,h) in zip(arc,arc[1:]):
            for z,side in ((0,1),(-4,-1)):
                row=[(sign*u,y,z),(sign*6.456,y,z),(sign*6.456,h,z),(sign*v,h,z)]
                m.face(row[::sign*side])
        m.face([(sign*6.456,-4.717,0),(sign*6.456,-4.717,-4),
                (sign*6.456,8,-4),(sign*6.456,8,0)][::sign])
    m.arch(0,-4,2.5,4,8,[(0,-4,''),(0,0,'')])
    m.box((0,9.241,-2),(12.917,2.486,4.003))
    for sign in (-1,1):
        m.box((5.687*sign,15.567,-1.96),(1.691,11.434,3.915))
        h=21.361 if sign<0 else 24.193
        m.box((5.906*sign,h-.986,-2.496),(1.383,h-19.897,2.411))
    return m


def apse():
    """The blind south face, a great open rose and the broken gable over it."""
    m=Mason()
    m.arch(0,-.257,2.5,4,8,[(0,-.112,'iron'),(0,.158,'shadow'),(.116,.329,'stone'),
           (.22,.373,'ivory'),(.237,.548,'lead'),(.356,.63,'stone'),(.471,.591,'shadow'),
           (.633,.741,'moss'),(.836,.891,'stone'),(.916,.713,'shadow'),(1.03,.921,'stone'),
           (1.283,1.191,'ivory'),(1.509,1.11,'moss'),(1.723,-.092,'shadow')])
    for s in (-1,1):
        for k in range(3):
            x=s*(2.99+k*.493)
            z=.754+.231*k
            m.lathe(x,z,[(-.09,.317,'shadow'),(.279,.319,'stone'),(.391,.237,'ivory'),
                    (.667,.2,'shadow'),(3.469,.186,'stone'),(3.67,.224,'ivory'),
                    (3.836,.293,'moss'),(4.052,.326,'stone')],8)
        m.box((s*5.193,6.922,.397),(1.313,14.119,1.864),'shadow')
        lancet(m,s*5.188,1.349,2.663,.462,6.394,'moon')
        m.box((s*5.196,9.268,.459),(1.654,.224,2.183),'stone')
        m.box((s*5.197,9.461,.518),(1.674,.149,2.221),'ivory')
        m.lathe(s*5.182,.997,[(9.525,.609,'shadow'),(20.573,.562,'moss'),
                (20.767,.722,'ivory'),(21.112,.819,'stone')])
        fleche(m,s*5.173,21.073,.978,1.014,7.387 if s<0 else 3.848)
        for i in range(4):
            m.box((s*(.312+1.079*i),9.985,.231),(.556,.812,.699),'shadow')
    m.box((0,10.369,.122),(12.216,.312,.879),'ivory')
    m.box((0,10.695,.116),(11.811,.446,1.146),'stone')
    # The open wheel rises clear of the masonry. Shattered petals alternate
    # with the few blue and gold lights still set in their lead cames.
    cy=15.387
    m.ring(0,cy,[(3.898,-1.193,'stone'),(3.898,.466,'shadow'),(4.061,.61,'ivory'),
           (4.197,.608,'stone'),(4.327,.486,'shadow'),(4.478,.763,'stone'),
           (4.659,.703,'ivory'),(4.838,.273,'stone'),(4.851,-1.195,'moss'),
           (3.898,-1.193,'shadow')],36)
    for i in range(12):
        a=tau*i/12
        def p(t,r,z):
            return r*cos(a+t),cy+r*sin(a+t),z
        m.span(p(0,.771,.219),p(0,4.139,.226),.303,.198,'stone')
        m.span(p(0,2.338,.244),p(.23,3.162,.237),.28,.136,'stone')
        m.span(p(0,2.338,.244),p(-.23,3.162,.237),.28,.136,'stone')
        x,y,_=p(pi/12,3.454,.132)
        m.ring(x,y,[(.333,-.048,'iron'),(.337,.357,'shadow'),(.527,.41,'stone'),
               (.584,.18,'ivory'),(.512,-.048,'moss')],12)
        if i not in (0,1,4,6,9):
            m.disk(x,y,.031,.416,'moon' if i%3 else 'amber',12)
    m.ring(0,cy,[(.821,-.28,'stone'),(.821,.487,'shadow'),(.924,.628,'gold'),
           (1.061,.598,'stone'),(1.19,.176,'moss')],28)
    m.disk(0,cy,.174,.866,'rose',28)
    m.arch(0,17.109,4.838,17.109,23.673,[(0,-.314,'moss'),(0,.182,'stone'),
           (.258,.331,'ivory'),(.703,.398,'stone'),(.894,-.296,'moss')],12)
    return m


def viaduct():
    """The drowned lower ambit. A two-centred arch below a damaged parapet."""
    m=Mason(True)
    arc=[(6.481,-4.571)]+pointed(6.481,5.181,13.491,0,8)
    for s in (-1,1):
        for (u,y),(v,h) in zip(arc,arc[1:]):
            for z,k in ((0,1),(-3.177,-1)):
                row=[(s*u,y,z),(s*9,y,z),(s*9,h,z),(s*v,h,z)]
                m.face(row[::s*k])
        m.face([(9*s,-4.571,0),(9*s,-4.571,-3.177),
                (9*s,13.491,-3.177),(9*s,13.491,0)][::s])
        m.box((s*8.367,4.117,-.209),(1.226,17.312,2.045))
    m.arch(0,-4.571,6.481,5.181,13.491,[(0,-3.177,''),(0,0,'')],8)
    m.box((0,14.246,-1.583),(18.006,1.533,3.239))
    return m


def coping():
    m=Mason()
    m.arch(0,-3.916,6.481,5.181,13.491,[(0,-.243,'iron'),(.017,.288,'shadow'),
           (.277,.528,'stone'),(.662,.416,'moss'),(.966,-.041,'stone')],8)
    for s in (-1,1):
        m.box((s*8.365,5.187,-.711),(1.457,.473,1.536),'stone')
        m.box((s*8.365,12.736,-.803),(1.67,.819,1.724),'moss')
        m.box((s*8.365,13.493,-.822),(1.787,.767,1.888),'stone')
        for x,h in ((6.637,9.277),(4.916,11.418)):
            m.pane(x*s,.061,h,.447,12.531,13.429,'black',4)
    for k in (-4,-3,0,1,2,4):
        x=k*1.941
        m.box((x,15.567,-.337),(1.362,1.176,1.424),'shadow')
        m.box((x,16.181,-.286),(1.489,.184,1.537),'stone')
        m.box((x,14.122,.158),(.379,1.132,.578),'moss')
    m.box((0,14.519,.094),(17.981,.376,.822),'stone')
    return m


def steeple(tall):
    """Octagonal roof lantern seen behind the drowned arcade."""
    m=Mason()
    shaft=25.119 if tall else 18.984
    # Narrow courses break the light along the shaft even in silhouette.
    m.lathe(0,0,[(-6.34,4.46,'shadow'),(4.794,4.229,'moss'),
            (9.752,4.073,'shadow'),(11.624,4.017,'moss'),(11.918,4.329,'stone'),
            (12.224,3.948,'shadow'),(shaft-.912,3.917,'shadow'),
            (shaft-.481,4.345,'stone'),(shaft,4.389,'lead')],8)
    for k in range(8):
        with m.at(0,0,0,k*pi/4):
            mat='amber' if (k+int(tall))%3 else 'black'
            m.pane(0,3.669,13.109,.862,shaft-3.136,shaft-1.534,mat,4)
            m.box((0,(13.109+shaft-1.534)/2,3.773),(.126,shaft-14.623,.171),'iron')
            m.box((1.277,17.892,3.722),(.28,11.164,.432),'stone')
            m.box((1.281,shaft-.668,3.834),(.521,.376,.528),'moss')
    fleche(m,0,shaft-.042,0,5.096,23.116 if tall else 13.682)
    for i in range(4):
        a=tau*i/4+pi/4
        x,z=4.074*sin(a),4.074*cos(a)
        m.lathe(x,z,[(shaft-7.149,.823,'shadow'),(shaft+1.539,.876,'stone'),
                (shaft+1.755,1.164,'lead')],6)
        fleche(m,x,shaft+1.722,z,1.2,8.514 if tall else 5.313,'slate',6)
    return m


def landing():
    """The next pier is visible through the portal when the grille rises."""
    m=Mason()
    m.box((0,-.289,-3),(5.041,.578,6.282),'shadow')
    for s in (-1,1):
        m.box((2.639*s,2.204,-1.035),(.793,6.978,3.383),'moss')
        m.box((2.538*s,.087,-4.031),(.446,.753,4.281),'stone')
        m.box((2.484*s,.589,-4.173),(.528,.226,4.517),'ivory')
        m.box((2.49*s,1.028,-6.028),(.681,2.268,.767),'shadow')
        m.lathe(2.498*s,-6.038,[(2.097,.414,'gold'),(2.531,.409,'ember'),
                (2.813,.142,'lead'),(3.717,.024,'gold')],6)
        m.lathe(2.469*s,-2.433,[(.536,.271,'moss'),(1.717,.218,'shadow'),
                (1.849,.333,'ivory'),(3.361,.027,'iron')],6)
    for i in range(16):
        m.box((0,.121*i-.083,-6.013-.374*i),(5.241,.217,.396),'shadow')
        m.box((0,.121*i+.013,-5.868-.374*i),(5.228,.081,.144),'ivory')
    return m


def skyline(s,place):
    """Broken outer loop. Some of its ribs now rise from below the water."""
    for side in (-1,1):
        for i,y in enumerate((-3.,-4.9,-6.4,-5.1,-3.4,-6.2,-7.2,-6.9)):
            x=62.92*side
            z=4+i*18
            h=y+.743*side
            turn=-side*pi/2
            if (i,side) in ((2,1),(4,-1),(7,1)):
                continue
            place(s,'viaduct',viaduct,x,h,z,turn)
            place(s,'coping',coping,x,h,z,turn)
        for i,(x,z) in enumerate(((24,-.842),(42,-.842),(56,-2.119),
                                  (9,141),(27,141),(45,141))):
            h=(-5.138 if i>=3 else -2.52)+.913*(i%3)
            turn=pi if i>=3 else 0
            place(s,'viaduct',viaduct,x*side,h,z,turn)
            place(s,'coping',coping,x*side,h,z,turn)
        for i,(x,z,h) in enumerate(((35,-7.89,-4.218),(64,12,-2.04),(73,69,-6.811),
                                     (64,103,-3.31),(47,146,-7.73),(19,146,-4.33))):
            tall=(i+side)%3==0
            place(s,'spire'+str(int(tall)),lambda:steeple(tall),x*side,h,z,.174*i,.792)
        # A scattered line of drowned watch houses breaks the far horizon.
        for i in range(6):
            x=82.22*side
            z=14.52+28.613*i
            h=-8.131-.691*i
            place(s,'spire0',lambda:steeple(False),x,h,z,.634*i,.62)
    place(s,'spire1',lambda:steeple(True),.822,-3.129,146.134,.321,.59)
    place(s,'landing',landing,0,1,-5,glow=1.99)
    s.exclude(0,-5.49,12,1,4,y=1)
    for side in (-1,1):
        s.exclude(4.239*side,-4.398,3.522,1.238,12,y=1)
