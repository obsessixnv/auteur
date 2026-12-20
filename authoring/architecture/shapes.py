"""Architectural solids. Local front is +Z. Positive Y is up."""

from dataclasses import dataclass, replace
from math import asin, atan2, cos, degrees, dist, hypot, pi, radians, sin, sqrt, tau
from random import Random

from .mesh import Surface
from .space import X, Y, Z, add, count, cross, dot, length, mul, scalar, sub, unit, vector


@dataclass(frozen=True)
class Cut:
    face: Surface
    rng: Random
    finish: bool
    stocks: dict | None = None

    def bed(self, name):
        if not self.stocks or name not in self.stocks:
            raise ValueError(f"unknown mortar material {name!r}")
        return replace(self.face, stock=self.stocks[name])

    def varied(self):
        return replace(self.face, shift=(self.rng.random(), self.rng.random()))


def _polygon(points):
    if not isinstance(points, (tuple, list)) or not 3 <= len(points) <= 256:
        raise ValueError("use a polygon with 3 to 256 points")
    p = [vector(v, 2) for v in points]
    if sum(x*y1-y*x1 for (x, y), (x1, y1) in zip(p, p[1:]+p[:1])) < 0:
        p.reverse()
    # Validating against every half-plane also catches self intersections.
    for i, (x, y) in enumerate(p):
        a, b = p[i-1]
        for j, (u, v) in enumerate(p):
            if (j != i and j != (i-1) % len(p) and
                    (x-a)*(v-b) - (y-b)*(u-a) < 1e-11):
                raise ValueError("expected a strictly convex polygon without repeated points")
    return p


def _trim(p, radius, rng, wear):
    """Cut each corner back independently to leave occasional broad spalls."""
    ring = []
    for i, (x, y) in enumerate(p):
        for other in (p[i-1], p[(i+1) % len(p)]):
            dx, dy = other[0] - x, other[1] - y
            size = radius
            if wear:
                size *= (1 - .55*wear) + wear*(rng.random() + 6*rng.random()**9)
            t = min(.38, size / hypot(dx, dy))
            ring.append((x + t*dx, y + t*dy))
    return ring


def _inset(p, radius):
    # Intersect adjacent inward-offset lines. Clamp only as much as needed
    # to keep every edge in the inset, even on a narrow keystone.
    edges = []
    for i, (x, y) in enumerate(p):
        dx, dy = x-p[i-1][0], y-p[i-1][1]
        d = hypot(dx, dy)
        edges.append((dx/d, dy/d, d))
    offsets = []
    for i, (a, b, _) in enumerate(edges):
        c, d, _ = edges[(i+1) % len(p)]
        k = 1/(1+a*c+b*d)
        offsets.append((-(b+d)*k, (a+c)*k))
    for i, (a, b, size) in enumerate(edges):
        x, y = offsets[i-1]
        u, v = offsets[i]
        reduction = a*(x-u) + b*(y-v)
        if reduction > 0:
            radius = min(radius, .8*size/reduction)
    return [(x+radius*a, y+radius*b) for (x, y), (a, b) in zip(p, offsets)], radius


def _return_strip(face, a, b, edge):
    """Join two rear corners to a chipped front along one straight side.

    Fan from the lower left until a steep notch would fold or flatten
    the next triangle. At that cut restart directly below the notch.
    Keep the bevel in step so both sides share the same welded edges.
    """
    base = edge[0][1]
    anchor = 0.
    for (t, low, high, _), (u, _, tip, _) in zip(edge, edge[1:]):
        # Signed double area in (fraction along edge, height above base).
        # Leave a quarter of the area of an individual vertical strip.
        height = high[2]-base[2]
        area = (u-anchor)*height - (t-anchor)*(tip[2]-base[2])
        if area < .25*(u-t)*height:
            face.facet([base, low, high])
            face.facet([a, low, base])
            base, anchor = low, t
        face.facet([base, tip, high])
    _, low, high, _ = edge[-1]
    face.facet([base, low, high])
    face.facet([a, low, base])
    face.facet([a, b, low])


