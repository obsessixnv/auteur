"""Directional washes baked into the actual corners of an assembly."""
from array import array
from dataclasses import dataclass
from hashlib import file_digest
from math import cos, sin
from pathlib import Path
from struct import Struct, pack
import subprocess
import sys
from tempfile import TemporaryDirectory

from .space import count, fields, label, scalar, vector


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


def _materials(names, materials):
    if not isinstance(names, (list, tuple)) or not names:
        raise ValueError("a wash needs a list of materials")
    keys = frozenset(label(k) for k in names)
    if len(keys) != len(names) or not keys.issubset(materials):
        raise ValueError("a wash needs distinct known materials")
    return keys


def brushes(items, materials):
    if not isinstance(items, (list, tuple)) or len(items) > 32:
        raise ValueError("washes must be a list of up to 32 entries")
    result = []
    for item in items:
        fields(item, ("materials", "at", "radii", "tint"), ("strength", "grain"))
        keys = _materials(item["materials"], materials)
        result.append(Wash(keys, vector(item["at"]),
                           vector(item["radii"], low=.001), vector(item["tint"], low=0, high=1),
                           scalar(item.get("strength", 1.), 0, 1),
                           scalar(item.get("grain", 0.), 0, 1)))
    return result


@dataclass(frozen=True)
class Recess:
    """Pigment retained where nearby parts of the assembly shelter a corner."""
    materials: frozenset
    tint: tuple
    radius: float
    samples: int

    @classmethod
    def read(cls, item, materials):
        fields(item, ("materials", "radius", "tint"), ("samples",))
        names = _materials(item["materials"], materials)
        return cls(names, vector(item["tint"], low=0, high=1),
                   scalar(item["radius"], .005, 2.), count(item.get("samples", 32), 8, 256))

    @staticmethod
    def version():
        # A cached assembly carries the result of the native intersection code.
        from ..project import ENGINE
        with ENGINE.open("rb") as source:
            return file_digest(source, "sha256").hexdigest()

    def measure(self, pending, jobs):
        from ..project import ENGINE
        # Identical local axes for all batches, even with separate material
        # slots. Put the receivers first in the packet, never in the drawing.
        receivers = [b for b, _ in pending if b.material in self.materials]
        if not receivers:
            return {}
        batches = receivers + [b for b, _ in pending if b.material not in self.materials]
        total = sum(len(b.vertices) for b in batches)
        faces = sum(len(b.indices)//3 for b in batches)
        size = sum(len(b.vertices) for b in receivers)
        if max(total, faces) > 2_000_000 or size*self.samples > 128_000_000:
            raise ValueError("split this assembly into smaller pieces before baking recesses")

        with TemporaryDirectory() as work:
            source, out = Path(work)/"corners", Path(work)/"shelter"
            with source.open("wb") as stream:
                stream.write(pack("<8s3I", b"AUTRC001", total, faces, size))
                point = Struct("<6f")
                for batch in batches:
                    stream.writelines(point.pack(*v[:6]) for v in batch.vertices)
                start = 0
                for batch in batches:
                    stream.write(pack(f"<{len(batch.indices)}I", *(start+i for i in batch.indices)))
                    start += len(batch.vertices)
            result = subprocess.run([ENGINE, "recess", source, "--radius", str(self.radius),
                                     "--samples", str(self.samples), "--jobs", str(jobs),
                                     "--out", out], capture_output=True)
            if result.returncode:
                raise ValueError(f"eng recess failed: {result.stderr.decode(errors='replace').strip()}")
            with out.open("rb") as stream:
                payload = stream.read(13+4*size)
        if len(payload) != 12+4*size or payload[:12] != pack("<8sI", b"AUTRV001", size):
            raise ValueError("invalid recess measurement length, version or count")
        values = array("f")
        values.frombytes(payload[12:])
        if sys.byteorder == "big":
            values.byteswap()
        if not all(0. <= t <= 1. for t in values):
            raise ValueError("invalid recess measurement outside [0,1]")
        weights = {}
        start = 0
        for batch in receivers:
            end = start+len(batch.vertices)
            weights[batch.identity] = (self.tint, memoryview(values)[start:end])
            start = end
        return weights


_RGB = Struct("<3f")
_WHITE = _RGB.pack(1., 1., 1.)


def coat(washes, material, bounds, vertices, recess=None):
    active = [w for w in washes if material in w.materials and w.strength and
              all(lo < a+r and hi > a-r for (lo, hi), a, r in zip(bounds, w.at, w.radii))]
    if not active and recess is None:
        return None
    data = bytearray()
    count = 0
    for index, v in enumerate(vertices):
        r = g = b = 1.
        if recess is not None:
            (red, green, blue), weights = recess
            t = weights[index]
            r, g, b = 1.-(1.-red)*t, 1.-(1.-green)*t, 1.-(1.-blue)*t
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
