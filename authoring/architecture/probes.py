"""Sample authored openings and witness surfaces on the exported float32 triangles."""

from dataclasses import dataclass
from re import fullmatch

from .space import X, Y, add, count, cross, dot, fields, label, length, mul, sub, unit, vector


def _overlaps(a, b, bounds):
    lo, hi = 0., 1.
    for p, q, (minimum, maximum) in zip(a, b, bounds):
        d = q-p
        if abs(d) < 1e-10:
            if not minimum <= p <= maximum:
                return False
            continue
        t0, t1 = (minimum-p)/d, (maximum-p)/d
        lo, hi = max(lo, min(t0, t1)), min(hi, max(t0, t1))
        if lo > hi:
            return False
    return True


def _crossing(a, b, c, origin, ray, edge=1e-8):
    # Two-sided, including a cut exactly on a shared edge.
    e, f = sub(b, a), sub(c, a)
    p = cross(ray, f)
    d = dot(e, p)
    if abs(d) < 1e-12:
        return None
    s = sub(origin, a)
    u = dot(s, p)/d
    if u < -edge or u > 1+edge:
        return None
    q = cross(s, e)
    v = dot(ray, q)/d
    if v < -edge or u+v > 1+edge:
        return None
    t = dot(f, q)/d
    return t if 0 <= t <= 1 else None


@dataclass
class Ray:
    name: str
    start: tuple
    end: tuple
    expect: str
    source: str | None = None
    distance: tuple | None = None
    fraction: float = 2.
    hit: dict | None = None

    def matches(self, actual):
        return (self.source is None or actual == self.source or
                actual.startswith(self.source+"/") or actual.startswith(self.source+"["))

    def inspect(self, batch, at, bounds, frame=None, *, target_only=False):
        origin, end = sub(self.start, at), sub(self.end, at)
        if frame is not None:
            axes = (frame.x, frame.y, frame.z)
            origin = tuple(dot(origin, axis) for axis in axes)
            end = tuple(dot(end, axis) for axis in axes)
        if not _overlaps(origin, end, bounds):
            return
        direction = sub(end, origin)
        points = batch.vertices
        idx = batch.indices
        for region in batch.ranges:
            if target_only and not self.matches(region["source"]):
                continue
            for t in range(region["first"], region["first"]+region["count"]):
                i = t*3
                crossing = _crossing(points[idx[i]], points[idx[i+1]], points[idx[i+2]],
                                     origin, direction)
                if crossing is not None and crossing < self.fraction:
                    self.fraction = crossing
                    self.hit = dict(id=batch.identity, source=region["source"], triangle=t,
                                    material=batch.material, distance=length(direction)*crossing)

    def verify(self):
        if self.expect == "clear" and self.hit:
            raise ValueError(f"{self.name} obstructed by {self.hit['source']} "
                             f"at {self.hit['distance']:.4f} m")
        if self.expect == "hit" and not self.hit:
            raise ValueError(f"{self.name} missed its witness surface")
        if self.source is not None:
            actual = self.hit["source"]
            if not self.matches(actual):
                raise ValueError(f"{self.name} expected {self.source}, hit {actual}")
        if self.distance is not None:
            measured = self.hit["distance"]
            if not self.distance[0] <= measured <= self.distance[1]:
                raise ValueError(f"{self.name} expected {self.distance} m, "
                                 f"hit {self.hit['source']} at {measured:.4f} m")
        return dict(name=self.name, start=self.start, end=self.end, expect=self.expect,
                    source=self.source, distance=self.distance, hit=self.hit)


def probes(rows):
    result = []
    names = set()
    for row in rows:
        fields(row, ("name", "from", "to", "expect"), ("grid", "source", "distance"))
        name = label(row["name"])
        if name in names:
            raise ValueError(f"duplicate probe {name}")
        names.add(name)
        start = vector(row["from"], low=-10_000, high=10_000)
        end = vector(row["to"], low=-10_000, high=10_000)
        direction = unit(sub(end, start))
        if row["expect"] not in ("clear", "hit"):
            raise ValueError(f"{name} must expect clear or hit")
        limits = row.get("distance")
        source = row.get("source")
        if "distance" in row or "source" in row:
            if row["expect"] != "hit":
                raise ValueError(f"{name} only hit probes can require a surface or distance")
            if "distance" in row:
                limits = vector(limits, 2, 0, 40_000)
                if limits[0] > limits[1]:
                    raise ValueError(f"{name} expected increasing distance limits")
            if "source" in row and (not isinstance(source, str) or
                    not all(fullmatch(r"[a-z][a-z0-9_]{0,47}(?:\[[0-9]{1,3}\])?", part)
                            for part in source.split("/"))):
                raise ValueError(f"{name} invalid source path")
        if "grid" not in row:
            result.append(Ray(name, start, end, row["expect"], source, limits))
            continue
        # The supplied ray passes through the centre of the grid.
        width, height, columns, rows_count = vector(row["grid"], 4, .001, 100)
        count(columns, 2, 16)
        count(rows_count, 2, 16)
        right = unit(cross(direction, Y if abs(direction[1]) < .99 else X))
        up = cross(right, direction)
        for i in range(columns):
            for j in range(rows_count):
                offset = add(mul(right, width*(i/(columns-1)-.5)),
                             mul(up, height*(j/(rows_count-1)-.5)))
                result.append(Ray(f"{name}[{i},{j}]", add(start, offset), add(end, offset),
                                  row["expect"], source, limits))
    if len(result) > 256:
        raise ValueError("use at most 256 rays including grids")
    return result