def _erode(face, outer, inner, back, front, bevel, rng, wear):
    """Chip the visible arris and vary how far it breaks back into the return.

    The inset contour is convex before erosion. Pulling samples radially
    toward its centre preserves their angular order, so its cap is still a
    valid triangle fan even at a deep notch.
    """
    cx, cy = (sum(axis)/len(inner) for axis in zip(*inner))
    cuts = []
    sides = []
    for i, (x, y) in enumerate(outer):
        sides.append(len(cuts))
        j = (i+1) % len(inner)
        dx, dy = outer[j][0]-x, outer[j][1]-y
        steps = min(14, 1 + int(hypot(dx, dy)*wear/.11))
        for k in range(steps):
            t = (k + (rng.uniform(-.27, .27) if k else 0))/steps
            a, b = inner[i]
            qx = a + t*(inner[j][0]-a)
            qy = b + t*(inner[j][1]-b)
            px, py = x+dx*t, y+dy*t
            notch = wear*(.16 + .58*rng.random() + 3.2*rng.random()**7)
            bite = min(.32, bevel*notch/hypot(qx-cx, qy-cy))
            drop = min(.58*(front-back), bevel*(1-.5*wear+notch))
            cuts.append((t, (px, py, back+bevel), (px, py, front-drop),
                         (qx+(cx-qx)*bite, qy+(cy-qy)*bite, front)))
    rear = [(x, y, back) for x, y in inner]
    sides.append(len(cuts))
    for j, (first, end) in enumerate(zip(sides, sides[1:])):
        a, b = rear[j], rear[(j+1) % len(rear)]
        face.facet([(cx, cy, back), b, a])
        strip = cuts[first:end]
        strip.append((1., *cuts[end % len(cuts)][1:]))
        _return_strip(face, a, b, strip)
    for i, edge in enumerate(cuts):
        prev = cuts[i-1]
        face.facet([(cx, cy, front), prev[3], edge[3]])
        # A broken chamfer is no longer planar. Give each fracture its own
        # normal rather than smoothing over the missing material.
        face.facet([prev[2], edge[2], edge[3]])
        face.facet([prev[2], edge[3], prev[3]])


def _prism(face, p, back, front, bevel, rng, wear=0, clip=True):
    if bevel and clip:
        p = _trim(p, bevel, rng, wear)
    if bevel:
        inner, b = _inset(p, min((front-back)*.42, bevel))
        if wear >= .3 and b > .003 and b < (front-back)*.3:
            _erode(face, p, inner, back, front, b, rng, wear)
            return
        rings = [(inner, back), (p, back+b), (p, front-b), (inner, front)]
    else:
        rings = [(p, back), (p, front)]
    rows = [[(x, y, z) for x, y in path] for path, z in rings]
    face.facet(rows[0][::-1])
    face.facet(rows[-1])
    for low, high in zip(rows, rows[1:]):
        for i in range(len(p)):
            face.facet([low[i-1], low[i], high[i], high[i-1]])


def _rectangle(x, y, width, height):
    return [(x, y), (x+width, y), (x+width, y+height), (x, y+height)]


def panel(cut, points, depth, bevel=0, wear=0, clip=True):
    """Extrude a convex XY outline symmetrically in Z. Bevel all edges in metres."""
    p = _polygon(points)
    d = scalar(depth)/2
    b = scalar(bevel, 0)
    if type(clip) is not bool:
        raise ValueError("clip must be a boolean")
    _prism(cut.face, p, -d, d, b if cut.finish else 0, cut.rng, scalar(wear, 0, 1), clip)


def block(cut, size, bevel=0, wear=0):
    """A centred dressed block. Wear from 0 to 1 cuts back the corners."""
    w, h, d = vector(size, low=.001)
    panel(cut, _rectangle(-w/2, -h/2, w, h), d, bevel, wear)


