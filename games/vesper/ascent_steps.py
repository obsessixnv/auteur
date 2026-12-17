"""Stepped marble with iron drains, worn metal edges and the rails of the upper walk."""
from math import atan2, cos, sin
from random import Random

from workshop import art
from oculus_mesh import Cast
from oculus_surface import FILES, prepare


def marble():
    if not all((art.MODELS/p).exists() for p in FILES):
        prepare(art.MODELS)


class Treads(Cast):
    """Raise stone in the horizontal frame and return it to the pitched body."""
    def __init__(self,run,rise,depth):
        super().__init__()
        t=atan2(rise,run)
        self.c,self.s,self.base=cos(t),sin(t),depth*.5

    def face(self,points,mat='slate',flip=False,normals=None,uvs=None):
        c,s=self.c,self.s
        pts=[(x,y*c+z*s+self.base,z*c-y*s) for x,y,z in points]
        if normals:
            normals=[(x,y*c+z*s,z*c-y*s) for x,y,z in normals]
        super().face(pts,mat,flip,normals,uvs)


def flag(m,rng,left,right,z0,z1,top,rise,marked,edge):
    # The overhang takes the wear first. Thin broken lips let the continuous
    # dark bedding read between individual slabs. The next riser hides the back.
    x=(left+right)*.5
    rim='brass' if marked and not edge else 'bone'
    stone=rng.choice(('nero','slate','slate','nero','slate'))
    gap=rng.uniform(.005,.017)
    l,r=left+gap,right-gap
    bevel=rng.uniform(.024,.053)
    height=top+rng.uniform(-.008,.005)
    d=height-rng.uniform(.016,.039)
    y0=height-rise-.063
    notch=rng.uniform(.042,.23) if rng.random()<.227 else .012
    bevel=max(bevel,.51*notch+.009)
    run=z1+(.008 if edge else .016)
    a,b=(l,height,z0),(r,height,z0)
    c,e=(r,height,run-bevel),(l,height,run-bevel)
    m.face([e,c,b,a],stone)
    m.face([e,(l,d,run-notch*.51),(r,d,run-notch*.18),c],rim)
    m.face([(l,y0,run-notch*.51),(r,y0,run-notch*.18),(r,d,run-notch*.18),
            (l,d,run-notch*.51)],'nero' if not marked else 'bronze')
    # Both reveals matter higher on the staircase, where the chips catch light.
    m.face([(l,y0,z0),(l,y0,run-notch*.51),(l,d,run-notch*.51),a],'nero')
    m.face([(r,y0,run-notch*.18),(r,y0,z0),b,(r,d,run-notch*.18)],'nero')
    if marked:
        z=run-.139
        for sign in (-1,1):
            m.face([(x,height+.002,z+.052),(x-sign*.114,height+.002,z-.016),
                    (x,height+.002,z-.066)][::-sign],'gold')
            u=x+sign*.146
            end=r-.037 if sign>0 else l+.037
            m.face([(u,height+.002,z+.024),(end,height+.002,z+.024),
                    (end,height+.002,z-.024),(u,height+.002,z-.024)][::sign],'brass')
    elif notch>.076:
        # Fractured corners break the bright reflection along the nosing.
        w=min(.246,r-l)
        m.face([(l,height+.003,run-bevel),(l+w,height+.003,run-bevel),
                (l,height+.003,run-bevel-notch)],'bone')


def flight(width,run,rise,count,depth):
    """Each tread is within a few millimetres of its ideal posed foot height."""
    marble()
    m=Treads(run,rise,depth)
    rng=Random(count*3109)
    dy,dz=rise/count,run/count
    outer=width*.5
    for i in range(count):
        z=dz*(i+.5)-run*.5
        y=rise*.5-dy*(i+.5)
        m.box((0,y-.399,z),(width-.016,.621,dz+.007),'shadow')
        # Stagger the head joints. A pair of narrow gutters flanks the run.
        left=-outer+.692
        right=-left
        n=8+i%2
        q=(right-left)/n
        joints=[left]+[left+q*k+rng.uniform(-.181,.181) for k in range(1,n)]+[right]
        for x0,x1 in zip(joints,joints[1:]):
            flag(m,rng,x0,x1,z-dz*.501,z+dz*.5,y,dy,i%7==6,False)
        for side in (-1,1):
            a,b=sorted([side*(outer-.488),side*outer])
            flag(m,rng,a,b,z-dz*.503,z+dz*.5,y,dy,False,True)
            x=side*(outer-.59)
            m.box((x,y-.054,z),(.202,.054,dz-.002),'iron')
            for j in (-1,0,1):
                m.box((x,y-.022,z+j*dz/3),(.19,.035,.057),'bronze' if j else 'brass')
            if i%7==6:
                m.box((x,y-.098,z+dz*.5),(.212,.159,.053),'patina')
    name=f"flight_{round(width*100)}_{round(run*100)}_{count}"
    m.export(name,"Steps of the condemned, rain flutes and a brass course every seven treads")
    return "keep_"+name


