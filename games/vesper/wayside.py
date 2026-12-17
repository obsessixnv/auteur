"""A nightingale in the crossing. Each wing belongs to one of the twin bells."""
from math import cos, sin, tau, pi, hypot
from random import Random

from keep_march_patina import Patina


class Inlay(Patina):
    def __init__(self,side=1):
        super().__init__()
        self.side=side


def enamel(m, shape, y, colour):
    """Clockwise in the x,z plane faces the sky."""
    shape=[(m.side*x,z) for x,z in shape]
    area=sum(x*b-z*a for (x,z),(a,b) in zip(shape,shape[1:]+shape[:1]))
    assert abs(area)>1e-8
    m.face([(x,y,z) for x,z in shape[::1 if area<0 else -1]],colour)


def bead(m, x, z, y, a, b, colour):
    enamel(m,[(x-a,z),(x,z-b),(x+a,z),(x,z+b)],y,colour)


def line(m,x,z,u,v,width,y,colour):
    scale=width*.5/hypot(v-z,u-x)
    dx,dz=(v-z)*scale,(x-u)*scale
    enamel(m,[(x-dx,z-dz),(x+dx,z+dz),(u+dx,v+dz),(u-dx,v-dz)],y,colour)


def arc(m,x,z,r,width,start,end,y,colour,n):
    def at(j,q):
        a=start+(end-start)*j/n
        return x+q*cos(a),z+q*sin(a)
    for i in range(n):
        enamel(m,[at(i,r),at(i,r-width),at(i+1,r-width),at(i+1,r)],y,colour)


def dial():
    m=Inlay()
    # Broad voussoirs, the dark face, and the two rims of the casting.
    rng=Random(1381)
    for i in range(32):
        a=tau*i/32
        if i not in (7,17,28):
            arc(m,0,0,rng.uniform(3.83,3.98),.47,a+.001,a+tau/32-.001,
                rng.uniform(.017,.024),rng.choice(('shadow','moss','iron','stone')),2)
        d=3.36
        arc(m,0,0,3.64,1.14,a+.001,a+tau/32-.001,.025,'copper' if i%7 else 'lead',2)
        for j in (0,1,2):
            u=a+tau*(j+.5)/96
            r=d if j==1 else 3.26
            line(m,r*cos(u),r*sin(u),3.51*cos(u),3.51*sin(u),.026 if j==1 else .018,
                 .032,'gold' if j==1 else 'iron')
        u=a+tau/64
        bead(m,3.15*cos(u),3.15*sin(u),.034,.075,.075,'ivory' if i%4==0 else 'iron')
    for radius,width,depth,tone in [
            (3.743,.035,.029,'copper'),(3.64,.049,.03,'gold'),(3.58,.025,.031,'iron'),
            (3.295,.017,.033,'gold'),(3.039,.061,.034,'gold'),(2.897,.346,.031,'iron'),
            (2.757,.017,.036,'copper'),(2.539,.03,.033,'gold')]:
        arc(m,0,0,radius,width,0,tau,depth,tone,64)

    for i in range(32):
        a=tau*i/32
        def p(j,r):
            u=a+tau*j/32
            return r*cos(u),r*sin(u)
        enamel(m,[(0,0),p(0,2.526),p(1,2.526)],.026,rng.choice(('black','slate','black')))
        for j in range(4):
            line(m,*p(j/4,2.74+.13*sin(pi*j/2)),*p((j+1)/4,2.74+.13*sin(pi*(j+1)/2)),
                 .04,.038,'gold' if i%5 else 'lead')
    # A bird viewed from above, head in profile, torn tail feathers.
    for sign in (-1,1):
        for j in range(3):
            x=sign*(.09+.085*j)
            u=sign*(.205+.168*j)
            z=2.362-.158*j
            line(m,x,.424,u,z,.115,.045+.001*j,'copper' if j else 'gold')
            line(m,x,.571,u,z,.023,.051+.001*j,'ivory')
            bead(m,u,z-.051,.056,.075,.189,'gold')
    for sx,sz,y,c in [(.722,1.417,.043,'gold'),(.618,1.256,.047,'copper'),(.442,.948,.05,'iron')]:
        bead(m,0,-.045,y,sx,sz,c)
    for j in range(7):
        a=.37*(1-j/9)
        for sign in (-1,1):
            line(m,0,.011+j*.119,a*sign,-.23+j*.122,.043,.054,'gold')
    bead(m,0,-.573,.057,.127,.289,'ember')
    for d,y,tone in [(.417,.05,'gold'),(.347,.057,'black'),(.19,.06,'copper'),(.07,.063,'amber')]:
        arc(m,.033,-1.47,d,.71*d,0,tau,y,tone,18)
    enamel(m,[(.192,-1.71),(.927,-1.844),(.348,-1.396)],.059,'gold')
    line(m,-.087,-1.722,-.294,-2.14,.043,.061,'gold')
    return m


