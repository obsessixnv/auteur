"""Trampled posies and the remains of the flower sellers' trays."""
from math import cos, sin, tau
from random import Random

from workshop import art
from keep_march_wake import bed


def bloom(m,x,y,z,r,phase,tone,pressed=False):
    """The lobes share one centre. A pressed flower sits flat against the street."""
    n=5 if tone=='mallow' else 6
    for i in range(n):
        a=phase+tau*i/n
        size=r*(1+.143*sin(i*3.47+phase))
        def p(u,v,h):
            b=x+size*(u*cos(a)-v*sin(a))
            d=z+size*(u*sin(a)+v*cos(a))
            return b,y+size*h+((bed(d)-bed(z)) if pressed else 0),d
        center=(x,y,z)
        lip=p(1.02,0,.043 if pressed else .464+.111*sin(7*a))
        ridge=p(.56,-.027,.023 if pressed else .108)
        left=p(.741,.301,.083 if pressed else .367)
        right=p(.773,-.343,.12 if pressed else .392)
        uv=[(.5,1),(1,.236),(.5,0),(0,.239)]
        if pressed:
            m.face([center,left,lip],tone,uvs=uv[:3])
            m.face([center,lip,right],tone,uvs=(uv[0],uv[2],uv[3]))
        else:
            corners=[center,left,lip,right]
            for j in range(4):
                face=[ridge,corners[j-1],corners[j]]
                coords=[(.5,.444),uv[j-1],uv[j]]
                m.face(face,tone,uvs=coords)
                m.face(face[::-1],tone,uvs=coords[::-1])
    m.lathe(x,z,[(y-.063*r,.18*r,'leaf'),(y+.137*r,.244*r,'straw'),
            (y+(.166 if pressed else .369)*r,.104*r,'straw')],5)


def leaf(m,stem,tip,width,tone='leaf'):
    axis=art.unit(art.sub(tip,stem))
    side=art.unit(art.cross((0,1,0) if abs(axis[1])<.97 else (1,0,0),axis))
    p=art.lerp(stem,tip,.432)
    for sign in (-1,1):
        a=art.add(p,art.mul(side,width*sign))
        a=art.add(a,(0,.279*width,0))
        pts=[stem,a,tip]
        uv=[(.5,1),(.5+.5*sign,.56),(.5,0)]
        m.face(pts,tone,uvs=uv)
        m.face(pts[::-1],tone,uvs=uv[::-1])


def bouquet(m,stem,head,seed,*,n=8,r=.119):
    """Long stems converge at a ring of braid under the cluster."""
    rng=Random(6923+seed)
    x,y,z=head
    k=art.lerp(stem,head,.38)
    for i in range(n):
        a=i*2.39996+seed
        d=(i/n)**.5*r*1.993
        top=x+d*cos(a),y+.081*(1-i/n),z+d*sin(a)
        end=art.add(stem,(.039*sin(3*a),.019*cos(a),.039*cos(3*a)))
        m.pipe(end,k,.013,'leaf',3)
        m.pipe(k,top,.011,'leaf',3)
        root=art.lerp(k,top,.366)
        other=art.add(root,(.25*cos(a),.119*rng.random(),.233*sin(a)))
        leaf(m,root,other,.038+.015*rng.random())
        bloom(m,*top,r*rng.uniform(.73,1.094),a,
              ('petal','mallow','petal','straw','petal','mallow')[i%6])
    m.pipe(art.lerp(stem,head,.32),art.lerp(stem,head,.461),.054,'wine',7)


def scatter(m,rng,x,z,dx,dz,count,phase):
    """Wind has piled petals along the gutter and drawn a few out in the rain."""
    for i in range(count):
        u=rng.gauss(0,.52)*dx
        v=rng.gauss(0,.52)*dz
        a=x+u*cos(phase)-v*sin(phase)
        b=z+u*sin(phase)+v*cos(phase)
        edge=9.16 if b>=147 else 4.397 if b>116 else 15.26
        if abs(a)>edge-.197 or b<96.6 or b>160.6:
            continue
        angle=phase+rng.uniform(-2.01,2.01)
        size=rng.uniform(.047,.149)
        h=rng.uniform(.013,.029)
        pigment=rng.choice(('petal','petal','straw','mallow','leaf','wine','ivory'))
        if i%19==0:
            bloom(m,a,bed(b)+h,b,size,angle,pigment,True)
            continue
        def p(t,w,lift):
            px=a+size*(t*cos(angle)-w*sin(angle))
            pz=b+size*(t*sin(angle)+w*cos(angle))
            return px,bed(pz)+h+lift,pz
        tip=p(.893,.02,.004)
        root=p(-.724,0,.001)
        peak=p(.21,-.05,rng.uniform(.009,.028))
        row=[root,p(.168,.482,.002),tip,p(.034,-.513,.006)]
        coords=[(.5,1),(1,.493),(.5,0),(.0,.451)]
        for j in range(4):
            m.face([row[j-1],row[j],peak],pigment,uvs=(coords[j-1],coords[j],(.469,.482)))


