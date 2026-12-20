"""Spindrift caught in the joints of the Graft Stair and lowered parapet."""

from math import cos, sin
from random import Random

from authoring.architecture.space import add, cross, seed_for, sub, unit
from .fallen import HOAR
from .massif import noise
from .thaw import THAW, flake, windfall


def season():
    from castle import joinery, site
    rows = [dict(kind='caps', at=(site.RIGHT,0,site.FOOT+7), seed=8971),
            dict(kind='corners', at=(0,0,site.FOOT), seed=12642),
            dict(kind='margin', at=(0,0,site.FOOT+7), seed=32791)]
    for k in (1,2,3,4):
        rows.append(dict(kind='heel', at=joinery.drum(k), seed=493+k*37))
    return rows


def crust(yard, rng, at, width, reach, height, salt, *, long=False, corner=False):
    """A low curled edge. The border flattens into meltwater on the flags."""
    m = 5 if yard.draft else 7
    n = 9 if yard.draft else 14
    x,y,z = at
    phase = rng.uniform(.09,.86)
    seed = rng.randrange(65536)
    rows, coords = [], []
    for j in range(m+1):
        v = j*2/m-1
        row, tex = [], []
        for i in range(n+1):
            u = i*2/n-1
            puff = noise(u*3.93,v*2.15,seed)
            grit = noise(u*8.92,v*4.951,seed+7)
            t = v*.78+.11*puff+.139*noise(u*2.31,1,seed+13)
            along = width*(u*.911+.072*grit)
            across = reach*t*(1-.37*u*u)
            load = .877-u**4 - abs(v)**2.4 + .583*puff + .367*grit
            if corner:
                # The uphill edge disappears through the next riser.
                # The wet edge below it frays out toward the walk.
                shelf = noise(u*6.38,1,seed+19)
                across = reach*(v*.881+.186*puff+.116*grit-.184*shelf)
                load += .471*v-.236+.419*shelf
            h = height*load if i not in (0,n) and j not in (0,m) else -.018
            dx,dz = (across,along) if long else (along,-across)
            row.append((x+dx,y+h,z+dz))
            # Keep the grain running across the slope. A planar projection
            # would stretch a few pixels over the front of a steep clod.
            tex.append((phase+along/.531, salt-.234*v+.014*grit))
        rows.append(row)
        coords.append(tex)
    yard.patch(THAW,rows,coords,'frosted joint')


def chip(yard, rng, p, w, h, d):
    """Salt and frost on a slanted fracture, with the old dressed face
    still visible at the edge."""
    yaw = rng.uniform(-.689,.834)
    a = rng.uniform(.064,.802)
    b = rng.uniform(.129,.767)
    corners = [(-.992,.646),(-a,.914),(.851,.919),(.947,-.551),
               (b,-.93),(-.796,-.827)]
    phase = rng.random()
    grid = []
    rake = rng.uniform(-.336,.261)
    cut = rng.randrange(6)
    for i,(shrink, rise) in enumerate(((.942,0),(1,.747),(.947,.841))):
        row = []
        for j,(u,v) in enumerate(corners):
            zoom = shrink*(.551 if i==2 and j==cut else 1)
            x = w*u*zoom+.017*w*sin(j*7.9+i)
            z = d*v*zoom+.023*d*cos(i*3.3+j)
            x,z = x*cos(yaw)+z*sin(yaw),z*cos(yaw)-x*sin(yaw)
            dy = h*(rise+rake*u-.227*v-.133*(j==cut))
            row.append(add(p,(x,dy if i else -.037,z)))
        grid.append(row)

    def facet(a, b, c, face=False):
        mat = THAW if face else HOAR
        n = yard.frame.turn(unit(cross(sub(b,a),sub(c,a))))
        points = [yard.point(q) for q in (a,b,c)]
        if face:
            tex = [(phase+x,.423+.81*(z-p[2])) for x,y,z in (a,b,c)]
        else:
            tex = [(phase+(x-z)/.229,y/.229) for x,y,z in (a,b,c)]
        yard.face(mat,points,(n,)*3,tex,'chipped edge')
    for lo,hi in zip(grid,grid[1:]):
        for j,q in enumerate(lo):
            facet(lo[j-1],q,hi[j])
            facet(lo[j-1],hi[j],hi[j-1])
    centre = add(p,(-.11*w,.891*h,-.116*d))
    for j,q in enumerate(grid[-1]):
        facet(centre,grid[-1][j-1],q,True)


