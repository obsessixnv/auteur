"""Directional washes baked into the actual corners of an assembly."""
from dataclasses import dataclass
from math import cos, sin
from struct import Struct

from .space import fields, label, scalar, vector


@dataclass(frozen=True)
class Wash:
    materials: frozenset
    at: tuple
    radii: tuple
    tint: tuple
    strength: float
    grain: float

    def weight(self, x, y, z):
        a, b, c = self.at
        w, h, d = self.radii
        s = 1 - ((x-a)/w)**2 - ((y-b)/h)**2 - ((z-c)/d)**2
        if s <= 0.:
            return 0.
        amount = s*s*(3-2*s)
        if self.grain:
            # Small-scale runnels are longer along the upright axis. Evaluate
            # in metres so split corners, adjoining pieces and UV seams agree.
            flow = (.31*sin(x*17+z*2.7+y*2.54) + .342*cos(x*4.5-z*38.13-y*3.1)
                    + .215*sin(x*51.29+z*63.1+y*11.54) + .131*cos(x*106.9-z*100.6-y*36.345))
            amount += 1.54*self.grain*flow*s
        return min(1., max(0., self.strength*amount))


def brushes(items, materials):
    if not isinstance(items, (list, tuple)) or len(items) > 32:
        raise ValueError("washes must be a list of up to 32 entries")
    result = []
    for item in items:
        fields(item, ("materials", "at", "radii", "tint"), ("strength", "grain"))
        names = item["materials"]
        if not isinstance(names, (list, tuple)) or not names:
            raise ValueError("a wash needs a list of materials")
        keys = frozenset(label(k) for k in names)
        if len(keys) != len(names) or not keys.issubset(materials):
            raise ValueError("a wash needs distinct known materials")
        result.append(Wash(keys, vector(item["at"]),
                           vector(item["radii"], low=.001), vector(item["tint"], low=0, high=1),
                           scalar(item.get("strength", 1.), 0, 1),
                           scalar(item.get("grain", 0.), 0, 1)))
    return result


_RGB = Struct("<3f")
_WHITE = _RGB.pack(1., 1., 1.)


def coat(washes, material, bounds, vertices):
    active = [w for w in washes if material in w.materials and w.strength and
              all(lo < a+r and hi > a-r for (lo, hi), a, r in zip(bounds, w.at, w.radii))]
    if not active:
        return None
    data = bytearray()
    count = 0
    for v in vertices:
        r = g = b = 1.
        for wash in active:
            t = wash.weight(*v[:3])
            if t:
                red, green, blue = wash.tint
                r *= 1.-(1.-red)*t
                g *= 1.-(1.-green)*t
                b *= 1.-(1.-blue)*t
        pixel = _RGB.pack(r, g, b)
        count += pixel != _WHITE
        data.extend(pixel)
    return (count, data) if count else None