def courses(cut, size, rows, columns, joint=.012, bevel=.015, wear=.4,
            variation=.18, recess=.008, omit=(), bed=None, flush=False, traffic=None,
            fracture=0, irregular=False, scour=0):
    """Fill a centred rectangle with staggered bonded stone. Omit [row, column] pairs."""
    w, h, d = vector(size, low=.001)
    count(rows, 1, 128)
    count(columns, 1, 128)
    scalar(variation, 0, .45)
    scalar(fracture, 0, 1)
    scalar(scour, 0, min(.025, .2*d, .08*(h/rows)))
    if type(irregular) is not bool:
        raise ValueError("irregular must be a boolean")
    scalar(recess, 0, d*.5)
    scalar(bevel, 0, d*.5)
    scalar(wear, 0, 1)
    scalar(joint, .0001, .2*min(w/columns, h/rows))
    holes = set()
    for pair in omit:
        row, col = vector(pair, 2)
        count(row, 0, rows-1)
        holes.add((row, count(col, 0, columns-1+row%2)))
    if type(flush) is not bool or flush and bed is None:
        raise ValueError("flush needs a mortar bed")
    if cut.face.stock.spec.kind == "flagstone":
        from .paving import lay, passages
        lines = passages(traffic, w, h)
        if cut.finish:
            return lay(cut, size, rows, columns, joint, bevel, wear, variation,
                       recess, holes, bed, flush, lines, fracture, irregular, scour)
    elif scour:
        raise ValueError("scour needs a flagstone material")
    elif irregular:
        raise ValueError("irregular needs a flagstone material")
    elif fracture:
        raise ValueError("fracture needs a flagstone material")
    elif traffic is not None:
        raise ValueError("traffic needs a flagstone material")
    if not cut.finish and not holes:
        block(cut, size)
        return
    if bed is not None:
        inset = min(d*.22, .1*w, .1*h, max(joint*.72, bevel*.54))
        top = d*.5 - min(.82*d, recess + inset)
        edge = 0. if flush else inset
        _prism(cut.bed(bed), _rectangle(-w/2+edge, -h/2+edge, w-2*edge, h-2*edge),
               -d*.5+inset*.5, top, 0, cut.rng)
    rng = cut.rng
    for j in range(rows):
        bottom = h*(j/rows-.5) + joint*.5
        weights = [rng.uniform(1-variation, 1+variation) for _ in range(columns + j%2)]
        if j%2:
            weights[0] *= .5
            weights[-1] *= .5
        scale = w/sum(weights)
        x = -w/2
        for i, weight in enumerate(weights):
            width = scale*weight
            section = _rectangle(x+joint*.5, bottom, width-joint, h/rows-joint)
            x += width
            if (j, i) in holes:
                continue
            z = d*.5 - rng.random()*recess
            b = bevel*rng.uniform(1-.60*wear, 1+.46*wear) if cut.finish else 0
            _prism(cut.varied(), section, -d*.5, z, b, rng, wear)


def _arch(span, rise, offset, side, t):
    # The two circular centres are mirrored about X=0. Recompute the angle
    # at each concentric radius to meet the opposing arc exactly at the apex.
    a = span*.5
    centre = (a*a - rise*rise)/(2*a)
    r = a - centre + offset
    angle = t*atan2(sqrt(r*r - centre*centre), -centre)
    return side*(centre + r*cos(angle)), r*sin(angle)


def _opening(span, rise, offset, segments):
    scalar(span, .01)
    scalar(rise, span*.5, 2*span)
    scalar(offset, 0)
    count(segments, 2, 128)


def arch_station(frame, settings, index, copies):
    """Align the local +Y of each ornament with the outward radius."""
    def sample(span, rise, offset=0):
        _opening(span, rise, offset, 2)
        u = (index+.5)/copies
        side = -1 if u < .5 else 1
        x, y = _arch(span, rise, offset, side, 1-abs(2*u-1))
        centre = side*((span*.5)**2 - rise**2)/span
        rotate = degrees(atan2(centre-x, y))
        return frame.local((x, y, 0), (0, 0, rotate))
    if copies%2:
        raise ValueError("use an even count for paired arch ornaments")
    return sample(**settings)