def page(m,x,z,a,scale,tone='ledger'):
    """A damp sheet folds upwards along one crease."""
    def point(u,v):
        b=(u-.5)*scale
        c=(v-.5)*1.262*scale
        px,pz=x+b*cos(a)-c*sin(a),z+b*sin(a)+c*cos(a)
        raised=.032*max(0.,2*abs(u-.403)+v-.81)**2
        return px,bed(pz)+.013+raised+.018*sin(3*u)*sin(3*v),pz
    m.billow(point,3,3,tone,back=False)


def trail(m,start,finish,width,seed,tone):
    """Long cut strips of waterlogged brocade. Leave the combat rings clear."""
    rng=Random(4891+seed)
    a,b=start
    x,z=finish
    torn=[rng.uniform(-.041,.037)+(.181 if j==3 else 0) for j in range(9)]
    holes={(rng.randrange(8),rng.randrange(8,16)) for i in range(5)}
    def point(u,v):
        t=v-v**4*torn[round(8*u)]
        w=width*(u-.5)*(.842+.117*sin(6*t+seed))
        px=a+(x-a)*t+.221*sin(7*t+seed)*t+w
        pz=b+(z-b)*t+.103*cos(8*u+2*t)*v+.147*sin(2*t+seed)*u
        crease=.016*(1+sin(17*u+13*t))+.009*(1+cos(23*t+u))
        return px,bed(pz)+.014+crease,pz
    m.billow(point,8,16,tone,holes=holes)


def turn(m,side):
    rng=Random(7136+side)
    if side<0:
        trail(m,(-7.431,151.884),(-2.681,146.472),1.741,1,'velvet')
        groups=[(-4.74,148.944,3.713,.475,82,-.754),(-2.61,146.91,1.63,.65,71,-.744),
                (-3.531,143.861,.66,1.766,54,.452),(-3.696,139.516,.627,2.36,88,.146),
                (-2.133,137.461,.84,.643,37,-.794)]
        for j in range(11):
            page(m,-3.424+rng.uniform(-.547,1.306),144.967-2.26*sin(j*.47),
                 rng.uniform(-2,2),rng.uniform(.127,.394))
    else:
        trail(m,(3.63,147.749),(2.242,142.142),1.022,4,'shroud')
        groups=[(4.327,149.021,1.804,.683,77,-.16),(3.229,147.625,.982,1.441,51,.314),
                (3.446,146.166,.834,2.185,79,-.062),(2.685,141.96,2.158,.469,84,.676),
                (.041,139.552,2.662,.449,37,.623),(3.568,137.72,.379,1.511,41,.127)]
        for j in range(7):
            a=.745*j
            page(m,4.114+1.336*sin(a),149.926+1.272*cos(a),a*.86,.167+.224*rng.random())
    for item in groups:
        scatter(m,rng,*item)


def fallen(m,side):
    rng=Random(413+side)
    if side<0:
        trail(m,(-2.95,128.52),(-3.624,119.58),1.039,6,'velvet')
        groups=[(-3.562,132.54,.634,2.955,76,.071),(-2.987,127.13,.857,2.687,66,.266),
                (-2.676,123.519,1.967,1.662,86,-.392),(-2.53,120.871,.578,2.565,64,.041),
                (-1.995,118.451,2.865,.424,89,-.59)]
        for j in range(6):
            page(m,-3.082+1.516*sin(j),122.873+2.147*cos(j*2.93),j,.19+.178*rng.random())
    else:
        trail(m,(3.326,134.192),(2.613,131.534),1.29,11,'shroud')
        trail(m,(3.759,126.512),(3.396,119.92),.497,7,'wine')
        groups=[(3.76,131.96,.622,4.19,74,-.092),(2.7,125.35,1.13,1.1,69,-.45),
                (2.796,122.022,1.733,.573,58,.92),(3.985,119.776,.621,2.218,43,.112),
                (4.143,117.151,.378,1.364,25,-.183)]
        for j in range(7):
            page(m,3.53+.618*sin(j),131.124+1.129*cos(3.261*j),j*.772,.211+.131*rng.random())
    for item in groups:
        scatter(m,rng,*item)
