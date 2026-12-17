"""The ward's sick elms, brace roots and split stumps on the funeral route."""
from math import cos,pi,sin,tau
from random import Random

from workshop import art
from keep_march_patina import Patina
from keep_march_vigils import cloth


def bole(m,points,radii,n,rng,*,shatter=False):
    """Uneven sapwood with continuous winding grain along each fork."""
    axis=art.unit(art.sub(points[-1],points[0]))
    side=art.unit(art.cross((.13,0,1),axis))
    back=art.unit(art.cross(axis,side))
    shift=rng.uniform(-.45,.45)
    prev=None
    for i,(p,r) in enumerate(zip(points,radii)):
        ring=[]
        norm=[]
        t=i/(len(points)-1)
        for j in range(n):
            angle=tau*j/n+t*shift
            radius=r*(1+.171*sin(17.39*j+2.291*t)+.105*cos(9.78*j-1.771*t))
            normal=art.add(art.mul(side,sin(angle)),art.mul(back,cos(angle)))
            node=p
            if shatter and i==len(points)-1:
                node=art.add(node,art.mul(axis,rng.uniform(-.092,.208)))
            ring.append(art.add(node,art.mul(normal,radius)))
            norm.append(normal)
        if prev is None:
            for j in range(n):
                m.face([p,ring[j-1],ring[j]],'shadow')
        else:
            for j in range(n):
                tag='wood' if (j*7)%n else 'moss'
                u0=(i-1)/(len(points)-1)
                v0,v1=j/n,(j+1)/n
                if n>6 and j%5==1:
                    tag='shadow'
                face=[prev[j-1],ring[j-1],ring[j],prev[j]]
                uv=[(u0,v0),(t,v0),(t,v1),(u0,v1)]
                if shatter:
                    m.fold(face,tag,uv)
                else:
                    m.face(face,tag,normals=[pn[j-1],norm[j-1],norm[j],pn[j]],uvs=uv)
        prev,pn=ring,norm
    for j in range(n):
        m.face([points[-1],ring[j],ring[j-1]],'wood' if shatter and j%4 else 'shadow')


def root(m,rng):
    for i in range(9):
        a=tau*i/9
        s,c=sin(a),cos(a)
        h=rng.uniform(.72,1.56)
        p=[(.09*s,h,.09*c),(.32*s,h*.54,.41*c),(.575*s,.121,.647*c),(.832*s,-.177,.762*c)]
        bole(m,p,[.179,.149,.112,.026],5,rng)


def pollard(seed):
    """A clot of prayer ribbons bound round the snapped tree on either transept."""
    m=Patina((1,.94,1))
    rng=Random(316+seed)
    root(m,rng)
    bole(m,[(0,-.416,0),(.09,.477,-.087),(-.084,.96,.04),(.081,1.318,.086)],
         [.447,.432,.341,.291],17,rng,shatter=True)
    for i in range(6):
        x,z=.238*sin(i*1.73),.266*cos(i*1.73)
        bole(m,[(.071,.744,0),(x,1.311,z),(.054+x*1.276,rng.uniform(1.462,1.817),z*1.197)],
            [.141,.081,.017],5,rng,shatter=True)
    for i in range(3):
        y=.674+.123*i
        m.lathe(0,0,[(y,.468,'cloth'),(y+.108,.406,'cloth')],13,caps=False)
    for j in range(5):
        with m.at(0,0,0,j*tau/5):
            def ribbon(u,t):
                return ((u-.5)*.123-.17*t+.03*sin(t*9),.814-.623*t+.17*t*t*sin(j),
                        .403+.241*t+.041*cos(7*t+u))
            cloth(m,ribbon,2,7)
            m.pipe((.041,.787,.357),(.074,.86,.454),.041,'gold',5)
    return m


def ironwood(seed):
    """Limbs fork above the camera and drift together in the prevailing wind."""
    m=Patina()
    rng=Random(seed+7718)
    root(m,rng)
    trunk=[(0,-.528,0),(.091,.061,.013),(.072,.776,-.09),(.139,1.597,-.153),
           (.021,2.818,-.091),(.064,3.546,.012),(.119,4.173,.169),
           (.421,4.898,.123),(.761,5.668,.231),(1.239,6.107,.023)]
    for i,p in enumerate(trunk):
        if i>=6:trunk[i]=art.add(p,(.11*seed*sin(i),.17*seed*cos(i),.133*seed*cos(i*3)))
    bole(m,trunk,[.381,.462,.421,.381,.349,.329,.297,.249,.174,.137],13,rng)

    def grow(p,d,r,depth):
        key=art.unit(art.cross(d,(.19,.084,1)))
        drift=art.mul(key,rng.uniform(-.122,.151)*sum(v*v for v in d)**.5)
        q=art.add(p,art.add(art.mul(d,.412),drift))
        u=art.add(p,art.add(art.mul(d,.704),art.mul(drift,.32)))
        end=art.add(p,d)
        if depth:
            bole(m,[p,q,u,end],[r,.856*r,.643*r,.482*r],max(3,depth+3),rng)
        else:
            # Narrow triangular twigs read from either side in silhouette.
            bole(m,[p,q,end],[r,max(.004,.54*r),.003],3,rng)
            if rng.random()<.14:
                # A handful of curled copper leaves remain on the leeward side.
                x,y,z=end
                leaf=[end,(x+.061,y-.09,z+.047),(x+.114,y-.18,z+.08),(x+.027,y-.086,z+.097)]
                m.fold(leaf,'moss')
                m.fold(leaf[::-1],'moss')
            return
        length=sum(v*v for v in d)**.5
        axis=art.unit(d)
        angle=rng.uniform(-pi,pi)
        for j in range(3 if depth>1 else 2):
            a=angle+j*tau*.42
            v=art.unit(art.add(art.mul(axis,.94 if j==0 else .44),
                       (sin(a)+.371,rng.uniform(-.22,.95),cos(a))))
            span=art.mul(v,length*rng.uniform(.467,.786))
            base=(end,u,q)[j]
            if base[1]+span[1]<4.016:
                span=(span[0],abs(span[1])+.18,span[2])
            grow(base,span,r*rng.uniform(.396,.644),depth-1)

    for i in range(9):
        a=i*2.39+seed*.632
        p=trunk[6+i%4]
        d=art.mul(art.unit((sin(a)+.167,rng.uniform(.06,1.146),cos(a))),rng.uniform(1.974,3.34))
        grow(p,d,.132+.094*rng.random(),3)
    return m
