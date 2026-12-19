"""Surface tools for The Sable Orchard. Pattern dimensions are millimetres.

The seam origin of a closed loft is at the back. V follows the under-to-over
order of its cross sections. Cloth and rigid pieces share this convention,
so an engraved seam can be followed by piping or by a row of actual rivets.
"""
import importlib.util
from math import cos, sin, sqrt, hypot, pi, tau
from pathlib import Path

# Only the engine's low-level chart, vector and glTF machinery is needed.
LIB = Path(__file__).resolve().parents[3] / "authoring"
_spec = importlib.util.spec_from_file_location("auteur_chart", LIB / "wardrobe/mesh.py")
mesh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mesh)
X, Y, Z, O, I = mesh.X, mesh.Y, mesh.Z, mesh.ORIGIN, mesh.IDENTITY
add, sub, mul, along, lerp, unit, dot, cross = (mesh.add, mesh.sub, mesh.mul, mesh.along,
                                              mesh.lerp, mesh.unit, mesh.dot, mesh.cross)
smooth, pulse, lin, mix, curve, spline = mesh.smooth, mesh.pulse, mesh.lin, mesh.mix, mesh.curve, mesh.spline
frame, rot, rx, ry, rz, compose = mesh.frame, mesh.rotate, mesh.around_x, mesh.around_y, mesh.around_z, mesh.compose


def locus(start, end, samples):
    return [mix(start, end, t) for t in lin(samples)]


def arc(points, count):
    return [spline(points, t) for t in lin(count)]


def ring(a, xr, zr, power=1.):
    return mesh.spow(sin(a), power)*xr, -mesh.spow(cos(a), power)*zr


def angles(n):
    return locus(-pi, pi, n+1)


def contact(chart, u, v, lift=0.):
    """Point and outward normal on a chart, in bind millimetres."""
    p, normal = chart.at(u, v)
    return along(mul(p, 1000), normal, lift), normal


def pair(i, j, t):
    return [(i, 1-t), (j, t)]


