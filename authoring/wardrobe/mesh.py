"""Charted surfaces for fitted equipment. Metres, +Y up, forward along -Z.

Every surface is a grid with its own rectangle in a shared atlas. The grid
keeps its rest positions and normals so the baker can paint in physical
units, follow gravity and shade one layer under another. Nothing here runs
during the simulation.
"""
from base64 import b64encode
import json
from math import cos, sin, sqrt, pi, tau, copysign, atan2
from struct import Struct, pack, unpack

X, Y, Z = (1., 0., 0.), (0., 1., 0.), (0., 0., 1.)
ORIGIN, IDENTITY = (0., 0., 0.), (X, Y, Z)
LIMIT = 20000


def add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def mul(a, f): return (a[0]*f, a[1]*f, a[2]*f)
def dot(a, b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def length(a): return sqrt(dot(a, a))
def along(a, b, f): return (a[0]+b[0]*f, a[1]+b[1]*f, a[2]+b[2]*f)
def lerp(a, b, t): return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t)
def mix(a, b, t): return a+(b-a)*t
def clamp(x, lo=0., hi=1.): return lo if x < lo else hi if x > hi else x
def lin(n): return [k/(n-1) for k in range(n)]
def spow(x, p): return copysign(abs(x)**p, x)


def smooth(x, a=0., b=1.):
    t = clamp((x-a)/(b-a))
    return t*t*(3-2*t)


def pulse(x, a, b, c, d):
    """Rise from a to b, hold, fall from c to d."""
    return smooth(x, a, b)*(1-smooth(x, c, d))


def unit(a, fallback=None):
    n = length(a)
    if n < 1e-12:
        if fallback is None:
            raise ValueError(f"No direction for {a}")
        return fallback
    return (a[0]/n, a[1]/n, a[2]/n)


def frame(y_axis, right=X):
    """A basis whose second axis is the given direction."""
    y = unit(y_axis)
    if abs(dot(y, unit(right))) > .995:
        right = Z if abs(y[2]) < .8 else Y
    z = unit(cross(right, y))
    return cross(y, z), y, z


def around_x(a): return X, (0, cos(a), sin(a)), (0, -sin(a), cos(a))
def around_y(a): return (cos(a), 0, -sin(a)), Y, (sin(a), 0, cos(a))
def around_z(a): return (cos(a), sin(a), 0), (-sin(a), cos(a), 0), Z


def rotate(basis, v):
    x, y, z = basis
    return (x[0]*v[0]+y[0]*v[1]+z[0]*v[2], x[1]*v[0]+y[1]*v[1]+z[1]*v[2],
            x[2]*v[0]+y[2]*v[1]+z[2]*v[2])


def compose(a, b): return tuple(rotate(a, v) for v in b)
def posed(origin, basis, p): return add(origin, rotate(basis, p))


def spline(points, t):
    """Catmull-Rom through evenly spaced tuples, t from 0 to 1."""
    n = len(points)-1
    x = clamp(t)*n
    i = min(n-1, int(x))
    f = x-i
    a, b, c, d = points[max(0, i-1)], points[i], points[i+1], points[min(n, i+2)]
    return tuple(.5*(2*q+(-p+r)*f+(2*p-5*q+4*r-s)*f*f+(-p+3*q-3*r+s)*f**3)
                 for p, q, r, s in zip(a, b, c, d))


def curve(knots, x):
    """Monotone piecewise cubic through sorted (x, y, ...) knots, clamped."""
    if x <= knots[0][0]: return knots[0][1:] if len(knots[0]) > 2 else knots[0][1]
    if x >= knots[-1][0]: return knots[-1][1:] if len(knots[-1]) > 2 else knots[-1][1]
    for i in range(len(knots)-1):
        if x <= knots[i+1][0]:
            break
    def slope(k, c):
        if k == 0 or k == len(knots)-1: return 0.
        a, b, d = knots[k-1], knots[k], knots[k+1]
        s0 = (b[c]-a[c])/(b[0]-a[0]); s1 = (d[c]-b[c])/(d[0]-b[0])
        return 0. if s0*s1 <= 0 else 2*s0*s1/(s0+s1)
    a, b = knots[i], knots[i+1]
    h = b[0]-a[0]
    t = (x-a[0])/h
    out = []
    for c in range(1, len(a)):
        m0, m1 = slope(i, c)*h, slope(i+1, c)*h
        out.append((2*t**3-3*t*t+1)*a[c]+(t**3-2*t*t+t)*m0+(-2*t**3+3*t*t)*b[c]+(t**3-t*t)*m1)
    return tuple(out) if len(out) > 1 else out[0]


