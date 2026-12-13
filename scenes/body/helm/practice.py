"""A compass and distance rings for the flat steering field."""
from itertools import count
from math import cos, sin, tau


def decoration() -> list[str]:
    lines = ["90.view 45", "90.position 1.19 1.94 -3.08", "90.target 0 .99 0"]
    ids = count(400)

    def mark(text, size, x, y, z):
        n = next(ids)
        lines.extend([f"{n}.label {text}", f"{n}.size {size:g}",
                      f"{n}.position {x:g} {y:g} {z:g}"])

    def circle(radius, steps):
        for i in range(steps):
            angle = tau * i / steps
            yield i, round(radius * sin(angle), 4) or 0, round(radius * cos(angle), 4) or 0

    # +Z is north and a left turn from north faces +X. Keep the bearings
    # well beyond the field so a few steps hardly move them on the horizon.
    compass = ("N", "NW", "W", "SW", "S", "SE", "E", "NE")
    for i, x, z in circle(540, len(compass)):
        mark(compass[i], 17 if i % 2 == 0 else 13, x, 30, z)
        mark("-", 15, x, 14, z)

    # Put the numbers on the diagonals to leave the axes clear for shoes.
    # A full stop occupies the bottom two rows of the seven-row font.
    for radius, steps in [(1, 16), (2, 32), (4, 48), (8, 32)]:
        for i, x, z in circle(radius, steps):
            quadrant = i % (steps // 4)
            if quadrant == steps // 8 and radius in (2, 4):
                mark(f"{radius}M", .13 if radius == 2 else .155, x, .083, z)
            elif quadrant == 0 and radius >= 4:
                mark("+", .18, x, .069, z)
            else:
                size = .11 + .017 * radius
                mark(".", size, x, size * .53, z)
    return lines
