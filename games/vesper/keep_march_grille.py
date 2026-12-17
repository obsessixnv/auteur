"""The portal ironwork was once a side chapel for the bearers of the dead."""
from math import pi, sqrt

from keep_mesh import pointed
from keep_march_quarry import Quarry, stretchers


def pin(m,x,y,z,r,metal='copper'):
    """Raise the head from its bed on the strap."""
    m.pipe((x,y,z-max(.02,r)),(x,y,z+.016),r,metal,6,tip=r*.64)


def shaft(m,x,z,r):
    """The worn bases, keyed drums and layered leaves of an engaged column."""
    order=[(-.23,1.52,'moss'),(.173,1.52,'moss'),(.215,1.43,'stone'),
            (.306,1.22,'sill'),(.403,1.22,'stone'),(.432,.85,'shadow'),
            (.473,.86,'slate'),(.517,.97,'stone'),(.632,.89,'stain'),
            (.662,1,'ivory'),(.72,1,'stone'),(.761,.82,'shadow')]
    for j in range(1,4):
        h=.76+j*.668+m.rng.uniform(-.087,.078)
        order.extend(((h-.015,.82,m.rng.choice(('sill','moss','stone'))),
                      (h,.779,'shadow'),(h+.012,.82,'slate')))
    order.extend(((3.401,.82,'stain'),(3.43,.93,'ivory'),(3.523,.93,'stone'),
            (3.563,.77,'shadow'),(3.78,1.17,'sill'),(3.868,1.4,'ivory'),(4.,1.4,'moss')))
    m.lathe(x,z,[(y,r*w,mat) for y,w,mat in order],9)
    for k in (-1,0,1):
        m.pipe((x,3.546,z+.6*r),(x+.76*k*r,3.795,z+1.273*r),
               .045,'sill' if k else 'ivory',5,tip=.021)
    pin(m,x,3.678,z+r*1.127,.038,'gold')
    # The bearer straps bridge the lowest drum and the damaged foot.
    m.lathe(x,z,[(.632,r*.836,'stone'),(.651,r*1.062,'copper'),
            (.684,r*1.061,'gold'),(.704,r*.937,'iron')],9,caps=False)


def archivolts():
    """Chamfered ribs spring from four ranks of capitals at four metres."""
    m=Quarry(139)
    m.arch(0,-.2,2.5,4,8,[(0,0,'stone'),(0,.29,'sill'),(.054,.35,'ivory'),
        (.105,.35,'stone'),(.15,.295,'shadow'),(.2,.48,'iron'),
        (.31,.61,'stone'),(.43,.58,'shadow'),(.48,.47,'black'),
        (.52,.73,'shadow'),(.66,.88,'stone'),(.72,.86,'ivory'),
        (.8,.69,'shadow'),(.86,.64,'black'),(.93,.985,'stone'),
        (1.04,1.08,'ivory'),(1.17,1.02,'moss'),(1.25,1.13,'shadow'),
        (1.39,1.27,'stone'),(1.53,1.31,'sill'),(1.61,1.15,'stone'),
        (1.64,.01,'shadow')],14)
    # Outer voussoirs build out from the dark mortar in two separate courses.
    m.wedges(0,2.5,4,8,1.264,1.633,1.383,.417,17,.025,.014)
    m.wedges(0,2.5,4,8,.014,.132,.368,.137,15,.013,.019)
    m.arch(0,4,2.5,4,8,[(.536,.724,'iron'),(.578,.889,'copper'),
                       (.633,.903,'gold'),(.65,.855,'shadow')],18)
    m.lathe(0,1.38,[(8.34,.026,'gold'),(8.97,.281,'stone'),(9.27,.334,'ivory'),
                    (9.5,.165,'stone'),(9.82,.024,'copper')],6)
    for sign in (-1,1):
        for x,z,r in ((2.78,.53,.157),(3.16,.808,.197),(3.53,1.016,.208),(3.958,1.257,.248)):
            shaft(m,sign*x,z,r)
        # Recessed plinth and impost sit behind the shafts.
        for h,spread,material in ((.1,.24,'shadow'),(.29,.125,'stone'),
                                  (3.84,.155,'sill'),(3.97,.094,'ivory')):
            m.box((sign*3.43,h,.674),(1.72,spread,1.25),material)
        for j,(u,v) in enumerate(pointed(2.5,4,8,1.584,14)[:-1]):
            if j<2:
                continue
            x=sign*u
            a=x+sign*.214
            m.pipe((x,v,1.268),(a,v+.442,1.412),.079,'moss',5,tip=.041)
            m.pipe((x,v+.057,1.316),(a,v+.178,1.488),.078,'stone',5,tip=.019)
            m.pipe((x,v+.137,1.331),(a-sign*.227,v+.374,1.512),.077,'ivory',5,tip=.016)
            if j%2:
                pin(m,x,v+.045,1.392,.057,'gold')
    for side in (-1,1):
        with m.at(side*2.5,0,-2,-side*pi/2):
            chapel(m,side)
    return m


