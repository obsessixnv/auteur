"""The thaw on the Long Walk. Loose leaves at the gate and in the court."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, seed_for

from .carve import RIND, Surface, radial, stem
from .embrace import embrace
from .fallen import DUFF, REED
from .massif import noise
from .spurs import CARMINE, blade


THAW = Surface('thaw', .912)


def weather():
    """Broken runs of old snow where wind drives it against the underside
    of the rail. The gate to the wooden gallery interrupts the south run.
    """
    from castle import ascent, court, oratory, site, winter
    from .rime import season
    rows = []

    def row(y, z, sign, layout):
        for x, scale, seed in layout:
            at = x, y, z-.177*sign
            rows.append(dict(kind='wrack', at=at, scale=scale,
                             seed=seed, yaw=180 if sign<0 else 0))

    low, high = winter.EDGE*.95, ascent.SIDE*.475
    row(winter.DECK, winter.BRIDGE+low, 1, [
        (32.71,.96,5041), (35.03,.82,623), (39.82,.73,6056),
        (41.89,1.14,5207), (44.62,.92,1931)])
    row(winter.DECK, winter.BRIDGE-low, -1, [
        (32.62,.73,83), (36.53,1.08,7528), (38.87,.84,5203),
        (41.61,.71,7141), (45.01,1.16,3729)])
    row(ascent.HIGH, ascent.TOP-high, -1, [
        (32.96,1.14,826), (35.72,.89,6706), (38.55,.76,133),
        (41.18,1.17,7449), (43.91,.95,1844), (45.62,.61,5487)])
    row(ascent.HIGH, ascent.TOP+high, 1, [
        (18.23,1.04,1454), (20.67,.67,3022), (25.93,1.11,2104),
        (28.58,.81,202), (30.48,.9,4739), (37.42,.84,1943),
        (40.71,1.18,5093), (43.55,.81,3881), (45.29,.94,9712)])
    # Each wing of this open chapel receives a different share of the storm.
    # The east arches are shadowed, the west lies in the lee of the ridge.
    bay = (oratory.SOUTH-oratory.NORTH)/3
    for sign, wall, layout in (
            (-1,oratory.WEST,[(.42,.796,638), (1.51,.97,6331), (2.43,.74,7179)]),
            (1,oratory.EAST,[(.48,1.064,751), (1.57,.96,219), (2.52,1.16,8313)])):
        for t, scale, seed in layout:
            at = wall-.281*sign, oratory.Y, oratory.NORTH+t*bay
            rows.append(dict(kind='wrack',at=at,scale=scale,seed=seed,yaw=90*sign))
    row(oratory.Y, oratory.NORTH, -1, [
        (oratory.WEST+2.202,.921,701), (oratory.EAST-2.202,.783,5952)])

    # Narrow crests fit the exposed steps, never the landings or the
    # sheltered area beneath either gate. Leave stretches of clean stone.
    rise = (ascent.HIGH-ascent.LOW)/39
    for side, steps in [
        (-1,[1,2,3,7,10,11,15,16,19,20,21,29,30,31,34,36,37]),
        (1,[3,4,5,8,10,14,18,19,20,23,26,27,29,31,32,33,34,35,36,37])]:
        for i in steps:
            offset = ascent.TREAD*(i+.5)+ascent.SPACE*(i//13)
            at = (ascent.X+side*(ascent.MOUTH/2-.022),
                  ascent.LOW+rise*(i+1),ascent.LOWER-offset)
            rows.append(dict(kind='tread',at=at,seed=167+i*8+side,yaw=90*side))

    # The protected stair below the gate catches the Mother's leaves.
    for side, steps in [(-1,[1,3,7,9,10,14]),(1,[0,1,2,5,6,7,10,11,12,15])]:
        for i in steps:
            x = site.LEFT+.368 if side<0 else site.RIGHT-.517
            at = x, (i+1)*site.STEP, site.FOOT-(i+.5)*site.RUN
            rows.append(dict(kind='blow',at=at,seed=420+i*43+side,yaw=180 if side<0 else 0))
    run = (site.COURT_FOOT-court.SOUTH)/site.COURT_STEPS
    rise = (court.Y-site.LANDING)/site.COURT_STEPS
    for side,steps in [(-1,[1,5,6]),(1,[0,2,3,4,6])]:
        for i in steps:
            at = side*(2.271+i*.108),site.LANDING+(i+1)*rise,site.COURT_FOOT-(i+.5)*run
            rows.append(dict(kind='blow',at=at,seed=82+i*13+side,yaw=180 if side<0 else 0))
    rows.append(dict(kind='pressed',at=(6.3,court.Y,site.MOTHER['at'][2]),seed=57))
    return rows + season()


def ridge(yard, seed, width, reach, height):
    """The wall is at local Z=0, paving extends towards -Z.

    A lip of dirty water runs under the foot of the bank. Cross sections
    have a closed edge beneath the paving, including at the broken ends.
    """
    rng = Random(seed)
    m, n = (8,37) if yard.draft else (11,49)
    offset = rng.uniform(0,1)
    rows, coords = [[] for _ in range(m+1)], [[] for _ in range(m+1)]
    for j in range(n+1):
        t = 2*(j+rng.uniform(-.234,.234))/n-1
        x = width*t
        lee = noise(2.789*x,7,seed)
        edge = noise(6.11*x,8,seed)
        load = 1-.871*abs(t)**3+.276*lee+.14*edge
        depth = reach*max(.11,load+.046*noise(x*28,1,seed))
        bank = height*max(.109,load+.09*noise(x*13,1,seed+7))
        for i in range(m+1):
            v = i/m
            shift = (.129*sin(seed*.541+t*1.487+8*v)+rng.uniform(-.223,.223)/(1+86*t*t))/m
            w = v+shift
            z = .074-reach*1.521*w
            y = (.058-z)/depth
            # The wind cuts the two ends of the bank at different angles.
            # Vary each cross section in the travel direction as well as
            # in height so buried edges leave a broken line in the thaw.
            arm = .079*cos(seed+v*11.37)+.047*sin(19.51*v-.47*seed)
            caught = .063*sin(v*13.72+seed*3.704)-.068
            dx = x+width*t*t*(arm+t*caught)
            h = bank*(.875-.13*lee+.037*edge-.664*y-.23*y*y)
            h += bank*(.126*noise(x*8,w*4,seed+2)+.044*rng.uniform(-1,1))
            h += .007*noise(22*x,z*17,seed+3)
            thaw = .686*noise(4*x,6*z,seed+8)+.452*noise(17*x,16*z,seed+9)
            margin = .0032+.009*(thaw-.851*w*w)-.012*w**5
            h = max(-.022,max(h,margin)-.028*abs(t)**6-.042*abs(t)**14)
            if j in (0,n) or i==m:
                h = min(h,-.032)
            rows[i].append((dx,h,z))
            salt = .61*w+.217*min(1.151,y)+.074
            salt += .522*abs(t)**3*(.93-salt)
            coords[i].append((offset+x/THAW.span,salt))
    yard.patch(THAW,rows,coords,'old snow')
    return rows


def cover(rows, x, z):
    """Top of the drift at a leaf's stalk or tip."""
    for front,rear in zip(rows,rows[1:]):
        if z>max(q[2] for q in front) or z<min(q[2] for q in rear):
            continue
        for a,b,c,d in zip(front,front[1:],rear[1:],rear):
            if x<min(a[0],d[0]) or x>max(b[0],c[0]):
                continue
            for u,v in ((b,c),(c,d)):
                dx,dz = x-a[0],z-a[2]
                ux,uz = u[0]-a[0],u[2]-a[2]
                vx,vz = v[0]-a[0],v[2]-a[2]
                det = ux*vz-uz*vx
                p,q = (dx*vz-dz*vx)/det,(ux*dz-uz*dx)/det
                if p>=0 and q>=0 and p+q<=1:
                    return max(0,a[1]+(u[1]-a[1])*p+(v[1]-a[1])*q)
    return 0