def caps(yard, seed):
    """Leave the candles clear and the shallow shelves free from large stones
    so the drop in the parapet reads."""
    from castle import site
    start = site.FOOT+7
    for i,(n,s,h) in enumerate(site.ledges()):
        rng = Random(seed_for(seed,f'cap {i}'))
        if i==0:
            n = site.FOOT+.62
        if i==1:
            continue
        if i>7:
            s = min(s,n+1.206)
        z = n-start
        length = s-n
        y = h-.006
        count = max(1,round(length/.326))
        for j in range(count):
            place = (j+rng.uniform(.36,.64))/count
            x = rng.uniform(-.205,.151)
            radius = min(.339-abs(x),rng.uniform(.141,.309))
            reach = min(.341,min(place,1-place)*length-.022)
            crust(yard,rng,(x,y,z+place*length),reach,radius,
                  rng.uniform(.012,.036),rng.uniform(.239,.393),long=True)
            for _ in range(5):
                a = x+rng.uniform(-.109,.089)
                b = z+place*length+rng.uniform(-.823,.83)*reach
                size = min((.358-abs(a))*.451,rng.uniform(.016,.067))
                flake(yard,rng,a,b,size,size*.77,rng.uniform(.016,.041),.263,level=y)
        # A few broken pieces lie where the stone rain spout tore away.
        chips = {2: ((.059,.269,.226,.083,.086),(.163,.508,.071,.061,.084)),
                 4: ((.091,.461,.192,.117,.169),(.013,.677,.11,.053,.052),
                     (-.162,.292,.081,.047,.094),(-.15,.403,.043,.037,.036)),
                 5: ((.074,1.043,.18,.079,.139),(-.042,1.224,.117,.050,.043)),
                 7: ((.161,.692,.079,.049,.107),)}
        for x,dz,w,height,depth in chips.get(i,()):
            chip(yard,rng,(x,y,z+dz),w,height,depth)


def rim(yard, seed, at, width, reach):
    """Broken frost rolled over the worn edge of a tread. Where it has
    parted, only wet grit survives in the lower crannies."""
    rng = Random(seed)
    x,y,z = at
    stations = ((-.088,-.023),(-.052,.008),(-.031,.02),(-.012,.013),
                (-.002,-.008),(-.004,-.027),(-.023,-.053))
    phase = rng.random()
    n = 6 if yard.draft else 9
    rows, coords = [], []
    for i,(setback,h) in enumerate(stations):
        row, tex = [], []
        t = i/(len(stations)-1)
        for j in range(n+1):
            u = 1-2*j/n
            pinch = noise(u*3.771,0,seed)
            sparkle = noise(u*6.79,t*3.75,seed+293)
            a = width*(u+.061*sparkle)
            height = .69-.511*u*u+.521*pinch+.183*sparkle
            if j in (0,n):
                height = -.419
            dz = setback*(reach if i<2 else 1)+.022*height-.012
            dy = h+.03*height-.013+.007*sparkle
            if i==0:
                dy = -.026
            row.append((x+a,y+dy,z+dz))
            tex.append((phase+a/.426,.172+.476*t+.029*pinch))
        rows.append(row)
        coords.append(tex)
    yard.patch(THAW,rows,coords,'frosted nosing')


def worn(yard, seed):
    from castle import site
    for i, marks in [
            (0,(2.842,3.319)), (1,(-2.436,3.047)), (2,(-3.188,2.117)),
            (3,(3.642,)), (4,(2.43,3.374)), (5,(-2.71,)),
            (6,(-3.362,2.81)), (7,(2.537,3.453)), (8,(-2.138,2.74)),
            (10,(-2.624,1.92,3.635)), (11,(2.588,3.34)),
            (13,(2.141,)), (14,(-2.975,3.312)), (15,(-1.928,2.63,3.224))]:
        for x in marks:
            salt = seed_for(seed,str(x))
            rng = Random(salt)
            cap = min(abs(x)-1.545,site.RIGHT-x-.268,x-site.LEFT-.081)
            width = min(cap,rng.uniform(.169,.491))
            rim(yard,salt,(x,(i+1)*site.STEP,-i*site.RUN),width,rng.uniform(.76,1.526))


