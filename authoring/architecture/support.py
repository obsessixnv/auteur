"""Walk support shared by the authored geometry, native box and route inspector."""

from dataclasses import dataclass
from math import atan2, cos, floor, hypot, radians, sin

from .space import Frame, add, count, dot, fields, label, mul, scalar, sub, vector

EPSILON = 1e-6


def point(value):
    return vector(value, low=-10_000, high=10_000)


def flat_distance(a, b):
    return hypot(a[0]-b[0], a[2]-b[2])


def aligned(at, yaw, pitch=0.):
    """Orient local −Z along the direction of travel. Return the native XYZW quaternion."""
    sy, cy = sin(yaw*.5), cos(yaw*.5)
    sp, cp = sin(pitch*.5), cos(pitch*.5)
    return Frame(at, (cos(yaw), 0., -sin(yaw)),
                 (sin(yaw)*sin(pitch), cos(pitch), cos(yaw)*sin(pitch)),
                 (sin(yaw)*cos(pitch), -sin(pitch), cos(yaw)*cos(pitch))), (
                     cy*sp, sy*cp, -sy*sp, cy*cp)


@dataclass(frozen=True)
class StockBox:
    name: str
    source: str
    body: int
    frame: Frame
    rotation: tuple
    size: tuple
    finish: str
    material: str
    bevel: float
    wear: float
    tiles: tuple | None = None

    def limits(self):
        # Half extents and absolute vertical limits for the unpitched walls.
        w, h, d = self.size
        return (w*.5, self.frame.at[1]-h*.5, self.frame.at[1]+h*.5, d*.5)

    def horizontal(self, p):
        v = sub(p, self.frame.at)
        return dot(v, self.frame.x), dot(v, self.frame.z)

    def record(self):
        return dict(name=self.name, body=self.body, at=self.frame.at, size=self.size,
                    rotation=self.rotation, finish=self.finish, material=self.material)


def _stock(row, obstacle):
    required = ("name", "body", "material")
    optional = ("contact", "bevel", "wear", "tiles")
    if obstacle:
        fields(row, required+("at", "size"), optional+("yaw",))
    else:
        fields(row, required+("start", "end", "width", "depth", "kind"),
               optional+("count", "first", "existing"))
    name, finish = label(row["name"]), label(row["material"])
    identity = count(row["body"], 1, 2**32-1)
    contact = label(row.get("contact", "stone"))
    bevel = scalar(row.get("bevel", .009), 0, .35)
    wear = scalar(row.get("wear", .27), 0, 1)
    layout = None
    if "tiles" in row:
        r, c = vector(row["tiles"], 2, 1, 128)
        layout = count(r, 1, 128), count(c, 1, 128)
    return name, identity, finish, contact, bevel, wear, layout


def obstacle(row):
    name, body, finish, contact, bevel, wear, layout = _stock(row, True)
    at = point(row["at"])
    size = vector(row["size"], low=.01)
    frame, rotation = aligned(at, radians(scalar(row.get("yaw", 0), -360, 360)))
    return StockBox(name, f"{name}/wall", body, frame, rotation,
                    size, finish, contact, bevel, wear, layout)


