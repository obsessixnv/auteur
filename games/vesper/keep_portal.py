"""Portal of the thorn. The two-centred arch is open through four metres of stone."""
from math import cos, sin, tau

from keep_mesh import Mason, fleche, lancet, pointed


def mass():
    m = Mason(True)
    # The inner jambs stand at 2.50 m from the centre to a spring line at
    # 4 m. Two arcs of radius 4.45 m meet on the axis at a height of 8 m.
    arc = [(2.5,-.32)]+pointed(2.5,4,8)
    for sign in (-1,1):
        for (u,y),(v,h) in zip(arc,arc[1:]):
            for z,side in ((0,1),(-4,-1)):
                ring = [(sign*u,y,z),(sign*6.4,y,z),(sign*6.4,h,z),(sign*v,h,z)]
                m.face(ring[::sign*side])
        m.face([(sign*6.4,-.32,0),(sign*6.4,-.32,-4),(sign*6.4,8,-4),(sign*6.4,8,0)][::sign])
    m.arch(0,-.32,2.5,4,8,[(0,-4,''),(0,0,'')])
    m.box((0,11.67,-2),(12.8,7.34,4))
    for z,side in ((0,1),(-4,-1)):
        m.face([(-6.4,15.34,z),(6.4,15.34,z),(0,19.5,z)][::side])
    for sign in (-1,1):
        m.face([(sign*6.4,15.34,0),(sign*6.4,15.34,-4),
                (0,19.5,-4),(0,19.5,0)][::sign])
    return m


def column(m,x,z,r):
    m.lathe(x,z,[(-.23,r*1.52,'shadow'),(.2,r*1.52,'stone'),(.32,r*1.22,'ivory'),
                (.42,r*1.22,'stone'),(.48,r*.9,'shadow'),(.62,r*.89,'stone'),
                (.66,r,'ivory'),(.72,r,'stone'),(.76,r*.81,'shadow'),
                (3.4,r*.81,'stone'),(3.43,r*.93,'ivory'),(3.51,r*.93,'stone'),
                (3.58,r*.77,'shadow'),(3.78,r*1.17,'stone'),(3.88,r*1.4,'ivory'),
                (4.,r*1.4,'shadow')],10)


def passage():
    m = Mason()
    # Chamfers step out from the edge of the moving doors.
    m.arch(0,-.2,2.5,4,8,[(0,-.01,'stone'),(0,.29,'shadow'),(.054,.35,'ivory'),
          (.105,.35,'stone'),(.15,.295,'shadow'),(.2,.48,'iron'),
          (.31,.61,'stone'),(.43,.58,'shadow'),(.48,.47,'black'),
          (.52,.73,'shadow'),(.66,.88,'stone'),(.72,.86,'ivory'),
          (.8,.69,'shadow'),(.86,.64,'black'),(.93,.985,'stone'),
          (1.04,1.08,'ivory'),(1.17,1.02,'stone'),(1.25,1.13,'shadow'),
          (1.39,1.27,'stone'),(1.53,1.36,'ivory'),(1.61,1.15,'stone'),
          (1.64,.01,'shadow')],14)
    for sign in (-1,1):
        for x,z,r in ((2.78,.53,.157),(3.16,.808,.197),(3.53,1.016,.208),(3.958,1.257,.248)):
            column(m,sign*x,z,r)
        # Crown stones are individually splayed about each centre.
        a = pointed(2.5,4,8,1.26,13)
        b = pointed(2.5,4,8,1.61,13)
        for i in range(13):
            def fan(edge, z):
                (x,y),(u,v) = edge[i:i+2]
                return [(sign*(x*(1-t)+u*t),y*(1-t)+v*t,z) for t in (.038,.962)]
            edge = fan(a,1.36)+fan(b,1.44)[::-1]
            m.face(edge[::-sign],('stone','ivory','stone','shadow')[i%4])
        # Unequal thickness mouldings at the shaft feet.
        for h,spread,material in ((.1,.24,'shadow'),(.29,.125,'stone'),
                                  (3.84,.155,'stone'),(3.97,.094,'ivory')):
            m.box((sign*3.43,h,.674),(1.72,spread,1.25),material)
    # A thin bronze bead runs over the pairs of capitals.
    m.arch(0,4,2.5,4,8,[(.536,.724,'shadow'),(.578,.889,'gold'),
                     (.633,.903,'gold'),(.65,.855,'shadow')],18)
    for sign in (-1,1):
        for i,(u,v) in enumerate(pointed(2.5,4,8,1.591,16)[:-1]):
            if i==0:
                continue
            x = sign*u
            m.disk(x,v,1.471,.068,'gold',8)
            m.ring(x,v,[(.072,1.344,'gold'),(.072,1.49,'iron'),
                         (.106,1.491,'stone'),(.12,1.347,'shadow')],8)
    # Hanging keystone and gilt seed.
    m.lathe(0,1.38,[(8.34,.026,'gold'),(8.97,.281,'stone'),(9.27,.334,'ivory'),
                     (9.5,.165,'stone'),(9.82,.024,'gold')],6)
    return m


