"""Reusable construction for fitted equipment: plate, strap, cloth, hardware.

Builders take rest positions in the figure's bind space and return charts.
Painted features go on the chart in metres, so a rivet has one position for
its dome, its seat and its stain.
"""
import json
from math import cos, sin, sqrt, pi, tau, atan2

from .mesh import (X, Y, Z, ORIGIN, IDENTITY, add, sub, mul, dot, cross, length, along, lerp, mix,
                   clamp, lin, spow, smooth, unit, frame, rotate, posed, around_x, around_y, around_z)


# ------------------------------------------------------------------ substances
def metal(tint, rough=.36, **more):
    return dict(name="metal", tint=tint, rough=rough, **more)


def leather(colour, rough=.56, **more):
    return dict(name="leather", colour=colour, rough=rough, **more)


def cloth(colour, weave="plain", pitch=.0014, **more):
    return dict(name="cloth", colour=colour, weave=weave, pitch=pitch, **more)


def quilt(colour, channel=.034, **more):
    return dict(name="quilt", colour=colour, channel=channel, **more)


def plain(colour, rough=.6, **more):
    return dict(name="plain", colour=colour, rough=rough, **more)


RUST = dict(bloom=(132, 74, 40), deep=(58, 31, 21), amount=.42)
VERDIGRIS = dict(bloom=(84, 118, 96), deep=(58, 50, 34), amount=.4, rough=.8)
TARNISH = dict(bloom=(96, 74, 44), deep=(52, 40, 28), amount=.45, rough=.62, metal=.55)


def worn(material, **changes):
    """A copy of a substance with some values changed, including nested ones."""
    out = dict(material)
    for key, value in changes.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = {**out[key], **value}
        else:
            out[key] = value
    return out


# ------------------------------------------------------------------ surfaces
def facing(rows, inside):
    """Whether a grid must be flipped for its front to look away from a point."""
    h, w = len(rows), len(rows[0])
    j, i = h//2, w//2
    du = sub(rows[j][min(w-1, i+1)], rows[j][max(0, i-1)])
    dv = sub(rows[min(h-1, j+1)][i], rows[max(0, j-1)][i])
    return dot(cross(du, dv), sub(rows[j][i], inside)) < 0


def ring(y, rx, rz=None, cx=0., cz=0., sides=24, a0=0., arc=tau, power=1., shape=None, j=0):
    """Points around a vertical axis. Angle zero faces +Z, the back."""
    rz = rx if rz is None else rz
    row = []
    for t in lin(sides+1):
        a = a0+t*arc
        p = (cx+rx*spow(sin(a), power), y, cz+rz*spow(cos(a), power))
        row.append(shape(p, a, j) if shape else p)
    return row


def lathe(part, material, profile, sides=24, *, centre=ORIGIN, basis=IDENTITY, a0=0., arc=tau,
          power=1., shape=None, skin=None, flip=False, free="", density=1., cap="", chart=None):
    """Turn a profile of (height, half width, depth, x, z) from base to crown."""
    rows = []
    for j, section in enumerate(profile):
        y, rx, *more = section
        rz = more[0] if more else rx
        cx, cz = (more[1], more[2]) if len(more) > 2 else (0., 0.)
        row = ring(y, rx, rz, cx, cz, sides, a0, arc, power, shape, j)
        rows.append([posed(centre, basis, p) for p in row])
    closed = abs(arc-tau) < 1e-9
    result = part.grid(rows, material, skin=skin, wrap=closed, flip=flip, free=free,
                       density=density, chart=chart)
    if closed:
        if "base" in cap: part.fan(rows[0][:-1], material, skin=skin, flip=not flip, density=density*.6)
        if "top" in cap: part.fan(rows[-1][:-1], material, skin=skin, flip=flip, density=density*.6)
    return result


def tube(part, material, path, radius, sides=8, *, skin=None, right=X, cap=True, flat=1.,
         density=1., chart=None, twist=0., free=""):
    """Sweep a round or oval section along a path. radius may be a list."""
    rows = []
    aim = [unit(sub(b, a)) for a, b in zip(path, path[1:])]
    for j, p in enumerate(path):
        before = aim[j-1] if j else aim[0]
        after = aim[j] if j < len(aim) else aim[-1]
        basis = frame(add(before, after), right)
        right = basis[0]
        r = radius[j] if isinstance(radius, (list, tuple)) else radius
        rows.append([posed(p, basis, (r*sin(a*tau+twist), 0, r*flat*cos(a*tau+twist))) for a in lin(sides+1)])
    result = part.grid(rows, material, skin=skin, wrap=True, density=density, chart=chart, free=free)
    if cap:
        part.fan(rows[0][:-1], material, skin=skin, flip=True, density=density*.5)
        part.fan(rows[-1][:-1], material, skin=skin, density=density*.5)
    return result


