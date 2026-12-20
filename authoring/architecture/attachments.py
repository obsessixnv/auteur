"""Check that the named features of a rigid assembly meet on the built mesh."""

from collections import defaultdict
from dataclasses import dataclass, field
from math import sqrt

from .space import add, count, cross, dot, fields, label, scalar, sub

MAX_COMPARISONS = 2_000_000
_FIRST_PASS = 256


def _separate(axis, a, b, tolerance):
    margin = tolerance*sqrt(dot(axis, axis))
    u, v, w = dot(axis, a[0]), dot(axis, a[1]), dot(axis, a[2])
    x, y, z = dot(axis, b[0]), dot(axis, b[1]), dot(axis, b[2])
    return max(x, y, z)+margin < min(u, v, w) or min(x, y, z) > max(u, v, w)+margin


def _touch(a, b, tolerance):
    """Triangle separating axes, including in-plane axes for coplanar faces."""
    def edges(t):
        return sub(t[1], t[0]), sub(t[2], t[1]), sub(t[0], t[2])

    u, v = edges(a), edges(b)
    n, m = cross(u[0], u[1]), cross(v[0], v[1])
    if _separate(n, a, b, tolerance) or _separate(m, a, b, tolerance):
        return False
    for edge in u:
        if _separate(cross(n, edge), a, b, tolerance):
            return False
        for other in v:
            if _separate(cross(edge, other), a, b, tolerance):
                return False
    return not any(_separate(cross(m, edge), a, b, tolerance) for edge in v)


class _Region:
    """Split only the pieces whose bounds overlap at least one other piece."""

    def __init__(self, faces):
        self.faces = faces
        self.children = None
        self.low = tuple(min(p[i] for t in faces for p in t) for i in range(3))
        self.high = tuple(max(p[i] for t in faces for p in t) for i in range(3))

    def divide(self):
        if self.children is None:
            axis = max(range(3), key=lambda k: self.high[k]-self.low[k])
            self.faces.sort(key=lambda t: t[0][axis]+t[1][axis]+t[2][axis])
            mid = len(self.faces)//2
            self.children = _Region(self.faces[:mid]), _Region(self.faces[mid:])
        return self.children

    def overlaps(self, other, tolerance):
        for i in range(3):
            if self.low[i] > other.high[i]+tolerance or other.low[i] > self.high[i]+tolerance:
                return False
        return True


@dataclass
class Attachment:
    name: str
    groups: tuple
    tolerance: float
    parts: dict = field(default_factory=lambda: defaultdict(list))
    triangles: int = 0
    tests: int = 0

    def inspect(self, batch, at):
        self.triangles += len(batch.indices)//3
        if self.triangles > 400_000:
            raise ValueError(f"{self.name} attachment exceeds 400000 triangles")
        points = [add(at, v) for v in batch.vertices]
        ix = batch.indices
        for region in batch.ranges:
            start = 3*region["first"]
            faces = self.parts[region["source"]]
            faces.extend((points[ix[i]], points[ix[i+1]], points[ix[i+2]])
                         for i in range(start, start+3*region["count"], 3))

    def _charge(self, amount):
        self.tests += amount
        if self.tests > MAX_COMPARISONS:
            raise ValueError(f"{self.name} attachment exceeds comparison budget")

    def _intersects(self, pending, stop=None):
        """Keep unvisited branches on the stack when a pair needs more work."""
        while pending:
            if stop is not None and self.tests >= stop:
                return None
            self._charge(1)
            a, b = pending.pop()
            if not a.overlaps(b, self.tolerance):
                continue
            if len(a.faces) < len(b.faces):
                a, b = b, a
            if len(a.faces) == 1:
                if _touch(a.faces[0], b.faces[0], self.tolerance):
                    return True
                continue
            left, right = a.divide()
            pending.append((right, b))
            pending.append((left, b))
        return False

    def _pairs(self, boxes):
        axis = max(range(3), key=lambda i: max(b.high[i] for b in boxes.values()) -
                   min(b.low[i] for b in boxes.values()))
        active, pairs = [], []
        for key in sorted(boxes, key=lambda k: (boxes[k].low[axis], k)):
            box = boxes[key]
            self._charge(len(active))
            active = [k for k in active if boxes[k].high[axis]+self.tolerance >= box.low[axis]]
            for other in active:
                region = boxes[other]
                if box.overlaps(region, self.tolerance):
                    # Deep overlaps often connect whole branches. Check them
                    # before spending time on the small incidental overlaps.
                    depth = sum(min(box.high[d], region.high[d])-max(box.low[d], region.low[d])
                                for d in range(3))
                    pairs.append((-depth, key, other))
            active.append(key)
        pairs.sort()
        return pairs

    def verify(self, built):
        for group in self.groups:
            if group not in built:
                raise ValueError(f"{self.name} missing attachment assembly {group}")
        if not self.parts:
            raise ValueError(f"{self.name} has no attachment geometry")
        boxes = {k: _Region(faces) for k, faces in self.parts.items()}
        parents = {name: name for name in boxes}

        def root(key):
            while parents[key] != key:
                parents[key] = parents[parents[key]]
                key = parents[key]
            return key

        # A pair of wide, nearly parallel surfaces can be expensive to rule
        # out. Look for shorter paths through their neighbours first.
        deferred = []
        for _, left, right in self._pairs(boxes):
            a, b = root(left), root(right)
            if a == b:
                continue
            pending = [(boxes[left], boxes[right])]
            hit = self._intersects(pending, self.tests+_FIRST_PASS)
            if hit is None:
                deferred.append((left, right, pending))
            elif hit:
                parents[b] = a

        for left, right, pending in deferred:
            a, b = root(left), root(right)
            if a != b and self._intersects(pending):
                parents[b] = a

        clusters = defaultdict(list)
        for key in sorted(boxes):
            clusters[root(key)].append(key)
        if len(clusters) != 1:
            groups = sorted(clusters.values(), key=lambda c: (-len(c), c[0]))

            def locate(key):
                box = boxes[key]
                centre = tuple(round((a+b)*.5, 5) for a, b in zip(box.low, box.high))
                return f"{key} at {centre}"

            examples = ", ".join(locate(c[0]) for c in groups[1:5])
            raise ValueError(f"{self.name} attachment has {len(groups)} disconnected groups "
                             f"among {len(boxes)} sources. Outside {groups[0][0]}: {examples}")
        return dict(name=self.name, assemblies=list(self.groups), tolerance=self.tolerance,
                    sources=len(boxes), triangles=self.triangles, groups=1, comparisons=self.tests)


def attachments(rows):
    count(len(rows), 0, 16)
    checks, names = [], set()
    for row in rows:
        fields(row, ("name", "assemblies", "tolerance"))
        name = label(row["name"])
        if name in names:
            raise ValueError(f"duplicate attachment {name}")
        names.add(name)
        selection = row["assemblies"]
        if not isinstance(selection, (list, tuple)) or not selection:
            raise ValueError(f"{name} needs an array of assembly names")
        groups = tuple(map(label, selection))
        if len(set(groups)) != len(groups):
            raise ValueError(f"{name} has a repeated assembly")
        checks.append(Attachment(name, groups, scalar(row["tolerance"], 0, .01)))
    return checks