def corners(yard, seed):
    """Wind has scoured the middle clean. A few wet pockets persist on the
    west, opposite a longer band on the open side of the stair."""
    from castle import site
    from .verglas import stairs
    stairs(yard, seed)
    worn(yard, seed)
    for side,steps in ((-1,(0,1,4,8,11,12,15)),
                       (1,(0,1,2,4,6,7,8,10,11,14,15))):
        for i in steps:
            rng = Random(seed+side+61*i)
            edge = site.LEFT+.047 if side<0 else site.RIGHT-.291
            z = -(i+.898)*site.RUN
            y = (i+1)*site.STEP
            width = rng.uniform(.239,.817) if side>0 else rng.uniform(.176,.411)
            if i in (0,15):
                width *= 1.29
            x = edge-width*side
            crust(yard,rng,(x,y-.002,z),width,.213,rng.uniform(.034,.061),.318,corner=True)
            for j in range(9):
                u = x+rng.uniform(-.891,.98)*width
                v = z+rng.uniform(.021,.177)
                w = rng.uniform(.027,.091)
                flake(yard,rng,u,v,w,w*.63,rng.uniform(.014,.036),.226,level=y)
                if j%3==2:
                    windfall(yard,rng,u,v+.044,rng.random()<.271,level=y,scale=.726)
            if side>0:
                # Broken ends of the narrow seam under the next tread.
                for j in range(5):
                    u = max(1.944,x-width+rng.uniform(-.341,.064))
                    v = z+rng.uniform(.003,.051)
                    w = rng.uniform(.026,.086)
                    flake(yard,rng,u,v,w,w*.713,rng.uniform(.009,.027),.259,level=y)
    # The upper step gives onto the gate. Flakes lodge where the bundled
    # columns interrupt the wet line at the edges of the top landing.
    for x,z,w in ((-2.924,1.819,.53),(-2.141,1.287,.351),
                  (2.431,1.392,.41),(3.139,1.833,.633),(3.43,2.741,.223)):
        rng = Random(seed_for(seed,str(x)))
        p = x,site.LANDING-.004,z-site.FOOT
        crust(yard,rng,p,w,.196,rng.uniform(.033,.06),.316)
        for _ in range(5):
            u = x+rng.uniform(-w,w)
            v = p[2]+rng.uniform(.061,.244)
            windfall(yard,rng,u,v,rng.random()<.2,level=site.LANDING)


def margin(yard, seed):
    """Shards of dirty ice among older leaves on the approach."""
    from castle import site
    from .verglas import lower
    lower(yard,seed)
    for side,marks in [
            (-1,(10.94,12.051,13.63,14.381,18.489,18.923,19.533,20.781,21.361)),
            (1,(10.81,11.413,12.221,14.566,14.984,15.731,16.948,17.512,
                17.973,18.506,19.971,20.441,21.112,22.72))]:
        for i,z in enumerate(marks):
            rng = Random(seed+side*7+i*51)
            x = site.LEFT+.361 if side<0 else site.RIGHT-.489
            x -= side*rng.uniform(-.042,.149)
            v = z-site.FOOT-7
            if i%3!=2:
                w = rng.uniform(.173,.521)
                crust(yard,rng,(x,0,v),w,.194,rng.uniform(.018,.041),.368,long=True)
            for j in range(11):
                u = x+rng.uniform(-.216,.198)
                t = v+rng.uniform(-.31,.327)
                size = rng.uniform(.015,.093)
                flake(yard,rng,u,t,size,.753*size,rng.uniform(.016,.039),.218)
                if j%5==1:
                    windfall(yard,rng,u,t,rng.random()<.29)
