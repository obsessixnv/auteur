"""Independent CPU reconstruction of the native skin from frame observations."""
import base64
import csv
import json
from math import dist
import struct

from scenes.body.porter.loom import BONES, origin
from .build import parents
from .model import centre, mul

IDS = (10, 11, 12, 20, 21, 22, 23, 24, 30, 31, 32, 33, 34)
CENTRES = [centre(i) for i in range(len(IDS))]


def poses(field):
    data = field.split()
    assert len(data) % 8 == 0
    return {int(data[i]): tuple(map(float, data[i+1:i+8])) for i in range(0, len(data), 8)}


def transform(pose, rest):
    dx, dy, dz, x, y, z, w = pose
    a, b, c = 1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)
    d, e, f = 2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)
    g, h, k = 2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)
    i, j, l = rest
    return (a, b, c, dx*1000-a*i-b*j-c*l,
            d, e, f, dy*1000-d*i-e*j-f*l,
            g, h, k, dz*1000-g*i-h*j-k*l)


def posed(p, m):
    x, y, z = p
    a, b, c, u, d, e, f, v, g, h, k, w = m
    return a*x+b*y+c*z+u, d*x+e*y+f*z+v, g*x+h*y+k*z+w


def deform(p, blend, matrices):
    i, j, t = blend
    ax, ay, az = posed(p, matrices[i])
    if not t:
        return ax, ay, az
    bx, by, bz = posed(p, matrices[j])
    return ax+t*(bx-ax), ay+t*(by-ay), az+t*(bz-az)


def load_model(path):
    """Decode the exported bytes, joining identical positions across UV cuts."""
    model = json.loads(path.read_text())
    raw = base64.b64decode(model["buffers"][0]["uri"].split(",", 1)[1])
    primitive = model["meshes"][0]["primitives"][0]

    def read(key, layout):
        idx = primitive["indices"] if key == "indices" else primitive["attributes"][key]
        view = model["bufferViews"][model["accessors"][idx]["bufferView"]]
        start = view["byteOffset"]
        return struct.iter_unpack("<"+layout, raw[start:start+view["byteLength"]])

    welded, blends, mapping = {}, [], []
    for p, ids, weights in zip(read("POSITION", "3f"), read("JOINTS_0", "4H"), read("WEIGHTS_0", "4f"), strict=True):
        assert weights[2:] == (0., 0.) and abs(sum(weights)-1) < 1e-6
        key = mul(p, 1000)
        i = welded.setdefault(key, len(welded))
        blend = ids[0], ids[1], weights[1]
        if i == len(blends):
            blends.append(blend)
        assert blends[i] == blend
        mapping.append(i)
    indices = [mapping[i] for i, in read("indices", "H")]
    return list(welded), blends, indices


