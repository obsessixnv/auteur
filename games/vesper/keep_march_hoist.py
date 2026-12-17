"""Barges once came under this road to take the sealed coffins to the ward.

One suspended cradle is still waiting. On the other side the quay crane has
fallen in on itself. The broken timbers point back to the gap in the skyline.
"""
from math import cos, pi, sin, tau
from random import Random

from workshop import art
from keep_mesh import fleche
from keep_march_quarry import Quarry, stretchers
from keep_march_wake import drape, line, swallowtail


QUAYS={-1:(-20.19,5.706,110.541),1:(20.51,5.092,108.631)}


def abutment(side,pos,yaw):
    """The granite piers are on the far side of the road piers."""
    m=Quarry(617+side)
    m.turn=-yaw
    m.offset=art.yaw(-yaw,art.mul(pos,-1))
    with m.at(*QUAYS[side]):
        m.box((0,-15.473,0),(5.14,30.119,5.114))
        m.box((0,-28.391,0),(6.202,11.685,6.328),'shadow')
        m.box((0,-.496,0),(5.964,.628,5.943),'shadow')
        for k in (0,-1,1,2):
            with m.at(0,0,0,k*pi/2):
                m.pane(0,2.597,-14.92,1.35,-5.697,-2.042,'black',6)
                m.arch(0,-15.32,1.35,-5.697,-2.042,
                       [(0,2.544,'moss'),(0,2.889,'shadow'),(.104,2.97,'sill'),
                        (.476,2.87,'moss'),(.477,2.541,'shadow')],6)
                m.wedges(0,1.35,-5.697,-2.042,.144,.461,2.973,.235,5)
                for t in (-1,1):
                    m.box((t*2.091,-7.551,2.636),(.699,14.863,.917),'stain')
                    m.box((t*2.117,-5.811,2.739),(.895,.498,1.078),'sill')
                    m.box((t*2.069,-1.991,2.712),(.923,2.882,1.031),'stone')
                    m.span((t*2.156,-3.124,2.822),(t*1.116,-1.007,2.692),
                           .38,.816,'shadow')
                stretchers(m,-3.038,3.038,-.458,3.273,.462,1.146,6,
                           ('stone','sill','moss'),chip=.069)
        # Submerged buttresses meet the piers carrying the promenade.
        with m.at(0,0,0,-side*pi/2):
            for t in (-1,1):
                m.span((1.466*t,-14.913,2.49),(1.466*t,-11.314,5.015),.883,1.137,'shadow')
    return m


def spoke(m,x,y,z,r,*,broken=False):
    """Oxidised iron strake with a wooden tread and a hooped axle."""
    shape=[(.741*r,z-.16,'ash'),(.741*r,z+.14,'oak'),(.774*r,z+.186,'gold'),
           (.873*r,z+.176,'ash'),(.914*r,z+.187,'copper'),(r,z+.138,'oak'),
           (r,z-.139,'iron'),(.892*r,z-.181,'iron'),(.747*r,z-.176,'oak'),
           (.741*r,z-.16,'ash')]
    m.ring(x,y,shape,22)
    m.pipe((x,y,z-.292),(x,y,z+.237),.28*r,'ash',9)
    m.pipe((x,y,z+.174),(x,y,z+.26),.232*r,'gold',9)
    m.pipe((x,y,z-.256),(x,y,z+.31),.164*r,'iron',9)
    for k in range(12):
        if broken and k in (1,2,3):
            continue
        a=k*tau/12+.148
        def p(d,h):
            return x+r*d*cos(a),y+r*d*sin(a),z+h
        m.span(p(.182,-.034),p(.819,.027),.091*r,.137*r,'oak')
        if k%2==0:
            m.pipe(p(.833,.149),p(.833,.207),.043*r,'gold',5)