def arch(cut, span, rise, thickness, depth, stones=9, offset=0, joint=.01,
         bevel=.014, wear=.3, key=0):
    """Two arcs of fitted voussoirs. Origin at the spring. Stones counts each half."""
    _opening(span, rise, offset, stones)
    scalar(thickness)
    scalar(depth)
    scalar(joint, .0001, span*.24/stones)
    scalar(bevel, 0, depth*.45)
    scalar(wear, 0, 1)
    scalar(key, 0)
    gap = joint/(rise*2) if cut.finish else 0.
    for side in (-1, 1):
        for i in range(stones):
            lo = i/stones + gap
            hi = (i+1)/stones - gap
            outer = offset + thickness + (key if i == stones-1 and cut.finish else 0)
            p = _polygon([_arch(span, rise, r, side, t)
                          for r, t in ((offset, lo), (outer, lo), (outer, hi), (offset, hi))])
            front = depth*.5
            if cut.finish:
                front += (outer-offset-thickness)*.42 + cut.rng.uniform(-1, 1)*bevel*wear
            _prism(cut.varied(), p, -depth*.5, front, bevel if cut.finish else 0, cut.rng, wear)


def haunch(cut, span, rise, width, depth, offset=0, stones=9, joint=.008, bevel=.008, wear=.3):
    """Fill the two spandrels outside an arch to its crown. Width spans both sides."""
    _opening(span, rise, offset, stones)
    scalar(width, span + offset*2 + .01)
    scalar(depth)
    scalar(joint, 0, span*.15/stones)
    if not cut.finish:
        joint = 0
    scalar(bevel, 0, depth*.45)
    scalar(wear, 0, 1)
    for side in (-1, 1):
        for i in range(stones):
            x0, y0 = _arch(span, rise, offset, side, i/stones)
            x1, y1 = _arch(span, rise, offset, side, (i+1)/stones)
            margin = min(.5*joint, .2*(y1-y0))
            dx = (x1-x0)*margin/(y1-y0)
            edge = side*(width-joint)*.5
            p = _polygon([(x0+dx, y0+margin), (edge, y0+margin),
                          (edge, y1-margin), (x1-dx, y1-margin)])
            _prism(cut.varied(), p, -depth*.5, depth*.5,
                   bevel if cut.finish else 0, cut.rng, wear)


def _curve(points, steps):
    """Subdivide joined cubic Bezier segments, sharing each anchor exactly."""
    if len(points) < 4 or (len(points)-1) % 3:
        raise ValueError("cubic paths need an initial point and three more per segment")
    result = [points[0]]
    for i in range(0, len(points)-1, 3):
        a, b, c, d = points[i:i+4]
        for j in range(1, steps+1):
            t, u = j/steps, 1-j/steps
            result.append(add(add(mul(a, u**3), mul(b, 3*t*u*u)),
                              add(mul(c, 3*t*t*u), mul(d, t**3))))
    return result


def _sweep(face, path, profile, closed, round_section, end_scale=1.):
    # A transported frame avoids twisting the section where a rail turns.
    # An XY path keeps +Z as the second section axis.
    n, m = len(path), len(profile)
    if closed and path[-1] == path[0]:
        path = path[:-1]
        n -= 1
    if n < (3 if closed else 2):
        raise ValueError("insufficient points on rail")
    edges = [sub(q, p) for p, q in zip(path, path[1:]+(path[:1] if closed else []))]
    tangents = list(map(unit, edges))
    direction = Z if abs(dot(Z, tangents[0])) < .95 else Y
    rings, normals, distances = [], [], [0.]
    for edge in edges:
        distances.append(distances[-1] + length(edge))
    scales = [1 + (end_scale-1)*d/distances[-1] for d in distances]
    slope = (end_scale-1)*hypot(*profile[0])/distances[-1]
    for i, p in enumerate(path):
        before = tangents[i-1] if i or closed else tangents[0]
        after = tangents[i] if i < len(tangents) else tangents[-1]
        tangent = unit(add(before, after))
        if abs(dot(tangent, direction)) > .999:
            direction = X if abs(tangent[0]) < .9 else Y
        right = unit(cross(tangent, direction))
        direction = cross(right, tangent)
        miter = 1 / max(.35, dot(tangent, before)) if abs(direction[2]) > .999999 else 1
        radial = [add(mul(right, miter*a), mul(direction, b)) for a, b in profile]
        rings.append([add(p, mul(v, scales[i])) for v in radial])
        if round_section:
            normals.append([unit(sub(unit(add(mul(right, a), mul(direction, b))), mul(tangent, slope)))
                            for a, b in profile])
    if not closed:
        face.facet(rings[0])
        face.facet(rings[-1][::-1])
    along = 0.
    for i, edge in enumerate(edges):
        k, end = (i+1)%n, along+length(edge)
        around = 0.
        for j in range(m):
            l = (j+1)%m
            finish = around + dist(profile[j], profile[l])
            ns = None
            if round_section:
                ns = [normals[i][j], normals[k][j], normals[k][l], normals[i][l]]
            face.facet([rings[i][j], rings[k][j], rings[k][l], rings[i][l]], ns,
                       [(along, -around*scales[i]), (end, -around*scales[k]),
                        (end, -finish*scales[k]), (along, -finish*scales[i])])
            around = finish
        along = end


