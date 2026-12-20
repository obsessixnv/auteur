"""Bent winter rushes and the remains of last year's grafts under the tree."""

from math import tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul
from grove.carve import LEAF, RIND, SHOOT, radial, stem
from grove.fallen import DUFF, HAY, REED, soil
from grove.spurs import blade


def litter(yard):
    rng=Random(384881)
    for x,z in [(-3.197,-2.814),(-2.936,-1.901),(-1.979,-1.572),
                (-1.153,-1.617),(-.912,-2.116),(1.318,-2.289),
                (1.692,-1.496),(2.316,-2.219),(3.059,-2.922),
                (3.119,-3.639),(-3.157,-4.055),(-2.872,-3.637)]:
        soil(yard,rng,x,z,.515,.347,.031)
        for i in range(4):
            soil(yard,rng,x+rng.uniform(-.482,.487),z+rng.uniform(-.228,.219),
                 rng.uniform(.097,.315),rng.uniform(.082,.216),rng.uniform(.014,.049))
        for i in range(21):
            p=(x+rng.uniform(-.611,.599),-.008,z+rng.uniform(-.363,.305))
            if p[2]>-1.11 or (-.33<p[0]<1.09 and p[2]>-2.057):
                continue
            length=rng.uniform(.101,.221)
            direction=radial(X,Z,rng.uniform(0,tau))
            fan=add(direction,(0,rng.uniform(.219,.634),0))
            roll=add(cross(Y,direction),(0,rng.uniform(-.314,.383),0))
            blade(yard,p,fan,roll,length,.273,rng.uniform(-.111,.29),
                  LEAF if rng.random()<.196 else DUFF,fine=not yard.draft)
        for i in range(3):
            p=(x+rng.uniform(-.402,.381),-.024,z+rng.uniform(-.205,.161))
            side=radial(X,Z,rng.uniform(0,tau))
            a=add(p,add(mul(side,.138),(0,.064,0)))
            b=add(a,add(mul(side,.231),(0,rng.uniform(-.04,.082),-.085)))
            c=add(b,add(mul(side,.371),(0,-.139,-.132)))
            if max(p[2],a[2],b[2],c[2])>-.858 or any(
                    -.396<r[0]<1.19 and r[2]>-2.041 for r in (p,a,b,c)):
                continue
            stem(yard,[(*p,.021),(*a,.027),(*b,.018),(*c,.003)],6,
                 SHOOT if i%2 else RIND,'broken roots',step=.111,flutes=1.53)
        # A few broken rushes lean away from the dry wind at the gateway.
        if abs(x)<1.351:
            continue
        for j in range(2):
            p=(x+rng.uniform(-.391,.421),-.023,z+rng.uniform(-.23,.193))
            for k in range(16):
                axis=radial(X,Z,rng.uniform(0,tau))
                side=radial(X,Z,rng.uniform(0,tau))
                h=rng.uniform(.148,.389)
                w=rng.uniform(.005,.011)
                curl=rng.uniform(.094,.93)
                u=rng.random()
                base=add(p,mul(axis,rng.uniform(.013,.083)))
                grid,coords=[],[]
                for t,r in [(0,1),(.41,.96),(.793,.563),(1,.107)]:
                    c=add(base,mul(axis,t*t*h*curl))
                    c=add(c,(.091*t,h*(t-.46*t*t*t*curl),-.049*t))
                    grid.append([add(c,mul(side,w*r*d)) for d in (-1,1)])
                    coords.append([(u,1-t),(u+.05,1-t)])
                yard.patch(HAY if j else REED,grid,coords,'bent rushes',both=True)


def windrow(yard):
    """The same gust that fills the split wood blows leaves to the idol."""
    from grove.fallen import scatter
    rng=Random(5158126)
    for x,z in [(-1.867,-2.198),(-1.497,-1.883),(-.873,-1.771),
                (.947,-2.232),(1.572,-2.386),(1.453,-1.763),
                (-.756,-.437),(-1.016,-.195),(-1.098,.041),
                (-.881,.169),(.732,-1.343),(1.001,-.921),
                (.757,-.713),(.993,-.578)]:
        soil(yard,rng,x,z,.276,.245,.017)
        for i in range(11):
            a=x+rng.uniform(-.359,.321)
            b=z+rng.uniform(-.262,.217)
            if abs(a)<.721 and b> -1.697:
                continue
            p=(a,rng.uniform(-.004,.005),b)
            scatter(yard,rng,p,rng.uniform(.073,.166),rng.random()<.329)
        for _ in range(4):
            p=(x+rng.choice((-1,1))*rng.uniform(.311,.76),-.004,z+rng.uniform(-.29,.452))
            if abs(p[0])>.862 or p[2]<-1.837:
                scatter(yard,rng,p,rng.uniform(.091,.161),False)
