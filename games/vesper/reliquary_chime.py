"""Small votive bells, their gilt stands and the stone awaiting a keepsake."""
from math import cos, pi, sin, tau

from keep_mesh import fleche
from reliquary_metal import Goldsmith
from reliquary_vigil import wax


def setting(m,r):
    m.lathe(0,0,[(-.29,r,'stone'),(.048,r,'stone'),(.098,r*.943,'silver'),
        (.112,r*.92,'gold'),(.133,r*.87,'bronze'),(.204,r*.845,'dial'),
        (.218,r*.853,'gold'),(.255,r*.69,'stone'),(.28,r*.727,'bronze'),
        (.302,r*.726,'gold'),(.321,r*.72,'steel')],12)
    for i in range(12):
        with m.at(0,0,0,i*tau/12):
            m.box((0,.121,r*.905),(.047,.093,.025),'bronze')


def finial(m):
    """A two-sided rose window, seated over the bearing and pinned to the arch."""
    y = 2.657
    m.box((0,2.426,0),(.111,.162,.126),'gold')
    for s in (-1,1):
        m.pipe((s*.223,y,.012),(s*.487,2.615,0),.036,'bronze',6)
        m.pipe((s*.189,2.766,0),(s*.403,2.851,0),.023,'gold',5)
        m.pipe((s*.11,2.841,0),(0,3.223,0),.024,'bronze',5)
        with m.at(0,0,0,0 if s==1 else pi):
            m.disk(0,y,.031,.21,'voices',30)
            m.button(0,y,.053,.047,'ember')
    m.halo(0,y,[(.193,-.061,'gold'),(.191,.054,'bronze'),(.201,.087,'gold'),
        (.247,.084,'dial'),(.263,.068,'gold'),(.26,-.072,'bronze'),
        (.25,-.087,'gold'),(.204,-.086,'dial'),(.193,-.061,'gold')],10,3)


def stand():
    m = Goldsmith()
    setting(m,1.05)
    # The final bell wears a second band of metal while it swings. Its
    # widest point stays 502 mm from the pivot, even at full extension.
    for side in (-1,1):
        x = .658*side
        m.lathe(x,0,[(.24,.19,'stone'),(.43,.21,'silver'),(.47,.194,'gold'),
            (.55,.14,'bronze'),(.67,.138,'gold'),(.976,.121,'chapel'),
            (1.001,.124,'gold'),(2.28,.116,'steel'),(2.31,.155,'gold'),
            (2.53,.129,'bronze'),(2.62,.155,'gold'),(2.69,.13,'steel')],10)
        fleche(m,x,2.65,0,.209,.916,'steel')
        for z in (-.298,.298):
            m.pipe((x,.292,z),(x,1.953,0),.052,'bronze',6,tip=.041)
        for i in range(6):
            a = i*tau/6
            m.pipe((x+.115*sin(a),.58,.115*cos(a)),(x+.115*sin(a),2.3,.115*cos(a)),
                   .019,'silver',5)
        for j in range(3):
            wax(m,side*(.425-j*.176),.483-.05*j,.568+.131*sin(16*side+j*4),j+side*3)
        m.button(x,2.337,.139,.086)
    m.arch(0,2.38,.483,2.41,3.2,[(0,-.076,'steel'),(0,.067,'bronze'),
        (.041,.114,'gold'),(.16,.103,'steel'),(.19,.132,'gold'),
        (.219,.071,'bronze'),(.217,-.078,'steel')])
    m.box((0,2.315,0),(1.57,.097,.161),'bronze')
    m.box((0,2.314,0),(1.555,.034,.181),'gold')
    finial(m)
    return m


def altar():
    m = Goldsmith()
    setting(m,.524)
    m.lathe(0,0,[(.292,.31,'steel'),(.327,.311,'gold'),(.396,.262,'stone'),
        (.428,.239,'silver'),(.731,.228,'chapel'),(.759,.244,'gold'),
        (.799,.249,'bronze'),(.839,.288,'stone'),(.879,.322,'silver'),
        (.891,.346,'gold'),(.931,.345,'dial'),(.945,.326,'bronze'),
        (.945,.286,'gold'),(.934,.268,'steel'),(.932,.257,'black')],8,caps=False)
    # The unlit flower remains when the pilgrim takes the relic. Each cap
    # follows the exact octagon of the turned brass lip, including its phase.
    corners = [(sin(tau*(i-.5)/8),cos(tau*(i-.5)/8)) for i in range(8)]
    for radius,y,mat,turn in ((.257,.932,'voices',1),(.31,.292,'steel',-1)):
        ring = corners[::turn]
        m.face([(radius*x,y,radius*z) for x,z in ring],mat,
               uvs=[(.5+.5*x,.5-.5*z) for x,z in ring])
    for i in range(8):
        with m.at(0,0,0,(i+.5)*tau/8):
            m.pipe((0,.354,.266),(0,.84,.254),.031,'bronze',6,tip=.027)
            m.lathe(0,.251,[(.716,.029,'steel'),(.733,.042,'gold'),
                            (.773,.039,'bronze'),(.792,.028,'silver')],6)
    return m
