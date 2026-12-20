"""The watch over the windlass.

An octagonal louvre straddles the ridge above the axle. The front gutter
discharges through the outside cheeks, clear of the travelling doors.
"""

from math import atan2, cos, degrees, hypot, sin
from random import Random

from . import towerwork
from .mason import along, block, group, line, piece, radial, turn


def louvre():
    seam = [
        turn("iron", (0, 0, 0), [(.676, -.234), (.751, -.029), (.784, .109),
             (.686, .158)], 8, smooth=False),
        turn("copper", (0, 0, 0), [(.742, .061), (.837, .108), (.794, .166),
             (.724, .191)], 8, smooth=False),
        turn("oak", (0, 0, 0), [(.712, .135), (.667, .272), (.611, .358),
             (.603, 1.129), (.706, 1.187)], 8, smooth=False),
        turn("nosing", (0, 0, 0), [(.681, .177), (.733, .217), (.71, .269),
             (.648, .316)], 8, smooth=False),
        turn("copper", (0, 0, 0), [(.617, 1.047), (.729, 1.135), (.779, 1.208)], 8,
             smooth=False),
        turn("copper", (.604, 0, 0), [(.078, .213), (.094, .279), (.069, .373),
             (.056, .944), (.093, 1.051), (.082, 1.15)], 6, repeat=radial(8)),
        turn("iron", (.683, 1.143, 0), [(.089, -.062), (.101, .211), (.018, .523)],
             6, smooth=False, repeat=radial(8)),
    ]
    pane = [(-.126, 0), (.126, 0), (.126, .442), (.087, .539),
            (0, .639), (-.087, .539), (-.126, .442)]
    face = [
        piece("panel", "ember", (0, .368, .563), points=pane, depth=.028),
        line("nosing", (0, .368, .593), [(x, y, 0) for x, y in pane], .046, 7, closed=True),
        block("iron", (0, .612, .604), (.027, .563, .068)),
        block("oak", (0, .462, .602), (.296, .042, .109), .006,
              rotate=(22, 0, 0), repeat=along(3, y=.149)),
        block("copper", (0, .351, .592), (.387, .064, .214), .012),
        turn("gilt", (0, 1.047, .623), [(.023, -.081), (.062, .009), (.019, .081)], 7),
    ]
    return group((0, 6.649, 1.169), [
        group((0, 0, 0), seam, 22.5),
        group((0, 0, 0), face, repeat=radial(8)),
        towerwork.fleche((0, 1.185, 0), .842, 1.683, 10),
    ], scale=.832)


def tiles():
    """Lay the short slates back into the older mill roof at the north end."""
    rng = Random(6136)
    parts = []
    length = hypot(1.6735, 1.774)
    rake = atan2(1.6735, 1.774)
    pitch = length/10
    for s in (-1, 1):
        for j in range(10):
            shift = .5*(j%2)
            for i in range(13+j%2):
                start = -1.279+shift*.014 + max(0, i-shift)*.247
                stop = -1.279+shift*.014 + min(13, i+1-shift)*.247
                d = (j+.5)*pitch + rng.uniform(-.011, .011)
                x = sin(rake)*d + cos(rake)*.093
                y = 6.712 - cos(rake)*d + sin(rake)*.093
                parts.append(block("slate" if rng.random()<.111 else "lapis",
                     (s*x, y, (start+stop)/2), (.043, pitch+.042, stop-start-.009),
                     rotate=(0, 0, s*(degrees(rake)+3.6))))
        for z in (-1.194, -.606, 1.507, 1.891):
            parts.append(line("copper", (0, 0, z), [(0, 6.824, 0), (1.691*s, 5.052, 0),
                              (1.736*s, 4.971, 0)], .038, 7))
    return [
        *parts,
        block("iron", (0, 6.733, .294), (.311, .207, 3.533), .031),
        block("copper", (0, 6.836, .317), (.337, .077, 3.584), .017),
    ]


