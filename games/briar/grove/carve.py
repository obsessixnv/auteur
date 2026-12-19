"""Cross-sections transported along a limb. All distances are metres."""

from dataclasses import dataclass, field
from math import ceil, cos, floor, sin, tau

from authoring.architecture.mesh import Batch
from authoring.architecture.space import Frame, X, Y, Z, add, cross, dot, length, mul, sub, unit


@dataclass(frozen=True)
class Surface:
    tile: str
    span: float
    tint: tuple = (1, 1, 1)
    relief: float = 0
    emission: tuple = ()
    detail: tuple = ()

    def maps(self):
        channels = ['albedo', 'normal', 'finish']
        if self.tile == 'bark' or self.relief:
            channels.append('cavity')
        return [f'{self.tile}-{c}.png' for c in channels]


WOOD = Surface('bark', 2.85, relief=.006)
RIND = Surface('bark', 1.94, (.85, .82, .78))
SHOOT = Surface('bark', .79, (.62, .53, .49))
RAW = Surface('bark', 2.2, (.44, .29, .22))
PIT = Surface('bark', 1.1, (.19, .13, .12))
GILT = Surface('gilt', .61)
LAC = Surface('lac', .32)
LEAF = Surface('leaf', .165)


def numbers(v):
    return ' '.join(f'{x:.7g}' for x in v)


class Yard:
    """Group adjacent plantings by finish for a single set of static mounts."""

    start = 40_000
    limit = 47_000

    def __init__(self, path, draft):
        self.path = path
        self.draft = draft
        self.files = []
        self.pending = {}
        self.want = set()
        self.frame = Frame()
        self.scale = 1

    def place(self, centre, at, yaw, scale):
        self.frame = Frame().local(sub(at, centre), (0, yaw, 0))
        self.scale = scale
        self.origin = centre

    def point(self, p):
        return self.frame.point(mul(p, self.scale))

    def face(self, material, points, normals, uv, feature):
        batch = self.pending.get(material)
        if batch and len(batch.indices) >= 19_850 * 3:
            self.flush(material)
            batch = None
        if not batch:
            batch = self.pending[material] = Batch(self.start + len(self.files), material.tile)
        batch.append(points, normals, uv, feature)

    def flush(self, m):
        batch = self.pending.pop(m)
        # Allocate the permanent number at flush, independent of how many
        # materials are being worked on at the same time.
        batch.identity = self.start + len(self.files)
        if batch.identity >= self.limit:
            raise ValueError('grove mount range exhausted')
        info = batch.write(self.path, 0, m, m.maps())
        if m.detail and not self.draft and info['triangles'] >= 2500:
            reduction, pixels = m.detail
            with (self.path / f"mesh_{batch.identity}.recipe").open('a') as f:
                f.write(f"lod {int(info['triangles']*reduction)} {pixels}\n")
        info['origin'] = self.origin
        info['surface'] = m
        self.want.add(m.tile)
        self.files.append(info)

    def finish(self):
        for m in list(self.pending):
            self.flush(m)

    def mounts(self):
        self.finish()
        lines = []
        for f in self.files:
            n, m = f['id'], f['surface']
            lines += [f'{n}.mount 9000', f"{n}.position {numbers(f['origin'])}", f"{n}.model {f['model']}"]
            if m.tint != (1, 1, 1):
                lines.append(f'{n}.colour {numbers(m.tint)}')
            if m.relief:
                lines.append(f'{n}.relief {m.relief}')
            if m.emission:
                lines.append(f'{n}.emission {numbers(m.emission)}')
        return ''.join(line + '\n' for line in lines)

    def patch(self, mat, rows, coords, name, *, wrap=False, both=False):
        """Draw a curved rectangular skin, optionally joined around the limb.

        The joined edge has two UV coordinates but a single normal. At a
        splintered edge where a fold turns past 90°, keep a sharp crease.
        """
        p = [[self.point(v) for v in row] for row in rows]
        m, n = len(rows), len(rows[0])
        normals = []
        for i, row in enumerate(p):
            lo, hi = p[max(0, i-1)], p[min(m-1, i+1)]
            normal = []
            for j, v in enumerate(row):
                left = row[j-1 if j or wrap else 0]
                right = row[(j+1) % n if wrap else min(n-1, j+1)]
                normal.append(unit(cross(sub(right, left), sub(hi[j], lo[j]))))
            normals.append(normal)
        for i in range(m-1):
            for j in range(n if wrap else n-1):
                k = (j+1) % n
                points = (p[i][j], p[i][k], p[i+1][k], p[i+1][j])
                ns = (normals[i][j], normals[i][k], normals[i+1][k], normals[i+1][j])
                uv = (coords[i][j], coords[i][j+1], coords[i+1][j+1], coords[i+1][j])
                ab, ac, ad = (sub(q, points[0]) for q in points[1:])
                t0, t1 = cross(ab, ac), cross(ac, ad)
                if (min(dot(t0, ns[0]), dot(t0, ns[1]), dot(t0, ns[2])) > .2*length(t0)
                        and min(dot(t1, ns[0]), dot(t1, ns[2]), dot(t1, ns[3])) > .2*length(t1)
                        and not both):
                    self.face(mat, points, ns, uv, name)
                    continue
                for indices, t in (((0, 1, 2), t0), ((0, 2, 3), t1)):
                    flat = unit(t)
                    vertices = tuple(points[v] for v in indices)
                    lit = tuple(ns[v] if dot(flat, ns[v]) > .2 else flat for v in indices)
                    tri_uv = tuple(uv[v] for v in indices)
                    self.face(mat, vertices, lit, tri_uv, name)
                    if both:
                        self.face(mat, vertices[::-1], [mul(v, -1) for v in lit[::-1]],
                                  tri_uv[::-1], name)