def offset(rows, normals, distance):
    """Move a grid along its unit normals."""
    w = len(rows[0])
    return [[along(p, normals[j*w+i], distance(i, j) if callable(distance) else distance)
             for i, p in enumerate(row)] for j, row in enumerate(rows)]


def plate(part, material, rows, *, thick=.0026, roll="", bead=.0032, inner=None, skin=None,
          flip=False, wrap=False, free=None, density=1., wall=True, edge=None):
    """A sheet of plate with real thickness.

    roll names the borders finished with a turned bead: u0 u1 v0 v1. The
    remaining exposed borders get a square wall. inner is the substance of
    the reverse face, or None where it can never be seen.
    """
    borders = ("v0", "v1") if wrap else ("u0", "u1", "v0", "v1")
    free = "".join(borders) if free is None else free
    chart = part.grid(rows, material, skin=skin, flip=flip, wrap=wrap, free=free, density=density)
    h, w = len(rows), len(rows[0])
    normals = chart.normals
    rows = [chart.points[j*w:(j+1)*w] for j in range(h)]
    back = offset(rows, normals, -thick)
    if inner:
        part.grid(back, inner, skin=skin, flip=not flip, wrap=wrap, density=density*.45)
    edge = edge or worn(material, wear=1., hammer=2e-5)
    def border(name):
        if name == "v0": idx = [(i, 0) for i in range(w)]; inward = (0, 1)
        elif name == "v1": idx = [(i, h-1) for i in range(w)]; inward = (0, -1)
        elif name == "u0": idx = [(0, j) for j in range(h)]; inward = (1, 0)
        else: idx = [(w-1, j) for j in range(h)]; inward = (-1, 0)
        line = []
        for i, j in idx:
            p, n = rows[j][i], normals[j*w+i]
            q = rows[j+inward[1]][i+inward[0]]
            out = sub(p, q)
            out = unit(sub(out, mul(n, dot(out, n))), X)
            line.append((p, n, out))
        return line
    for name in borders:
        if name not in free:
            continue
        line = border(name)
        if name in roll:
            # A bead turned outward, a little proud of the face.
            arc = [2.45, 1.45, .5, -.5, -1.5, -2.45]
            strip = [[add(add(p, mul(n, -thick/2+bead*sin(a))), mul(o, bead*(.25+cos(a)))) for p, n, o in line]
                     for a in arc]
        elif wall:
            strip = [[p for p, n, o in line], [along(along(p, o, thick*.35), n, -thick*.5) for p, n, o in line],
                     [along(p, n, -thick) for p, n, o in line]]
        else:
            continue
        # Orient the strip so its front faces away from the plate.
        reverse = (name in ("v0", "u1")) != flip
        part.grid(strip, edge, skin=skin, flip=reverse, wrap=wrap and name[0] == "v", density=density,
                  free="")
    return chart


def sheet(part, material, rows, *, thick=.003, lining=None, skin=None, flip=False, free="u0u1v0v1",
          density=1., hem=""):
    """Cloth or leather with a visible reverse and a rounded edge."""
    chart = part.grid(rows, material, skin=skin, flip=flip, free=free, density=density)
    h, w = len(rows), len(rows[0])
    normals = chart.normals
    back = offset(rows, normals, -thick)
    part.grid(back, lining or material, skin=skin, flip=not flip, density=density*.5)
    for name in ("u0", "u1", "v0", "v1"):
        if name not in free:
            continue
        if name == "v0": a, b = rows[0], back[0]
        elif name == "v1": a, b = rows[-1], back[-1]
        elif name == "u0": a, b = [r[0] for r in rows], [r[0] for r in back]
        else: a, b = [r[-1] for r in rows], [r[-1] for r in back]
        reverse = (name in ("v0", "u1")) != flip
        part.grid([a, b], material, skin=skin, flip=reverse, density=density*.6)
    return chart


