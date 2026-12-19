"""Plate defences shared by the outfits: cannons, joint cups, shoulder shells.

A cup over an elbow or knee is fixed to the lower bone, as the point of the
elbow and the kneecap are. It turns about the hinge with that bone and the
plate above it stays on the upper bone, so a bent joint opens onto the mail
of the arming clothes and never onto nothing.
"""
from math import cos, sin, pi, tau, sqrt, exp

from .mesh import X, Y, Z, add, sub, mul, dot, cross, mix, lin, clamp, smooth, spow, unit, along, curve
from . import kit


class Limb:
    """Cylindrical coordinates on one arm or leg in the bind. Angle zero is
    the rear, a quarter turn the outside and a half turn the front."""
    def __init__(self, body, kind, side):
        self.body, self.arm, self.side = body, kind == "arm", side
        self.cx = side*(body.sx if self.arm else body.hx)
        self.top = body.shoulder if self.arm else body.hip
        first = (7 if side > 0 else 4) if self.arm else (13 if side > 0 else 10)
        self.slots = (first, first+1, first+2)
        self.hinge = (body.shoulder-body.elbow) if self.arm else (body.hip-body.knee)

    def radii(self, d):
        if self.arm:
            rx, rz = self.body.arm(d)
            return rx, rz, 0.
        return self.body.leg(d)

    def at(self, d, a, grow=0.):
        rx, rz, back = self.radii(d)
        return (self.cx+self.side*(rx+grow)*sin(a), self.top-d, back+(rz+grow)*cos(a))

    def axis(self, d):
        return (self.cx, self.top-d, self.radii(d)[2])

    def joint(self):
        return self.axis(self.hinge)


def joint(part, limb, material, shrink=.93, **more):
    """The body inside an elbow or knee, as a ball fixed to the bone below.

    Linear blending thins a bent sleeve on the outside of the hinge. The
    ball is round about the hinge axis, so it fills the bend at any angle
    and stays inside the sleeve of a straight limb.
    """
    rx, rz, _ = limb.radii(limb.hinge)
    return kit.orb(part, material, limb.joint(), rz*shrink, rx*shrink, X, **more)


def cannon(part, limb, material, d0, d1, grow, *, a0=-pi/2, a1=3*pi/2, rows=10, sides=30, shape=None,
           top=None, low=None, roll="v0v1", thick=.0026, bead=.003, inner=None, edge=None, ease=None):
    """A plate wrapped around a limb between two distances from its top joint.
    top and low may give the border distance for each angle."""
    whole = a1-a0 > tau-1e-6
    grid = []
    for v in lin(rows):
        s = ease(v) if ease else v
        row = []
        for t in lin(sides+1):
            a = mix(a0, a1, t)
            hi, lo = (top(a) if top else d0), (low(a) if low else d1)
            d = mix(lo, hi, s)
            g = grow(d, a) if callable(grow) else grow
            p = limb.at(d, a, g)
            row.append(shape(p, a, d) if shape else p)
        grid.append(row)
    return kit.plate(part, material, grid, wrap=whole, roll=roll, thick=thick, bead=bead, inner=inner,
                     flip=kit.facing(grid, limb.axis((d0+d1)/2)), edge=edge)


def cup(part, material, centre, side, front, radii, *, reach=1.12, rows=9, sides=28, keel=.006,
        spread=.12, point=0., thick=.0028, bead=.0032, edge=None, flute=0):
    """A bowl over a hinge. front is -1 for a knee and +1 for an elbow, whose
    point looks to the rear. radii are across, along the limb and deep."""
    rx, ry, rz = radii
    grid = []
    for v in lin(rows):
        row = []
        for t in lin(sides+1):
            psi = t*tau
            limit = reach*(1+spread*cos(2*psi))
            th = limit*(1-v)
            x, y = rx*sin(th)*cos(psi), ry*sin(th)*sin(psi)
            depth = rz*cos(th)+keel*exp(-(x/.012)**2)*(.35+.65*smooth(th, limit, limit*.3))
            depth += point*exp(-(th/.42)**2)
            if flute:
                depth += .0016*cos(flute*psi)*smooth(th, .2, .6)*smooth(th, limit, limit*.8)
            row.append(add(centre, (side*x, y, front*depth)))
        grid.append(row)
    chart = kit.plate(part, material, grid, wrap=True, roll="v0", free="v0", thick=thick, bead=bead,
                      flip=kit.facing(grid, centre), edge=edge)
    return chart


