"""Memorials in the House of Wax.

Positions and control data are metres in the level. Inside each sculpture the
artist works in millimetres, facing +Z with +X on the viewer's right.
"""
from dataclasses import dataclass
from math import cos, radians, sin
from pathlib import Path

from atelier.cut import add, compose, mul, rot, rx, ry, rz


@dataclass(frozen=True)
class Memorial:
    name: str
    eyes: tuple
    tilt: tuple
    fruit: tuple
    side: int

    @property
    def basis(self):
        tilt, turn, cant = self.tilt
        return compose(ry(turn), compose(rx(tilt), rz(cant)))

    @property
    def tear(self):
        return add(self.eyes, rot(self.basis, (self.side*25, -16, 97)))


MEMORIALS = (
    Memorial("Lien", (4, 1876, 62), (-.143, .095, .065), (0, 1573, 367), 1),
    Memorial("Maud", (39, 1831, 84), (.048, -.101, -.16), (-126, 1515, 326), -1),
    Memorial("Rhea", (-52, 1767, 164), (.307, .126, .078), (25, 1380, 374), 1),
)


@dataclass(frozen=True)
class Seat:
    guest: Memorial
    first: int
    at: tuple
    yaw: float
    live: bool

    def world(self, point):
        return add(self.at, rot(ry(radians(self.yaw)), mul(point, .001)))

    def anchor(self, offset, point):
        half = radians(self.yaw)/2
        owner = self.first + offset
        return [f"{owner}.body static", f"{owner}.shape ball .01", f"{owner}.collision off",
                f"{owner}.position {numbers(*self.world(point))}",
                f"{owner}.rotation 0 {sin(half):.10g} 0 {cos(half):.10g}"]


def numbers(*items):
    return " ".join(f"{n:.10g}" for n in items)


def _seats(placements):
    seats = [Seat(guest, 31000+i*1000, tuple(place["at"]), place["yaw"], place["live"])
             for i, (guest, place) in enumerate(zip(MEMORIALS, placements, strict=True))]
    if sum(s.live for s in seats) > 1:
        raise ValueError("Only one memorial can carry the living graft")
    return seats


def install(t, placements):
    """Add physical plinths, a camera stop at each figure and the moving tear.

    The weep marker holds world coordinates at the drop, the fruit and the
    lamp. 'body' and 'pear' are collision-free bodies created by bake().
    'fall' is the vertical distance the tear travels before it disappears.
    """
    for s in _seats(placements):
        t.box(s.world((0, 407, 0)), (1.49, .814, 1.074), "stone", s.yaw)
        t.box(s.world((0, 1393, 17)), (.592, 1.14, .57), "stone", s.yaw, camera_only=True)
        if s.live:
            tear = s.guest.tear
            lamp = s.world(add(tear, (0, -26, 129)))
            light = t.light(lamp, (1, .7, .31), 25, .71)
            t.mark("weep", s.world(tear), body=s.first+76, pear=s.first+75,
                   fruit=s.world(s.guest.fruit), lamp=lamp, light=light, fall=.196,
                   axis=rot(ry(radians(s.yaw)), (0, 0, 1)))


def bake(dest: Path, placements, *, draft: bool) -> str:
    """Write all the sculpted surfaces, including the moving pear and tear."""
    from .press import Chapel

    root = Path(dest)/"effigies"
    root.mkdir(exist_ok=True, parents=True)
    records, count = [], 0
    for s in _seats(placements):
        chapel = Chapel(s, draft)
        chapel.sculpt()
        count += chapel.triangles()
        records.extend(chapel.save(root))
    if count > 260_000:
        raise ValueError(f"{count} triangles across the House of Wax")
    return "\n".join(records)+"\n"