class Trial:
    def __init__(self, path):
        points, blends, indices = load_model(path)
        self.n = len(points)
        self.sole = {}
        for bone in (5, 10):
            # Below the welt the complete outsole follows the foot rigidly.
            self.sole[bone] = [p for p, b in zip(points, blends)
                               if b[0] == bone and b[2] == 0 and p[1] < 40]
        self.glove = [p for p, b in zip(points, blends) if b == (12, 0, 0) and p[1] < 850]
        self.pivots = [(i, b[1], mul(origin(i), 1000)) for i, b in enumerate(BONES[:13]) if b[1] is not None]
        # Only edges with different weights can change length. Accumulate
        # these once in the bind pose, including diagonals and texture seams.
        pairs = set()
        # The seat spans the entire width of both thighs. Account for
        # triangles crossing either depth boundary of the 360 mm board.
        self.seat = {i: (p, b) for i, (p, b) in enumerate(zip(points, blends))
                     if b[0] in (2, 3, 4, 8, 9) and 350 < p[1] < 1100}
        self.seat_edges = []
        for k in range(0, len(indices), 3):
            ids = indices[k:k+3]
            for a, b in zip(ids, ids[1:]+ids[:1]):
                if a < b and a in self.seat and b in self.seat:
                    self.seat_edges.append((a, b))
                if blends[a] != blends[b]:
                    pairs.add((min(a, b), max(a, b)))
        self.edges = [(a, b, dist(points[a], points[b])) for a, b in sorted(pairs)]
        self.moving = [(i, points[i], blends[i]) for i in sorted({i for e in pairs for i in e})]
        self.mounted = parents(IDS)

    def seat_height(self, matrices):
        pts = {i: deform(p, b, matrices) for i, (p, b) in self.seat.items()}
        assert all(abs(x) < 750 for x, y, z in pts.values())
        bottom = min((y for x, y, z in pts.values() if -610 <= z <= -250), default=1e6)
        for a, b in self.seat_edges:
            _, y, z = pts[a]
            _, v, w = pts[b]
            for boundary in (-610, -250):
                if (z-boundary)*(w-boundary) < 0:
                    bottom = min(bottom, y+(v-y)*(boundary-z)/(w-z))
        assert bottom < 1e6
        return bottom-455

    def audit(self, path, *, bench=False, extra_mounts=()):
        errors = {}
        counts = dict(contact_samples=0, supported_samples=0, planted_samples=0,
                      both_thighs_on_bench=0, left_landings=0, right_landings=0)
        planted = {5: False, 10: False}
        pairs = self.edges
        now = [None]*self.n
        largest = ratio = 0.
        with path.open(newline="") as src:
            for row in csv.DictReader(src, delimiter="\t"):
                tick = int(row["tick"])

                def measure(name, value):
                    if name not in errors or value > errors[name]["mm"]:
                        errors[name] = dict(mm=value, tick=tick)

                bodies = poses(row["bodies"])
                supports = set(row["contacts"].split())
                gear = poses(row["mounts"])
                assert set(gear) == set(self.mounted).union(extra_mounts)
                for part, parent in self.mounted.items():
                    assert bodies[parent] == gear[part], (tick, part, parent)
                matrices = [transform(bodies[ident], c) for ident, c in zip(IDS, CENTRES, strict=True)]
                measure("furthest_chest_z", bodies[10][2]*1000)
                for i, parent, pivot in self.pivots:
                    measure("anchor_separation", dist(posed(pivot, matrices[i]), posed(pivot, matrices[parent])))
                for bone, points in self.sole.items():
                    a, b, c, d = matrices[bone][4:8]
                    bottom = min(a*x+b*y+c*z+d for x, y, z in points)
                    # Reference rig foot collider in scenes/body/rig.py.
                    corner = bodies[IDS[bone]][1]*1000-abs(a)*72.5-abs(b)*45-abs(c)*143
                    measure("floor_penetration", max(0, -bottom))
                    if abs(corner) <= 3:
                        counts["supported_samples"] += 1
                        measure("supported_sole_error", abs(bottom-corner))
                    # Like the helm judge, distinguish contact history
                    # from current geometric support on this flat deck.
                    contact = f"1:{IDS[bone]}" in supports
                    down = contact and corner <= 10
                    counts["planted_samples"] += down
                    if down and not planted[bone] and tick > 1:
                        counts["left_landings" if bone == 5 else "right_landings"] += 1
                    planted[bone] = down
                    if contact:
                        counts["contact_samples"] += 1
                        measure("contact_sole_gap", abs(bottom))
                        measure("contact_collider_gap", abs(corner))
                        measure("contact_sole_error", abs(bottom-corner))
                a, b, c, d, e, f, g, h = matrices[12][4:12]
                measure("highest_glove", max(a*x+b*y+c*z+d for x, y, z in self.glove))
                measure("forward_glove", max(e*x+f*y+g*z+h for x, y, z in self.glove)-bodies[10][2]*1000)
                if bench and {"2:20", "2:30"}.issubset(supports):
                    counts["both_thighs_on_bench"] += 1
                    seat = self.seat_height(matrices)
                    measure("seat_penetration", max(0, -seat))
                    measure("seat_gap", max(0, seat))
                    if tick >= 575:
                        measure("settled_seat_error", abs(seat))
                for i, p, blend in self.moving:
                    now[i] = deform(p, blend, matrices)
                for i, j, before in pairs:
                    length = dist(now[i], now[j])
                    if length-before > largest:
                        largest = length-before
                        errors["edge_extension"] = dict(mm=largest, tick=tick, vertices=[i, j], initial_mm=before)
                    if length > ratio*before:
                        ratio = length/before
                        errors["edge_ratio"] = dict(ratio=ratio, tick=tick, vertices=[i, j], initial_mm=before)
        return dict(frames=tick+1, changing_edges=len(pairs), **counts, **errors)