def wheel(m, height):
    r = 3.06
    m.disk(0,height,.044,r,'rose',48)
    m.ring(0,height,[(r,.012,'iron'),(r,.426,'shadow'),(r+.145,.562,'stone'),
           (r+.24,.544,'ivory'),(r+.318,.449,'iron'),(r+.411,.701,'stone'),
           (r+.55,.702,'ivory'),(r+.62,.136,'stone'),(r+.73,-.03,'shadow')],48)
    for radius in (.54,.79,2.265,2.924):
        m.ring(0,height,[(radius,.06,'iron'),(radius,.331,'iron'),
               (radius+.078,.354,'gold'),(radius+.125,.26,'shadow'),
               (radius+.125,.055,'iron')],36)
    def xy(angle, distance, z):
        return sin(angle)*distance,height+cos(angle)*distance,z
    for i in range(12):
        a = tau*i/12
        m.span(xy(a,.615,.248),xy(a,2.992,.248),.113,.208,'stone')
        cx,cy,_ = xy(a+tau/24,2.644,.1)
        m.ring(cx,cy,[(.196,.08,'iron'),(.196,.266,'shadow'),
                       (.286,.27,'stone'),(.299,.08,'iron')],12)
        for side in (-1,1):
            m.span(xy(a,1.48,.232),xy(a+side*.146,2.21,.232),.078,.171,'stone')
            m.span(xy(a,1.5,.246),xy(a+side*.257,.784,.246),.081,.181,'stone')


def gable():
    m = Mason()
    wheel(m,13.07)
    for sign in (-1,1):
        for h,w,d,mat in ((.02,.52,.73,'shadow'),(.155,.245,.82,'stone'),
                          (.296,.085,.884,'ivory')):
            m.span((sign*6.48,15.292+h,.146),(0,19.496+h,.146),w,d,mat)
        for i in range(8):
            x = sign*(.68+.56*i)
            y = 19.5-abs(x)*.65
            m.lathe(x,.321,[(y+.256,.175,'shadow'),(y+.602,.198,'stone'),
                    (y+.71,.093,'ivory'),(y+.961,.025,'stone')],5)
        for i in range(4):
            x = sign*(4.032+.284*i)
            m.box((x,12.41,.2),(.155,5.55,.39),'stone')
        for y,w,h,mat in ((9.316,.70,.204,'shadow'),(9.49,.78,.136,'stone'),
                          (9.582,.83,.068,'ivory')):
            m.span((sign*4.63,y,.39),(sign*.47,y,.39),w,h,mat)
        for i in range(7):
            x = sign*(1.17+.515*i)
            m.box((x,9.125,.32),(.234,.324,.473),'shadow')
            m.box((x,9.259,.356),(.288,.093,.598),'ivory')
    for radius,z,mat in ((.758,.18,'stone'),(.615,.191,'gold')):
        m.ring(0,20.518,[(radius,z-.16,'iron'),(radius,z+.13,mat),
                (radius+.069,z+.17,mat),(radius+.098,z-.19,'iron')],24)
    for i in range(8):
        a = tau*i/8
        m.span((.767*sin(a),20.518+.767*cos(a),.16),
               (1.113*sin(a),20.518+1.113*cos(a),.16),.054,.052,'gold')
    return m


