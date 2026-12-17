"""The Broken Light. Salt-damaged tracery and the procession of the little boats."""
from math import cos, pi, sin, tau
from random import Random

from inundation_copper import bezel
from inundation_shoal import drips, sprig
from keep_mesh import fleche, pointed
from keep_march_clock import quatrefoil


def token(m,x,y,z,sign):
    """A brass boat and a red pennon hang from the chain between two arches."""
    with m.at(x,y,z):
        m.box((0,.24,.126),(.067,.982,.071),'lead')
        for s in (-1,1):
            m.face([(0,-.372,.076),(s*.442,-.288,.114),(s*.683,.031,.087),
                    (0,-.131,.145)][::s],'copper' if sign==s else 'gold')
            m.span((0,-.091,.161),(s*.683,.072,.089),.083,.061,'gold')
            m.span((0,.647,.114),(s*.519,-.013,.11),.034,.036,'copper')
            m.face([(s*.046,.036,.142),(s*.449,.008,.123),
                    (s*.042,.611,.124)][::s],'red' if sign==s else 'lead')
        m.pipe((0,.717,.119),(0,1.111,.108),.033,'iron',5,tip=.014)
        m.face([(0,1.084,.18),(sign*.46,.953,.141),(0,.826,.138)][::-sign],'cloth')


def loop(m,s):
    """An iron grill for candles remains behind the twisted vertical bars."""
    x=5.173*s
    with m.at(x,0,1.414):
        for i in range(-2,3):
            u=i*.167
            m.span((u,2.733,.077),(u+.037*sin(i),7.91-.269*abs(i),.064),
                   .041,.048,'copper' if i%2 else 'lead')
        for h in (3.349,5.117,7.079):
            m.box((0,h,.104),(.966,.061,.041),'gold')
        for i in range(7):
            a=i*.633
            m.span((-.417,3.209+a,.123),(.413,3.708+a,.111),.046,.043,'iron')
            m.span((.418,3.209+a,.14),(-.389,3.701+a,.129),.047,.044,'iron')
        m.box((0,2.74,.184),(1.021,.096,.441),'stone')
        for i in range(-2,3):
            u=.159*i
            h=.149+.027*sin(i*1.673)
            m.lathe(u,.219,[(2.767,.071,'ivory'),(2.824+h,.061,'ivory'),
                (2.841+h,.036,'gold'),(2.977+h,.017,'ember')],5)
    for i in range(4):
        h=.191+i*.253
        m.box((s*4.116,h,.816),(.917,.256,1.57),'stone' if i%2 else 'moss')
    for sgn in (-1,1):
        m.lathe(x+.673*sgn,1.234,[(-.437,.214,'moss'),(1.013,.199,'stone'),
            (1.097,.231,'shadow'),(1.298,.162,'ivory'),
            (6.981,.133,'stone'),(7.103,.174,'copper'),
            (8.671,.159,'stone'),(9.143,.238,'moss')],6)


def gallery(m,side):
    """Alternating votive ship models and the remains of their hangers."""
    s=side
    rng=Random(1534+side)
    x=s*5.31
    for j in range(4):
        h=10.417+j*2.636
        m.box((x,h,1.141),(1.738,.174,1.147),'stone')
        m.box((x,h+.146,1.141),(1.651,.11,1.346),'ivory')
        m.box((x,h+.261,1.212),(1.861,.157,1.342),'moss')
        with m.at(x,h,0):
            drips(m,rng,.501,.14,1.819)
        if j==3:
            break
        m.pane(x,1.573,h+.347,.611,h+1.85,h+2.644,'black',5)
        m.arch(x,h+.311,.604,h+1.822,h+2.631,
              [(0,1.553,'lead'),(0,1.771,'shadow'),(.083,1.874,'gold'),
               (.148,1.909,'stone'),(.193,1.547,'moss')],5)
        if j!=1 or s<0:
            token(m,x,h+1.224,1.734,s)
        else:
            m.span((x,h+2.39,1.837),(x+.114,h+1.694,1.852),.066,.051,'iron')
        for a in (-1,1):
            m.lathe(x+.721*a,1.839,[(h+.217,.167,'stone'),(h+.497,.109,'moss'),
                    (h+1.846,.077,'stone'),(h+2.029,.138,'ivory')],6)
    if s==1:
        for i in range(3):
            with m.at(x,18.447+.241*i,.917):
                sprig(m,rng,i*.331-.331,.04,1.046)


def soffit(m):
    """Vaulted intrados visible after the grille sinks out of the doorway."""
    for z in (-.731,-2.019,-3.326):
        m.arch(0,-.011,2.499,4,7.998,[(.217,z-.137,'iron'),(.016,z-.133,'shadow'),
               (.009,z+.011,'gold'),(.037,z+.137,'lead'),(.217,z+.142,'stone')],9)
    for s in (-1,1):
        for i in range(6):
            h=.324+i*.604
            m.box((s*2.651,h,-2.015),(.079,.111,4.051),'shadow')
        for z in (-1.382,-2.713):
            m.box((s*2.645,1.673,z),(.078,2.846,.871),'lead')
            with m.at(s*2.604,.812,z,-s*pi/2):
                m.pane(0,.01,0,.341,1.18,1.692,'black',5)
                m.arch(0,.01,.309,1.162,1.689,[(0,.013,'iron'),(.053,.038,'copper')],5)
                m.disk(0,1.849,.034,.142,'gold',10)


