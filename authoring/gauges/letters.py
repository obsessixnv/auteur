"""Inscription capitals drawn for the strip. One cap height is ten pen units."""

from math import ceil, hypot

from .plate import Plate, ramp


ROUND = ((4, 0), (6.2, .5), (7.5, 2), (8, 4), (8, 6), (7.5, 8),
         (6.2, 9.5), (4, 10), (1.8, 9.5), (.5, 8), (0, 6), (0, 4),
         (.5, 2), (1.8, .5), (4, 0))
BOWL = ((0, 10), (0, 0), (4.4, 0), (6, .5), (6.8, 1.7), (6.8, 3.2),
        (6, 4.5), (4.4, 5), (0, 5))
OPEN = ((7.5, 1), ROUND[1], *ROUND[:5:-1], (7.5, 9))
STROKES = {
    "A": [((0, 10), (4, 0), (8, 10)), ((1.5, 6.4), (6.5, 6.4))],
    "B": [BOWL, ((4.4, 5), (6.3, 5.5), (7.1, 6.8), (7.1, 8.3), (6.2, 9.5), (4.5, 10), (0, 10))],
    "C": [OPEN],
    "D": [((0, 0), (0, 10), *ROUND[7::-1], (0, 0))],
    "E": [((6.5, 0), (0, 0), (0, 10), (6.5, 10)), ((0, 4.8), (5.2, 4.8))],
    "F": [((6.6, 0), (0, 0), (0, 10)), ((0, 4.8), (5.2, 4.8))],
    "G": [(*OPEN, (7.5, 5.7), (4.7, 5.7))],
    "H": [((0, 0), (0, 10)), ((7.3, 0), (7.3, 10)), ((0, 4.8), (7.3, 4.8))],
    "I": [((0, 0), (0, 10))],
    "J": [((4.6, 0), (4.6, 8), (4, 9.5), (2.4, 10), (.6, 9.5), (0, 8.1))],
    "K": [((0, 0), (0, 10)), ((7, 0), (0, 6.6)), ((2.8, 4), (7.6, 10))],
    "L": [((0, 0), (0, 10), (6.5, 10))],
    "M": [((0, 10), (0, 0), (4.8, 9.5), (9.5, 0), (9.5, 10))],
    "N": [((0, 10), (0, 0), (7.8, 10), (7.8, 0))],
    "O": [ROUND],
    "P": [BOWL],
    "Q": [ROUND, ((4.6, 7.3), (7.8, 10.6), (9.5, 11.1))],
    "R": [BOWL, ((3.5, 5), (6.1, 9.1), (7.9, 10))],
    "S": [((6.4, 1.4), (5.1, .3), (3.3, 0), (1.4, .4), (.3, 1.6), (.3, 3),
           (1.6, 4.2), (5.4, 5.8), (6.7, 7), (6.7, 8.4), (5.5, 9.6), (3.4, 10), (1.3, 9.6), (0, 8.5))],
    "T": [((0, 0), (7.6, 0)), ((3.8, 0), (3.8, 10))],
    "U": [((0, 0), (0, 6.8), (.6, 8.7), (2.1, 9.7), (3.8, 10), (5.5, 9.7), (7, 8.7), (7.6, 6.8), (7.6, 0))],
    "V": [((0, 0), (4.1, 10), (8.2, 0))],
    "W": [((0, 0), (3.5, 10), (6, 2.2), (8.5, 10), (12, 0))],
    "X": [((0, 0), (7.6, 10)), ((7.6, 0), (0, 10))],
    "Y": [((0, 0), (4, 5), (8, 0)), ((4, 5), (4, 10))],
    "Z": [((0, 0), (7.1, 0), (0, 10), (7.1, 10))],
    "-": [((0, 5.6), (4.8, 5.6))],
    "'": [((1, 0), (0, 2.8))],
}


def inscription(name, span):
    """Fit the name and its shadow within the available strip length."""
    text = name.strip().upper()
    if not name.isascii() or not text or set(text)-set(STROKES)-{" "}:
        raise ValueError(f"{name!r} needs a name in A–Z, space, hyphen or apostrophe")
    letters = []
    x = 0
    for char in text:
        if char == " ":
            x += 4.4
            continue
        paths = STROKES[char]
        letters.append((x, paths))
        x += max(px for path in paths for px, _ in path)+4.2
    extent = x-4.2
    scale = min(.70, (span-9)/max(1, extent))
    if scale < .56:
        raise ValueError(f"{name!r} is too long for the strip. Shorten it or increase its width.")
    width = ceil(extent*scale)+38
    plate = Plate(width, 22)
    plate.shade(width*.5, 11, width*.5, 11)
    gold = ramp((255, 246, 216, 255), (253, 229, 188, 255), (240, 205, 155, 255))

    for shadow in (True, False):
        ink = (9, 10, 14, 255) if shadow else lambda y: gold((y-6.5)/8)
        weight = 1.1 if shadow else 0
        for offset, paths in letters:
            for path in paths:
                # Centre crossbars on sample centres even at 640 × 360.
                # A line thinner than one logical unit can otherwise disappear.
                points = [((offset+px-.5*extent)*scale+.5*width, 6.5+.8*py+.4*shadow)
                          for px, py in path]
                for i, ((a, b), (u, v)) in enumerate(zip(points, points[1:])):
                    dy = abs(b-v)/hypot(a-u, b-v)
                    stroke = .76+.34*dy+weight
                    plate.line(ink, stroke, (a, b), (u, v))
                    if i:
                        plate.disc(ink, a, b, stroke*.5)
                for end, near in ((0, 1), (-1, -2)):
                    a, b = points[end]
                    u, v = points[near]
                    if path[end][1] in (0, 10) and abs(b-v) > 2:
                        plate.line(ink, .68+weight, (a-1, b), (a+1, b))
                    elif b == v and abs(a-u) >= 3 and path[end][1] in (0, 10):
                        step = .9 if path[end][1] <= 5 else -.9
                        plate.line(ink, .68+weight, (a, b), (a, b+step))
    return plate
