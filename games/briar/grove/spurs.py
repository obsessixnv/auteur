"""Last leaves, twig forks and the openwork pears tied under old limbs."""

from math import cos, sin, tau

from authoring.architecture.space import X, Y, Z, add, cross, mul, sub, unit
from .carve import GILT, LEAF, RIND, SHOOT, Surface, lerp, orthogonal, radial, stem

BRASS = Surface('gilt', .57, (.51, .45, .39))
EMBER = Surface('gilt', .86, emission=(.207, .083, .016))
RUSSET = Surface('leaf', .165, (.69, .65, .48))
BLOOD = Surface('leaf', .165, (1, .61, .47))
CARMINE = Surface('crimson', .18, emission=(.081, .023, .017))
CLARET = Surface('crimson', .172, (.76, .59, .631), emission=(.024, .012, .011))


def blade(yard, p, axis, broad, size, plump, curl, mat=LEAF, fine=False):
    """The spear end rolls over a raised midrib. Give the reverse its own normals."""
    vein = unit(axis)
    side = orthogonal(vein, broad)
    normal = cross(side, vein)
    if not fine:
        # A bowed, broad-footed silhouette for the high sprays.
        points, normals, coords = [], [], []
        for t, w in ((0,0), (.19,.78), (.56,1), (1,0), (.56,-1), (.19,-.78)):
            delta = add(mul(vein,t), add(mul(side,w*plump),mul(normal,curl*t*t)))
            points.append(yard.point(add(p,mul(delta,size))))
            normals.append(yard.frame.turn(unit(add(normal,mul(vein,-2*curl*t)))))
            coords.append((.5+.49*w, t))
        yard.face(mat, points, normals, coords, 'leaf')
        yard.face(mat, points[::-1], [mul(v,-1) for v in normals[::-1]], coords[::-1], 'leaf')
        return
    grid, uv = [], []
    widths = [(0, .025), (.2, .79), (.48, 1), (.74, .66), (1, .026)]
    for t, w in widths:
        c = add(add(p, mul(vein, t*size)), mul(normal, size*curl*t*t))
        wing = mul(side, w * plump * size)
        mid = add(c, mul(normal, w * size * .058))
        grid.append((sub(c, wing), mid, add(c, wing)))
        uv.append(((.5-w*.49, t), (.5, t), (.5+w*.49, t)))
    yard.patch(mat, grid, uv, 'leaf', both=True)


def leaves(yard, rng, points, *, scale=1, dense=False, canopy=False):
    count = rng.randint(2, 6) if dense else rng.randint(3, 8)
    start = rng.uniform(.26, .64)
    angle = rng.random() * tau
    for j in range(count):
        u = (start + (1 - start) * (j+.5) / count) * (len(points)-1)
        i = int(u)
        a, b = points[i], points[i+1]
        p, tangent = lerp(a, b, u-i), unit(sub(b, a))
        axis = orthogonal(tangent)
        angle += rng.uniform(2.07, 3.12)
        side = radial(axis, cross(tangent, axis), angle)
        direction = add(add(side, mul(tangent, rng.uniform(.2, 1.1))), mul(Y, rng.uniform(-.74, .21)))
        broad = radial(axis, cross(tangent, axis), angle + rng.uniform(.75, 2.45))
        size = scale * rng.uniform(.123, .212)
        plump = rng.uniform(.218, .35)
        curl = rng.uniform(-.29, .38)
        mat = rng.choice((RUSSET, LEAF, LEAF, BLOOD))
        if canopy:
            # Keep each twig's clusters compact, with an occasional turned
            # leaf showing its pale, rusted back against the sky.
            size *= 1.07 + .24*sin(start*23+1.6)
            plump *= 1.27
            mat = CLARET if mat is RUSSET or start < .312 else CARMINE
        blade(yard,p,direction,broad,size,plump,curl,mat,dense)


