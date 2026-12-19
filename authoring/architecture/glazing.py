"""Author glass cartoons, split panes at scores and draw raised lead cames.

A cartoon uses image coordinates with its origin at the top left. The same
paths supply both the texture painter and the raised metal or cut geometry.
"""

from dataclasses import replace
from math import cos, hypot, sin, tau

from .materials import _colour
from .space import fields, label, scalar, vector


class Cartoon:
    """One named window in a square atlas. All records are JSON-compatible."""

    def __init__(self, size, box, outline, ground):
        self.data = dict(size=size, box=box, outline=outline, ground=ground, paths=[])

    def fill(self, colour, points):
        self.data["paths"].append(dict(kind="fill", points=points, colour=colour))

    def stroke(self, colour, width, points, *, raised=False):
        self.data["paths"].append(dict(kind="lead" if raised else "paint",
                                       points=points, width=width, colour=colour))

    def score(self, a, b, width, colour="121421"):
        """Cut every existing panel crossed completely by the segment."""
        self.data["paths"].append(dict(kind="score", points=[a, b], width=width, colour=colour))


def _side(a, b, p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])


def validate(panes):
    if not isinstance(panes, dict) or not 1 <= len(panes) <= 32:
        raise ValueError("use 1 to 32 stained glass panes")
    boxes = []
    remaining = 65000
    for name, pane in panes.items():
        label(name)
        fields(pane, ("box", "size", "outline", "ground", "paths"))
        _colour(pane["ground"])
        x, y, w, h = vector(pane["box"], 4, 0, 1)
        if min(w, h) < .01 or x+w > 1 or y+h > 1:
            raise ValueError(f"{name} needs a nonempty atlas box within [0,1]")
        if any(x < r and y < b and x+w > l and y+h > t for l, t, r, b in boxes):
            raise ValueError(f"{name} overlaps another atlas box")
        boxes.append((x, y, x+w, y+h))
        width, height = vector(pane["size"], 2, 1, 8192)
        outline = pane["outline"]
        if not isinstance(outline, (list, tuple)) or not 3 <= len(outline) <= 128:
            raise ValueError(f"{name} needs a convex outline")
        outline = [vector(p, 2, 0, 8192) for p in outline]
        for i, point in enumerate(outline):
            if point[0] > width or point[1] > height:
                raise ValueError(f"{name} outline is outside its drawing")
            for j, p in enumerate(outline):
                if j not in (i, (i-1) % len(outline)) and _side(outline[i-1], point, p) < 1e-8:
                    raise ValueError(f"{name} outline must be strictly convex, clockwise on paper")
        if not isinstance(pane["paths"], (tuple, list)):
            raise ValueError(f"{name} needs a list of paths")
        scores = 0
        for path in pane["paths"]:
            fields(path, ("kind", "points", "colour"), ("width",))
            kind, points = path["kind"], path["points"]
            _colour(path["colour"])
            if kind not in ("fill", "paint", "lead", "score"):
                raise ValueError(f"unknown stained glass path {kind!r}")
            if not isinstance(points, (list, tuple)) or len(points) < (3 if kind == "fill" else 2):
                raise ValueError(f"{name} has a short path")
            if kind == "score":
                scores += 1
                if len(points) != 2 or scores > 128:
                    raise ValueError(f"{name} accepts up to 128 straight scores")
            if kind != "fill":
                scalar(path.get("width"), .01, min(width, height)*.3)
            elif "width" in path:
                raise ValueError("a filled region has no stroke width")
            remaining -= len(points)
            if remaining < 0:
                raise ValueError("stained glass exceeds 65000 drawing points")
            previous = None
            for point in points:
                p = vector(point, 2, -8192, 16384)
                if p == previous:
                    raise ValueError(f"{name} repeats a path station")
                previous = p


def _intersection(a, b, step):
    return (a[0]+step*(b[0]-a[0]), a[1]+step*(b[1]-a[1]))


