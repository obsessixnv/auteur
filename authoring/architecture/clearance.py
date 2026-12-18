"""Check routes against the exported triangles, with independent support witnesses."""

from dataclasses import dataclass
from math import ceil, floor, hypot

from .probes import _crossing
from .space import add, dot, mul, sub
from .support import EPSILON, flat_distance, nearest

# The collision and tessellated surfaces must agree within one centimetre.
SUPPORT_TOLERANCE = .01


@dataclass
class Witness:
    at: tuple
    distance: float = 1.
    source: str = ""
    fraction: float = 2.

    def test(self, a, b, c, source):
        # A long-enough ray distinguishes a missing floor from a misplaced one.
        # At coincident deck borders account for float32 rounding on a vertex.
        t = _crossing(a, b, c, add(self.at, (0, .1, 0)), (0., -.2, 0.), edge=2e-6)
        if t is not None and t < self.fraction:
            # At a recessed joint the mortar is visible. Elsewhere the upper
            # stone wins, even when a hidden plane is closer to the datum.
            self.distance, self.source, self.fraction = abs(t-.5)*.2, source, t


def _clip(vertices, index, sign, offset):
    """Clip an ordered polygon to the half-space sign * coordinate >= offset."""
    kept = []
    previous = vertices[-1]
    d = previous[index]*sign - offset
    for p in vertices:
        e = p[index]*sign - offset
        if (d < 0) != (e < 0):
            kept.append(add(previous, mul(sub(p, previous), d/(d-e))))
        if e >= 0:
            kept.append(p)
        previous, d = p, e
    return kept


@dataclass
class Corridor:
    name: str
    a: tuple
    b: tuple
    radius: float
    height: float
    step: float

    def __post_init__(self):
        length = flat_distance(self.a, self.b)
        if length < .01:
            raise ValueError(f"{self.name} needs distinct horizontal endpoints")
        dx, dy, dz = mul(sub(self.b, self.a), 1/length)
        self.along = dx, 0., dz
        self.across = -dz, 0., dx
        self.grade = dy
        self.length = length
        # The checked prism includes the actor at both ends of a turn.
        r = self.radius
        x, y, z = (sorted(pair) for pair in zip(self.a, self.b))
        self.low = x[0]-2*r, y[0]+self.step-r*abs(dy), z[0]-2*r
        self.high = x[1]+2*r, y[1]+self.height+r*abs(dy), z[1]+2*r
        self.planes = [(0,1,-r), (0,-1,-length-r), (1,1,-r), (1,-1,-r),
                       (2,1,self.step), (2,-1,-self.height)]

    def allow_for_treads(self, extra):
        # The feet can stand above the straight line between landings.
        # A spherical cap of radius r swept along that line reaches r times
        # the norm of the plane normal (−grade, 1) above its centre in the
        # sheared coordinates. Checking only the vertical tip clips crowns.
        cap = self.radius*(hypot(1., self.grade)-1.)
        self.high = add(self.high, (0., extra+cap, 0.))
        self.planes[-1] = (2, -1, -self.height-extra-cap)

    def overlaps(self, x0, x1, y0, y1, z0, z1):
        a,b,c = self.low
        d,e,f = self.high
        return x0 <= d and x1 >= a and y0 <= e and y1 >= b and z0 <= f and z1 >= c

    def test(self, a, b, c, source):
        tri = []
        for v in (a,b,c):
            p = sub(v, self.a)
            u = dot(p, self.along)
            tri.append((u, dot(p, self.across), p[1]-u*self.grade))
        for axis, sign, limit in self.planes:
            tri = _clip(tri, axis, sign, limit)
            if not tri:
                return
        raise ValueError(f"{self.name} blocked by {source}, "
                         f"{tri[0][0]:.3f} m along the leg at {tri[0][2]:.3f} m height")


def _clip_range(segment, start, slope, low, high):
    """Intersect a horizontal distance interval with one linear constraint."""
    if abs(slope) < 1e-12:
        return segment if low-EPSILON <= start <= high+EPSILON else None
    a, b = (low-start)/slope, (high-start)/slope
    lo, hi = max(segment[0], min(a,b)), min(segment[1], max(a,b))
    return (lo, hi) if lo <= hi else None


def _check_line(corridor, offset, surfaces):
    """Require continuous support, including holes shorter than the station spacing."""
    start = add(corridor.a, mul(corridor.across, offset))
    spans = []
    extra = 0.
    for deck in surfaces:
        rel = sub(start, deck.start)
        band = _clip_range((0., corridor.length), dot(rel, deck.right),
                           dot(corridor.along, deck.right), -.5*deck.width, .5*deck.width)
        if band is None:
            continue
        x = dot(rel, deck.direction)
        dx = dot(corridor.along, deck.direction)
        width = deck.length/len(deck.boxes)
        for i, box in enumerate(deck.boxes):
            along = _clip_range(band, x, dx, width*i, width*(i+1))
            if along is None:
                continue
            if deck.kind == "steps":
                base, grade = box.frame.at[1]+box.size[1]*.5, 0.
            else:
                base = deck.height(x)
                grade = (deck.end[1]-deck.start[1])/deck.length*dx
            valid = _clip_range(along, start[1]-base, corridor.grade-grade,
                                -corridor.step, corridor.step)
            if valid is not None:
                spans.append(valid)
                for t in valid:
                    extra = max(extra, base-start[1]+(grade-corridor.grade)*t)
    end = 0.
    for a,b in sorted(spans):
        if a > end+EPSILON:
            break
        end = max(end, b)
    if end < corridor.length-EPSILON:
        p = add(start, mul(corridor.along, end))
        raise ValueError(f"{corridor.name} gap in support {end:.5f} m along the leg "
                         f"near X={p[0]:.4f}, Z={p[2]:.4f}")
    return len(spans), extra