def sprig(yard, rng, base, direction, extent, r, forks, *, red=.47, size=1, lean=0, canopy=False):
    """Grow out a spur, alternating its side shoots on the bends."""
    count = 4 + forks
    pts, heading = [], unit(direction)
    axis = orthogonal(heading)
    p = base
    for i in range(count+1):
        frac = i / count
        radius = max(.0046, r * (1 - .79 * frac**1.16))
        pts.append((*p, radius))
        if i < count:
            a = rng.uniform(0, tau)
            flutter = radial(axis, cross(heading, axis), a)
            heading = unit(add(add(heading, mul(flutter, rng.uniform(.15, .55))), (0, lean, 0)))
            p = add(p, mul(heading, extent/count * rng.uniform(.68, 1.28)))
    stem(yard, pts, 3+forks, SHOOT if forks < 2 else RIND, 'spur',
         phase=rng.random(), flutes=.34)
    if rng.random() < red and forks < 2:
        leaves(yard, rng, pts, scale=size, canopy=canopy)
    if not forks:
        return
    angle = rng.uniform(0, tau)
    for i in (2, count-1, count):
        p = pts[i]
        aim = unit(sub(p, pts[i-1]))
        axis = orthogonal(aim)
        side = radial(axis, cross(aim, axis), angle)
        angle += rng.uniform(1.81, 3.53)
        bearing = unit(add(aim, mul(side, rng.uniform(.57, 1.8))))
        length = extent * rng.uniform(.33, .71) * (1 if i < count else .78)
        sprig(yard, rng, p[:3], bearing, length, r * (.58 if i < count else .36),
              forks-1, red=red, size=size, lean=lean, canopy=canopy)


def collar(yard, p, radius, wire, mat, sides=14):
    """A closed roll of metal with its seam on the inside."""
    rows = []
    for k in range(sides+1):
        spoke = radial(X,Z,tau * (k%sides)/sides)
        c = add(p,mul(spoke,radius))
        section = []
        for j in range(5):
            normal = radial(spoke,Y,tau*(j%4)/4)
            vertex = yard.point(add(c,mul(normal,wire)))
            section.append((vertex,yard.frame.turn(normal),(j/4,k*2/sides)))
        rows.append(section)
    for a,b in zip(rows,rows[1:]):
        for j in range(4):
            points, ns, uv = zip(a[j],a[j+1],b[j+1],b[j])
            yard.face(mat,points,ns,uv,'binding')


def pear(yard, p, drop, size=1, phase=0):
    """Pear-shaped reliquary with a gilded stone, iron bars and a hanging point."""
    centre = add(p, (0, -drop, 0))
    def point(t, r=0, angle=0):
        return add(centre, (r * size * cos(angle), -t * size, r * size * sin(angle)))
    def post(mat, profile, name, sides=10):
        stem(yard, [(*point(t), r * size) for t, r in profile], sides, mat, name, cap=True)
    # Eyes in the suspension. The stalk ends inside the supporting limb.
    stem(yard, [(*p, .027*size), (*centre, .023*size)], 5, BRASS, 'suspension')
    for t in (-.086, -.30):
        if drop < -.38 * t:
            continue
        eye = add(centre, (0, -size*t, 0))
        path = []
        for j in range(9):
            a = tau * j / 8
            path.append((*add(eye, (.052*size*cos(a), .101*size*sin(a), .018*size*cos(a))), .014*size))
        stem(yard, path, 4, GILT, 'chain')
    post(BRASS, [(-.041, .043), (.019, .123), (.108, .094), (.159, .161)], 'calyx')
    stem(yard, [(*point(.122), .016*size), (*point(.48), .016*size)], 5, GILT, 'suspension')
    post(EMBER, [(.44, .029), (.66, .101), (.83, .154), (.95, .231), (1.046, .254),
                 (1.15, .24), (1.25, .138), (1.29, .031)], 'heart', 12)
    # Bars spread slowly at the neck. They close sharply above the finial.
    profile = [(.134,.127), (.312,.196), (.614,.26), (.77,.334), (.951,.464),
               (1.113,.489), (1.215,.46), (1.307,.390), (1.388,.274), (1.448,.175)]
    for i in range(9):
        a = phase + tau * i / 9
        path = [(*point(t, r, a + .16 * sin(4*t)), (.019 + .007 * abs(1-t))*size)
                for t, r in profile]
        stem(yard, path, 4, GILT if i % 3 else BRASS, 'cage')
    for t, r, w in [(.151, .164, .032), (.341, .207, .018), (1.109, .486, .031),
                    (1.315, .381, .022), (1.415, .213, .042)]:
        collar(yard, point(t), r * size, w * size, GILT if t != 1.109 else BRASS)
    post(BRASS, [(1.409,.212), (1.467,.158), (1.531,.052), (1.656,.012)], 'finial')