def strap(part, material, path, normals, width, thick=.0035, *, skin=None, density=1., edge=None,
          crown=.0006):
    """A flat belt lying on a surface. normals face away from the body."""
    rows = [[], [], [], [], [], []]
    aim = [unit(sub(b, a)) for a, b in zip(path, path[1:])]
    for j, (p, n) in enumerate(zip(path, normals)):
        t = unit(add(aim[j-1] if j else aim[0], aim[j] if j < len(aim) else aim[-1]))
        n = unit(sub(n, mul(t, dot(n, t))))
        s = cross(t, n)
        w = width[j] if isinstance(width, (list, tuple)) else width
        for k, (side, lift) in enumerate(((-.5, 0), (-.5, 1), (-.2, 1), (.2, 1), (.5, 1), (.5, 0))):
            bulge = crown if abs(side) < .4 else 0
            rows[k].append(add(add(p, mul(s, side*w)), mul(n, lift*thick+bulge)))
    # rows run along the strap. Columns are the six points across it.
    grid = [[rows[k][j] for k in range(6)] for j in range(len(path))]
    return part.grid(grid, material, skin=skin, density=density, free="u0u1")


def dome(part, material, centre, normal, r, h=None, sides=7, *, skin=None, chart=None, density=1.2,
         washer=0.):
    """A rivet or stud head. Shares one chart between repeats."""
    h = r*.6 if h is None else h
    basis = frame(normal)
    # The crown is a pole row, so every triangle keeps an area in the chart.
    profile = [(0., r), (h*.5, r*.86), (h*.88, r*.5), (h, 0.)]
    rows = [[posed(centre, basis, (rr*sin(a*tau), y, rr*cos(a*tau))) for a in lin(sides+1)]
            for y, rr in profile]
    return part.grid(rows, material, skin=skin, wrap=True, chart=chart, density=density)


def orb(part, material, centre, across, reach=None, axis=Y, *, sides=16, rows=9, skin=None, density=.6):
    """A closed ball or spindle about an axis: the body inside a joint, a bead, a knot."""
    reach = across if reach is None else reach
    basis = frame(axis)
    grid = []
    for j, v in enumerate(lin(rows)):
        # Both ends are pole rows, so every triangle keeps an area in the chart.
        r = 0. if j in (0, rows-1) else across*sin(pi*v)
        grid.append([posed(centre, basis, (r*sin(a*tau), -reach*cos(pi*v), r*cos(a*tau))) for a in lin(sides+1)])
    return part.grid(grid, material, skin=skin, wrap=True, density=density)


def cap(part, ring, material, toward, *, skin=None, density=.5):
    """Close an open ring of points with a fan that faces the given direction."""
    centre = tuple(sum(c)/len(ring) for c in zip(*ring))
    normal = ORIGIN
    for a, b in zip(ring, ring[1:]+ring[:1]):
        normal = add(normal, cross(sub(a, centre), sub(b, centre)))
    return part.fan(ring, material, skin=skin, flip=dot(normal, toward) < 0, density=density)


def block(part, material, centre, size, basis=IDENTITY, bevel=.0015, *, skin=None, density=1., chart=None):
    """A chamfered box: a buckle plate, a tablet, a chape."""
    x, y, z = mul(size, .5)
    b = min(bevel, x*.6, y*.6, z*.6)
    loop = [(-x+b, z), (x-b, z), (x, z-b), (x, -z+b), (x-b, -z), (-x+b, -z), (-x, -z+b), (-x, z-b), (-x+b, z)]
    rows = [[posed(centre, basis, (i*(1-r/x), hh, j*(1-r/z))) for i, j in loop]
            for hh, r in [(-y, b), (-y+b, 0), (y-b, 0), (y, b)]]
    result = part.grid(rows, material, skin=skin, wrap=True, density=density, chart=chart)
    # Repeats share the charts of both faces as well as the sides.
    caps = getattr(chart, "caps", (None, None))
    result.caps = (part.fan(rows[0][:-1], material, skin=skin, flip=True, density=density*.6, chart=caps[0]),
                   part.fan(rows[-1][:-1], material, skin=skin, density=density*.6, chart=caps[1]))
    return result