def barge():
    """Both of the original gilt shoots are bedded into the dark fillet."""
    bed = [
        piece("panel", "slate", (0, 5.094, 1.618), points=[(-.491, 0), (.491, 0),
              (.456, .525), (0, 1.034), (-.456, .525)], depth=.082, bevel=.012),
        turn("copper", (0, 5.163, 1.645), [(.083, -.074), (.099, -.016),
             (.072, .069)], 8, smooth=False),
    ]
    parts = [
        *bed,
        block("slate", (0, 5.311, -1.636), (.146, .486, .074), .011),
        piece("arch_rail", "nosing", (0, 5.537, 1.696),
              span=.937, rise=.666, offset=.038, radius=.083, sides=8),
        piece("arch_rail", "copper", (0, 5.537, 1.778),
              span=.937, rise=.666, offset=.091, radius=.035, sides=6),
        block("oak", (0, 5.041, 1.838), (3.447, .154, .324), .026),
        block("copper", (0, 5.121, 1.862), (3.553, .086, .419), .018),
        turn("copper", (0, 6.395, 1.951), [(.055, -.521), (.106, -.247),
             (.078, .184), (.131, .277), (.073, .493)], 8, smooth=False),
        towerwork.finial((0, 6.864, 1.951), .541),
    ]
    for s in (-1, 1):
        parts += [
            turn("nosing", (.511*s, 5.138, 1.696), [(.129, -.081), (.112, .039),
                 (.064, .129), (.062, .34), (.104, .399), (.097, .444)], 8),
            line("copper", (0, 0, 1.761), [(s*.518, 5.543, 0), (s*.553, 5.342, .042),
                 (s*.879, 5.119, .056), (s*1.229, 5.135, .001)], .053, 7, cubic=6),
            line("nosing", (0, 0, 2.013), [(s*1.781, 5.024, 0), (s*.709, 6.168, -.018),
                 (0, 6.877, 0)], .088, 7),
            line("copper", (0, 0, 2.091), [(s*1.79, 4.971, 0), (s*.716, 6.107, 0),
                 (0, 6.838, 0)], .042, 7),
            turn("copper", (s*1.329, 4.826, 1.779), [(.087, -.384), (.129, -.33),
                 (.117, .057), (.146, .139)], 8),
            block("iron", (s*1.295, 4.688, 1.746), (.36, .116, .318), .019),
            line("iron", (0, 0, 1.987), [(s*1.671, 5.062, -.206), (s*1.439, 4.472, -.21),
                 (s*.867, 4.358, -.209), (s*.493, 4.106, -.313)], .081, 7, cubic=8),
        ]
        for j in range(4):
            x = .418+j*.323
            y = 6.887-x*1.025
            parts += [
                turn("copper", (s*x, y, 2.009), [(.067, -.083), (.084, .046),
                     (.031, .181), (.014, .231)], 6, rotate=(0, 0, -s*31)),
                turn("gilt", (s*x, y-.058, 2.071),
                     [(.041, -.048), (.06, .015), (.047, .057)], 7, rotate=(90, 0, 0)),
            ]
    return parts


def gutters():
    a = []
    for s in (-1, 1):
        x = 1.735*s
        a += [
            turn("verdigris", (x, 4.951, -.021), [(.116, -1.214), (.117, 2.013)],
                 9, rotate=(90, 0, 0)),
            block("iron", (s*1.558, 4.901, .154), (.231, .193, 3.265), .023),
            block("oak", (s*1.504, 4.887, -.954), (.184, .242, .149),
                  .018, repeat=along(4, z=.726)),
            turn("verdigris", (x, 4.926, 1.789),
                 [(.106, -1.314), (.111, -.512), (.196, -.38), (.186, -.286),
                  (.235, -.207), (.191, -.167), (.223, .077), (.239, .13)], 12),
            turn("copper", (x, 4.83, 1.789),
                 [(.217, -.087), (.24, -.074), (.233, -.019), (.217, -.01)], 12),
            line("verdigris", (x, 3.738, 1.789), [(0, 0, 0), (s*.009, -.356, .007),
                 (s*.144, -.379, .258), (s*.223, -.421, .487)], .111, 9,
                 cubic=6, end_radius=.132),
            turn("copper", (x+s*.215, 3.324, 2.262),
                 [(.137, -.094), (.159, -.013), (.151, .048)], 10, rotate=(102, s*19, 0)),
            turn("iron", (x+s*.238, 3.311, 2.312),
                 [(.117, -.017), (.121, .01)], 10, rotate=(102, s*19, 0)),
        ]
        for y in (3.735, 4.373):
            a += [
                block("iron", (s*1.453, y, 1.68), (.519, .069, .131), .008),
                turn("copper", (x, y, 1.789),
                     [(.127, -.077), (.153, -.037), (.146, .036), (.121, .062)], 8),
            ]
        for z in (-1.147, -.674, .127, .974):
            a.append(turn("copper", (x, 4.951, z), [(.128, -.047), (.134, .048)], 9,
                          rotate=(90, 0, 0)))
    return a


def roof():
    return [*barge(), *tiles(), louvre(), *gutters()]
