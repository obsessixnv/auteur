"""Rain roots, fingers of mycelium and the fruit they keep from falling.

The X direction follows the course. Z is the depth out of the dressed
stone. At the sole the plinth stands 115 mm proud of the wall and the
copper cap at the knee another 144 mm beyond it.
"""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, mul
from grove.carve import lerp, radial, stem
from grove.shell import face_angle

from .coats import CORD, GILL, PEAR, RIND


def vein(yard,limb,rng,offset,first,last,radius,mat=CORD):
    """Raise a length of damp grain. At the two ends it sinks out of sight."""
    stride=(len(limb.skin)-1)*(last-first)
    count=max(5,round(stride*(.64 if yard.draft else .94)))
    a0=face_angle(limb.stations[round((len(limb.skin)-1)*(first+last)/2)])
    a1=rng.uniform(-.121,.121)
    nodes=[]
    for j in range(count+1):
        t=j/count
        i=(len(limb.skin)-1)*first+stride*t
        a=a0+offset+a1*t+.018*sin(9*t)+.014*cos(15*t)
        r=radius*(.21+.941*sin(.5*tau*t)**.692)
        p=limb.offset(i,a,r*(-1.8 if j in (0,count) else .177))
        nodes.append((*p,r))
    stem(yard,nodes,4 if yard.draft else 5,mat,'fibre',phase=rng.random(),flutes=.464)


def branch(yard,nodes,seed,*,sides=13,step=.144,hairs=3,mat=RIND,cut=False):
    """A laterally compressed shoot. Its cut end turns to show the grain."""
    rng=Random(seed)
    phase=rng.random()
    def rind(p,ring,a,t):
        x,y,z=p
        depth=.764+.079*sin(ring.run*3.48)
        if cut:
            depth+=min(1,t*1.17)*(1-depth)
            if t>.79:
                u=(t-.79)/.21
                tip=nodes[-1]
                end=tip[2]+.16*(x-tip[0])+.138*(y-tip[1])
                end+=.007*sin(14*a+.41)+.004*sin(21*a-.89)
                end-=.041*max(0,sin(5*a+.968))**19
                z+=(end-z)*u**4
        return (x,y,ring.p[2]+depth*(z-ring.p[2]))

    limb=stem(yard,nodes,max(6,round(sides*.714)) if yard.draft else sides,
              mat,'severed bough' if cut else 'stock',phase=phase,twist=.476,
              step=step*(1.404 if yard.draft else 1),profile=rind,flutes=.911 if cut else 1.18)
    thick=max(p[3] for p in nodes)
    for k in range(hairs if not yard.draft else round(hairs*.68)):
        start=rng.uniform(.064,.55)
        reach=rng.uniform(.154,.402)
        width=rng.uniform(.037,.116)*thick
        vein(yard,limb,rng,rng.uniform(-.222,.222),start,start+reach,width,
             mat if k%4==3 else CORD)
    return limb


def spur(yard,path,seed,thick=False):
    rng=Random(seed)
    heavy=thick and max(p[3] for p in path)>.1
    sides=(6 if thick else 4) + (0 if yard.draft else 3 if heavy else 1)
    step=.089 if heavy else .108 if thick else .143
    return stem(yard,path,sides,CORD,'secondary root',phase=rng.random(),
                step=step*(1.396 if yard.draft else 1),twist=.612,flutes=.711)


def shelf(yard,p,radius,yaw,roll,rng):
    """An undulating lip, thin above and deeply gilled underneath."""
    n=8 if yard.draft else 10 if radius<.103 else 12
    spread=rng.uniform(1.476,1.843)
    depth=rng.uniform(.759,1.026)
    lean=rng.uniform(.086,.346)
    skew=rng.uniform(-.177,.194)
    phi=rng.uniform(0,tau)
    width=rng.uniform(.353,.514)
    u=radial(X,Z,-yaw)
    out=radial(Z,X,yaw)
    up=radial(Y,u,-roll)
    side=radial(u,Y,roll)
    rows,coords=[],[]
    # Continuous skin from the back to the crown, around the margin
    # and underneath. Only the ends of the fan enter the timber.
    profile=[(.042,.48,.016),(.48,.66,.236),(.783,.652,.448),
             (.947,.451,.563),(1,.312,.625),(.996,.147,.687),
             (.896,-.028,.753),(.612,-.263,.846),(.194,-.425,.951),
             (.039,-.452,.991)]
    if yard.draft:
        profile=[profile[k] for k in (0,1,3,4,5,7,9)]
    for rho,thickness,v in profile:
        row,tex=[],[]
        for j in range(n+1):
            t=j/n
            a=(1-2*t)*spread
            fold=.057*sin(5*a+phi)+.039*sin(9*a-.231)+.098*sin(2*a+.713)
            r=radius*rho*(1+fold*rho)
            x=r*(sin(a)+skew*rho)
            # At either end curl back into the mortar even where the fan
            # is tilted away from its host.
            z=r*(depth*cos(a)-.29*(abs(a)/spread)**8)
            y=radius*width*thickness+r*(lean+.058*sin(3*a+phi)+.047*cos(7*a))
            row.append(add(p,add(add(mul(side,x),mul(up,y)),mul(out,z))))
            tex.append((.007+.983*t,v))
        rows.append(row)
        coords.append(tex)
    yard.patch(GILL,rows,coords,'bracket')