class Chart:
    """One rectangle of an atlas and the rest surface it paints."""
    def __init__(self, atlas, material, cols, rows, points, normals, us, vs, *,
                 wrap=False, free="", density=1., scene=0):
        self.atlas, self.material = atlas, dict(material)
        self.cols, self.rows, self.points, self.normals = cols, rows, points, normals
        self.us, self.vs, self.wrap, self.free = us, vs, wrap, free
        self.density, self.scene, self.features, self.rect = density, scene, [], None
        self.zones, self.salt = [], None
        self.w = sum(self._run(points[j*cols:(j+1)*cols]) for j in range(rows))/rows
        self.h = sum(self._run(points[i::cols]) for i in range(cols))/cols
        self.w, self.h = max(self.w, 1e-4), max(self.h, 1e-4)
        atlas.charts.append(self)

    @staticmethod
    def _run(line):
        return sum(length(sub(a, b)) for a, b in zip(line, line[1:]))

    def at(self, u, v):
        """Rest position and unit normal at chart coordinates from 0 to 1."""
        def cell(xs, x):
            for k in range(len(xs)-2, -1, -1):
                if x >= xs[k]:
                    break
            span = xs[k+1]-xs[k]
            return k, clamp((x-xs[k])/span if span else 0.)
        i, f = cell(self.us, clamp(u))
        j, g = cell(self.vs, clamp(v))
        c = self.cols
        def blend(data):
            a, b = lerp(data[j*c+i], data[j*c+i+1], f), lerp(data[(j+1)*c+i], data[(j+1)*c+i+1], f)
            return lerp(a, b, g)
        return blend(self.points), unit(blend(self.normals), Y)

    def mark(self, kind, **values):
        """Add a painted feature. Positions are metres from the chart origin."""
        self.features.append(dict(k=kind, **values))
        return self

    def xy(self, u, v):
        return u*self.w, v*self.h

    def zone(self, material, u0=0., u1=1., v0=0., v1=1., *, h=0., inset=False):
        """Lay another material over a rectangle given in chart fractions."""
        self.zones.append(dict(material=dict(material), x0=u0*self.w, x1=u1*self.w, y0=v0*self.h,
                               y1=v1*self.h, h=h, inset=inset))
        return self

    def job(self):
        r = lambda values: [round(c, 6) for p in values for c in p]
        return dict(rect=self.rect, w=self.w, h=self.h, cols=self.cols, rows=self.rows,
                    us=self.us, vs=self.vs, p=r(self.points), n=r(self.normals),
                    material=self.material, wrap=self.wrap, free=self.free, scene=self.scene,
                    features=self.features, zones=self.zones, salt=self.salt)


class Atlas:
    def __init__(self, name, size):
        self.name, self.size, self.charts, self.texels = name, size, [], 0.

    def pack(self, gap=4):
        """Shelf-pack every chart at the largest common texel density."""
        size = self.size
        def attempt(density):
            boxes = []
            for chart in self.charts:
                d = density*chart.density
                boxes.append((max(4, round(chart.w*d)), max(4, round(chart.h*d))))
            order = sorted(range(len(boxes)), key=lambda k: (-boxes[k][1], -boxes[k][0], k))
            x = y = shelf = gap
            rects = [None]*len(boxes)
            for k in order:
                w, h = boxes[k]
                if w+2*gap > size: return None
                if x+w+gap > size:
                    x, y, shelf = gap, y+shelf+gap, 0
                if y+h+gap > size: return None
                rects[k] = (x, y, w, h)
                x, shelf = x+w+gap, max(shelf, h)
            return rects
        lo, hi = 8., 16000.
        if attempt(lo) is None:
            raise ValueError(f"Atlas {self.name} cannot hold {len(self.charts)} charts")
        for _ in range(40):
            mid = (lo+hi)/2
            if attempt(mid) is None: hi = mid
            else: lo = mid
        self.texels = lo
        for chart, rect in zip(self.charts, attempt(lo)):
            chart.rect = rect
        return lo


