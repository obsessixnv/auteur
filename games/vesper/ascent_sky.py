"""The monastery below the clock walks, seen from above its work yards.

Each district belongs to a nearby static arch. Its masonry and fittings share
that arch's culling cell. Nothing here needs a simulated body of its own.
"""
from math import atan2, cos, hypot, pi, sin, tau

from workshop import art
from keep_march_ranges import vault


# Each near roof gives a horizontal reference through the deep haze. Keep
# the skyline below the eclipsed moon on the two north-facing staircases.
# X, Z, eaves, masonry radius, kind, rotation about the eaves.
NEAR=(
    (-23.446,109.821,-.63,2.489,1,1.93),
    (25.281,109.871,-3.78,4.269,2,-1.67),
    (-22.423,92.01,2.64,3.027,0,1.227),
    (14.681,85.14,-4.41,3.957,1,-1.49),
    (22.68,86.21,-.37,3.514,3,-.89),
    (39.82,79.38,4.29,4.252,0,-1.37),
    (15.962,78.73,2.758,3.994,2,-2.36),
    (10.176,78.915,-6.719,2.631,0,3.61),
    (-57.49,83.961,-1.77,3.42,3,1.793),
    (-57.731,73.596,5.133,3.487,1,1.561),
    (-55.891,66.012,-1.318,2.961,0,1.226),
    (-40.165,104.74,4.671,3.371,2,2.777),
    (-32.816,104.146,-5.266,2.955,1,2.965),
    (-21.291,56.553,-1.915,3.29,3,-1.894),
    (-16.471,52.463,2.453,3.127,2,-1.278),
    (-7.66,49.551,-14.316,3.62,3,3.113),
    (-1.916,53.339,-4.611,3.137,1,1.271),
    (33.76,53.046,-.238,3.393,2,-1.199),
    (42.137,56.329,2.379,2.616,3,2.951),
    (26.194,-6.398,3.233,2.789,1,1.864),
    (56.839,11.541,7.552,3.942,2,-1.716),
    (62.194,6.608,3.611,3.214,1,-.511),
    (-39.416,17.746,-4.196,3.352,3,.32),
    (-32.081,20.138,.851,2.476,0,-.511),
    (-26.871,16.062,6.691,3.429,2,1.161),
    (-27.23,7.16,-2.44,3.46,3,2.112),
    (-54.873,17.92,4.584,4.87,1,.983),
    (-20.811,129.662,3.117,3.861,0,2.79),
    (23.293,138.479,-.16,4.28,1,-1.91),
)
# Ends of aqueducts, height of the deck, number of bays.
SPANS=(
    (-57.49,83.961,-57.73,73.596,-2.38,2),
    (-53.68,70.851,-53.23,39.773,-12.149,4),
    (-40.165,104.74,-32.816,104.146,-5.911,2),
    (-52.313,17.726,-32.081,20.136,-6.477,3),
    (-24.726,19.071,-25.148,-16.682,-3.771,4),
    (-14.292,49.641,2.094,50.027,-11.376,2),
    (-26.206,55.747,-26.134,88.615,-18.111,4),
    (-9.166,86.679,9.313,91.798,-17.461,2),
    (16.15,78.842,40.238,79.371,-.316,3),
    (31.46,54.276,58.471,58.445,-5.276,3),
    (56.811,11.72,54.155,1.37,1.329,2),
    (-42.451,-21.318,-18.773,-21.899,.676,3),
    (13.661,-17.833,43.972,-20.214,-2.93,4),
    (-68.673,64.049,-70.556,1.978,3.563,7),
    (65.919,81.849,65.098,35.836,-4.36,6),
    (16.621,141.62,39.181,112.123,1.112,5),
)