def _bisect(piece, a, b):
    """Split only when the score reaches both edges of this piece."""
    l = hypot(b[0]-a[0], b[1]-a[1])
    d = [_side(a, b, p)/l for p in piece]
    if min(d) >= -1e-6 or max(d) <= 1e-6:
        return (piece,)
    left, right, hits = [], [], []
    for i, p in enumerate(piece):
        if (d[i-1] < -1e-6 and d[i] > 1e-6) or (d[i-1] > 1e-6 and d[i] < -1e-6):
            q = _intersection(piece[i-1], p, d[i-1]/(d[i-1]-d[i]))
            left.append(q)
            right.append(q)
            hits.append(q)
        if abs(d[i]) <= 1e-6:
            hits.append(p)
        if d[i] >= -1e-6:
            left.append(p)
        if d[i] <= 1e-6:
            right.append(p)
    for x, y in hits:
        projection = ((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/l
        if not -1e-5 <= projection <= l+1e-5:
            return (piece,)
    return left, right


def pieces(pane):
    """Return convex cut glass pieces in drawing coordinates."""
    result = [pane["outline"]]
    for path in pane["paths"]:
        if path["kind"] == "score":
            result = [part for face in result for part in _bisect(face, *path["points"])]
            if len(result) > 1024:
                raise ValueError("over 1024 pieces in one aperture")
    return result


def _clip(a, b, outline, radius):
    """Keep the entire lead, including the wings, inside the aperture."""
    start, stop = 0., 1.
    for i, p in enumerate(outline):
        edge = outline[i-1]
        margin = radius*hypot(p[0]-edge[0], p[1]-edge[1])
        s, t = _side(edge, p, a)-margin, _side(edge, p, b)-margin
        if s < 0 and t < 0:
            return None
        if s < 0:
            start = max(start, s/(s-t))
        if t < 0:
            stop = min(stop, s/(s-t))
    if stop-start < 1e-6:
        return None
    return _intersection(a, b, start), _intersection(a, b, stop)


def _solder(paths, outline):
    """One bead at each meeting of two or more structural scores."""
    earlier, nodes = [], {}
    for path in paths:
        if path["kind"] != "score":
            continue
        a, b = path["points"]
        for u, v, width in earlier:
            s, t = _side(u, v, a), _side(u, v, b)
            if abs(s-t) < 1e-8 or not -.00001 <= s/(s-t) <= 1.00001:
                continue
            p = _intersection(a, b, s/(s-t))
            if (p[0]-u[0])*(p[0]-v[0])+(p[1]-u[1])*(p[1]-v[1]) > 1e-6:
                continue
            radius = .75*max(path["width"], width)
            if _clip(p, p, outline, radius):
                key = round(p[0], 5), round(p[1], 5)
                if key not in nodes or radius > nodes[key][1]:
                    nodes[key] = (p, radius)
        earlier.append((a, b, path["width"]))
    return nodes.values()


def glazing(cut, pane, width, height, depth=.012, came=.005):
    """Fit a named stained glass cartoon in a centred XY opening, facing +Z."""
    spec = cut.face.stock.spec
    if spec.kind != "stained" or label(pane) not in spec.panes:
        raise ValueError(f"expected a named pane of a stained material, got {pane!r}")
    art = spec.panes[pane]
    w, h = art["size"]
    sx, sy = scalar(width, .05)/w, scalar(height, .05)/h
    d = .5*scalar(depth, .001, 1.)
    rise = scalar(came, .0005, .15)
    x, y, uw, uh = art["box"]
    face = replace(cut.face, shift=(0., 0.))

    def point(p, z):
        return ((p[0]-.5*w)*sx, (.5*h-p[1])*sy, z)

    def chart(p):
        return ((x+p[0]/w*uw)*spec.span, (y+p[1]/h*uh)*spec.span)

    # Each piece has its own front, return and back. The rear chart draws
    # inward to give every narrow side a nonzero UV area.
    plates = pieces(art) if cut.finish else [art["outline"]]
    for plate in plates:
        centre = tuple(sum(axis)/len(plate) for axis in zip(*plate))
        corners = [_intersection(p, centre, .009) for p in reversed(plate)]
        top = d+cut.rng.uniform(-.135, .12)*min(d, rise)
        crown = top+cut.rng.uniform(-.11, .26)*min(d, rise)
        base = [point(p, -d) for p in corners]
        rim = [point(p, top) for p in corners]
        uv = [chart(p) for p in corners]
        inner = [chart(_intersection(p, centre, .07)) for p in corners]
        face.facet(base[::-1], uv=inner[::-1])
        for i in range(len(rim)):
            face.facet([point(centre, crown), rim[i-1], rim[i]],
                       uv=[chart(centre), uv[i-1], uv[i]])
            face.facet([base[i-1], base[i], rim[i], rim[i-1]],
                       uv=[inner[i-1], inner[i], uv[i], uv[i-1]])

    if not cut.finish:
        return
    for path in art["paths"]:
        if path["kind"] not in ("lead", "score"):
            continue
        coords = path["points"]
        radius = path["width"]*.41
        lift = min(rise, radius*min(sx, sy)*1.6)*cut.rng.uniform(.91, 1.)
        for a, b in zip(coords, coords[1:]):
            ends = _clip(a, b, art["outline"], radius)
            if not ends:
                continue
            p, q = ends
            dx, dy = q[0]-p[0], q[1]-p[1]
            length = hypot(dx, dy)
            if length < 1e-5:
                continue
            # A narrow, flat crown and two sloping wings running into the
            # glass. Place the outer edge inside the painted seam.
            rx, ry = dy*radius/length, -dx*radius/length
            low = d-.28*min(d, lift)
            high = d+lift
            strips = [((p[0]+t*rx, p[1]+t*ry), (q[0]+t*rx, q[1]+t*ry), z)
                      for t, z in ((-1, low), (-.34, high), (.34, high), (1, low))]
            for (u, v, z0), (r, s, z1) in zip(strips, strips[1:]):
                face.facet([point(u, z0), point(v, z0), point(s, z1), point(r, z1)],
                           uv=[chart(k) for k in (u, v, s, r)])

    for p, radius in _solder(art["paths"], art["outline"]):
        ring = []
        for i in range(7):
            a = -tau*i/7
            r = radius*cut.rng.uniform(.81, 1.)
            ring.append((p[0]+r*cos(a), p[1]+r*sin(a)))
        high = d+1.42*min(rise, radius*min(sx, sy)*.95)
        for i, q in enumerate(ring):
            face.facet([point(p, high), point(ring[i-1], d), point(q, d)],
                       uv=[chart(p), chart(_intersection(p, ring[i-1], .45)),
                           chart(_intersection(p, q, .45))])