class Part:
    """One exported mesh, either weighted to several pivots or rigid on one."""
    def __init__(self, name, prompt, atlas, centres, *, bones=None, bone=None, scene=0, lod=None):
        self.name, self.prompt, self.atlas, self.centres = name, prompt, atlas, centres
        self.bones, self.bone, self.scene, self.lod = bones, bone, scene, lod
        self.origin = centres[bone] if bone is not None else ORIGIN
        self.verts, self.tris = [], []     # (point, normal, chart, u, v, weights)

    def _weights(self, skin, p):
        if not self.bones:
            return None
        if skin is None:
            raise ValueError(f"{self.name} needs weights")
        pairs = skin(p) if callable(skin) else [(skin, 1.)]
        pairs = [(k, w) for k, w in pairs if w > 1e-4]
        pairs = sorted(pairs, key=lambda kw: -kw[1])[:4]
        total = sum(w for _, w in pairs)
        return [(self.bones.index(k), w/total) for k, w in pairs]

    def grid(self, rows, material, *, skin=None, wrap=False, flip=False, density=1., free="",
             chart=None, loop=False, crease=None):
        """Add a rectangular sheet. Row j, column i. Returns its chart.

        The front faces along the row direction crossed with the column
        direction, or the reverse with flip. wrap joins the last column to the
        first. free names the borders that are exposed edges: u0 u1 v0 v1.
        """
        h, w = len(rows), len(rows[0])
        if wrap:
            rows = [list(row[:-1])+[row[0]] for row in rows]
        if loop:
            rows = list(rows[:-1])+[rows[0]]
        def tangent(p, a, b):
            if a is None: return sub(b, p)
            if b is None: return sub(p, a)
            return sub(b, a)
        normals = []
        for j, row in enumerate(rows):
            below = rows[j-1] if j else (rows[h-2] if loop else None)
            above = rows[j+1] if j < h-1 else (rows[1] if loop else None)
            for i, p in enumerate(row):
                left = row[i-1] if i else (row[w-2] if wrap else None)
                right = row[i+1] if i < w-1 else (row[1] if wrap else None)
                du = tangent(p, left, right)
                dv = tangent(p, below[i] if below else None, above[i] if above else None)
                n = cross(dv, du) if flip else cross(du, dv)
                normals.append(unit(n, Y))
        # A row collapsed to one point is a pole. It takes the axis of its neighbour.
        for j, row in enumerate(rows):
            if all(length(sub(p, row[0])) < 1e-9 for p in row):
                k = (j-1 if j else 1)*w
                axis = ORIGIN
                for n in normals[k:k+w-1]:
                    axis = add(axis, n)
                normals[j*w:(j+1)*w] = [unit(axis, Y)]*w
        flat = [p for row in rows for p in row]
        if chart is None:
            def spacing(lines):
                steps = [0.]*(len(lines[0])-1)
                for line in lines:
                    for k, (a, b) in enumerate(zip(line, line[1:])):
                        steps[k] += length(sub(a, b))
                total, out = sum(steps) or 1., [0.]
                floor = total*.02/len(steps)
                steps = [max(s, floor) for s in steps]
                total = sum(steps)
                for s in steps: out.append(out[-1]+s/total)
                out[-1] = 1.
                return out
            us = spacing(rows)
            vs = spacing([[row[i] for row in rows] for i in range(w)])
            chart = Chart(self.atlas, material, w, h, flat, normals, us, vs, wrap=wrap, free=free,
                          density=density, scene=self.scene)
        elif (chart.cols, chart.rows) != (w, h):
            raise ValueError("A shared chart needs the same grid")
        base = len(self.verts)
        for j in range(h):
            for i in range(w):
                p = flat[j*w+i]
                self.verts.append((p, normals[j*w+i], chart, chart.us[i], chart.vs[j],
                                   self._weights(skin, p)))
                if i and j:
                    d = base+j*w+i
                    a, b, c = d-w-1, d-w, d-1
                    quad = ((a, d, b), (a, c, d)) if flip else ((a, b, d), (a, d, c))
                    for tri in quad:
                        q = [flat[k-base] for k in tri]
                        if length(cross(sub(q[1], q[0]), sub(q[2], q[0]))) > 1e-10:
                            self.tris.append(tri)
        return chart

    def fan(self, rim, material, *, skin=None, flip=False, density=1., chart=None, lift=0.):
        """Close a planar loop of points. The first point is not repeated."""
        n = len(rim)
        centre = tuple(sum(c)/n for c in zip(*rim))
        normal = ORIGIN
        for a, b in zip(rim, rim[1:]+rim[:1]):
            normal = add(normal, cross(sub(a, centre), sub(b, centre)))
        normal = unit(normal if not flip else mul(normal, -1), Y)
        centre = along(centre, normal, lift)
        ux = unit(sub(rim[0], centre), X)
        uy = cross(normal, ux)
        radius = max(length(sub(p, centre)) for p in rim) or 1e-4
        if chart is None:
            k = 5
            pts = [add(centre, add(mul(ux, (2*i/(k-1)-1)*radius), mul(uy, (2*j/(k-1)-1)*radius)))
                   for j in range(k) for i in range(k)]
            chart = Chart(self.atlas, material, k, k, pts, [normal]*(k*k), lin(k), lin(k),
                          density=density, scene=self.scene)
            chart.planar, chart.plane = True, (centre, ux, uy, radius)
        base = len(self.verts)
        def uv(p):
            d = sub(p, centre)
            return .5+.5*dot(d, ux)/radius, .5+.5*dot(d, uy)/radius
        self.verts.append((centre, normal, chart, .5, .5, self._weights(skin, centre)))
        for p in rim:
            u, v = uv(p)
            self.verts.append((p, normal, chart, clamp(u), clamp(v), self._weights(skin, p)))
        for i in range(n):
            a, b = base+1+i, base+1+(i+1) % n
            self.tris.append((base, b, a) if flip else (base, a, b))
        return chart

    # -- export ------------------------------------------------------------
    def prune(self):
        """Keep only the pivots that carry weight. The owner stays first."""
        if not self.bones:
            return
        used = sorted({k for v in self.verts for k, _ in v[5]})
        if 0 not in used:
            raise ValueError(f"{self.name} puts no weight on its owner")
        index = {old: new for new, old in enumerate(used)}
        self.bones = [self.bones[k] for k in used]
        self.verts = [v[:5]+([(index[k], w) for k, w in v[5]],) for v in self.verts]

    def pieces(self):
        """Split a rigid part at the triangle ceiling. Weighted parts cannot split."""
        def compact(name, tris):
            # The importer refuses vertices that no triangle uses.
            used = sorted({i for tri in tris for i in tri})
            index = {old: new for new, old in enumerate(used)}
            return name, [self.verts[i] for i in used], [tuple(index[i] for i in tri) for tri in tris]
        if len(self.tris) <= LIMIT:
            return [compact(self.name, self.tris)]
        if self.bones:
            raise ValueError(f"Weighted mesh {self.name} has {len(self.tris)} triangles, limit {LIMIT}")
        # Triangles were appended surface by surface. Cut between surfaces.
        out, start, k = [], 0, 0
        while start < len(self.tris):
            end = min(len(self.tris), start+LIMIT)
            if end < len(self.tris):
                # Do not separate triangles that share the same first chart run.
                chart = self.verts[self.tris[end][0]][2]
                while end > start and self.verts[self.tris[end-1][0]][2] is chart:
                    end -= 1
                if end == start:
                    raise ValueError(f"One surface of {self.name} exceeds the triangle ceiling")
            out.append(compact(f"{self.name}_{chr(97+k)}", self.tris[start:end]))
            start, k = end, k+1
        return out

    def write(self, folder, size=1., occlusion=True):
        """Write glTF files and recipes. Returns [(stem, triangles)]."""
        written = []
        maps = [f"{self.atlas.name}_{kind}.png" for kind in ("colour", "normal", "orm")]
        for name, verts, tris in self.pieces():
            if not tris:
                raise ValueError(f"Mesh {name} is empty")
            views, access, data = [], [], bytearray()
            def put(values, kind, component=5126):
                while len(data) % 4: data.append(0)
                offset = len(data)
                row = Struct("<"+{5126: "f", 5123: "H", 5125: "I"}[component]*len(values[0]))
                for value in values: data.extend(row.pack(*value))
                views.append(dict(buffer=0, byteOffset=offset, byteLength=len(data)-offset))
                access.append(dict(bufferView=len(views)-1, componentType=component, type=kind,
                                   count=len(values)))
                return len(access)-1
            origin, n = self.origin, self.atlas.size
            points = [unpack("<fff", pack("<fff", *sub(v[0], origin))) for v in verts]
            uvs = []
            for _, _, chart, u, v, _ in verts:
                x, y, w, h = chart.rect
                uvs.append(((x+.5+u*(w-1))/n, (y+.5+v*(h-1))/n))
            attrs = dict(POSITION=put(points, "VEC3"), NORMAL=put([v[1] for v in verts], "VEC3"),
                         TEXCOORD_0=put(uvs, "VEC2"))
            access[0].update(min=list(map(min, zip(*points))), max=list(map(max, zip(*points))))
            index = put([(i,) for tri in tris for i in tri], "SCALAR",
                        5123 if len(points) < 65535 else 5125)
            material = dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                            metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1))
            if occlusion: material["occlusionTexture"] = dict(index=2)
            doc = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])],
                       nodes=[dict(mesh=0)],
                       meshes=[dict(primitives=[dict(material=0, attributes=attrs, indices=index)])],
                       materials=[material], textures=[dict(source=i) for i in range(3)],
                       images=[dict(uri=uri) for uri in maps], bufferViews=views, accessors=access)
            if self.bones:
                used = {k for v in verts for k, _ in v[5]}
                if used != set(range(len(self.bones))):
                    raise ValueError(f"{name} leaves a pivot without weight")
                joints = [tuple([k for k, _ in v[5]]+[0]*(4-len(v[5]))) for v in verts]
                weights = [tuple([w for _, w in v[5]]+[0.]*(4-len(v[5]))) for v in verts]
                attrs.update(JOINTS_0=put(joints, "VEC4", 5123), WEIGHTS_0=put(weights, "VEC4"))
                centres = [self.centres[k] for k in self.bones]
                inverse = [(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -x, -y, -z, 1) for x, y, z in centres]
                count = len(centres)
                doc["skins"] = [dict(skeleton=0, joints=list(range(count)),
                                     inverseBindMatrices=put(inverse, "MAT4"))]
                doc["nodes"] = [dict(translation=centres[0], children=list(range(1, count)))]
                doc["nodes"].extend(dict(translation=sub(p, centres[0])) for p in centres[1:])
                doc["nodes"].append(dict(mesh=0, skin=0))
                doc["scenes"][0]["nodes"].append(count)
            doc["buffers"] = [dict(byteLength=len(data),
                              uri="data:application/octet-stream;base64,"+b64encode(data).decode())]
            (folder/(name+".gltf")).write_text(json.dumps(doc, separators=(",", ":"))+"\n")
            recipe = (f"provider fixture\nprompt {self.prompt}\nseed 255\nscale {size:.9f}\n"
                      f"parts {components(points, tris)}\ntriangles {len(tris)}\n")
            if self.lod and not self.bones and len(tris) > 2*self.lod[0]:
                recipe += f"lod {self.lod[0]} {self.lod[1]}\n"
            (folder/(name+".recipe")).write_text(recipe+"cost 0\n")
            written.append((name, len(tris)))
        return written


def components(points, triangles):
    """Connected pieces after welding identical float32 positions."""
    unique, ids = {}, []
    for p in points:
        ids.append(unique.setdefault(p, len(unique)))
    labels = list(range(len(unique)))
    def root(k):
        while labels[k] != k:
            labels[k] = labels[labels[k]]
            k = labels[k]
        return k
    for a, b, c in triangles:
        r = root(ids[a])
        labels[root(ids[b])] = r
        labels[root(ids[c])] = r
    return len({root(k) for k in range(len(labels))})