def rail(cut, path, radius=None, sides=8, profile=None, closed=False, cubic=0, end_radius=None):
    """Sweep a round rod or a convex [right, front] section along a polyline or cubics."""
    if len(path) > 1024:
        raise ValueError("rail exceeds 1024 points")
    points = [vector(v) for v in path]
    if type(closed) is not bool:
        raise ValueError("closed must be a boolean")
    count(cubic, 0, 64)
    if cubic:
        points = _curve(points, cubic)
    if (profile is None) == (radius is None):
        raise ValueError("specify radius or profile on a rail")
    if profile is not None:
        section = _polygon(profile)
    else:
        count(sides, 3, 64)
        radius = scalar(radius)
        section = [(radius*cos(tau*j/sides), radius*sin(tau*j/sides)) for j in range(sides)]
    if len(points)*len(section) > 120_000:
        raise ValueError("reduce the rail sampling")
    if end_radius is not None and (closed or profile is not None):
        raise ValueError("only open round rails accept end_radius")
    scale = scalar(end_radius)/radius if end_radius is not None else 1.
    _sweep(cut.face, points, section, closed, profile is None, scale)


def arch_rail(cut, span, rise, offset=0, segments=24, radius=None, sides=8, profile=None):
    """Carry one continuous moulding along both sides of a pointed or round opening."""
    _opening(span, rise, offset, segments)
    path = [(*_arch(span, rise, offset, -1, i/segments), 0.) for i in range(segments+1)]
    path.extend([(-x, y, 0.) for x, y, _ in path[-2::-1]])
    rail(cut, path, radius, sides, profile)


def rim(cut, orbit, radius=None, sides=8, profile=None, segments=32, start=0, sweep=360):
    """A closed hoop or an open arc in XY. Angles in degrees from +X toward +Y."""
    scalar(orbit)
    scalar(start, -360, 360)
    scalar(sweep, 1, 360)
    count(segments, 3, 512)
    closed = sweep == 360
    path = []
    for i in range(segments + (not closed)):
        a = radians(start + sweep*i/segments)
        path.append((orbit*cos(a), orbit*sin(a), 0.))
    rail(cut, path, radius, sides, profile, closed)


def ring(cut, inner, width, depth, stones, joint=.01, bevel=.012, wear=.28,
         start=0, sweep=360, omit=()):
    """Radial stones or cast segments in the XY plane. Joint is a width in metres."""
    scalar(inner, .01)
    scalar(width)
    scalar(depth)
    count(stones, 3, 512)
    scalar(start, -360, 360)
    scalar(sweep, 1, 360)
    step = radians(sweep)/stones
    scalar(joint, .0001, .48*inner*step)
    scalar(bevel, 0, depth*.42)
    scalar(wear, 0, 1)
    omitted = {count(i, 0, stones-1) for i in omit}
    if not cut.finish and not omitted:
        r, h = width*.5, depth*.5
        rim(cut, inner+r, profile=[(-r,-h), (r,-h), (r,h), (-r,h)],
            segments=stones, start=start, sweep=sweep)
        return
    for i in range(stones):
        if i in omitted:
            continue
        centre = radians(start)+(i+.5)*step
        p = []
        # Offset each radial edge by half the physical joint width.
        for r, sign in ((inner,-1), (inner+width,-1), (inner+width,1), (inner,1)):
            a = centre + sign*(step*.5-asin(joint*.5/r))
            p.append((r*cos(a), r*sin(a)))
        _prism(cut.varied(), p, -depth*.5, depth*.5, bevel if cut.finish else 0,
               cut.rng, wear)


