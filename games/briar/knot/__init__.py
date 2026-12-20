"""The living Knot at the far end of Crown Garden.

The sculpture faces +Z. Poses are local millimetres. The public placement,
terrain hooks and joint bodies all use world metres.
"""
from pathlib import Path
from math import isfinite

from atelier.cut import add, mul

FIRST = 35500
EYES = (-421, 1932, -48)
CROWN = (-177, 3044, -533)
HINGE = (0, 658, 0)
HAND = (-580, 1442, 468)


def _origin(at):
    x, y, z = at
    if not all(map(isfinite, (x, y, z))):
        raise ValueError("Invalid Knot centre")
    return x, y, z


def install(t, at):
    """Add the two roots and the narrow stop below the crossing.

    The hinge and eyes are light sockets. The seam is the cut contact at
    age 109. The hand is the palm centre at crown 121. The bud is the body
    of the seed while it travels. Both actions start on the same foot mark.
    """
    base = _origin(at)

    def place(p):
        return add(base, mul(p, .001))

    t.box(place((-666, 1030, -238)), (.51, 2.06, .637), "wood", 0)
    t.box(place((767, 1112, -980)), (.56, 2.224, .52), "wood", 0)
    t.box(place((12, 405, -187)), (.89, .81, .388), "wood", 0)
    t.mark("knot", base, foot=place((-86, 0, 1047)), seam=place(HINGE),
           hinge=place(add(HINGE, (0, 0, 85))), hand=place(HAND), bud=FIRST+16,
           eyes=place(add(EYES, (18, 5, 173))), bloom=place(CROWN))


def bake(dest: Path, at, *, draft: bool) -> str:
    """Write knot/ and rules/knot.ts. Pose with briarKnot(w, act, age).

    'cut' and 'crown' are clamped to 204. Passing null resets both choices.
    The code uses absolute positions, so an ending may be skipped directly.
    """
    from .bench import Knot
    root = Path(dest)
    work = Knot(_origin(at), draft)
    work.sculpt()
    return work.finish(root)