def districts(rng,anchors):
    """Reuse the procession's placement stream so the following debris is stable."""
    groups=[([],[]) for _ in anchors]
    def pocket(x,z):
        # No model may span 100 m. Keep distant structures in the
        # corresponding sector of this particular cross of bridges.
        if z>=95:
            return 4
        if abs(x)>46:
            return 1 if x<0 else 3
        return 2 if z<32 else 0
    homes=[]
    def place(x,z,y,r,kind,turn,near):
        # The eaves of adjoining workshops can touch. Keep their steeples
        # and the individual windows distinct.
        if not near and any(hypot(a-x,b-z)<r+w+.921 for a,b,w in homes):
            return
        homes.append((x,z,r))
        groups[pocket(x,z)][0].append((x,z,y,r,kind,turn,near))
    for roof in NEAR:
        place(*roof,True)
    for sign in (-1,1):
        def roof(x,y,z):
            kind=rng.randrange(3)
            x*=sign
            angle=atan2(-x,62-z)
            turn=angle+.449*sin(x*.617+z)
            r=2.569+1.317*(.5+.5*cos(x*.161+z*.237))
            if abs(x)<32 and z<0:
                y=min(y,2.653)
            if z<0 and 26<abs(x)<45:
                y=min(y,3.692)
            place(x,z,y,r,kind,turn,False)
        for x,z,y in ((35,119,5.629),(36,126,-2.231),(67,75,-3.164),
                      (67,59,2.031),(62,1,-3.857)):
            roof(x,y,z)
        for _ in range(10):
            roof(rng.uniform(58,100),rng.uniform(-39,-17)+31,rng.uniform(4,83))
        # Small lanterns mark the end of the aqueduct beyond the gate.
        for i in range(5):
            x=sign*(13.9+7*i)
            z=-21.37 if sign<0 else -18.4
            place(x,z,rng.uniform(-12,-7)+13.156,2.327,i%3,.12*i*sign,False)
        for _ in range(8):
            roof(rng.uniform(9,40),rng.uniform(-22,8)+9.6,rng.uniform(-49,-21))
        for k in range(3):
            x=sign*rng.uniform(19,39)
            y=rng.uniform(-27,-13)+19.4
            z=rng.uniform(131,144)
            place(x,z,y,3.213,k,pi+.676*sign,False)
    for link in SPANS:
        x,z,u,v,_,_=link
        groups[pocket(.5*(x+u),.5*(z+v))][1].append(link)
    return groups


def wall(m,r,kind,near):
    if kind in (0,2):
        m.lathe(0,0,[(-47.226,r+.48,''),(-13.007,r,''),(-.113,r,'')],8)
        if near:
            for i in range(8):
                with m.at(0,0,0,i*pi/4):
                    m.box((.342*r,-8.453,r*.938),(.548,17.239,.625))
                    m.box((.342*r,-6.647,r*.953),(.761,.819,.861))
    else:
        m.box((0,-23.154,0),(2*r,46.269,1.47*r))
        if near:
            for side in (-1,1):
                for end in (-1,1):
                    m.box((side*r*.93,-13.072,end*r*.695),(.786,25.511,.891))
            for y in (-7.417,-1.034):
                m.box((0,y,0),(r*2+.589,.389,r*1.471+.643))


