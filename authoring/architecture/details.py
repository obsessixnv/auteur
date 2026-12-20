"""Short runs of ironwork, growth and fallen material on local architectural surfaces."""

from dataclasses import replace
from math import asinh, ceil, cos, cosh, hypot, sin, sinh, tau

from .shapes import _arch, _curve, _prism, blade, rail
from .space import Z, Frame, add, count, cross, dot, fields, label, length, mul, scalar, sub, unit, vector


def chain(cut, span, sag, links, gauge, sides=6):
    """Hang alternating oval links on a catenary between (-span/2,0,0) and (+span/2,0,0)."""
    scalar(span, .03)
    scalar(sag, .001*span, span*.75)
    count(links, 3, 128)
    count(sides, 4, 12)
    # Solve sag = a*(cosh(span/(2*a)) - 1), then invert arc length.
    lo, hi = .00001, 4.
    for _ in range(40):
        t = (lo+hi)/2
        if (cosh(t)-1)/t > sag*2/span:
            hi = t
        else:
            lo = t
    a = span/(2*t)
    pitch = 2*a*sinh(t)/links
    scalar(gauge, .0005, pitch*.125)
    local = cut.face.frame
    for i in range(links):
        along = (i+.5-links*.5)*pitch
        u = asinh(along/a)
        p = (a*u, a*(cosh(u)-cosh(t)), 0.)
        x = unit((1., sinh(u), 0.))
        y = Z if i%2 else cross(Z, x)
        frame = Frame(local.point(p), local.turn(x), local.turn(y), local.turn(cross(x, y)))
        face = replace(cut.varied(), frame=frame)
        path = [((pitch*.5+1.35*gauge)*cos(j*tau/14), pitch*.332*sin(j*tau/14), 0.)
                for j in range(14)]
        rail(replace(cut, face=face), path, gauge, sides, closed=True)


def _leaf(cut, frame, scale, curl):
    # A thin, folded solid keeps both sides visible at a raking angle.
    profile = [(w*scale, h*scale) for w, h in (
        (.023, 0), (.315, .20), (.33, .39), (.192, .729), (.012, 1))]
    face = replace(cut.varied(), frame=frame)
    blade(replace(cut, face=face), profile, keel=.084*scale, curl=curl*scale)


def vine(cut, path, leaves, size, stem=.008, cubic=0):
    """Drape staggered leaves along a polyline or cubics on a front-facing surface."""
    scalar(size, .01, 2)
    scalar(stem, .0005, .2*size)
    count(leaves, 1, 256)
    count(cubic, 0, 32)
    points = [vector(v) for v in path]
    if cubic:
        points = _curve(points, cubic)
    rail(cut, points, stem, 5)
    distances = [length(sub(b, a)) for a, b in zip(points, points[1:])]
    pitch = sum(distances)/leaves
    j, used = 0, 0.
    rng = cut.rng
    for i in range(leaves):
        distance = pitch*(i+rng.uniform(.19, .81))
        while distance > used+distances[j]:
            used += distances[j]
            j += 1
        f = (distance-used)/distances[j]
        p = add(points[j], mul(sub(points[j+1], points[j]), f))
        scale = size*rng.uniform(.62, 1.28)*(1-.23*i/leaves)
        rot = (rng.uniform(-12, 42), rng.uniform(-57, 57), (-1)**i*rng.uniform(91, 166))
        _leaf(cut, cut.face.frame.local(p, rot), scale, rng.uniform(-.16, .19))


def scatter(cut, extent, pieces, radius, kind="rubble"):
    """Set chipped stone or fallen leaves on local Y=0, within a centred XZ rectangle."""
    w, d = vector(extent, 2, .001)
    count(pieces, 1, 512)
    scalar(radius, .01, 2)
    if kind not in ("rubble", "leaves"):
        raise ValueError("scatter kind must be rubble or leaves")
    rng = cut.rng
    for _ in range(pieces):
        scale = radius*(.22+.78*rng.random()**2)
        p = (w*(rng.random()-.5), 0., d*(rng.random()-.5))
        frame = cut.face.frame.local(p, (0., rng.random()*360, 0.))
        if kind == "leaves":
            _leaf(cut, frame.local((0., .002, 0.), (88., 0., 0.)), scale, rng.uniform(-.19, -.04))
        else:
            aspect = rng.uniform(.47, .94)
            n = rng.randint(4, 7)
            outline = []
            for j in range(n):
                t = (j+rng.uniform(-.21, .21))*tau/n
                outline.append((scale*cos(t), scale*aspect*sin(t)))
            frame = frame.local(rotate=(rng.uniform(-105, -75), 0., 0.))
            face = replace(cut.varied(), frame=frame)
            _prism(face, outline, -.24*scale, scale*rng.uniform(.195, .85),
                   .143*scale, rng, .29, False)


