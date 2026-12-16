"""Stepped octagonal keeps and roof lanterns, built floor by floor."""
from math import cos, sin, tau

from keep_mesh import Mason, fleche, lancet, radial


SHAFT = 4.388
HEIGHT = 19.8
STOREY = 7.4
CORNER = tau/16


def shell():
    m = Mason(True)
    m.lathe(0,0,[(-.5,4.817,''),(1.2,4.817,''),(2.6,SHAFT,''),
                 (HEIGHT,SHAFT,'')])
    for i in range(8):
        with m.at(0,0,0,(i+.5)*tau/8):
            m.box((0,8.9,4.517),(.721,18.1,.657))
    return m


def apron():
    """The lower row of lights overlooks a projecting defensive skirt."""
    m = Mason()
    m.lathe(0,0,[(-.21,4.89,'moss'),(.34,4.89,'shadow'),(.48,4.828,'stone'),
            (1.21,4.828,'moss'),(1.34,4.799,'stone')])
    for y in (2.611,8.032,17.92):
        m.lathe(0,0,[(y,4.362,'stone'),(y+.137,4.593,'shadow'),
               (y+.32,4.623,'stone'),(y+.41,4.386,'ivory')],caps=False)
    m.lathe(0,0,[(18.65,4.38,'shadow'),(19.14,4.843,'shadow'),
            (19.29,4.843,'stone'),(19.55,4.722,'shadow'),
            (19.63,4.97,'ivory'),(19.827,4.97,'stone')])
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            for side in (-1,1):
                tone = ('black','amber','black','red','black')[(i+side)%5]
                lancet(m,side*.654,4.064,3.83,.278,3.04,tone,False)
            lancet(m,0,4.061,9.37,1.139,7.53,
                   ('red','black','red','amber','black','black','amber','black')[i])
            for yy in (11.4,13.43):
                m.box((0,yy,4.158),(2.254,.088,.147),'iron')
            for side in (-1,1):
                m.box((side*.62,12.16,4.125),(.059,5.64,.077),'iron')
            # Copper downpipes emerge through scalloped gable caps.
            m.pipe((1.446,1.387,4.139),(1.446,18.792,4.139),.077,'lead',6)
            for y in (1.508,4.841,8.48,12.17,15.72,18.5):
                m.pipe((1.446,y,4.139),(1.446,y+.099,4.139),.101,'iron',6)
            m.pipe((1.446,1.411,4.139),(1.446,1.017,4.628),.078,'lead',6)
            m.disk(1.446,1.019,4.654,.072,'black',8)
            for j in range(5):
                m.box(((j-2)*.674,18.954,4.289),(.28,.906,.478),'shadow')
                m.box(((j-2)*.674,19.24,4.349),(.367,.207,.484),'stone')
        with m.at(0,0,0,tau*i/8+CORNER):
            m.box((0,.43,4.539),(1.097,1.293,1.156),'shadow')
            m.box((0,1.122,4.635),(1.18,.214,1.104),'stone')
            m.box((0,1.913,4.639),(.945,1.375,.897),'stone')
            # Engaged shafts taper into the cantilevered balcony.
            for x in (-.282,.282):
                m.lathe(x,4.868,[(2.46,.17,'shadow'),(2.62,.223,'stone'),
                        (2.782,.142,'stone'),(7.84,.142,'stone'),(8.129,.234,'ivory'),
                        (8.272,.221,'shadow'),(8.34,.131,'ivory'),(17.817,.131,'stone'),
                        (18.012,.192,'ivory')],6)
            m.box((0,18.174,4.534),(.827,.374,.884),'stone')
    return m


def drum():
    m = Mason(True)
    m.lathe(0,0,[(-.103,4.144,''),(STOREY,4.144,'')])
    return m