@dataclass(frozen=True)
class Surface:
    name: str
    kind: str
    start: tuple
    end: tuple
    width: float
    length: float
    direction: tuple
    right: tuple
    boxes: list[StockBox]
    existing: bool

    def height(self, along, smooth=False):
        if self.kind == "steps" and not smooth:
            i = min(len(self.boxes)-1, max(0, floor(along*len(self.boxes)/self.length)))
            box = self.boxes[i]
            return box.frame.at[1]+box.size[1]*.5
        return self.start[1]+(self.end[1]-self.start[1])*along/self.length

    def support(self, p, smooth=False):
        rel = sub(p, self.start)
        along = dot(rel, self.direction)
        if not -EPSILON <= along <= self.length+EPSILON:
            return None
        if abs(dot(rel, self.right)) > self.width*.5+EPSILON:
            return None
        return self.height(along, smooth)

    def record(self):
        side = mul(self.right, self.width*.5)
        boundary = [sub(self.start, side), add(self.start, side),
                    add(self.end, side), sub(self.end, side)]
        result = dict(name=self.name, kind=self.kind, start=self.start, end=self.end,
                      width=self.width, length=self.length, boundary=boundary,
                      finish=self.boxes[0].finish, material=self.boxes[0].material,
                      bodies=[b.body for b in self.boxes])
        if self.kind == "steps":
            result["treads"] = [dict(body=b.body, y=b.frame.at[1]+b.size[1]*.5,
                                    at=b.frame.at, size=b.size, rotation=b.rotation)
                                for b in self.boxes]
        else:
            result["normal"] = self.boxes[0].frame.y
        return result


def surface(row, step):
    name, body, finish, contact, bevel, wear, layout = _stock(row, False)
    start, end = point(row["start"]), point(row["end"])
    width, depth = scalar(row["width"], .1), scalar(row["depth"], .02)
    kind = row["kind"]
    if kind not in ("floor", "ramp", "steps"):
        raise ValueError(f"{name} expected floor, ramp or steps")
    existing = row.get("existing", False)
    if type(existing) is not bool or existing and kind != "floor":
        raise ValueError(f"{name} only flat surfaces can bind an existing box")
    if existing and any(key in row for key in ("tiles", "bevel", "wear")):
        raise ValueError(f"{name} configure details on the existing assembly")
    dx, rise, dz = sub(end, start)
    length = scalar(hypot(dx, dz), .1, 100)
    direction = (dx/length, 0., dz/length)
    yaw = atan2(-dx, -dz) if dx else 0. if dz < 0 else radians(180)
    if kind == "floor" and rise != 0:
        raise ValueError(f"{name} floor endpoints differ in height")
    if kind == "ramp" and (abs(rise) < .001 or length/hypot(length, rise) <= .55):
        raise ValueError(f"{name} expected a non-flat ramp with an upward normal over .55")
    steps = 1
    first = rest = 0.
    if kind == "steps":
        steps = count(row.get("count"), 2, 128)
        if length/hypot(length, rise) <= .55:
            raise ValueError(f"{name} stair pitch normal must point upward over .55")
        if rise <= 0 or length/steps < .15:
            raise ValueError(f"{name} draw steps uphill with at least .15 m per tread")
        first = scalar(row.get("first", rise/steps), .001, step)
        rest = scalar((rise-first)/(steps-1), .001, step)
    elif "count" in row or "first" in row:
        raise ValueError(f"{name} only steps use count or first")
    pitch = atan2(rise, length) if kind == "ramp" else 0.
    boxes = []
    for i in range(steps):
        x, _, z = add(start, mul(direction, length*(i+.5)/steps))
        y = start[1]+first+rest*i if steps > 1 else start[1]+rise*.5
        frame, rotation = aligned((x, y, z), yaw, pitch)
        frame = frame.local((0., -depth*.5, 0.))
        size = width, depth, scalar(length/(steps*cos(pitch)), .01)
        source = f"{name}/tread[{i}]" if steps > 1 else f"{name}/deck"
        boxes.append(StockBox(name, source, body+i, frame, rotation, size, finish,
                              contact, bevel, wear, layout))
    return Surface(name, kind, start, end, width, length, direction, boxes[0].frame.x,
                   boxes, existing)


def nearest(surfaces, p, step, smooth=False):
    """Select the closest supported height within the permitted upward or downward step."""
    best = None
    for deck in surfaces:
        h = deck.support(p, smooth)
        if h is None or abs(p[1]-h) > step+EPSILON:
            continue
        if best is None or abs(p[1]-h) < abs(p[1]-best[1]):
            best = (deck, h)
    return best
