"""Memorial chapels, tracery, ribs and votive fixtures of the nave."""
from math import cos, sin, tau
from random import Random

from keep_mesh import Mason, fleche, lancet, radial
from keep_vault import rib, shaft


def panel():
    """A half-width blind panel closes the shorter wall returns."""
    m=Mason()
    m.box((0,5.886,-.414),(3,12.228,.828),'shadow')
    lancet(m,0,.013,1.763,.969,8.423,'black')
    for s in (-1,1):
        shaft(m,1.29*s,.114,8.673,.129)
    for y,h in ((.164,.4),(1.331,.237),(1.493,.141)):
        m.box((0,y,.096),(2.994,h,.438),'stone')
    return m


def gallery():
    """A carved screen rising over the central ambulatory."""
    m=Mason()
    m.box((0,2.227,-.212),(6,4.515,.424),'shadow')
    for y,h,d,mat in ((.097,.367,.622,'stone'),(.362,.139,.682,'ivory'),
                      (3.87,.292,.63,'stone'),(4.139,.182,.71,'shadow')):
        m.box((0,y,-.021),(5.999,h,d),mat)
    for x in (-2.41,-1.205,0,1.205,2.41):
        lancet(m,x,.014,.683,.452,2.717,'moon' if x else 'red',False)
        m.box((x,1.653,.086),(.895,.087,.134),'iron')
    return m


def rose_end():
    """Wide blind end to one of the twin side chapels."""
    m=Mason()
    for s in (-1,1):
        lancet(m,4.69*s,.018,1.721,.909,8.276,'amber')
        shaft(m,3.713*s,.177,9.712,.196)
        shaft(m,5.717*s,.163,8.661,.166)
    m.disk(0,6.372,.017,3.416,'rose',48)
    m.ring(0,6.372,[(3.234,.016,'iron'),(3.234,.335,'iron'),(3.382,.366,'ivory'),
                    (3.413,.295,'shadow'),(3.528,.361,'stone'),(3.697,-.017,'shadow')],48)
    for r in (.644,1.006,2.521):
        m.ring(0,6.372,[(r,.023,'iron'),(r,.22,'shadow'),
                       (r+.083,.253,'gold'),(r+.124,.048,'iron')],36)
    for i in range(12):
        a = i*tau/12
        m.span((.75*sin(a),6.372+.75*cos(a),.128),
               (3.26*sin(a),6.372+3.26*cos(a),.128),.219,.151,'stone')
        cx,cy=2.918*sin(a+tau/24),6.372+2.918*cos(a+tau/24)
        m.ring(cx,cy,[(.242,.039,'iron'),(.242,.225,'stone'),(.331,.227,'stone'),
                     (.358,.025,'iron')],12)
    for y,h,d in ((.151,.41,.417),(1.417,.206,.547),(2.463,.202,.403)):
        m.box((0,y,.075),(11.997,h,d),'stone')
    for i in range(-4,5):
        lancet(m,.773*i,.019,.294,.259,.902,'black',False)
    return m


def canopy():
    """Transition from the rectangular crossing to a lofty octagonal lantern."""
    m = Mason(True)
    courses = []
    for y,d in ((11.827,1),(13.28,.818),(15.39,.627),(17.96,.437),(19.08,.245)):
        ring = []
        for i in range(32):
            a = tau*i/32
            s,t=sin(a),cos(a)
            f=d/max(abs(s),abs(t)) if d==1 else d
            ring.append((18*f*s,y,12*f*t))
        if courses:
            last=courses[-1]
            for j in range(len(ring)):
                face = [last[j],last[j-1],ring[j-1],ring[j]]
                m.face(face,uvs=[(x/5.38,z/3.962) for x,_,z in face])
                # The lead roof follows the web over an eight-inch bed. Close
                # the sides to the sun as well as the soffit to the interior.
                top = [(x,y+.204,z) for x,y,z in reversed(face)]
                m.face(top,uvs=[(x/5.38,z/3.962) for x,_,z in top])
        courses.append(ring)
    m.box((0,19.26,0),(9.341,.312,6.422))
    return m


def fan():
    m = Mason()
    for i in range(16):
        a = tau*i/16
        s,t=sin(a),cos(a)
        points = [(18*f*s,y,12*f*t) for y,f in ((11.703,1/max(abs(s),abs(t))),
                  (13.19,.818),(15.29,.627),(17.84,.437),(18.93,.245))]
        rib(m, points, .224)
    for y,f in ((13.137,.818),(17.795,.437),(18.917,.245)):
        for i in range(32):
            a,b = tau*i/32,tau*(i+1)/32
            m.span((18*f*sin(a),y,12*f*cos(a)),
                   (18*f*sin(b),y,12*f*cos(b)),.238,.247,'stone')
    pts=[(sin(tau*i/48),cos(tau*i/48)) for i in range(48)]
    m.face([(4.51*s,19.093,3.013*t) for s,t in pts[::-1]],'rose',
           uvs=[(.5+.5*s,.5-.5*t) for s,t in pts[::-1]])
    return m


def cenotaph():
    """Mortuary shrine on a two-metre plinth."""
    m=Mason()
    m.lathe(0,0,[(-.07,1.077,'shadow'),(.354,1.077,'stone'),(.514,.98,'ivory'),
           (.65,.904,'shadow'),(1.288,.88,'stone'),(1.398,1.079,'ivory'),
           (1.581,.761,'shadow'),(5.506,.687,'black'),(5.716,1.048,'stone')])
    for i in range(4):
        with m.at(0,0,0,tau*i/4):
            lancet(m,0,.706,1.764,.457,3.621,'red',False)
            shaft(m,-.576,.609,5.139,.131)
            fleche(m,-.613,5.666,.616,.343,2.017,'stone',6)
    fleche(m,0,5.616,0,1.205,3.239,'stone')
    return m


