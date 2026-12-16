"""Outworks. Dimensions are measured to the face of the ashlar."""
from math import cos, pi, sin, tau
from keep_mesh import Mason, fleche, lancet


def curtain():
    m = Mason(True)
    m.box((0,4.875,-1.23),(8,10.25,2.46))
    for i in range(5):
        m.box(((i-2)*1.6,10.578,-.367),(.946,1.16,.727))
    return m


def battlements():
    m = Mason()
    for i in range(5):
        x=(i-2)*1.6
        m.box((x,11.203,-.367),(1.046,.151,.863),'stone')
        m.box((x,11.322,-.37),(.99,.1,.821),'lead')
        lancet(m,x,.009,5.414,.284,2.684,'black' if i%3 else 'amber',False)
        for side in (-1,1):
            m.box((x+side*.375,8.946,.072),(.312,.71,.475),'shadow')
            m.box((x+side*.375,9.188,.141),(.467,.179,.566),'stone')
    for y,h,depth,tone in ((.362,.864,.333,'moss'),(.821,.114,.38,'stone'),
                           (4.726,.212,.253,'shadow'),(4.883,.107,.342,'stone'),
                           (8.676,.173,.307,'stone'),(9.473,.413,.48,'stone'),
                           (9.752,.139,.589,'ivory'),(9.951,.226,.493,'shadow')):
        m.box((0,y,.034),(7.996,h,depth),tone)
    return m


def watch():
    m = Mason(True)
    m.lathe(0,0,[(-.42,2.008,''),(1.097,2.008,''),(2.327,1.827,''),(13.564,1.827,'')])
    return m


def watch_cap():
    m = Mason()
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            lancet(m,0,1.696,8.121,.312,3.364,'amber' if i%3 else 'black',False)
            lancet(m,0,1.696,3.23,.217,2.437,'black',False)
            m.box((0,12.129,1.756),(.349,.828,.482),'stone')
        with m.at(0,0,0,(i+.5)*tau/8):
            m.lathe(0,1.809,[(.78,.197,'stone'),(1.556,.191,'stone'),
                    (11.99,.107,'stone'),(12.342,.301,'shadow')],6)
    for y,r in ((.68,2.14),(6.912,1.936)):
        m.lathe(0,0,[(y,r,'shadow'),(y+.21,r,'stone'),(y+.286,r-.069,'ivory')])
    m.lathe(0,0,[(12.037,1.801,'shadow'),(12.554,2.134,'stone'),
            (12.734,2.202,'ivory'),(13.587,2.077,'stone')])
    fleche(m,0,13.531,0,2.69,10.754)
    return m


def flyer():
    """Two flying arches. The bands follow quarter circles to their landings."""
    m = Mason()
    for height,radius in ((19.746,4.627),(17.16,4.079)):
        last = None
        for i in range(15):
            a = i*pi/28
            def band(t):
                return -.42+(radius+t)*sin(a),height-radius+(radius+t)*cos(a)
            edge = [(*band(t),z) for t,z in ((-.37,-.31),(-.37,.31),(-.28,.431),
                    (.164,.431),(.217,.531),(.31,.531),(.36,.456),(.36,-.456),
                    (.31,-.531),(.217,-.531),(.164,-.431),(-.28,-.431))]
            if last:
                for j in range(len(edge)):
                    mat = 'ivory' if j in (2,5,9) else 'stone' if i%4 else 'shadow'
                    m.face([last[j-1],edge[j-1],edge[j],last[j]],mat)
            last = edge
    for i in range(1,6):
        x = i*.567
        lower = 13.081+(4.079**2-(x+.42)**2)**.5
        upper = 15.119+(4.627**2-(x+.42)**2)**.5
        m.lathe(x,0,[(lower,.191,'stone'),(lower+.467,.17,'ivory'),
                (lower+.587,.118,'stone'),(upper-.529,.121,'stone'),
                (upper-.392,.204,'ivory'),(upper-.19,.205,'shadow')],6)
    return m