def torus(part, material, centre, radius, wire, basis=IDENTITY, sides=14, rows=6, *, skin=None,
          density=1., arc=tau, a0=0., chart=None):
    """A ring about the basis Y axis: a buckle frame, a key ring, a link."""
    rx, rz = radius if isinstance(radius, tuple) else (radius, radius)
    closed = abs(arc-tau) < 1e-9
    grid = []
    for t in lin(sides+1):
        a = a0+arc*t
        grid.append([posed(centre, basis, ((rx+wire*cos(b*tau))*sin(a), wire*sin(b*tau), (rz+wire*cos(b*tau))*cos(a)))
                     for b in lin(rows+1)])
    return part.grid(grid, material, skin=skin, wrap=True, loop=closed, density=density, chart=chart,
                     flip=True)


# ------------------------------------------------------------------ marks
def studs(part, chart, material, places, r=.0034, *, skin=None, geometry=True, colour=None,
          share=None, stain=None, h=None):
    """Rivet heads at chart fractions. Geometry and paint agree."""
    cache = part.__dict__.setdefault("_studs", {})
    key = json.dumps(material, sort_keys=True)
    made = share or cache.get(key)
    for u, v in places:
        p, n = chart.at(u, v)
        x, y = chart.xy(u, v)
        mark = dict(x=x, y=y, r=r*1.02)
        if stain: mark["stain"] = stain
        if geometry:
            # The modelled head sits on a painted seat. Paint no second dome.
            mark["h"] = 0.
            made = dome(part, material, along(p, n, -r*.08), n, r, h, skin=skin, chart=made)
        elif colour:
            mark.update(colour=colour)
            if h: mark["h"] = h
        chart.mark("rivet", **mark)
    if made is not None:
        cache[key] = made
    return made


def row(chart, edge, inset, pitch, *, start=0., end=1., phase=.5):
    """Evenly spaced chart fractions along one border, a fixed distance in."""
    along_u = edge[0] == "v"
    span = (chart.w if along_u else chart.h)*(end-start)
    count = max(1, round(span/pitch))
    out = []
    for k in range(count):
        t = start+(end-start)*(k+phase)/count
        d = inset/(chart.h if along_u else chart.w)
        d = d if edge[1] == "0" else 1-d
        out.append((t, d) if along_u else (d, t))
    return out


def seam(chart, pts, *, width=.0016, dash=.0042, colour=(150, 138, 112), pucker=1e-4, proud=1.6e-4):
    """A row of stitches through chart fractions."""
    chart.mark("line", pts=[list(chart.xy(u, v)) for u, v in pts], width=width, dash=dash,
               colour=colour, pucker=pucker, proud=proud)


def groove(chart, pts, *, width=.0012, depth=-1.2e-4, **more):
    chart.mark("line", pts=[list(chart.xy(u, v)) for u, v in pts], width=width, depth=depth, **more)


def spot(chart, s, t):
    """Chart fractions of a place given as fractions of its columns and rows."""
    def at(axis, f):
        f = clamp(f)*(len(axis)-1)
        k = min(int(f), len(axis)-2)
        return mix(axis[k], axis[k+1], f-k)
    return at(chart.us, s), at(chart.vs, t)


def embroider(chart, pts, colour, *, width=None, **more):
    """Couched metal thread through chart fractions: a closed shape, or a
    stroke when a width is given."""
    if width is not None:
        more["width"] = width
    chart.mark("stitch", pts=[list(chart.xy(u, v)) for u, v in pts], colour=colour, **more)


def border_lines(chart, edges, insets, **more):
    """Engraved lines running parallel to borders, in metres from each."""
    for edge in edges:
        for inset in insets:
            if edge[0] == "v":
                v = inset/chart.h if edge[1] == "0" else 1-inset/chart.h
                groove(chart, [(k/24, v) for k in range(25)], **more)
            else:
                u = inset/chart.w if edge[1] == "0" else 1-inset/chart.w
                groove(chart, [(u, k/24) for k in range(25)], **more)


def shell(point, angles, low, high, rows, ease=None):
    """Rows of a surface between two edge curves. point(angle, height) gives a
    position, low(angle) and high(angle) the heights of the two borders."""
    out = []
    for v in lin(rows):
        s = ease(v) if ease else v
        out.append([point(a, mix(low(a), high(a), s)) for a in angles])
    return out


def arc(a0, a1, count):
    return [mix(a0, a1, t) for t in lin(count)]


def on_face(chart, p):
    """Chart metres of a point on a flat face made by Part.fan."""
    centre, ux, uy, radius = chart.plane
    d = sub(p, centre)
    return radius+dot(d, ux), radius+dot(d, uy)