def pier():
    m = Mason()
    # Square buttress stepped back above the weatherings, with a pair of
    # thin engaged shafts outside its deep pointed niche.
    for y,h,w,z,d,mat in ((.11,.64,1.89,1.01,2.52,'shadow'),(.526,.235,1.74,1,2.43,'stone'),
                           (3.2,5.12,1.484,.899,2.238,'stone'),(5.8,.15,1.73,.94,2.38,'ivory'),
                           (6.1,.46,1.58,.853,2.22,'shadow'),(9.53,6.42,1.26,.714,1.92,'stone'),
                           (12.74,.188,1.55,.752,2.14,'stone'),(13.13,.57,1.29,.681,1.91,'ivory'),
                           (14.69,2.62,1.08,.578,1.73,'stone')):
        m.box((0,y,z),(w,h,d),mat)
    for x in (-.632,.632):
        column(m,x,2.02,.13)
    for x in (-.578,.578):
        m.lathe(x,1.671,[(6.33,.142,'stone'),(6.51,.192,'ivory'),(6.73,.127,'shadow'),
                (12.53,.129,'stone'),(12.74,.181,'ivory')],7)
        fleche(m,x,13.34,1.627,.264,3.781,'stone',6)
    lancet(m,0,2.023,1.13,.424,4.218,'black',False)
    guardian(m)
    lancet(m,0,1.678,6.94,.399,5.04,'red')
    lancet(m,0,1.446,13.81,.313,1.84,'black',False)
    fleche(m,0,15.96,.666,.958,6.4,'stone')
    return m


def guardian(m):
    """Weathered effigy gathering its mantle round the hanging light."""
    m.box((0,1.07,2.263),(.949,.278,.719),'moss')
    m.box((0,1.244,2.295),(1.046,.127,.696),'ivory')
    prev = None
    for y,rx,rz,k in ((1.281,.394,.337,0),(1.382,.37,.354,1),(1.51,.382,.312,.8),
                      (1.979,.316,.291,1),(2.523,.231,.21,.9),(2.687,.258,.213,.62),
                      (3.288,.336,.255,.39),(3.511,.354,.259,.53),
                      (3.712,.289,.222,.21),(3.796,.19,.133,.16)):
        ring = []
        for j in range(28):
            a = tau*j/28
            crease = 1+.106*k*sin(9*a+1.6*y)+.053*k*sin(6*a-2*y)
            ring.append((rx*crease*sin(a),y,2.275+rz*crease*cos(a)))
        if prev:
            for j in range(28):
                m.face([prev[j-1],prev[j],ring[j],ring[j-1]],'stone' if j%3 else 'shadow')
        prev = ring
    m.lathe(0,2.284,[(3.652,.253,'shadow'),(3.96,.28,'stone'),
            (4.157,.224,'stone'),(4.327,.091,'stone'),(4.464,.013,'moss')],9)
    m.pane(0,2.564,3.672,.147,3.962,4.196,'black')
    m.arch(0,3.681,.147,3.962,4.196,[(0,2.552,'black'),(0,2.642,'shadow'),
           (.075,2.678,'ivory'),(.125,2.513,'stone'),(.126,2.246,'moss')],6)
    for sign in (-1,1):
        arm=(.301*sign,3.441,2.322)
        elbow=(.365*sign,2.95,2.419)
        wrist=(.266*sign,3.163,2.819)
        m.pipe(arm,elbow,.132,'ivory',8,tip=.174)
        m.pipe(elbow,wrist,.167,'stone',8,tip=.123)
        m.pipe(wrist,(.245*sign,3.181,2.914),.144,'ivory',8,tip=.09)
        m.span((.25*sign,3.52,2.41),(0,3.292,2.555),.058,.061,'gold')
    m.disk(0,3.294,2.595,.092,'gold',12)


def cresset():
    m = Mason()
    m.lathe(0,0,[(-.89,.025,'gold'),(-.61,.192,'iron'),(-.35,.281,'iron'),
                  (-.32,.292,'gold'),(.235,.344,'ember'),(.274,.373,'gold'),
                  (.336,.361,'iron'),(.422,.327,'lead'),(.611,.069,'iron'),
                  (.82,.016,'gold')],8)
    for i in range(8):
        a = tau*(i+.5)/8
        m.pipe((.29*sin(a),-.325,.29*cos(a)),(.36*sin(a),.3,.36*cos(a)),.026,'iron',5)
    m.span((0,-1.23,-.83),(0,-.497,.006),.115,.143,'iron')
    m.box((0,-.5,-.416),(.119,.125,.827),'iron')
    return m