def outcrop(cut, profile, sides=32, subdivisions=3, relief=.58, aspect=1, lean=(0, 0), coat=None):
    """Fracture a [radius, height] profile. Coat upward faces above a local snow line."""
    if not 2 <= len(profile) <= 64:
        raise ValueError("use 2 to 64 stations")
    levels = [vector(v, 2) for v in profile]
    if min(r for r, _ in levels) < .001 or any(a[1] >= b[1] for a, b in zip(levels, levels[1:])):
        raise ValueError("outcrop needs positive radii and strictly increasing heights")
    scalar(aspect, .05, 8)
    scalar(relief, 0, 1)
    count(sides, 5, 192)
    count(subdivisions, 1, 16)
    if sides*subdivisions*(len(levels)-1) > 110_000:
        raise ValueError("reduce the outcrop sampling")
    dx, dz = vector(lean, 2)
    if coat is not None:
        fields(coat, ("material", "level"), ("slope",))
        layer = cut.bed(label(coat["material"]))
        floor = scalar(coat["level"], -100, 100)
        slope = scalar(coat.get("slope", .48), 0, 1)
    rng = cut.rng
    if not cut.finish:
        subdivisions = 1
        sides = max(6, sides//3)
        relief = 0.
    # Shared vertical fractures survive changes in the authored cross section.
    # The detail between them follows the bedding of each individual stratum.
    bottom = levels[0][1]
    span = levels[-1][1] - bottom
    phases = [rng.random()*tau for _ in range(5)]
    ridges = []
    for i in range(sides):
        a = tau*(i + relief*rng.uniform(-.24, .24))/sides
        broad = .23*sin(2*a+phases[0]) + .29*cos(3*a+phases[1])
        fault = .27*abs(sin(4*a+phases[2])) + .36*abs(sin(9*a+phases[3])) - .39
        ridges.append((a, broad + fault + rng.uniform(-.23, .23)))
    stations = [levels[0]]
    for (r, y), (s, h) in zip(levels, levels[1:]):
        stations.extend((r+(s-r)*i/subdivisions, y+(h-y)*i/subdivisions)
                        for i in range(1, subdivisions+1))
    rows = []
    for i, (radius, y) in enumerate(stations):
        f = (y-bottom)/span
        x, z = dx*f, dz*f
        row = []
        gap = min(y-stations[i-1][1], stations[i+1][1]-y) if 0 < i < len(stations)-1 else 0
        for a, ridge in ridges:
            erosion = .14*sin(6*a + 12*f + phases[4]) + rng.uniform(-.115, .115)
            r = radius*max(.16, 1+relief*(ridge+erosion))
            h = y + gap*relief*rng.uniform(-.41, .41)
            row.append((x + r*cos(a), h, z - aspect*r*sin(a)))
        rows.append(row)
    weights = {}
    if coat is not None:
        # A continuous accumulation field puts the transition inside triangles
        # and shares every new vertex exactly between adjacent faces.
        for i, row in enumerate(rows):
            for j, p in enumerate(row):
                across = sub(row[(j+1)%sides], row[j-1])
                vertical = sub(rows[min(i+1, len(rows)-1)][j], rows[max(i-1, 0)][j])
                normal = unit(cross(across, vertical))
                snow = normal[1]-slope + .25*(p[1]-floor)/span
                weights[p] = min((p[1]-floor)/span, snow)

    def facet(a, b, c):
        if coat is None:
            cut.face.facet([a, b, c])
            return
        positive, negative = [], []
        for p, q in ((a,b), (b,c), (c,a)):
            u, v = weights[p], weights[q]
            (positive if u > 0 else negative).append(p)
            if (u > 0) != (v > 0):
                p0, p1, f0, f1 = (p, q, u, v) if u > 0 else (q, p, v, u)
                t = min(.96, max(.04, f0/(f0-f1)))
                boundary = add(p0, mul(sub(p1, p0), t))
                positive.append(boundary)
                negative.append(boundary)
        if positive:
            layer.facet(positive)
        if negative:
            cut.face.facet(negative)

    for i, row in ((0, rows[0]), (-1, rows[-1])):
        centre = (0., bottom, 0.) if not i else (dx, levels[-1][1], dz)
        if coat is not None:
            weights[centre] = (centre[1]-floor)/span if i else -1
        for j in range(sides):
            tri = [centre, row[j-1], row[j]]
            facet(*(tri if i else tri[::-1]))
    for low, high in zip(rows, rows[1:]):
        for j in range(sides):
            a, b, c, d = low[j-1], low[j], high[j], high[j-1]
            for tri in (((a,b,c), (a,c,d)) if rng.random() < .5 else ((a,b,d), (b,c,d))):
                facet(*tri)


def vault(cut, span, depth, rise, shell=.28, segments=12, ribs=None):
    """Groin vault over a rectangular bay, centred on the spring plane."""
    scalar(span, .32, 64)
    scalar(depth, .32, 64)
    scalar(rise, .5*max(span, depth), 2*min(span, depth))
    scalar(shell, .015, min(span, depth)*.6)
    count(segments, 3, 64)
    # Both perpendicular barrel surfaces use the same normalized circular
    # arc. Their intersection is exactly the diagonal even for unequal bays.
    base = max(span, depth)
    curve = [(2*x/base, y) for x,y in (
        _arch(base, rise, 0, 1, i/segments) for i in range(segments+1))]
    curve[0], curve[-1] = (1., 0.), (0., rise)
    w, d = span*.5, depth*.5
    for side in (-1, 1):
        for end in (-1, 1):
            xs, zs = w*side, d*end
            axes = ((xs, zs, lambda u, y, v: (u, y, v)),
                    (zs, xs, lambda u, y, v: (v, y, u)))
            for width, run, point in axes:
                # The inside surface unwraps along arc length and distance
                # down the barrel. Keep a continuous UV from spring to crown.
                chords = [(s, y, t, h, hypot(width*(t-s), h-y))
                          for (s,y), (t,h) in zip(curve, curve[1:])]
                remaining = sum(row[-1] for row in chords)
                for s,y,t,h,arc in chords:
                    p = [(width*s, y, run*s), (width*t, h, run*t),
                         (width*t, h, run)]
                    if s != 1.:
                        p.append((width*s, y, run))
                    q = [point(*v) for v in p]
                    uv = [((remaining-(arc if b == h else 0.)) * (1 if width > 0 else -1), z)
                          for _,b,z in p]
                    if cross(sub(q[1],q[0]), sub(q[2],q[0]))[1] > 0:
                        q.reverse()
                        uv.reverse()
                    cut.face.facet(q, uv=uv)
                    cut.face.facet([add(v, (0,shell,0)) for v in reversed(q)], uv=uv[::-1])
                    edge = [point(width*s, y, run), point(width*t, h, run)]
                    rim = edge + [add(v, (0,shell,0)) for v in reversed(edge)]
                    normal = cross(sub(rim[1],rim[0]), sub(rim[2],rim[0]))
                    if dot(normal, point(0.,0.,run)) < 0:
                        rim.reverse()
                    cut.face.facet(rim)
                    remaining -= arc
    if ribs is not None:
        fields(ribs, ("material", "radius"), ("sides",))
        radius = scalar(ribs["radius"], .003, min(w,d)*.15)
        sides = count(ribs.get("sides", 8), 4, 24)
        rib = replace(cut, face=cut.bed(ribs["material"]))
        for sign in (-1, 1):
            path = [(w*t, y, sign*d*t) for t,y in curve]
            path += [(-x, y, -z) for x,y,z in reversed(path[:-1])]
            rail(rib, path, radius, sides)


def _stations(rng, extent, lip, pitch, wear):
    # Either face sharing the arris must use exactly the same stations.
    # Keep the centre station and one row close to the outside shoulder.
    span = extent-lip
    steps = max(1, ceil(span/pitch))
    if steps > 15:
        raise ValueError("use a coarser pitch for this ashlar")
    stations = [-extent]
    for index in range(-steps, steps+1):
        reach = min(lip,span/steps) if abs(index)==steps else span/steps
        offset = 0. if index == 0 else rng.uniform(-.31,.31)*wear*reach
        stations.append(index*span/steps+offset)
    return [*stations, extent]


def _dress(rng, p, half, bevel, wear):
    # Cut the twelve edges and eight corners against sloping planes.
    # Retreat along the original ray from the centre. Adjacent triangles
    # keep their order even where a chip spans several faces.
    q = tuple(map(abs, p))
    run = sum(q)
    flat = max(half)
    depth = bevel*(1+wear*(rng.uniform(-.63,.19)+1.62*rng.random()**4))
    scale = (sum(half)-min(2*depth, 1.18*min(half)))/run
    for axis in range(3):
        other = (axis+1)%3
        along = q[axis]+q[other]
        if along > 0:
            limit = half[axis]+half[other]-min(depth, .84*min(half[axis],half[other]))
            scale = min(scale, limit/along)
    # A shallow pick mark behind the bevel, leaving an untouched bearing
    # at the middle of every face.
    radius = sorted(q[i]/half[i] for i in range(3))[1]
    scoop = max(0.,radius-.33)*wear*rng.random()**3
    return mul(p, min(1.,scale)-scoop*bevel*.42/flat)


def ashlar(cut, size, bevel=.02, wear=.74, pitch=.115):
    """Dress all six faces of a centred stone, retaining its support planes."""
    size = vector(size, low=.018)
    scalar(bevel, .001, min(size)*.22)
    scalar(wear, 0, 1)
    scalar(pitch, .015, 1.)
    half = mul(size,.5)
    axes = [_stations(cut.rng,h,bevel,pitch,wear) for h in half]
    if not cut.finish:
        from .shapes import block
        return block(cut, size)
    vertices = {}
    sides = {}
    triangles = []
    for axis in range(3):
        u, v = (axis+1)%3, (axis+2)%3
        for sign in (-1, 1):
            def node(i, j):
                p = [0.]*3
                p[axis] = sign*half[axis]
                p[u],p[v] = axes[u][i],axes[v][j]
                key = tuple(p)
                if key not in vertices:
                    vertices[key] = _dress(cut.rng,key,half,bevel,wear)
                    sides[key] = []
                return key

            for j in range(len(axes[v])-1):
                for i in range(len(axes[u])-1):
                    loop = [node(i,j),node(i+1,j),node(i+1,j+1),node(i,j+1)]
                    if sign < 0:
                        loop.reverse()
                    if cut.rng.random()<.5:
                        loop.append(loop.pop(0))
                    for f in (loop[:3], (loop[0],loop[2],loop[3])):
                        a,b,c = (vertices[p] for p in f)
                        normal = unit(cross(sub(b,a),sub(c,a)))
                        for p in f:
                            sides[p].append(normal)
                        triangles.append((f,normal,axis,sign))

    # Keep the tool marks smooth within one chisel plane. A fracture
    # steeper than 40 degrees has a separate normal on the other side.
    for f,normal,axis,sign in triangles:
        normals, uv = [], []
        for p in f:
            total = (0.,0.,0.)
            for other in sides[p]:
                if dot(other,normal)>.766:
                    total = add(total,other)
            normals.append(unit(total))
            # The three pairs of charts follow the uncut stone. The grain
            # stays continuous across the silhouette of a chip on each face.
            x,y,z = p
            uv.append(((z,sign*y),(x,sign*z),(x,-sign*y))[axis])
        cut.face.facet([vertices[p] for p in f],normals=normals,uv=uv)


DETAILS = {fn.__name__: fn for fn in (chain, vine, scatter, outcrop, vault, ashlar)}
