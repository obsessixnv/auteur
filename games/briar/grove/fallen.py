"""Low winter growth. The local walking plane is Y=0."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, unit
from .carve import LEAF, Surface, radial, stem
from .spurs import blade

DUFF = Surface('autumn', .24)
FROST = Surface('mould', .51)
HAY = Surface('straw', .42)
REED = Surface('straw', .42, (.57,.51,.45))


def soil(yard, rng, x, z, width, length, height):
    """Undulating clod whose outside edge runs beneath the stonework."""
    rows, coords = [], []
    for i in range(5):
        row, uv = [], []
        for j in range(5):
            u = .5*j-1 + rng.uniform(-.135,.135)
            v = .5*i-1 + rng.uniform(-.135,.135)
            h = height * (1-u*u-v*v+rng.uniform(-.31,.31))
            if i in (0,4) or j in (0,4):
                h = min(h, -.008)
            p = (x + width*u, h, z - length*v)
            row.append(p)
            uv.append((p[0]/FROST.span, -p[2]/FROST.span))
        rows.append(row)
        coords.append(uv)
    yard.patch(FROST, rows, coords, 'matted leaves')


def litter(yard, seed):
    rng = Random(seed)
    piles = [(rng.uniform(-.826,.826), rng.uniform(-.31,.31)) for _ in range(5)]
    for x,z in piles:
        for i in range(4):
            soil(yard,rng,x+rng.uniform(-.15,.15),z+rng.uniform(-.09,.09),
                 rng.uniform(.071,.231),rng.uniform(.05,.157),rng.uniform(.008,.021))
    # A few newly shed leaves settle over older, wet, frost-bitten ones.
    for i in range(63):
        if i < 43:
            x,z = rng.choice(piles)
            x += rng.uniform(-.19,.19)
            z += rng.uniform(-.16,.16)
        else:
            x,z = rng.uniform(-.95,.95),rng.uniform(-.46,.46)
        fresh = rng.random() < .16
        length = rng.uniform(.077,.149) * (1.3 if fresh else 1)
        p = (x, rng.uniform(-.006,-.001), z)
        v = radial(X,Z, rng.uniform(0,tau))
        vein = add(v, (0,rng.uniform(.17,.43),0))
        side = add(cross(v,Y), (0,rng.uniform(-.25,.25),0))
        blade(yard,p,vein,side,length,rng.uniform(.221,.376),rng.uniform(-.28,.071),
              LEAF if fresh else DUFF, fine=not yard.draft)
    for i in range(8):
        x,z = rng.choice(piles)
        v = radial(X,Z, rng.uniform(0,tau))
        p = (x,-.013,z)
        q = add(add(p,mul(v,rng.uniform(.071,.148))),(0,.036,0))
        r = add(q,mul(add(v,(rng.uniform(-.23,.23),-.16,.19)),rng.uniform(.094,.26)))
        stem(yard,[(*p,.009),(*q,.006),(*r,.002)],4,REED,'spent petiole',phase=rng.random())


def grass(yard, seed):
    rng = Random(seed)
    for j in range(6):
        x,z = rng.uniform(-.61,.61),rng.uniform(-.25,.25)
        soil(yard,rng,x,z,.119,.09,.028)
        height = rng.uniform(.16,.47)
        for k in range(17):
            theta = rng.uniform(0, tau)
            length = rng.uniform(.56,1.22) * height
            tilt = rng.uniform(.06,.92)
            p = (x + rng.uniform(-.084,.084),-.028,z + rng.uniform(-.074,.074))
            axis = radial(X,Z,theta)
            side = radial(X,Z,theta + rng.uniform(.81,2))
            width = rng.uniform(.0041,.011)
            u = rng.random()
            rows, coords = [], []
            for t, w in ((0,.91), (.39,1), (.76,.63), (1,.043)):
                centre = add(p, mul(axis, tilt*length*t*t))
                centre = add(centre, (length*.13*t*t, length*(t-.63*tilt*t**3), 0))
                row = [add(centre,mul(side,width*w*d)) for d in (-1,1)]
                rows.append(row)
                coords.append(((u,1-t),(u+.06,1-t)))
            yard.patch(HAY if rng.random() < .32 else REED,rows,coords,'bent grass',both=True)
        for k in range(2):
            h = height*rng.uniform(.95,1.26)
            sway = rng.uniform(-.117,.212)
            axis = unit((sway,.57,rng.uniform(-.13,.14)))
            p = (x, -.014, z)
            q = add(p,(sway*.31,h*.56,0))
            r = add(q,mul(axis,h*.55))
            s = add(r,mul(axis,.07))
            stem(yard,[(*p,.0043),(*q,.0032),(*r,.0026),(*s,.0011)],3,REED,
                 'bent rush',phase=rng.random())
            for i in range(5):
                a = tau*i*.38
                v = add(axis,mul(radial(X,Z,a),.46))
                start = add(r,mul(axis,.012*i))
                mid = add(start,mul(v,.016))
                end = add(start,mul(v,.039))
                stem(yard,[(*start,.0019),(*mid,.0051),(*end,.0012)],
                     3,HAY,'oat grain',phase=rng.random())