class Graded(Cast):
    def __init__(self,slope):
        super().__init__()
        self.slope=slope

    def face(self,points,mat='bronze',flip=False,normals=None,uvs=None):
        super().face([(x,y+self.slope*x,z) for x,y,z in points],mat,flip,normals,uvs)


def head(m,x,y,size,mat):
    """Four beaten facets of a wrought-iron pike."""
    z=-.181
    points=[(x-size,y,z),(x,y,z+size*.66),(x+size,y,z),(x,y,z-size*.66)]
    tip=(x,y+size*2.99,z)
    foot=(x,y-size*.822,z)
    for i,p in enumerate(points):
        q=points[i-1]
        m.face([q,p,tip],mat if i%2 else 'iron')
        m.face([p,q,foot],'bronze')


def tracery(m,x0,x1,height):
    centre=.5*(x0+x1)
    # Punched straps form a set of drooping cusps, each less than a metre.
    for sign,x in ((-1,x0),(1,x1)):
        m.span((x,.489,-.177),(centre,.697,-.172),.041,.039,'iron')
        m.span((centre,.687,-.175),(x,height,-.179),.038,.052,'bronze')


def railing(width,slope,kind):
    """Ornamental open ironwork, including lengths wrenched off the old mountings."""
    m=Graded(slope)
    n=max(1,round(width/1.04))
    for k in range(n):
        x=width*((k+.5)/n-.5)
        m.box((x,.102,-.207),(width/n-.014,.463,.705),'nero')
        m.box((x,.321,-.199),(width/n-.009,.09,.731),'bone' if k%4 else 'slate')
    m.box((0,-.209,-.256),(width-.008,.367,.851),'nero')
    m.box((0,.064,-.237),(width-.011,.081,.826),'slate')
    if width<1.6:
        m.box((0,.607,-.212),(width-.032,.543,.474),'slate')
        m.box((0,.927,-.194),(width-.013,.12,.614),'bone')
        return m
    count=max(4,round(width/.352))
    length=width-.048
    gap=length/count
    # A missing rail is a feature of some landings, not of the entire walk.
    split=abs(slope)<.011 and 5.2<width<5.96
    bend=.118 if abs(slope)<.01 else .043
    def top(i):
        return .973-bend*sin(3.14159*i/count)
    def pin(i):
        return -.5*length+i*gap
    for i in range(count+1):
        x=pin(i)
        if split and .49<i/count<.81:
            m.span((x,.317,-.191),(x-.079,.499,-.378),.053,.066,'iron')
            continue
        big=i%4==0
        cap=top(i)+(.22 if big else .122)
        w=.067 if big else .049
        m.box((x,(.324+cap)*.5,-.181),(w,cap-.324,w),'iron')
        head(m,x,cap,.087 if big else .063,'brass' if big else 'bronze')
        if big:
            m.box((x,.391,-.181),(.134,.122,.128),'bronze')
        if i and i%3==2 and (not split or i/count<.472):
            tracery(m,pin(i-1),x,top(i))
    m.box((0,.49,-.182),(length,.042,.082),'bronze')
    if split:
        m.span((pin(0),top(0),-.182),(pin(round(count*.592)),.771,-.273),.069,.074,'brass')
        m.span((pin(round(count*.743)),.912,-.411),(pin(count),top(count),-.182),.062,.085,'iron')
    else:
        for i in range(2):
            a,b=count*i*.5,count*(i+1)*.5
            m.span((pin(a),top(a),-.182),(pin(b),top(b),-.182),.064,.086,'bronze')
    return m