def framework(m,side,stop):
    """Radiating struts take the load back to the quay wall."""
    h=-side
    broken=side>0
    for z in (-1.612,1.612):
        m.span((0,-.113,z),(h*stop,-.113,z),.399,.474,'ash')
        m.span((0,.062,z),(h*(stop-.211),.062,z),.428,.181,'oak')
        # A shallow arch follows the compression braces.
        m.span((h*2.431,-4.089,z),(h*6.37,-.102,z),.399,.534,'ash')
        m.span((h*2.441,-3.176,z),(h*(stop-.49),-.061,z),.349,.432,'oak')
        m.span((h*2.449,-2.36,z),(h*(stop-.064),-.248,z),.191,.238,'ash')
        m.box((h*3.481,-2.668,z),(.298,5.884,.366),'ash')
        for j in range(4):
            q=(j+1)/5
            x=h*(3.816+(stop-4.431)*q)
            height=(1-q)*3.161
            m.box((x,-height*.48,z),(.161,height+.128,.209),'oak')
        m.box((h*2.841,2.382,z),(.491,5.487,.462),'oak')
        for y in (.478,3.896,4.683):
            m.box((h*2.841,y,z),(.563,.287,.529),'iron')
        if not broken:
            m.span((h*2.841,4.598,z),(h*(stop-.213),.089,z),.201,.278,'ash')
            m.span((h*2.841,4.598,z),(h*5.736,.288,z),.187,.201,'oak')
        else:
            m.span((h*2.841,4.618,z),(h*5.964,1.287,z+.324),.198,.219,'ash')
            m.span((h*6.297,.214,z),(h*(stop+.019),1.745,z),.202,.296,'oak')
    rng=Random(81+side)
    for i in range(4):
        x=h*(stop-1.534-i*1.916)
        m.box((x,-.197,0),(.239,.257,4.419),'ash')
        for z in (-2.068,2.068):
            m.box((x,-.218,z),(.308,.38,.225),'copper')
    for i in range(19):
        x=stop*(i+.48)/19
        m.box((h*x,.126,0),(stop/19-.029,.195,3.827),'ash' if i%4==0 else 'oak')
    for z in (-1.631,1.631):
        for i in range(6):
            x=3.147+i*(stop-3.611)/5
            y=rng.uniform(.433,1.316) if broken and i>1 else 1.243
            m.box((x*h,.147+y*.491,z),(.139,y,.131),'ash')
        end=stop-.154 if not broken else stop*.531
        m.span((h*2.717,1.252,z),(h*end,1.252,z),.189,.137,'ash')
        m.span((h*2.717,1.343,z),(h*end,1.343,z),.142,.057,'copper')
    # The ridge runs across the quay. Lead flashing closes the broken ends.
    for sign in (-1,1):
        m.box((-h*2.233,1.97,sign*1.649),(.374,4.158,.414),'oak')
        m.box((0,3.718,sign*1.679),(5.646,.193,.242),'oak')
        for i in range(3):
            x=(i-1)*1.945
            skirt=[(x-.983,3.641,2.4*sign),(x+.983,3.641,2.4*sign),
                   (x+.983,6.412,0),(x-.983,6.412,0)]
            if sign<0:
                skirt.reverse()
            m.face(skirt,'slate')
            m.face(skirt[::-1],'ash')
            m.span((x-.941,3.581,2.391*sign),(x-.941,6.406,0),.141,.163,'lead')
            m.span((x,3.817,2.298*sign),(x,2.632,1.626*sign),.151,.133,'oak')
        m.box((0,2.693,1.647*sign),(5.617,.162,.209),'ash')
        m.box((0,3.618,2.419*sign),(6.108,.152,.236),'iron')
        m.box((0,3.546,2.486*sign),(6.139,.083,.162),'gold')
    m.box((0,6.417,0),(6.227,.222,.213),'lead')
    for x in (-2.76,2.76):
        fleche(m,x,6.396,0,.427,1.579,'lead',6)