def yard(m,r,kind,near):
    """Potters' kilns, signal towers, fractured screens and row houses."""
    if kind==0 or kind==2:
        s=r*.924
        m.lathe(0,0,[(-1.099,r+.014,'stone'),(-.719,r+.577,'lead'),
                (-.338,r+.592,'shadow'),(-.169,r+.67,'stone'),
                (.146,r+.683,'copper')],8,caps=kind==2)
        for i in range(-2,3) if near else (-1,0,1):
            with m.at(0,0,0,i*pi/4):
                colour='amber' if (i+kind)%3==0 else 'black'
                m.pane(0,s+.023,-6.243,.618,-3.412,-2.214,colour,4)
                m.box((0,-4.098,s+.074),(.146,4.097,.157),'iron')
                if near:
                    m.box((0,-4.558,s+.086),(1.366,.152,.19),'lead')
                    m.box((0,-6.313,s+.171),(1.899,.231,.329),'stone')
        if kind==0:
            # Fish-scale slate converges on a copper lantern.
            m.lathe(0,0,[(.121,r+.691,'lead'),(3.13,r*.716,'slate'),
                    (6.499,r*.249,'slate'),(6.572,r*.331,'lead'),
                    (6.952,r*.318,'gold'),(7.079,r*.25,'iron'),
                    (8.496,r*.248,'shadow'),(8.643,r*.364,'copper'),
                    (12.99,.143,'slate'),(13.71,.053,'gold')],8,caps=False)
            m.box((0,7.721,r*.241),(.379,1.081,.093),'red')
            if near:
                for i in range(4):
                    a=i*pi/2
                    m.span(((r+.612)*sin(a),.22,(r+.612)*cos(a)),
                           (r*.247*sin(a),6.43,r*.247*cos(a)),.154,.159,'copper')
        else:
            for j in range(8):
                if j==6:
                    continue
                a=j*pi/4
                x,z=.82*r*sin(a),.82*r*cos(a)
                h=(2.91,7.038,6.24,2.317,4.058,1.151,0.,1.61)[j]
                m.lathe(x,z,[(-.171,.679,'lead'),(h-.336,.571,'shadow'),
                        (h-.282,.745,'stone'),(h,.743,'lead')],5)
            if near:
                m.lathe(-.49,-.651,[(-.316,1.142,'stone'),(6.525,.96,'shadow'),
                        (6.949,1.181,'lead'),(8.711,.781,'copper'),
                        (15.001,.076,'slate')],8)
        return
    m.box((0,-.326,0),(2*r+.612,.569,1.47*r+.711),'shadow')
    m.box((0,-.114,0),(2*r+.817,.337,1.47*r+.826),'copper')
    h=2.291*r if kind==1 else 1.316*r
    d=.799*r+.316
    w=r+.362
    for side in (-1,1):
        with m.at(0,0,0,pi if side<0 else 0):
            m.face([(-w,-.069,d),(w,-.069,d),(w,h,0),(-w,h,0)],'slate')
            m.face([(w,-.07,d),(w,-.07,-d),(w,h,0)],'shadow')
            if not near and side<0:
                continue
            for i in (-1,0,1):
                x=.53*r*i
                z=.736*r+.011
                mat='amber' if i+side==0 else 'black'
                m.pane(x,z,-5.722,.52,-3.036,-2.01,mat,3)
                m.box((x,-3.88,z+.061),(.114,3.759,.116),'iron')
            if near:
                m.span((w,.01,d),(w,h,0),.184,.202,'lead')
                m.box((0,-2.11,d-.253),(w*2,.224,.717),'wood')
                if kind==1:
                    for i in (-1,1):
                        x=i*.49*r
                        m.box((x,.869,d-.652),(1.253,1.977,1.491),'wood')
                        m.pane(x,d+.111,.269,.391,1.291,1.863,'red' if i<0 else 'black',4)
                        m.lathe(x,d-.461,[(1.914,1.222,'lead'),
                                (3.778,.207,'slate'),(4.137,.116,'copper')],4)
    for i in range(2 if kind==1 else 4):
        x=(-.656+.362*i)*r
        y=h+1.475+sin(i*4.091)
        m.box((x,y*.5,.64),(.613,y+.332,.71),'shadow')
        m.box((x,y+.133,.64),(.884,.446,.991),'stone')
        m.box((x,y+.844,.64),(.389,1.057,.487),'iron')


def bridge(m,x,z,u,v,y,count):
    d=hypot(u-x,v-z)
    w=d/count
    with m.at(x,y,z,atan2(z-v,u-x)):
        for i in range(count):
            vault(m,w*(i+.5),0,w,-52,-8.361,-.474,3.14)
        m.box((d*.5,-.137,0),(d,.691,3.641))


def build(m,group,position,yaw,stone):
    """Transform the world-space roofs back into this fixed bearing's frame."""
    buildings,spans=group
    with m.at(*art.yaw(-yaw,art.mul(position,-1)),-yaw):
        for x,z,y,r,kind,turn,near in buildings:
            with m.at(x,y,z,turn):
                if stone:
                    wall(m,r,kind,near)
                else:
                    yard(m,r,kind,near)
        if stone:
            for beam in spans:
                bridge(m,*beam)