def flake(yard, rng, x, z, width, depth, h, v, *, level=0):
    """A loosened snow clod or a slick of grit cut by a boot heel."""
    small = width<.064
    profile = (.749,1.34) if yard.draft or small else (.57,.918,1.43)
    n = (5 if yard.draft else 6) if small else (7 if yard.draft else 9)
    u = rng.random()
    slope = rng.uniform(-.49,.47)
    angle = rng.uniform(0,tau)
    shapes = [(angle+tau*(j+rng.uniform(-.193,.193))/n,rng.uniform(.698,1.237))
              for j in range(n)]
    rows, coords = [], []
    for w in profile:
        row, uv = [], []
        for a,b in shapes:
            d = h*(1-.884*w*w+rng.uniform(-.291,.27))
            if w>1:
                d = -.021
            dz = b*w*depth*sin(a)
            dx = b*w*width*cos(a)+slope*dz
            row.append((x+dx,level+d,z+dz))
            uv.append((u+dx/THAW.span,v+dz/THAW.span))
        uv.append(uv[0])
        rows.append(row)
        coords.append(uv)
    yard.patch(THAW,rows,coords,'thaw',wrap=True)
    base = yard.point((x,level+h,z))
    points = [yard.point(q) for q in rows[0]]
    for j,p in enumerate(points):
        yard.face(THAW,(base,p,points[j-1]),(Y,)*3,
                  ((u,v),coords[0][j],coords[0][(j-1)%n]),'thaw')


