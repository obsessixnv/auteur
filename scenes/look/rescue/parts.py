"""Hard equipment built in the same upright coordinates as the suit."""
from collections import defaultdict
from math import cos, sin, tau

from scenes.body.porter.loom import cross, dot, sub, unit
from .model import centre, export, mul
from .shell import PAD, SIZE

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
AXES = X, Y, Z
PANELS = {
    "shell": (0, 0, 1280, 384), "visor": (1280, 0, 2048, 384),
    "bladder": (0, 384, 512, 1024), "pack": (512, 384, 1280, 1024),
    "flap": (1280, 384, 1664, 832), "comms": (1664, 384, 2048, 832),
    "rescue": (1280, 832, 2048, 1024)
}
for k, name in enumerate([
        "basalt", "matte", "seal", "foam", "web", "edge", "steel", "zinc",
        "arc", "red", "ember", "silver", "lime", "lamp", "led", "braid",
        "nylon", "slot", "tread", "serial", "caution", "piping", "black", "stick",
        "keeper", "tracer", "ocean", "coating", "label", "zip", "hatch", "reflect"]):
    x, y = (k % 8)*256, 1024+(k//8)*256
    PANELS[name] = (x, y, x+256, y+256)
PANELS = {k: (*v, 0, 1) for k, v in PANELS.items()}


def tex(mat, u, v):
    x, y, w, h, _, _ = PANELS[mat]
    return (x+PAD+u*(w-x-2*PAD))/SIZE, (y+PAD+(1-v)*(h-y-2*PAD))/SIZE


def shift(p, *moves):
    return tuple(a+sum(v[i]*t for v, t in moves) for i, a in enumerate(p))


def rounded(x, y, rx, ry, radius, facets):
    """CCW contour in the XY plane. Returns the perimeter without repeating the first point."""
    r = min(rx*.99, ry*.99, radius)
    if r <= 0 or facets == 0:
        return [(x+rx, y+ry), (x-rx, y+ry), (x-rx, y-ry), (x+rx, y-ry)]
    pts = []
    for k, (a, b) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(facets+1):
            t = (k+i/facets)*tau/4
            pts.append((x+a*(rx-r)+r*cos(t), y+b*(ry-r)+r*sin(t)))
    return pts


class Gear:
    def __init__(self, bone):
        self.offset = centre(bone)
        self.vertices = {}
        self.indices = []
        self.edges = defaultdict(list)

    def face(self, points, uv, normals=None, flip=False):
        if normals is None:
            n = unit(cross(sub(points[1], points[0]), sub(points[2], points[0])))
            normals = [n]*len(points)
        verts = []
        for p, n, t in zip(points, normals, uv, strict=True):
            point = tuple(round(v*.001, 6) for v in sub(p, self.offset))
            verts.append((point, mul(n, -1) if flip else n, t))
        if flip:
            verts.reverse()
        for i in range(1, len(verts)-1):
            for v in (verts[0], verts[i], verts[i+1]):
                self.indices.append((self.vertices.setdefault(v, len(self.vertices)),))
        for a, b in zip(verts, verts[1:]+verts[:1]):
            self.edges[a[0]].append(b[0])
            self.edges[b[0]].append(a[0])

    def grid(self, rows, mat, *, closed=False, flip=False, flat=False, uv=None, loop=False):
        """Ordered rows. A cylinder repeats the first point implicitly."""
        m, n = len(rows)-1, len(rows[0])-int(not closed)
        normals = []
        if not flat:
            for j, row in enumerate(rows):
                before = j-1 if j else (m-1 if loop else 0)
                after = j+1 if j < m else (1 if loop else m)
                ns = []
                for i, p in enumerate(row):
                    a = row[i-1] if i or closed else p
                    b = row[(i+1) % len(row)] if closed or i < n else p
                    du = sub(b, a)
                    dv = sub(rows[after][i], rows[before][i])
                    ns.append(unit(cross(du, dv)))
                normals.append(ns)
        for j in range(m):
            for i in range(n):
                order = (i, j), (i+1, j), (i+1, j+1), (i, j+1)
                points = [rows[y][x % len(rows[y])] for x, y in order]
                coords = [tex(mat, *uv(x/n, y/m)) if uv else tex(mat, x/n, y/m) for x, y in order]
                ns = None if flat else [normals[y][x % len(rows[y])] for x, y in order]
                self.face(points, coords, ns, flip)

    def patch(self, make, nu, nv, mat, **kwargs):
        self.grid([[make(i/nu, j/nv) for i in range(nu+1)] for j in range(nv+1)], mat, **kwargs)

    def cap(self, centre, rim, mat, flip, coords=None):
        n = len(rim)
        if coords is None:
            coords = [(.5+.47*cos(tau*i/n), .5+.47*sin(tau*i/n)) for i in range(n)]
        for j in range(n):
            self.face([centre, rim[j-1], rim[j]],
                      [tex(mat, .5, .5), tex(mat, *coords[j-1]), tex(mat, *coords[j])], flip=flip)

    def tube(self, points, radius, mat, sides=8, *, loop=False, cap=True, end=None):
        """Parallel-transport a polygonal cross section along a polyline."""
        rows, u = [], None
        radii = [radius]*len(points) if isinstance(radius, (int, float)) else radius
        for i, p in enumerate(points):
            a = points[i-1] if loop or i else p
            b = points[(i+1) % len(points)] if loop or i+1 < len(points) else p
            t = unit(sub(b, a))
            if u is None:
                u = unit(cross(Y if abs(t[1]) < .90 else X, t))
            v = unit(cross(t, u))
            u = cross(v, t)
            r = radii[i]
            rows.append([shift(p, (u, r*cos(tau*k/sides)), (v, r*sin(tau*k/sides)))
                         for k in range(sides)])
        if loop:
            rows.append(rows[0])
        self.grid(rows, mat, closed=True, loop=loop)
        if cap and not loop:
            self.cap(points[0], rows[0], mat, True)
            self.cap(points[-1], rows[-1], end or mat, False)

    def box(self, p, size, mat, *, axes=AXES, radius=0, bevel=0, front=None, facets=2):
        """Rounded rectangular moulding. Its broad face looks along local +Z."""
        rx, ry, rz = mul(size, .5)
        u, v, w = axes
        assert dot(cross(u, v), w) > .999 and 0 <= bevel < min(rx, ry, rz)
        rows = []
        cuts = [(-rz, bevel), (-rz+bevel, 0), (rz-bevel, 0), (rz, bevel)] if bevel else [(-rz, 0), (rz, 0)]
        for z, d in cuts:
            coords = rounded(0, 0, rx-d, ry-d, max(radius-d, radius*.24), facets)
            rows.append([shift(p, (u, x), (v, y), (w, z)) for x, y in coords])
        self.grid(rows, mat, closed=True, flat=True)
        for index, direction in [(0, -1), (-1, 1)]:
            use = front if front and direction == 1 else mat
            rim = rows[index]
            uv = [(.5+.5*x/(rx-bevel), .5+.5*y/(ry-bevel)) for x, y in coords]
            if len(rim) == 4:
                self.face(rim, [tex(use, x, y) for x, y in uv], flip=direction == -1)
            else:
                self.cap(shift(p, (w, direction*rz)), rim, use, direction == -1, uv)

    def buckle(self, p, width, height, depth, mat="steel", *, axes=AXES, radius=5):
        u, v, w = axes
        self.tube([shift(p, (u, x), (v, y))
                   for x, y in rounded(0, 0, width/2, height/2, radius, 3)],
                  depth/2, mat, 8, loop=True)

    def strap(self, points, width, depth=4, mat="web", axis=X, *, end=False):
        """Padded webbing. The upper face follows the full tape UV."""
        if len(axis) == 3 and isinstance(axis[0], (int, float)):
            axis = [axis]*len(points)
        rows = []
        for i, (p, side) in enumerate(zip(points, axis, strict=True)):
            tangent = sub(points[min(i+1, len(points)-1)], points[max(0, i-1)])
            normal = unit(cross(side, tangent))
            rows.append([shift(p, (side, a*width/2), (normal, b*depth/2))
                         for a, b in [(-1, 1), (1, 1), (1, -1), (-1, -1)]])
        for i in range(4):
            self.grid([[r[i-1], r[i]] for r in rows], mat if i % 2 else "edge")
        if end:
            uv = [tex("edge", x, y) for x, y in [(0, 0), (1, 0), (1, 1), (0, 1)]]
            self.face(rows[0], uv, flip=True)
            self.face(rows[-1], uv)

    def save(self, out, name, description):
        unseen = set(self.edges)
        parts = 0
        while unseen:
            stack = [unseen.pop()]
            parts += 1
            while stack:
                for q in self.edges[stack.pop()]:
                    if q in unseen:
                        unseen.remove(q)
                        stack.append(q)
        export(out, name, description, "oilskin", list(zip(*self.vertices)), self.indices, parts=parts)
