"""Right-handed transforms and shared recipe checks. Distances are metres."""

from dataclasses import dataclass
from hashlib import blake2b
from math import cos, isfinite, radians, sin, sqrt
from re import fullmatch

Point = tuple[float, float, float]
ZERO = (0., 0., 0.)
X = (1., 0., 0.)
Y = (0., 1., 0.)
Z = (0., 0., 1.)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def length(a):
    return sqrt(dot(a, a))


def unit(a):
    norm = length(a)
    if norm < 1e-12:
        raise ValueError(f"zero direction at {a}")
    return mul(a, 1 / norm)


def seed_for(seed, name):
    """Keep local variations independent of the order of other features."""
    return int.from_bytes(blake2b(f"{seed}/{name}".encode(), digest_size=8).digest())


def scalar(value, low=0.0001, high=100):
    if type(value) not in (int, float) or not low <= value <= high or not isfinite(value):
        raise ValueError(f"expected a number in [{low}, {high}], got {value!r}")
    return value


def count(value, low=1, high=256):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"expected an integer in [{low}, {high}], got {value!r}")
    return value


def vector(values, size=3, low=-100, high=100):
    if not isinstance(values, (tuple, list)) or len(values) != size:
        raise ValueError(f"expected a vector of length {size}, got {values!r}")
    return tuple(scalar(v, low, high) for v in values)


def label(value):
    if not isinstance(value, str) or not fullmatch(r"[a-z][a-z0-9_]{0,47}", value):
        raise ValueError(f"expected a short lower-case name, got {value!r}")
    return value


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("expected an object")
    missing = sorted(set(required) - obj.keys())
    extra = sorted(obj.keys() - set(required) - set(optional))
    if missing:
        raise ValueError(f"missing {', '.join(missing)}")
    if extra:
        raise ValueError(f"unknown {', '.join(extra)}")


@dataclass(frozen=True, slots=True)
class Frame:
    at: Point = ZERO
    x: Point = X
    y: Point = Y
    z: Point = Z
    scale: float = 1.

    def turn(self, v):
        a, b, c = v
        x, y, z = self.x, self.y, self.z
        return (a*x[0] + b*y[0] + c*z[0],
                a*x[1] + b*y[1] + c*z[1],
                a*x[2] + b*y[2] + c*z[2])

    def point(self, v):
        # Keep the axes orthonormal. Surface normals use turn() directly.
        return add(self.at, self.turn(v if self.scale == 1. else mul(v, self.scale)))

    def local(self, at=ZERO, rotate=ZERO):
        """Apply X, then Y, then Z in degrees, then translate inside this frame."""
        if rotate == ZERO:
            return Frame(self.point(at), self.x, self.y, self.z, self.scale)
        a, b, c = map(radians, rotate)
        sa, ca, sb, cb, sc, cc = sin(a), cos(a), sin(b), cos(b), sin(c), cos(c)
        return Frame(self.point(at),
                     self.turn((cc*cb, sc*cb, -sb)),
                     self.turn((cc*sb*sa - sc*ca, sc*sb*sa + cc*ca, cb*sa)),
                     self.turn((cc*sb*ca + sc*sa, sc*sb*ca - cc*sa, cb*ca)),
                     self.scale)