def windfall(yard, rng, x, z, fresh, snow=(), *, level=0, scale=1):
    axis = radial(X,Z,rng.uniform(0,tau))
    lifted = add(axis,(0,rng.uniform(.164,.338),0))
    broad = add(cross(axis,Y),(0,rng.uniform(-.28,.27),0))
    size = scale*rng.uniform(.108,.203)
    # The older brown leaves have settled into the crust. Above the
    # wet paving the stem and the leaf tip stay at their original level.
    set_in = .004+(.006 if fresh else .014)*(.94+.47*sin(x*11.74+z*28))
    h = max(0,cover(snow,x,z)-set_in)
    tip = max(0,cover(snow,x+size*axis[0],z+size*axis[2])-set_in)
    slope = min(.4,max(-.42,(tip-h)/size))
    lifted = add(lifted,(0,slope,0))
    p = (x,level+.003+h,z)
    blade(yard,p,lifted,broad,size,rng.uniform(.263,.401),
          rng.uniform(-.276,-.108),CARMINE if fresh else DUFF,fine=not yard.draft)
    a = add((x,level-.024,z),mul(axis,-.047))
    b = add((x,level+h+.001-.012*slope,z),mul(axis,-.012))
    c = add((x,level+h+.009+.028*slope,z),mul(axis,.028))
    stem(yard,[(*a,.0021),(*b,.0037),(*c,.0019)],3,REED,'spent petiole')


def rush(yard, rng, x, z):
    """Short blades bent down the rail where they emerge from thawed mud."""
    lean = rng.choice((-1,1))
    length = rng.uniform(.182,.339)
    for j in range(rng.randrange(14,26)):
        base = x+rng.uniform(-.039,.042),-.026,z+rng.uniform(-.041,.039)
        h = length*rng.uniform(.581,1.28)
        w = rng.uniform(.0028,.0066)
        angle = rng.uniform(-1.37,.804)
        across = radial(X,Z,angle+1.421)
        tilt = rng.uniform(.463,1.19)
        rows, coords = [], []
        offset = rng.random()
        for t, r in ((0,.91), (.31,1), (.617,.718), (.856,.41), (1,.041)):
            a = tilt*t*t
            p = add(base,(h*(a*cos(angle)+.144*t)*lean,h*(t-.63*a*t),h*sin(angle)*a))
            rows.append([add(p,mul(across,w*r*sign)) for sign in (-1,1)])
            coords.append(((offset,1-t),(offset+.041,1-t)))
        yard.patch(REED,rows,coords,'windblown reeds',both=True)


def wrack(yard, seed):
    rng = Random(seed_for(seed,'thaw'))
    width = rng.uniform(1.026,1.336)
    depth = rng.uniform(.349,.68)
    height = rng.uniform(.067,.119)
    snow = ridge(yard,seed,width,depth,height)
    # Keep the large deposits and the leaves the same at both resolutions.
    form = Random(seed_for(seed,'debris'))
    scatter = Random(seed_for(seed,'leaves'))
    for i in range(7):
        x = rng.uniform(-width,width)
        z = rng.uniform(-depth-.189,-.151)
        size = rng.uniform(.067,.184)
        flake(yard,form,x,z,size,size*rng.uniform(.413,.829),
              rng.uniform(.004,.024),rng.uniform(.353,.741))
    for i in range(12):
        x = rng.uniform(-width,width)
        z = rng.uniform(-depth-.373,-.169)
        size = rng.uniform(.015,.057)
        flake(yard,form,x,z,size,size*rng.uniform(.35,.884),
              rng.uniform(.006,.019),rng.uniform(.324,.817))
    for i in range(scatter.randrange(4,11)):
        x = scatter.uniform(-width,width)
        windfall(yard,scatter,x,-scatter.uniform(.212,.941),scatter.random()<.143,snow)
    if scatter.random()<.48:
        rush(yard,scatter,scatter.uniform(-width,width),-scatter.uniform(.208,.377))


def tread(yard, seed):
    """A clot of dirty snow under the coping, feathering over the tread.
    The uphill edge disappears against the riser on the next step.
    """
    rng = Random(seed)
    side = yard.frame.z[0]
    h = rng.uniform(.046,.108)
    reach = rng.uniform(.241,.492)
    m, n = (5,8) if yard.draft else (8,11)
    start = rng.random()
    rows, coords = [], []
    for i in range(m+1):
        row, uv = [], []
        t = i/m
        z = .048-reach*1.242*t
        for j in range(n+1):
            u = j/n
            x = .311*(u-.5)+.011*side
            if j not in (0,n):
                x += .007*noise(x*32,t*3,seed+3)
            along = .5+.5*side*(2*u-1)
            v = t+.102*noise(x*7,z*11,seed+1)
            level = h*(.483+.722*along**1.41-.911*v-.083*v*v)
            level += .008*noise(17*x,23*z,seed+2)-.024*(1-along)**8
            if i==m or j in (0,n):
                level = -.021
            row.append((x,max(-.022,level),z))
            uv.append((start+x/THAW.span,.092+.563*t+.114*(1-along)))
        rows.append(row)
        coords.append(uv)
    yard.patch(THAW,rows,coords,'frozen step')
    for i in range(3):
        w = rng.uniform(.019,.046)
        flake(yard,rng,rng.uniform(-.061,.061),-reach*rng.uniform(.51,1.16),
              w,w*1.131,rng.uniform(.008,.028),rng.uniform(.211,.714))


