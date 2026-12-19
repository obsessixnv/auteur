"""Low winter growth. The local walking plane is Y=0."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, seed_for, unit
from .carve import LEAF, Surface, radial, stem
from .spurs import CARMINE, blade
from .winter import folded

DUFF = Surface('autumn', .24)
FROST = Surface('mould', .51)
HOAR = Surface('hoar', .543)
HAY = Surface('straw', .42)
REED = Surface('straw', .42, (.57,.51,.45))


def soil(yard, rng, x, z, width, length, height, mat=FROST, *, level=0):
    """Undulating clod whose outside edge runs beneath the stonework."""
    rows, coords = [], []
    for i in range(5):
        row, uv = [], []
        for j in range(5):
            u = .5*j-1 + rng.uniform(-.135,.135)
            v = .5*i-1 + rng.uniform(-.135,.135)
            h = height * (1-u*u-v*v+rng.uniform(-.31,.31))
            if i in (0,4) or j in (0,4):
                h = min(h, -.018 if mat is HOAR else -.008)
            if mat is HOAR:
                # Break up the square outline of each buried clod.
                u *= (1-.21*v*v)
                v *= (1-.19*u*u)
            p = (x + width*u, h+level, z - length*v)
            row.append(p)
            uv.append((p[0]/mat.span, -p[2]/mat.span))
        rows.append(row)
        coords.append(uv)
    yard.patch(mat, rows, coords, 'matted leaves')


def scatter(yard,rng,p,size,fresh):
    """A wet leaf resting on its midrib. Turn its lighter margin upwards."""
    theta = rng.uniform(0,tau)
    aim = radial(X,Z,theta)
    direction = unit(add(aim,(0,rng.uniform(.093,.274),0)))
    broad = add(cross(aim,Y),(0,rng.uniform(-.28,.29),0))
    curl,turn = rng.uniform(-.253,.041),rng.uniform(-.674,.617)
    folded(yard,p,direction,broad,size,rng.uniform(.281,.381),curl,
           CARMINE if fresh else DUFF,turn)
    start = add(add(p,mul(aim,-.24*size)),(0,-.004,0))
    stem(yard,[(*start,.0016),(*add(p,(0,.008,0)),.0031),
               (*add(add(p,mul(aim,.276*size)),(0,.019,0)),.0016)],
         3,REED,'spent petiole')


def line_of_frost(yard,seed):
    """The wall is on the +Z side. Fine debris catches against its base."""
    rng = Random(seed_for(seed,'thaw'))
    phase = rng.uniform(0,tau)
    for i in range(14):
        x = (i-6.5)*.148+rng.uniform(-.066,.062)
        z = .297+.112*cos(i*.62+phase)+rng.uniform(-.062,.084)
        width = rng.uniform(.097,.253)
        depth = rng.uniform(.121,.24)
        soil(yard,rng,x,z,width,depth,rng.uniform(.009,.031),
             HOAR if sin(i+phase)>-.36 else FROST)
        for j in range(3):
            p = (x+rng.uniform(-width,width),rng.uniform(.003,.011),
                 z+rng.uniform(-.28,.14))
            vein = add(radial(X,Z,rng.uniform(0,tau)),(0,.254,0))
            blade(yard,p,vein,cross(vein,Y),rng.uniform(.071,.164),
                  rng.uniform(.229,.417),rng.uniform(-.36,-.012),DUFF)
    # These are the last leaves the wind has carried across the walk.
    for i in range(10):
        p = (rng.uniform(-.896,.914),rng.uniform(-.005,.002),
             -rng.uniform(.128,.615) if i<7 else -rng.uniform(.647,1.379))
        scatter(yard,rng,p,rng.uniform(.089,.207),rng.random()<.39)


def litter(yard, seed):
    rng = Random(seed)
    line_of_frost(yard,seed)
    piles = [(rng.uniform(-.826,.826), rng.uniform(-.31,.31)) for _ in range(5)]
    for x,z in piles:
        for i in range(4):
            soil(yard,rng,x+rng.uniform(-.15,.15),z+rng.uniform(-.09,.09),
                 rng.uniform(.084,.258),rng.uniform(.073,.181),rng.uniform(.008,.026),
                 HOAR if i==0 or (i==3 and z>.09) else FROST)
    # A few newly shed leaves settle over older, wet, frost-bitten ones.
    for i in range(63):
        if i < 43:
            x,z = rng.choice(piles)
            x += rng.uniform(-.19,.19)
            z += rng.uniform(-.16,.16)
        else:
            x,z = rng.uniform(-.95,.95),rng.uniform(-.46,.46)
        fresh = rng.random() < .16
        length = rng.uniform(.087,.161) * (1.29 if fresh else 1)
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