def cradle(m,origin):
    """A slatted bier cradle held by crossed lines. The sheet has torn free."""
    x,y,z=origin
    m.pipe((x,y+.068,z),(x,y-.557,z),.053,'iron',6)
    for k in (-1,1):
        a,b=x+k*1.257,y-1.62
        for sign in (-1,1):
            m.pipe((x,y-.521,z),(a,b,z+.643*sign),.042,'cord',5)
            m.box((a,b-.348,z+.625*sign),(.135,.866,.147),'oak')
            m.box((a,b-.017,z+.625*sign),(.175,.114,.181),'copper')
        m.box((a,b-.684,z),(.213,.184,1.579),'iron')
        m.box((a,b,z),(.164,.113,1.469),'ash')
    for j in range(9):
        m.box((x+.286*(j-4),y-2.267,z),(.274,.189,1.477),'oak' if j%3 else 'ash')
    for k in (-1,1):
        m.box((x,y-2.248,z+.721*k),(2.944,.237,.152),'lead')
        m.box((x,y-2.286,z+.766*k),(2.974,.058,.094),'gold')
        m.box((x,y-1.667,z+.662*k),(2.794,.145,.159),'oak')
        for j in range(7):
            if k>0 and j in (3,4):
                continue
            m.box((x+(j-3)*.307,y-1.958,z+.66*k),(.103,.641,.109),'oak')
    def cover(u):
        return x-.969+1.421*u,y-1.636,z+.731
    drape(m,cover,1.223,'shroud',31,width=9,rows=7,holes=4,wind=.372)


def working(m):
    """A windlass and overhanging pulley with an empty suspended litter."""
    spoke(m,8.398,1.528,1.928,1.466)
    m.pipe((8.398,1.528,-1.973),(8.398,1.528,1.939),.186,'oak',8)
    for z in (-1.473,1.489):
        m.box((8.398,.953,z),(.514,1.687,.474),'ash')
        m.span((5.739,.196,z),(8.399,1.542,z),.248,.225,'oak')
        m.box((8.398,1.556,z),(.667,.443,.571),'iron')
    for i in range(8):
        z=-.642+i*.163
        m.pipe((8.398,1.528,z),(8.398,1.528,z+.15),.53,'cord',9)
    for z in (-.368,.368):
        m.span((6.013,.33,z),(15.021,.651,z),.279,.287,'oak')
        m.span((10.921,-.253,z),(14.351,.606,z),.229,.191,'ash')
        m.span((2.911,4.449,1.559*(-1 if z<0 else 1)),(14.773,.571,z),.118,.141,'iron')
    m.pipe((14.694,.593,-.659),(14.694,.593,.659),.12,'iron',8)
    spoke(m,14.694,.591,0,.431)
    m.cable(line((8.587,1.992,0),(14.694,1.002,0),.322),.052,'cord',9,5)
    cradle(m,(15.047,.62,0))
    drape(m,line((3.801,1.28,1.689),(6.526,1.28,1.689)),4.291,
          'velvet',382,width=10,rows=10,holes=3,wind=.139)


def wreck(m):
    """The return cable has failed, leaving splinters and a loose sling."""
    rng=Random(719)
    with m.at(7.369,.844,1.189,.552):
        spoke(m,0,0,0,1.679,broken=True)
        m.pipe((0,0,-.239),(0,0,.751),.142,'iron',7)
    for i in range(9):
        z=-1.639+.382*i
        a,b,c=(rng.random() for _ in range(3))
        m.span((7.821,.101,z),(11.182+2.361*a,.811-2.8*b,z+c*.597),.208,.19,'oak')
    m.span((2.863,4.113,1.637),(10.988,.201,.865),.24,.381,'ash')
    m.span((5.889,.192,-1.342),(11.182,1.961,-.776),.253,.231,'oak')
    m.cable(line((2.836,4.682,1.667),(9.113,.086,1.727),1.256,.437),.064,'cord',11)
    # The canopy is torn from its outer eyelets, snagged on a cracked beam.
    a,b=(7.092,1.366,-1.689),(10.578,.122,-1.84)
    m.span(a,b,.097,.119,'copper')
    m.cable(line(a,b,.284),.042,'cord',9)
    drape(m,line(a,b,.284),2.621,'shroud',133,width=13,rows=9,holes=6,wind=.213)
    for k in range(4):
        start=(9.799,.087,.047-1.016*sin(3*k))
        end=(12.78+1.427*cos(k),-1.081-1.014*rng.random(),.098+1.364*sin(8*k))
        m.cable(line(start,end,.317,1.207),.04,'cord',8)
        swallowtail(m,end,.574+.464*rng.random(),'wine',.334*k,.131)


def hoist(m,side):
    with m.at(*QUAYS[side]):
        framework(m,side,11.953 if side<0 else 10.321)
        if side<0:
            working(m)
        else:
            # Mirror the direction of the loose beams without negative scale.
            with m.at(0,0,0,pi):
                wreck(m)