def chapel(m,side):
    """Deep lancet reveals. All iron and stone stand behind the jamb line."""
    for i in (-1,0,1):
        x=i*1.003
        m.pane(x,-.697,.78,.36,2.38,3.086,'black')
        m.arch(x,.785,.349,2.38,3.086,[(0,-.703,'black'),(0,-.186,'slate'),
            (.026,-.156,'copper'),(.049,-.139,'lead'),(.087,-.137,'shadow'),
            (.124,-.11,'stone'),(.149,-.184,'shadow'),(.152,-.715,'moss')],6)
        m.wedges(x,.349,2.38,3.086,.059,.15,-.093,.117,6,.007,.027)
        grate(m,x,i+side)
    # Shared central shafts, unbroken beds behind each foot and capital.
    for i in (-3,-1,1,3):
        x=i*.5015
        m.lathe(x,-.154,[(.784,.11,'moss'),(.883,.119,'sill'),(.922,.089,'ivory'),
            (1.016,.063,'stone'),(1.764,.063,'slate'),(1.769,.058,'shadow'),
            (1.78,.063,'shadow'),(2.248,.063,'stain'),(2.329,.097,'ivory'),
            (2.394,.108,'sill'),(2.436,.071,'shadow')],7)
        pin(m,x,2.36,-.062,.026)
    stretchers(m,-1.653,1.653,.766,-.014,.112,.522,3,
                ('stain','sill','sill'),gap=.01,bevel=.012,chip=.044)
    stretchers(m,-1.608,1.608,3.405,-.067,.14,.324,4,
                ('sill','stone'),bevel=.011)
    m.box((0,.698,-.324),(3.256,.057,.596),'shadow')
    m.box((0,.829,-.335),(3.208,.024,.493),'lead')
    m.box((0,3.497,-.213),(3.166,.076,.294),'moss')


def grate(m,x,key):
    """Five mortised bars, two folded braces and a copper spandrel boss."""
    half=.351
    c=((3.086-2.38)**2-half**2)/(2*half)
    for i in range(-2,3):
        u=i*.126
        h=2.38+sqrt((c+half)**2-(c+abs(u))**2)
        a=(x+u,.819,-.226)
        b=(x+u,h+.018,-.226)
        if i==2 and key==-2:
            # One bar was struck in. Both ends are still in the masonry.
            q=(x+.209,1.199,-.288)
            m.span(a,q,.033,.039,'iron')
            m.span(q,b,.033,.039,'iron')
        else:
            m.span(a,b,.037,.039,'iron')
        m.box((x+u,.865,-.226),(.063,.086,.061),'lead')
    for j,y in enumerate((1.056,1.643,2.285)):
        m.box((x,y,-.19),(.745,.067 if j==1 else .043,.041),'iron')
        for i in (-2,0,2):
            pin(m,x+i*.126,y,-.169,.018,'lead' if i else 'gold')
    for s in (-1,1):
        for a,b in ((1.056,1.643),(2.285,1.643)):
            m.span((x+s*.248,a,-.168),(x,b,-.162),.021,.031,'copper')
        m.arch(x+s*.16,2.29,.138,2.387,2.691,[(0,-.216,'iron'),
               (.009,-.172,'lead'),(.031,-.171,'copper'),(.032,-.221,'iron')],4)
    y=1.643
    m.plate([(x-.154,y),(x,y-.224),(x+.154,y),(x,y+.224)],
            -.124,.063,.012,'iron','lead')
    m.ring(x,y,[(.069,-.143,'iron'),(.071,-.084,'copper'),
               (.093,-.092,'gold'),(.104,-.139,'iron')],10)
    pin(m,x,y,-.116,.046,'gold')
    for side in (-1,1):
        pin(m,x,y+side*.151,-.122,.017,'copper')

    winged_seal(m,x,y)


def winged_seal(m,x,y):
    """Two uneven fans of gilt feathers echo the nightingale on the crossing."""
    for side in (-1,1):
        for i in range(3):
            u=.082+i*.052
            v=.091+i*.047
            dx=.221+i*.046
            dy=.257+i*.083
            feather=[(u-.052,v),(u-.004,v-.048),(dx,dy-.064),(dx+.007,dy)]
            m.plate([(x+side*a,y+b) for a,b in feather],-.089-i*.009,.091,.006,
                    'gold' if i!=1 else 'copper','lead')
        m.plate([(x+side*.013,y-.067),(x+side*.092,y-.118),
                 (x+side*.145,y-.263),(x+side*.042,y-.187)],
                -.098,.076,.008,'gold','iron')