def lerp(a, b, t):
    return add(a, mul(sub(b, a), t))


def orthogonal(direction, previous=None):
    if previous is None:
        previous = X if abs(direction[0]) < .79 else Z
    return unit(sub(previous, mul(direction, dot(direction, previous))))


def cubic(p, a, b, q, t):
    # Three quarters of the centred slope preserves a hint of an elbow.
    s = t*t*(3 - 2*t)
    return tuple(x + (y-x)*s + .37*t*(t-1)*((t-1)*(y-u) + t*(v-x))
                 for u, x, y, v in zip(p, a, b, q))


def route(path, step):
    """Densify long intervals only."""
    dense = []
    for i, (a, b) in enumerate(zip(path, path[1:])):
        span = length(sub(b, a))
        n = max(1, ceil(span / step))
        p, q = path[max(i-1, 0)], path[min(i+2, len(path)-1)]
        for t in range(n):
            dense.append(cubic(p, a, b, q, t/n) if t else a)
    return dense + [path[-1]]


def radial(u, v, angle):
    return add(mul(u, cos(angle)), mul(v, sin(angle)))


@dataclass
class Ring:
    p: tuple
    radius: float
    run: float
    tangent: tuple
    axis: tuple
    side: tuple

    def spoke(self, angle):
        return radial(self.axis, self.side, angle)


@dataclass
class Limb:
    stations: list
    skin: list
    wounds: list = field(default_factory=list)

    def rind(self, t, a):
        """Return a point on the skin. t in stations, a in turns."""
        n = len(self.skin[0])
        i = min(floor(t), len(self.skin) - 2)
        j = floor(a*n)
        def pair(row):
            return lerp(row[j % n], row[(j+1) % n], a*n-j)
        return lerp(pair(self.skin[i]), pair(self.skin[i+1]), t-i)

    def offset(self, t, a, altitude):
        i = min(floor(t), len(self.skin)-2)
        p = self.rind(t, a)
        c = lerp(self.stations[i].p, self.stations[i+1].p, t-i)
        for centre, angle, reach, width in self.wounds:
            dx = ((a-angle+.5)%1-.5) / width
            dy = (t-centre) / reach
            # Continue the grain under each graft instead of through its eye.
            cover = max(0, min(1, (1.3-dx*dx-dy*dy)*2))
            altitude -= (altitude+.04)*cover
        return add(p, mul(unit(sub(p,c)), altitude))


def tangent_at(path, index, stride):
    """Smooth large direction changes over a knot's diameter.

    A tangent computed from the two closest stations alone can fold the
    sides of a thick buttress across one another at the inside of a bend.
    """
    reach = max(1, ceil(1.34*path[index][3] / stride))
    return unit(sub(path[min(len(path)-1, index+reach)], path[max(0, index-reach)]))


def stem(yard, path, sides, mat, name, *, step=100, phase=.0, flutes=.0,
         twist=.0, profile=None, cap=False):
    """A closed cross-section with optional fluting and an irregular profile."""
    path = route(path, step)
    count = len(path)
    run = 0
    stations, rows, uv = [], [], []
    turns = max(.085, tau * max(p[3] for p in path) / mat.span)
    if turns > .74:
        turns = round(turns)
    prev = None
    for i, node in enumerate(path):
        c = node[:3]
        tangent = tangent_at(path, i, step)
        if i:
            run += length(sub(c, path[i-1]))
        axis = orthogonal(tangent, prev)
        prev = axis
        side = cross(tangent, axis)
        a = twist * run
        axis = radial(axis, side, a)
        ring = Ring(c, node[3], run, tangent, axis, cross(tangent, axis))
        stations.append(ring)
        r, s = [], []
        for j in range(sides):
            theta = tau * j / sides
            ray = ring.spoke(theta)
            f = 1
            if flutes:
                w = phase * tau
                f += flutes * (.087 * sin(3*theta + .81*run + w)
                               + .073 * cos(5*theta - .49*run + 5*w)
                               + .061 * sin(9*theta + .55*run + w)
                               + .042 * sin(16*theta + .97*run + 4*w))
            p = add(c, mul(ray, ring.radius * f))
            if profile:
                p = profile(p, ring, theta, i / (count-1))
            r.append(p)
            s.append((phase + turns * j/sides, phase - run / mat.span))
        s.append((phase + turns, phase - run / mat.span))
        rows.append(r)
        uv.append(s)
    yard.patch(mat, rows, uv, name, wrap=True)
    if cap:
        ring = stations[-1]
        a = yard.point(ring.p)
        normal = yard.frame.turn(ring.tangent)
        for j, p in enumerate(rows[-1]):
            theta, nxt = tau * j / sides, tau * (j+1) / sides
            face = (a, yard.point(p), yard.point(rows[-1][(j+1) % sides]))
            cap_uv = ((0,0), (.19 * cos(theta), .19 * sin(theta)), (.19 * cos(nxt), .19 * sin(nxt)))
            yard.face(mat, face, (normal,)*3, cap_uv, name)
    return Limb(stations, rows)