class Form:
    """Pattern on a single rigid mount, or one region of a weighted mesh."""
    def __init__(self, part, center=O, basis=I, skin=None, scale=1.):
        self.part, self.center, self.basis = part, center, basis
        self.skin, self.scale = skin, scale

    def turn(self, offset, basis=I):
        return Form(self.part, self.at(offset), compose(self.basis, basis), self.skin, self.scale)

    def at(self, point):
        return along(self.center, rot(self.basis, point), self.scale)

    def _skin(self, p):
        d = sub(mul(p, 1000), self.center)
        return self.skin(tuple(dot(axis, d)/self.scale for axis in self.basis))

    def sheet(self, rows, material, *, caps="", **kw):
        """One chart. Row and column closure are optional, caps need closed rows."""
        rows = [[mul(self.at(p), .001) for p in row] for row in rows]
        skin = self._skin if callable(self.skin) else self.skin
        chart = self.part.grid(rows, material, skin=skin, **kw)
        for end, row in (("l", rows[0]), ("h", rows[-1])):
            if end in caps:
                self.part.fan(row[:-1], material, flip=end == "h", skin=skin, density=.32)
        return chart

    def loft(self, mat, sections, n=20, *, warp=None, power=1., caps="", span=None, **kw):
        """Cross sections in increasing Y, given as Y, X radius, Z radius, optional X, Z."""
        theta = angles(n) if span is None else locus(*span, n+1)
        rows = []
        for j, section in enumerate(sections):
            y, w, d, x, z = (*section, 0., 0.)[:5]
            row = []
            for a in theta:
                dx, dz = ring(a, w, d, power)
                p = (x+dx, y, z+dz)
                if warp:
                    p = warp(p, a, j/(len(sections)-1))
                row.append(p)
            rows.append(row)
        return self.sheet(rows, mat, flip=True, wrap=span is None, caps=caps, **kw)

    def bead(self, mat, pos, size, n=12, steps=6, basis=I, **kw):
        """Ellipsoidal raised metalwork or a knot in a strap."""
        x, y, z = size
        rings = [(y*sin(a), x*cos(a), z*cos(a)) for a in locus(-pi/2, pi/2, steps+1)]
        return self.turn(pos, basis).loft(mat, rings, n, **kw)

    def pipe(self, mat, path, r=1., n=8, *, steps=None, loop=False, guide=X, caps="", **kw):
        """Sweep around a space curve. Path entries may set one or both section radii."""
        if steps:
            path = arc(path, steps)
        if loop and path[0] != path[-1]:
            path = [*path, path[0]]
        rows, first = [], guide
        for k, knot in enumerate(path):
            before = path[k-1] if k else (path[-2] if loop else knot)
            after = path[k+1] if k+1 < len(path) else (path[1] if loop else knot)
            axis = unit(sub(after, before))
            if loop:
                guide = first
            guide, _, second = frame(axis, guide)
            w = max(0., knot[3]) if len(knot) > 3 else r
            d = max(0., knot[4]) if len(knot) > 4 else w
            rows.append([along(along(knot, guide, w*sin(a)), second, -d*cos(a)) for a in angles(n)])
        return self.sheet(rows, mat, flip=True, wrap=True, loop=loop, caps=caps, **kw)

    def trim(self, chart, mat, *, v=0., u=None, r=2., lift=0., n=6, samples=None,
             interval=(0., 1.), **kw):
        """Raised wire on a line of a chart. Return to this form's local axes first."""
        if u is None:
            ts = chart.us if samples is None else locus(*interval, samples)
            uv = [(t, v) for t in ts]
        else:
            ts = chart.vs if samples is None else locus(*interval, samples)
            uv = [(u, t) for t in ts]
        points = [self.place(chart, a, b, lift)[0] for a, b in uv]
        closed = u is None and interval == (0., 1.) and chart.wrap
        if closed:
            points[-1] = points[0]
        return self.pipe(mat, points, r, n, loop=closed, guide=Y if u is None else X, **kw)

    def place(self, chart, u, v, lift=0.):
        p, normal = contact(chart, u, v, lift*self.scale)
        delta = sub(p, self.center)
        return (tuple(dot(t, delta)/self.scale for t in self.basis),
                tuple(dot(t, normal) for t in self.basis))

    def lining(self, chart, mat, *, density=.5):
        """Draw the reverse of an open loft with a separate dark finish."""
        rows = [chart.points[j*chart.cols:(j+1)*chart.cols] for j in range(chart.rows)]
        skin = self._skin if callable(self.skin) else self.skin
        return self.part.grid(rows, mat, wrap=chart.wrap, skin=skin, density=density)

    def pin(self, chart, mat, u, v, r=4., n=8, lift=0.):
        p, normal = self.place(chart, u, v, lift)
        return self.turn(p, frame(normal)).loft(
            mat, [(-.4*r, r, r), (.16*r, r, r), (.58*r, .72*r, .72*r), (.78*r, 0., 0.)],
            n, density=.65)


def band(form, mat, y, x, z, width, n=20, *, shift=(0., 0.), flare=0., lip=2., **kw):
    """An edge-turned strap around a limb."""
    a, b = shift
    return form.loft(mat, [(y-width/2, x-lip, z-lip, a, b),
                           (y-width/2+lip, x, z, a, b),
                           (y+width/2-lip, x+flare, z+flare, a, b),
                           (y+width/2, x-lip+flare, z-lip+flare, a, b)],
                     n, free="v0 v1", **kw)


def hoop(form, mat, pos, size, wire, normal=Z, guide=X, n=24, k=8, **kw):
    """A closed elliptical ring in a plane given by its normal."""
    w, h = size
    tangent, _, vertical = frame(normal, guide)
    path = [along(along(pos, tangent, w*cos(a)), vertical, h*sin(a)) for a in angles(n)]
    path[-1] = path[0]
    return form.pipe(mat, path, wire, k, loop=True, guide=normal, **kw)