def flush(yard,limb,at,count,size,seed):
    """A wet seam runs along the bough. Shelves crowd its gentler side."""
    rng=Random(seed)
    k=(len(limb.skin)-1)*at
    aim=face_angle(limb.stations[round(k)])
    radius=max(.073,limb.stations[round(k)].radius)
    run=limb.stations[-1].run
    for i in range(count):
        u=(i+.5)/count-.5
        a=aim+.152*sin(i*2.39+seed)+rng.uniform(-.039,.042)
        j=k+(len(limb.skin)-1)*(size*count*.657*u)/run
        j=max(.21,min(len(limb.skin)-1.21,j))
        width=rng.uniform(.681,1.021)*size*(1.166-abs(u))
        p=limb.offset(j,a,-min(.31*radius,.284*width))
        turn=(a-aim)*1.44+rng.uniform(-.272,.291)
        shelf(yard,p,width,turn,rng.uniform(-.237,.257),rng)


def cluster(yard,u,y,d,size,count,seed):
    """The skin of a damp mortar joint is nearly level with the stone."""
    rng=Random(seed)
    for i in range(count):
        s=(i+.5)/count-.5
        r=rng.uniform(.671,1.074)*size*(1.31-abs(s))
        x=u+size*(.723*count*s+rng.uniform(-.039,.11))
        height=y+rng.uniform(-.51,.49)*size
        p=(x,height,d-.191*r)
        shelf(yard,p,r,rng.uniform(-.29,.29),rng.uniform(-.198,.161),rng)


PROFILE = [(0,.019),(.082,.083),(.193,.123),(.322,.132),(.476,.183),
           (.583,.239),(.688,.318),(.791,.343),(.889,.311),(.961,.228),
           (.995,.13),(1,.064),(.969,.013)]


def fruit(yard,start,top,height,seed,turn=0):
    """A dark pear, still in its tight cradle of rain roots."""
    rng=Random(seed)
    x,y,z=top
    phase=rng.uniform(0,tau)
    skew=rng.uniform(-.085,.087)
    shear=rng.uniform(-.124,.126)
    def skin(t,r,a):
        lobes=.059*sin(4*a+phase+t*1.2)+.043*sin(7*a-.37*t)
        b=r*height*(1+lobes)
        return (x+height*(skew*t+.028*sin(6.41*t))+b*sin(a),
                y-height*t+b*.028*cos(5*a+phase),
                z+.713*b*cos(a)+height*(.046*sin(3.21*t)+shear*t))
    sides=12 if yard.draft else 18
    grid,coords=[],[]
    for t,r in reversed(PROFILE):
        grid.append([skin(t,r,tau*(j/sides-.5)+turn) for j in range(sides)])
        coords.append([(j/sides,.014+.97*t) for j in range(sides+1)])
    yard.patch(PEAR,grid,coords,'offering',wrap=True)
    # The stalk reaches well into both the pear and its supporting root.
    bend=add(lerp(start,top,.47),(skew,.057,-.014))
    lower=skin(.163,0,0)
    stem(yard,[(*start,.092*height),(*bend,.066*height),(*top,.043*height),
               (*lower,.029*height)],7,CORD,'pedicel',step=.065,flutes=.981)
    for side in (-1,1):
        off=rng.uniform(.628,.884)
        angle=rng.uniform(-.613,.516)
        path=[(*start,height*.034),(*bend,height*.023)]
        for t,r in PROFILE[:12]:
            a=side*(off+.494*sin(t*5.42+phase)+.264*t)+angle
            w=height*(.013+.033*sin(.5*tau*t)**.816)
            p=skin(t,r*(.99+.036*sin(5*t)),a)
            path.append((*p,w))
        path.append((*skin(.973,0,0),height*.009))
        stem(yard,path,5,CORD,'umbilical',phase=rng.random(),flutes=.917)
    # One strand crosses the breast and is almost swallowed by the skin.
    path=[(*bend,.024*height),(*top,.027*height)]
    side=1 if seed%3==0 else -1
    for t,r in PROFILE[1:12]:
        a=side*(1.042-1.837*t+.27*sin(6.719*t+phase))
        w=height*(.009+.013*sin(.5*tau*t))
        path.append((*skin(t,r*1.014,a),w))
    path.append((*skin(.964,0,0),height*.008))
    stem(yard,path,5,RIND,'breast',flutes=.71,phase=rng.random())
    # The black tip still has a few short spines of desiccated calyx.
    for i in range(4):
        a=tau*i/4+phase
        p=skin(.959,.038,a)
        tip=add(skin(.996,.09,a),mul((sin(a),-.77,cos(a)),height*.082))
        stem(yard,[(*p,.036*height),(*skin(.999,.083,a),.031*height),(*tip,.004)],
             4,CORD,'calyx')