def blow(yard, seed):
    """Some curled over on themselves, others pressed against the stone."""
    rng = Random(seed)
    wind = Random(seed_for(seed,'dust'))
    for j in range(6):
        x = rng.uniform(-.613,.031)
        z = rng.uniform(-.091,.066)
        w = rng.uniform(.028,.103)
        flake(yard,wind,x,z,w,.451*w,rng.uniform(.005,.015),rng.uniform(.571,.816))
    for j in range(rng.randrange(3,8)):
        x = rng.uniform(-.59,.094) if j else rng.uniform(-1.26,-.311)
        windfall(yard,rng,x,rng.uniform(-.077,.041),rng.random()<.329)


def pressed(yard, seed):
    """Pale fibres appearing between the flags beneath the two western
    roots. Follow them with black pools of water and drifts of fallen cork.
    """
    rng = Random(seed)
    paths = [
        [(1.479,.126,.127,.067),(1.173,.094,.291,.058),(.96,.043,.388,.043),
         (.587,.024,.512,.027),(.153,.032,.477,.019),(-.082,.041,.582,.013),
         (-.335,-.039,.693,.009)],
        [(.55,.071,.003,.067),(.212,.054,.11,.053),(-.061,.031,.194,.04),
         (-.291,.013,.159,.031),(-.541,.029,.251,.019),(-.744,-.021,.413,.009)],
        [(1.618,.081,-.187,.086),(1.28,.074,-.355,.058),(.901,.038,-.419,.048),
         (.661,.04,-.557,.039),(.483,.029,-.49,.025),(.203,-.022,-.368,.011)],
        [(.344,.064,-.682,.047),(.192,.052,-.738,.034),(.068,.033,-.926,.019),
         (-.157,.034,-1.013,.018),(-.362,.011,-1.013,.012),(-.42,-.036,-1.038,.004)],
        [(1.84,.177,-1.811,.092),(1.539,.1,-1.74,.061),(1.162,.059,-1.622,.049),
         (.979,.047,-1.504,.035),(.788,.031,-1.543,.026),(.61,-.012,-1.423,.014)],
        [(1.631,.114,-2.337,.081),(1.562,.067,-2.514,.071),(1.328,.043,-2.687,.048),
         (1.199,.035,-2.928,.034),(.987,.033,-3.118,.019),(.746,-.021,-3.283,.009)]]
    dust = Random(seed_for(seed,'dust'))
    for path in paths:
        stem(yard,path,7 if yard.draft else 9,RIND,'rootlet',step=.115,
             flutes=1.36,phase=rng.uniform(0,tau),twist=.785)
        for i,node in enumerate(path[1:-1]):
            x,y,z,r = node
            if i>0:
                w = rng.choice((-1,1))
                way = rng.uniform(.156,.34)
                stem(yard,[(x,y,z,.49*r),(x-.098,y*.68,z+.116*w,.38*r),
                           (x-.131,.023,z+.773*way*w,.26*r),
                           (x-.281,-.029,z+way*w,.17*r)],5,RIND,'hair roots',
                     step=.083,flutes=.53)
            for j in range(4):
                u,v = rng.uniform(-.22,.19),rng.uniform(-.147,.132)
                size = rng.uniform(.078,.249)
                flake(yard,dust,x+u,z+v,size,size*rng.uniform(.43,.88),
                      rng.uniform(.008,.047),rng.uniform(.569,.754))
            for j in range(4):
                windfall(yard,rng,x+rng.uniform(-.331,.147),z+rng.uniform(-.304,.276),
                         rng.random()<.313)
            if i and rng.random()<.21:
                rush(yard,rng,x-.11,z+.13)
    embrace(yard,seed)
    for x,z in [(3.39,1.076),(3.369,-3.13),(3.141,-2.98)]:
        for i in range(4):
            size = rng.uniform(.048,.151)
            flake(yard,dust,x+rng.uniform(-.255,.14),z+rng.uniform(-.19,.137),
                  size,size*.71,rng.uniform(.012,.029),rng.uniform(.539,.767))
            windfall(yard,rng,x+rng.uniform(-.228,.115),z+rng.uniform(-.16,.19),
                     rng.random()<.208)