def wing(side):
    """Mirror the chasing on opposite sides of the breastplate."""
    m=Inlay(side)
    for i in range(8):
        t=i/7
        a=.36+t*.35
        z=-.652+.188*i
        u=3.016-1.602*t*t
        v=-1.195+2.871*t
        # The roots join the breastplate. Each tip has a copper quill.
        enamel(m,[(a,z),(a+.07,z+.267),(.783*u,v+.123),(u,v-.127)],.066+.001*i,
               'gold' if i%3 else 'copper')
        line(m,a+.076,z+.106,u*.866,v-.021,.063,.076,'black')
        line(m,a+.076,z+.106,u*.866,v-.021,.027,.077,'ember')
        bead(m,.898*u,v-.025,.078,.099,.034,'amber' if i in (0,3,7) else 'ivory')
    line(m,.415,-.645,1.739,-1.003,.154,.077,'gold')
    line(m,1.739,-1.003,2.41,-1.327,.149,.076,'copper')
    # The same split braid continues along the cross street. Leave the odd
    # run of cobbles exposed where a wheel has torn out the metal.
    rng=Random(4331)
    for i in range(36):
        x=3.72+i*.704
        b=x+.694
        if i in (9,10,26):continue
        for sign in (-1,1):
            c=.336*sign
            line(m,x,c,b,c,.125,.021,rng.choice(('iron','iron','copper')))
            line(m,x,c,b,c,.026,.026,'ember' if i%3==0 else 'gold')
            line(m,x,.418*sign,b,.418*sign,.032,.018,'lead')
            u,v=.5*(x+b),.197*sign
            line(m,x,0,u,v,.067,.024,'copper')
            line(m,u,v,b,0,.067,.025,'gold' if i%3 else 'ivory')
        if i%3==0:
            bead(m,x+.353,0,.029,.127,.079,'amber')
        if i%6==1:
            for z in (-.731,.731):
                bead(m,x,z,.029,.525,.192,'iron')
                bead(m,x,z,.034,.416,.146,'gold')
                bead(m,x+.151,z,.037,.24,.122,'copper')
                bead(m,x+.295,z,.041,.14,.054,'ember')
    return m


def build(s):
    from road import bake
    _,near,_,far,y,_=s.ground[s.props["crossing"]]
    center=(0,y,(near+far)/2)
    # Smaller than the combat rings' ground offset. None of the inlay
    # changes a walking surface, a keeper's path or the player's reach.
    s.emit(bake(s,'waybird',dial),center,key=5080,glow=(.795,.44,.144))
    for side in (-1,1):
        key=5081+int(side>0)
        code='east' if side>0 else 'west'
        s.emit(bake(s,'wing_'+code,wing,side),center,key=key,glow=(7.1,3.126,.893))
        s.lines.extend([f'value.{code}_wing 1',f'{key}.fade {code}_wing',
                        f'value.{code}_heard -600'])