def foil(cut, outer, lobes, radius=None, sides=8, profile=None, segments=10, aspect=.91):
    """Cusped openwork. Adjacent circular lobes intersect on their shared bisector."""
    scalar(outer)
    count(lobes, 3, 24)
    count(segments, 4, 32)
    scalar(aspect, .5, .99)
    h = pi/lobes
    r = outer/(1 + aspect/sin(h))
    off = outer-r
    q = off*cos(h) + sqrt(r*r - (off*sin(h))**2)
    end_angle = atan2(q*sin(h), q*cos(h)-off)
    path = []
    for i in range(lobes):
        a = tau*i/lobes + pi/2
        for j in range(segments):
            t = a + end_angle*(2*j/segments-1)
            path.append((off*cos(a)+r*cos(t), off*sin(a)+r*sin(t), 0.))
    rail(cut, path, radius, sides, profile, True)

def lathe(cut, profile, sides=24, flutes=0, groove=0, smooth=True, turns=None):
    """Turn [radius, height] around Y. Optional turns fixes whole UV repeats along every ring."""
    if not 2 <= len(profile) <= 128:
        raise ValueError("use 2 to 128 lathe stations")
    count(sides, 3, 512)
    count(flutes, 0, sides//3)
    scalar(groove, 0, .35)
    repeats = count(turns, 1, 512)*cut.face.stock.spec.span if turns is not None else None
    if type(smooth) is not bool:
        raise ValueError("smooth must be a boolean")
    levels = [vector(v, 2) for v in profile]
    if any(r < 0 or r == 0 and i not in (0, len(levels)-1) for i, (r, _) in enumerate(levels)):
        raise ValueError("only the top or bottom radius may be zero")
    if len(levels) == 2 and levels[0][0] == levels[1][0] == 0:
        raise ValueError("a lathe needs at least one positive radius")
    start = [tau*i/sides for i in range(sides)]
    ring = []
    for a in start:
        r = 1 - groove*(.5+.5*cos(flutes*a)) if flutes and cut.finish else 1
        ring.append((r*cos(a), 0., -r*sin(a)))
    rows = [[(r*x, y, r*z) for x, _, z in ring] for r, y in levels]
    for end in (0, -1):
        radius, height = levels[end]
        if radius == 0:
            continue
        if flutes:
            for j in range(sides):
                cap = [(0., height, 0.), rows[end][j-1], rows[end][j]]
                cut.face.facet(cap if end else cap[::-1])
        else:
            cut.face.facet(rows[end] if end else rows[end][::-1])
    v = 0.
    for i, ((a, y), (b, h)) in enumerate(zip(levels, levels[1:])):
        height = hypot(b-a, h-y)
        if height < .00001:
            raise ValueError("the lathe profile repeats a station")
        u = angle = 0.
        taper = (b-a)/height
        normals = []
        if smooth:
            for j in range(sides):
                around = sub(ring[(j+1)%sides], ring[j-1])
                vertical = sub(rows[i+1][j], rows[i][j])
                normals.append(unit(cross(around, vertical)))
        for j in range(sides):
            k = (j+1)%sides
            width = dist(ring[j], ring[k])
            stop = u + width * (a+b)/2
            row = [rows[i][j], rows[i][k], rows[i+1][k], rows[i+1][j]]
            if repeats is not None:
                # Continuous grain through shoulders, at the cost of stretching
                # where radii differ. U at the seam differs by a whole tile count.
                left, right = repeats*j/sides, repeats*(j+1)/sides
                uv = [(left, -v), (right, -v), (right, -v-height), (left, -v-height)]
            elif abs(taper) > 1e-6:
                # Develop a cone sector in the UV chart. Equal apparent band
                # widths would stretch a pattern at a narrow finial or pole.
                end_angle = angle+2*asin(.5*width*taper)
                uv = [(r*sin(t)/taper, (a-r*cos(t))/taper - v)
                      for r, t in ((a, angle), (a, end_angle), (b, end_angle), (b, angle))]
                angle = end_angle
            else:
                uv = [(u, -v), (stop, -v), (stop, -v-height), (u, -v-height)]
            ns = [normals[j], normals[k], normals[k], normals[j]] if smooth else None
            if a == 0 or b == 0:
                pole = 0 if a == 0 else 2
                row.pop(pole+1)
                uv.pop(pole+1)
                if repeats is not None:
                    uv[pole] = ((left+right)/2, uv[pole][1])
                if smooth:
                    ns.pop(pole+1)
                    ns[pole] = unit(add(normals[j], normals[k]))
            cut.face.facet(row, ns, uv)
            u = stop
        v += height


def orb(cut, radius, height=None, segments=32, latitudes=16, half=False):
    """A smooth ellipsoid, or an upper dome with a flat base. Height is its Y radius."""
    scalar(radius)
    height = radius if height is None else scalar(height)
    count(segments, 6, 256)
    count(latitudes, 3, 128)
    if type(half) is not bool:
        raise ValueError("half must be a boolean")
    rows = []
    min_angle = 0 if half else -pi/2
    distance = 0.
    previous = None
    for i in range(latitudes+1):
        a = min_angle + (pi/2-min_angle)*i/latitudes
        r = 0. if i == latitudes or (not half and i == 0) else cos(a)
        y = sin(a)
        if previous is not None:
            distance += dist((r*radius, y*height), previous)
        previous = r*radius, y*height
        row = []
        for j in range(segments):
            theta = tau*j/segments + pi/2
            x, z = r*cos(theta), -r*sin(theta)
            row.append(((radius*x, height*y, radius*z), unit((x/radius, y/height, z/radius))))
        rows.append((row, distance))
    if half:
        cut.face.facet([p for p, _ in rows[0][0]][::-1])
    for i, ((a, v), (b, w)) in enumerate(zip(rows, rows[1:])):
        for j in range(segments):
            k = (j+1)%segments
            u, end = radius*tau*j/segments, radius*tau*(j+1)/segments
            corners = [a[j], a[k], b[k], b[j]]
            uv = [(u,-v), (end,-v), (end,-w), (u,-w)]
            if (i == 0 and not half) or i+1 == latitudes:
                pole = 0 if i == 0 else 2
                corners.pop(pole+1)
                uv.pop(pole+1)
                uv[pole] = ((u+end)/2, uv[pole][1])
            points, normals = zip(*corners)
            cut.face.facet(points, normals, uv)


def blade(cut, profile, keel=.035, curl=0):
    """A raised, folded blade. Specify [half width, height] stations from base to tip."""
    scalar(keel)
    scalar(curl, -10, 10)
    if not 2 <= len(profile) <= 64:
        raise ValueError("use 2 to 64 blade stations")
    levels = [vector(v, 2) for v in profile]
    span = levels[-1][1] - levels[0][1]
    widest = max(w for w, _ in levels)
    if min(w for w, _ in levels) <= 0 or span <= 0:
        raise ValueError("blade stations need positive widths and increasing heights")
    rows = []
    for w, y in levels:
        z = curl*((y-levels[0][1])/span)**2
        k = keel*w/widest
        rows.append([(-w,y,z), (0.,y,z+k), (w,y,z), (0.,y,z-k*.44)])
    cut.face.facet(rows[0][::-1])
    cut.face.facet(rows[-1])
    for low, high in zip(rows, rows[1:]):
        if high[0][1] <= low[0][1]:
            raise ValueError("blade heights must increase")
        for j in range(4):
            cut.face.facet([low[j-1], low[j], high[j], high[j-1]])


OPERATORS = {fn.__name__: fn for fn in (
    block, panel, courses, arch, haunch, rail, arch_rail, rim, ring, foil, lathe, orb, blade)}