def votives(seed):
    """Irregular rows of candles, wax tears, and little copper drip trays."""
    rng=Random(seed+693)
    m=Mason()
    m.box((0,-.863,0),(2.132,.328,.913),'shadow')
    m.box((0,-.634,0),(2.254,.13,.966),'stone')
    for i in range(21):
        row=i//7
        x=(i%7-3)*.286+rng.uniform(-.041,.041)
        z=(row-1)*.285+rng.uniform(-.034,.034)
        h=rng.uniform(-.376,.197)+(2-row)*rng.uniform(.116,.38)
        r=rng.uniform(.053,.108)
        m.lathe(x,z,[(-.568,.126,'iron'),(-.503,.111,'gold'),
                (-.461,r,'ivory'),(h-.103,r,'ivory'),(h,.74*r,'ivory')],6)
        for j in range(2):
            a = rng.uniform(-1.6,1.6)
            m.pipe(radial(x,z,h-.076,r*.84,a),
                   radial(x,z,h-rng.uniform(.125,.263),r*.96,a),.014,'ivory',4,tip=.008)
        shift=rng.uniform(-.021,.021)
        m.lathe(x+shift,z,[(h,.013,'iron'),(h+.032,.011,'iron'),
                (h+.081,.037,'ember'),(h+.174,.007,'ember')],5)
    return m


def crossing():
    m=Mason()
    m.box((0,11.778,0),(18.012,.794,.651),'shadow')
    m.box((0,11.442,0),(18.016,.26,.938),'stone')
    for s in (-1,1):
        m.span((8.843*s,8.48,0),(6.1*s,11.609,0),.82,.511,'stone')
        m.span((8.843*s,9.43,0),(5.606*s,11.618,0),.77,.388,'ivory')
    return m


def corona():
    """The suspended votive wheel over the turn to the twin chapels."""
    m=Mason()
    m.lathe(0,0,[(-1.693,.033,'gold'),(-1.341,.209,'gold'),(-1.07,.166,'iron'),
            (-.732,.511,'iron'),(-.624,.601,'gold'),(.369,.697,'amber'),
            (.466,.766,'gold'),(.597,.717,'iron'),(.816,.443,'lead'),
            (1.384,.227,'iron'),(1.551,.302,'gold'),(2.641,.141,'iron'),
            (2.751,.208,'gold'),(2.913,.121,'lead')],12)
    m.pipe((0,2.719,0),(0,10.232,0),.062,'iron',8)
    for i in range(12):
        with m.at(0,0,0,tau*(i+.5)/12):
            m.pipe((0,-.721,.549),(0,.481,.741),.047,'iron',5)
            if i%2==0:
                m.span((0,-.311,.36),(0,-.382,2.497),.117,.102,'gold')
                m.pipe((0,1.687,.166),(0,-.337,2.469),.033,'iron',6)
                m.pipe((0,3.911,.011),(0,.179,2.464),.032,'gold',6)
    for i in range(24):
        a,b=tau*i/24,tau*(i+1)/24
        for y in (-.533,-.352,.166):
            m.span(radial(0,0,y,2.477,a),radial(0,0,y,2.477,b),.131,.103,'gold')
        with m.at(0,0,0,a):
            m.lathe(0,2.478,[(-1.146,.014,'gold'),(-.58,.091,'iron'),(-.516,.109,'gold'),
                    (-.161,.041,'iron'),(.191,.107,'gold'),(.331,.154,'iron'),
                    (.383,.134,'gold'),(.544,.088,'ivory'),(.633,.057,'ember'),
                    (.78,.009,'ember')],6)
        apex=radial(0,0,.149,2.477,(a+b)*.5)
        for t in (a,b):
            m.span(apex,radial(0,0,-.304,2.477,t),.044,.034,'gold')
    return m


def lectern():
    """Rows of narrow memorial tablets in an arcade of dark bronze."""
    m=Mason()
    for y,h,depth,tone in ((.096,.244,.981,'shadow'),(.296,.21,.885,'stone'),
                          (.731,.697,.759,'lead'),(1.093,.138,.919,'iron'),
                          (1.213,.094,.979,'gold')):
        m.box((0,y,0),(5.618,h,depth),tone)
    for i in range(-4,5):
        x=i*.608
        m.box((x,.737,.39),(.474,.613,.061),'shadow')
        m.box((x,.737,.431),(.381,.517,.049),'iron')
        m.disk(x,.844,.459,.084,'gold',8)
        for j in range(3):
            width=.187+.111*cos(i+3*j)**2
            m.box((x,.667-j*.061,.46),(width,.023,.013),'gold')
        m.lathe(x,-.073,[(1.236,.219,'stone'),(1.376,.224,'shadow'),
                (1.54,.133,'stone'),(1.719,.204,'gold'),(1.79,.179,'lead'),
                (1.911,.031,'iron')],8)
    for s in (-1,1):
        m.lathe(2.727*s,0,[(.227,.254,'shadow'),(.393,.23,'stone'),
                (1.443,.181,'shadow'),(1.565,.236,'ivory'),
                (1.757,.114,'stone'),(2.683,.012,'iron')])
    return m