def gallery():
    m = Mason()
    m.lathe(0,0,[(-.014,4.53,'stone'),(.57,4.49,'stone'),(.75,4.19,'shadow')])
    m.lathe(0,0,[(6.32,4.13,'stone'),(6.52,4.309,'stone'),(6.63,4.637,'ivory'),
            (6.84,4.637,'stone'),(7.04,4.467,'shadow'),(7.31,4.81,'stone'),
            (7.438,4.83,'lead')])
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            for sign in (-1,1):
                hue = ('amber','red','black','amber','amber','black','red')[(i+sign)%7]
                lancet(m,sign*.665,3.839,1.02,.504,4.193,hue,False)
                m.box((sign*.665,2.38,3.91),(1.03,.095,.134),'iron')
                m.box((sign*.665,3.63,3.91),(1.03,.095,.134),'iron')
            # Carved cusps under a common hood with a small oculus.
            m.arch(0,.92,1.237,4.35,6.20,[(0,3.857,'iron'),(0,4.061,'shadow'),
                  (.143,4.193,'stone'),(.241,4.12,'ivory'),(.301,3.82,'stone')],6)
            m.disk(0,5.251,3.91,.512,'red',16)
            m.ring(0,5.251,[(.396,3.869,'iron'),(.396,4.107,'shadow'),(.509,4.145,'stone'),
                    (.52,3.866,'iron')],16)
            for x in (-1.099,-.554,0,.554,1.099):
                m.box((x,.673,4.201),(.138,.94,.171),'stone')
            m.box((0,1.168,4.205),(3.48,.133,.242),'ivory')
            m.box((0,1.303,4.205),(3.56,.156,.329),'stone')
        with m.at(0,0,0,tau*i/8+CORNER):
            m.lathe(0,4.26,[(-.04,.416,'shadow'),(.73,.416,'stone'),
                    (1.286,.327,'stone'),(1.483,.447,'ivory'),(1.638,.331,'shadow'),
                    (6.144,.288,'stone'),(6.397,.534,'ivory'),(6.824,.539,'shadow')])
    return m


def crown():
    """Bell-shaped leaded slate cap and four sharp satellite roofs."""
    m = Mason()
    m.lathe(0,0,[(-.036,4.804,'shadow'),(.126,5.028,'lead'),(.37,5.028,'lead'),
            (.56,4.761,'iron'),(1.289,4.322,'slate'),(3.022,3.477,'slate'),
            (3.136,3.568,'lead'),(3.21,3.522,'lead'),(8.5,2.002,'slate'),
            (8.551,2.124,'lead'),(8.69,2.05,'lead'),(15.7,.295,'slate'),
            (15.83,.366,'gold'),(16.19,.233,'iron'),(16.54,.48,'gold'),
            (16.891,.162,'gold'),(19.64,.041,'iron')])
    for i in range(8):
        angle = tau*i/8+CORNER
        for y,z,h,d in ((.41,4.998,3.14,3.53),(3.14,3.53,8.6,2.07),
                        (8.6,2.07,15.77,.306)):
            m.span(radial(0,0,y,z,angle),radial(0,0,h,d,angle),.096,.088,'lead')
        with m.at(0,0,0,angle):
            h = 9.3 if i%2 else 6.37
            m.lathe(0,4.406,[(-1.599,.142,'stone'),(-.338,.673,'shadow'),
                    (.044,.785,'ivory'),(1.904,.681,'stone'),(2.099,.781,'shadow')])
            fleche(m,0,1.988,4.406,1.036,h,'slate')
        with m.at(0,0,0,tau*i/8):
            m.box((0,1.92,3.576),(1.428,2.346,1.723),'shadow')
            lancet(m,0,4.45,1.13,.444,1.906,'amber' if i%3==0 else 'black',False)
            fleche(m,0,3.025,3.65,1.117,3.531,'slate',6)
    # A vane seen in silhouette from across the causeway.
    for sign in (-1,1):
        m.span((0,17.6,.01),(sign*.962,18.329,.01),.088,.078,'gold')
    return m