def wing(part, material, centre, side, radius, *, lobes=9, dome=.012, ripple=.0022, scallop=.05,
         rows=7, sides=45, thick=.0024, bead=.0026, turn=0., oval=1., edge=None):
    """A fluted fan on the outside of a hinge. It lies across the hinge axis,
    so it keeps its place however far the joint bends."""
    grid = []
    for v in lin(rows):
        row = []
        for t in lin(sides+1):
            psi = t*tau
            r = radius*(1-v)*(1+scallop*cos(lobes*psi)*smooth(1-v, .35, 1.))
            out = dome*(1-(1-v)**2)+ripple*cos(lobes*psi)*smooth(1-v, .12, .7)*(1-v)
            row.append(add(centre, (side*out, r*sin(psi+turn)*oval, r*cos(psi+turn))))
        grid.append(row)
    return kit.plate(part, material, grid, wrap=True, roll="v0", free="v0", thick=thick, bead=bead,
                     flip=kit.facing(grid, add(centre, (-side*.05, 0, 0))), edge=edge)


def ball(centre, side):
    """Latitude and longitude about a shoulder. Longitude zero is the rear,
    a quarter turn the outside and a half turn the front."""
    def point(lat, lon, r):
        return (centre[0]+side*r*cos(lat)*sin(lon), centre[1]+r*sin(lat), centre[2]+r*cos(lat)*cos(lon))
    return point


def shell(part, material, point, lat0, lat1, lon0, lon1, radius, *, rows=10, sides=30, centre,
          roll="v0", thick=.0028, bead=.0032, inner=None, edge=None, free=None):
    """Part of a ball. Every limit may be a function of the other coordinate."""
    grid = []
    value = lambda f, x: f(x) if callable(f) else f
    for v in lin(rows):
        row = []
        for t in lin(sides+1):
            lon = mix(value(lon0, v), value(lon1, v), t)
            lat = mix(value(lat0, lon), value(lat1, lon), v)
            r = radius(lat, lon) if callable(radius) else radius
            row.append(point(lat, lon, r))
        grid.append(row)
    return kit.plate(part, material, grid, roll=roll, thick=thick, bead=bead, inner=inner, edge=edge,
                     flip=kit.facing(grid, centre), free=free)


def hinge(part, material, chart, u, v, *, length=.02, r=.0028, upright=True):
    """A barrel hinge laid on a surface at chart fractions."""
    p, n = chart.at(u, v)
    q, _ = chart.at(u, min(1., v+.02)) if upright else chart.at(min(1., u+.02), v)
    aim = unit(sub(q, p), Y)
    path = [along(along(p, n, r*.7), aim, (k/3-.5)*length) for k in range(4)]
    kit.tube(part, material, path, r, 7, right=n, cap=True, density=1.3)
    for k in (-1, 1):
        s = cross(aim, n)
        kit.block(part, material, along(along(p, n, .0006), s, k*.0062), (.009, .0014, length*.8),
                  (s, n, aim), .0005)


def torso_point(knots, power=.86, shape=None):
    def point(a, y):
        w, f, bk = curve(knots, y)
        depth = bk if cos(a) >= 0 else f
        p = (w*spow(sin(a), power), y, depth*spow(cos(a), power))
        return shape(p, a, y) if shape else p
    return point


def sleeve(part, limb, material, stations, *, sides=18, skin=None, shape=None, free="", inside=False):
    """A tube through (distance, growth) stations on a limb, lowest first."""
    rows = []
    for d, g in stations:
        row = []
        for t in lin(sides+1):
            a = t*tau
            p = limb.at(d, a, g)
            row.append(shape(p, a, d) if shape else p)
        rows.append(row)
    flip = kit.facing(rows, limb.axis(stations[len(stations)//2][0])) != inside
    return part.grid(rows, material, skin=skin, wrap=True, flip=flip, free=free)