def inscription(m):
    """The little boats climb towards the lost light above the arch."""
    rng=Random(9181)
    for s in (-1,1):
        loop(m,s)
        gallery(m,s)
        for k in range(4):
            x=s*(.518+.986*k)
            h=9.394-.476*abs(x)
            m.box((x,h-.284,.236),(.766,1.124,.691),'stone')
            m.pane(x,.607,h-.771,.288,h-.064,h+.491,'black',5)
            m.arch(x,h-.731,.281,h-.093,h+.467,[(0,.581,'lead'),
                (.029,.713,'ivory'),(.123,.617,'stone')],4)
            m.disk(x,h-.261,.671,.157,'copper',9)
        for i,(x,y) in enumerate(pointed(2.5,4,8,1.101,16)[1:15]):
            if i%4==0:
                m.disk(s*x,y,1.124,.097,'gold',8)
            else:
                m.disk(s*x,y,1.11,.056,'lead',6)
        for i,(x,y) in enumerate(pointed(2.5,4,8,1.588,10)[0:10:2]):
            m.span((s*x,y,.312),(s*x*1.083,y+.148,.591),.149,.141,'moss')
        with m.at(s*4.493,0,.814):
            sprig(m,rng,0,.943,.618)
    for i in range(-5,6):
        x=i*.923
        m.box((x,10.556,.843),(.719,.329,.557),'shadow')
        m.box((x,10.721,.919),(.647,.09,.636),'ivory')
        if i%2==0:
            with m.at(x,0,0):
                drips(m,rng,.492,10.674,1.143)
    soffit(m)


def light(m):
    """Lighter tracery lies behind the old wheel, some panes burst out."""
    cy=15.387
    for j in range(12):
        a=tau*(j+.5)/12
        def p(r,t,z):
            return r*cos(a+t),cy+r*sin(a+t),z
        with m.at(*p(1.718,0,-.047)):
            bezel(m,0,0,[(.433,-.059,'iron'),(.419,.219,'stone'),
                (.309,.277,'gold'),(.273,.139,'copper')],9)
            if j not in (2,4,11):
                m.disk(0,0,.144,.309,'red' if j%2 else 'moon',12)
        for s in (-1,1):
            m.span(p(1.121,s*.213,.013),p(1.674,s*.211,.116),.106,.094,'lead')
            m.span(p(1.679,s*.207,.11),p(2.607,s*.147,.134),.119,.101,'gold')
            m.span(p(2.607,s*.147,.134),p(3.017,0,.147),.088,.125,'copper')
        m.disk(*p(4.281,0,.743),.147,'gold',8)
        m.disk(*p(4.546,0,.812),.066,'lead',6)
    for j in range(8):
        a=tau*j/8
        m.span((.182*sin(a),cy+.182*cos(a),.316),
               (.828*sin(a),cy+.828*cos(a),.31),.103,.116,'gold')
    m.disk(0,cy,.423,.271,'amber',12)
    bezel(m,0,cy,[(.314,.319,'copper'),(.271,.483,'gold'),(.181,.41,'iron')],12)
    m.span((0,22.053,.091),(0,23.909,.089),.234,.268,'stone')
    m.span((0,20.176,.126),(0,20.737,.124),.187,.222,'gold')
    quatrefoil(m,0,21.413,.134,.881,'moon')
    for s in (-1,1):
        m.span((0,22.386,.079),(s*3.94,19.423,.073),.18,.252,'stone')
        m.span((s*.583,21.104,.066),(s*1.122,19.791,.059),.157,.143,'gold')
        m.span((s*2.31,20.441,.062),(s*3.36,18.469,.071),.133,.148,'stone')
        m.span((s*2.813,20.192,.048),(s*2.916,22.186,.059),.198,.221,'lead')
        m.span((s*.916,21.217,.063),(s*2.463,20.238,.057),.188,.221,'lead')
        for i,(x,y) in enumerate(pointed(4.838,17.109,23.673,.864,12)[1::2]):
            if s==1 and i in (0,1,2):
                continue
            m.lathe(x*s,.163,[(y-.308,.188,'moss'),(y+.017,.226,'stone'),
                (y+.317,.129,'ivory'),(y+.811,.013,'lead')],6)
    m.lathe(0,.163,[(23.571,.134,'shadow'),(24.28,.431,'stone'),
        (24.521,.366,'ivory'),(24.859,.491,'lead')],8)
    fleche(m,0,24.793,.164,.627,3.613,'slate',6)