def _bounds(points):
    x, y, z = zip(*points)
    return min(x), max(x), min(y), max(y), min(z), max(z)


class Proof:
    def __init__(self, floors, blockers, radius, height, step):
        self.decks, self.obstacles = floors, blockers
        self.radius, self.height, self.step = radius, height, step
        self.corridors = []
        self.probes = {}
        self.paths = []

    def support(self, path, p):
        result = nearest(self.decks, p, self.step)
        if result is None:
            raise ValueError(f"{path} no support near {p}")
        deck, h = result
        location = (p[0], h, p[2])
        by_area = self.probes.setdefault(deck.name, {})
        key = floor(p[0]), floor(p[2])
        witness = by_area.setdefault(key, {}).setdefault(location, Witness(location))
        return deck, witness

    def path(self, name, points, views):
        # Require a reachable centre and both sides of the locomotion envelope.
        if not 2 <= len(points) <= 256:
            raise ValueError(f"{name} needs 2 to 256 waypoints")
        for p in points:
            _, witness = self.support(name, p)
            if abs(witness.at[1]-p[1]) > SUPPORT_TOLERANCE+EPSILON:
                raise ValueError(f"{name} waypoint {p} disagrees with deck {witness.at}")
        legs, probes = [], []
        distance = 0.
        previous = None
        for i, (start, end) in enumerate(zip(points, points[1:])):
            title = f"{name}[{i}]"
            corridor = Corridor(title, start, end, self.radius, self.height, self.step)
            distance += corridor.length
            if distance > 1000:
                raise ValueError(f"{name} exceeds one kilometre")
            self.corridors.append(corridor)
            samples = max(1, ceil(corridor.length/.12))
            intervals = [_check_line(corridor, side, self.decks)
                         for side in (-self.radius, 0., self.radius)]
            counts, rises = zip(*intervals)
            corridor.allow_for_treads(max(rises))
            leg_floors = []
            offset = mul(corridor.across, self.radius)
            for k in range(samples+1):
                p = add(start, mul(sub(end, start), k/samples))
                deck, witness = self.support(title, p)
                if previous is not None and abs(previous[1]-witness.at[1]) > self.step+EPSILON:
                    raise ValueError(f"{title} excessive step between {previous} and {witness.at}")
                previous = witness.at
                if not leg_floors or leg_floors[-1] != deck.name:
                    leg_floors.append(deck.name)
                probes.extend((witness, self.support(title, sub(p, offset))[1],
                               self.support(title, add(p, offset))[1]))
                for box in self.obstacles:
                    w, low, high, d = box.limits()
                    if low >= witness.at[1]+self.height or high <= witness.at[1]:
                        continue
                    u, v = box.horizontal(p)
                    if max(0, abs(u)-w)**2 + max(0, abs(v)-d)**2 <= self.radius**2:
                        raise ValueError(f"{title} meets obstacle {box.name} near {p}")
            legs.append(dict(surfaces=leg_floors, length=corridor.length, stations=samples+1,
                             support_intervals=list(counts), raised_by=max(rises)))
        self.paths.append((dict(name=name, points=points, views=views, legs=legs,
                                length=distance), probes))

    def inspect(self, batch, group, at, bounds, frame):
        sample_map = self.probes.get(group)
        if frame is None:
            x,y,z = [[v+off for v in axis] for off, axis in zip(at, bounds)]
            limits = (*x,*y,*z)
        else:
            limits = _bounds([frame.point((x,y,z))
                              for x in bounds[0] for y in bounds[1] for z in bounds[2]])
        spans = [s for s in self.corridors if s.overlaps(*limits)]
        if not spans and not sample_map:
            return
        # Work only on geographic candidates. World vertices come from the same
        # float32 batches the engine consumes. No silhouette proxy participates.
        points = ([add(p, at) for p in batch.vertices] if frame is None else
                  [frame.point(p[:3]) for p in batch.vertices])
        indices = batch.indices
        for region in batch.ranges:
            source = region["source"]
            for t in range(region["first"]*3, (region["first"]+region["count"])*3, 3):
                a, b, c = (points[i] for i in indices[t:t+3])
                x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
                z0, z1 = min(a[2], b[2], c[2]), max(a[2], b[2], c[2])
                y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
                for span in spans:
                    if span.overlaps(x0, x1, y0, y1, z0, z1):
                        span.test(a,b,c,source)
                if not sample_map:
                    continue
                for x in range(floor(x0-EPSILON), floor(x1+EPSILON)+1):
                    for z in range(floor(z0-EPSILON), floor(z1+EPSILON)+1):
                        for sample in sample_map.get((x,z), {}).values():
                            u, _, v = sample.at
                            if x0-EPSILON <= u <= x1+EPSILON and z0-EPSILON <= v <= z1+EPSILON:
                                sample.test(a,b,c,source)

    def verify(self):
        completed = []
        for record, samples in self.paths:
            worst = max(samples, key=lambda w: w.distance)
            if worst.distance > SUPPORT_TOLERANCE+EPSILON:
                reason = (f"missed visible walk surface at {worst.at}" if not worst.source else
                          f"{worst.source} differs by {worst.distance:.5f} m near {worst.at}")
                raise ValueError(f"{record['name']} {reason}")
            completed.append(dict(record, samples=len(samples),
                                  max_error=worst.distance, worst_at=worst.at,
                                  source=worst.source))
        return completed
