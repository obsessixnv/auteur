"""The pitched vestry, above the older entrance.

The upper window looks down the stair. Its ridge runs back into the slate.
The drain on the lower face crosses the corner to follow the south buttress.
"""

from math import atan2, cos, degrees, hypot, sin, sqrt

from . import carving, crown, towerwork
from .mason import along, block, group, line, piece, turn


def roofers(m, centre, span, rise, length, thickness, lap=0):
    """The right-hand verge covers the cut edge of the left-hand one."""
    run = span/2
    r = hypot(run, rise)
    pitch = degrees(atan2(run, rise))
    x, y, z = centre
    return [block(m, (x+s*run/2, y+rise/2, z+s*.006), (thickness, r+lap, length),
                  min(.028, thickness*.2), rotate=(0, 0, s*pitch)) for s in (-1, 1)]


def lancet():
    # The upper vestry holds a narrow copy of the orchard glass mounted below.
    scale = .439
    path = [((x-64)*.01*scale, (390-y)*.01*scale) for x, y in crown.OUTLINE]
    parts = [
        piece("panel", "shade", (0, 0, -.024), points=path[::-1], depth=.072),
        piece("glazing", "glass", (0, 1.95*scale, .031), pane="vine1",
              width=1.28*scale, height=3.9*scale, depth=.024, came=.009),
        line("iron", (0, 0, .054), [(x, y, 0) for x, y in path], .029, 6, closed=True),
        block("calcite", (0, -.05, .01), (.893, .121, .46), .023),
        block("iron", (0, .44, .071), (.772, .033, .027), .004,
              repeat=along(3, y=.374)),
        piece("arch_rail", "plinth", (0, 1.212, .031),
              span=.609, rise=.532, radius=.066, sides=8, segments=11),
    ]
    for s in (-1, 1):
        parts += [
            turn("calcite", (s*.351, 0, .057), [(.111, -.036), (.127, .051), (.079, .127),
                 (.063, 1.074), (.107, 1.163), (.123, 1.238)], 8, smooth=False),
            turn("copper", (s*.351, 0, .061), [(.081, .923), (.082, .967)], 8),
        ]
    return group((0, .381, .136), parts)


def saddle():
    """The flanks of the dormer run into the main roof at the valley flashing."""
    parts = [
        block("courses", (0, .731, -.206), (1.378, 1.592, .606), .039),
        piece("panel", "courses", (0, 1.494, -.189), depth=.546, bevel=.016, wear=.658,
              points=[(-.688, 0), (.688, 0), (0, 1.081)]),
        block("nosing", (0, .092, .039), (1.524, .281, .487), .044),
        block("plinth", (0, .197, .051), (1.587, .107, .534), .016),
        block("copper", (0, .26, .118), (1.473, .057, .482), .011),
        lancet(),
        piece("arch_rail", "nosing", (0, 1.593, .212), span=.698, rise=.525,
              radius=.043, offset=.125, sides=7, segments=11),
        *roofers("slate", (0, 1.405, -1.353), 1.729, 1.364, 3.281, .131),
        *roofers("calcite", (0, 1.387, .258), 1.723, 1.362, .198, .146, .166),
        *roofers("copper", (0, 1.442, .354), 1.779, 1.402, .084, .072),
        block("copper", (0, 2.797, -1.342), (.227, .121, 3.49), .028),
        turn("calcite", (0, 2.694, .187), [(.147, -.104), (.174, .068),
             (.152, .134), (.086, .241)], 7),
        towerwork.finial((0, 2.879, .187), .514),
    ]
    for s in (-1, 1):
        col = .626*s
        parts += [
            piece("panel", "plinth", (.604*s, 0, 0), depth=.151, bevel=.017,
                  rotate=(0, 90, 0), points=[(.249, .161), (1.897, 1.436), (.233, 1.427)]),
            turn("nosing", (col, .208, .133), [(.13, .001), (.107, .159), (.069, .214),
                 (.074, .977), (.127, 1.086), (.13, 1.264)], 8, smooth=False),
            block("copper", (col, 1.283, .143), (.261, .066, .248), .015),
            towerwork.pinnacle((s*.739, 1.546, .181), .259),
            line("verdigris", (0, 0, 0), [(s*.906, 1.43, .23), (s*.886, 1.443, -.561),
                 (s*.878, 1.461, -1.445), (s*.429, 2.289, -2.467),
                 (0, 2.835, -3.266)], .052, 6),
            line("calcite", (0, 0, 0), [(s*.837, 1.416, .278), (s*.715, 1.273, .168),
                 (s*.63, 1.262, .181)], .079, 6),
        ]
        for j in range(7):
            x = .872*(j+.5)/7
            y = 2.748-1.364*x/.8645
            parts.append(block("lapis", (s*(x+.071), y+.049, -1.291+.008*(j%2)),
                               (.038, .258, 3.059), rotate=(0, 0, s*34.7)))
        for j in range(3):
            x = s*(.25+.193*j)
            y = 2.914-abs(x)*1.591
            parts.append(carving.leaf("nosing", (x, y-.094, .312),
                         .242, -26*s, .191))
    return group((-1.942, -.006, 4.008), parts)


def comb(width, rise):
    """The thin rail shelters the upright iron teeth on the roof ridge."""
    count = 12
    # Each pier sits over the base of every other tie on the original ridge.
    step = 2*(width-.378)/31
    origin = (count-15.5)*step/2
    width = count*step+.302
    a = [
        block("plinth", (0, .032, .141), (width-.112, .158, .209), .021),
        block("nosing", (0, .587, .057), (width-.174, .095, .316), .013),
        block("copper", (0, .638, .087), (width-.119, .042, .324), .011),
    ]
    for j in range(count):
        u = (j-(count-1)/2)*step
        a += [
            piece("arch_rail", "calcite", (u, .241, .123),
                  span=step-.123, rise=.319, radius=.052, sides=6, segments=7),
            turn("copper", (u, .118, 0), [(.062, -.049), (.081, .173), (.076, .211)],
                 7, rotate=(90, 0, 0)),
        ]
    for j in range(count+1):
        u = (j-count/2)*step
        a.append(turn("nosing", (u, 0, .012), [(.128, 0), (.095, .137), (.116, .211),
                      (.089, .311), (.124, .531), (.126, .651)], 8, smooth=False))
        if j%3 == 0:
            a += [
                block("nosing", (u, .628, .054), (.271, .134, .361), .026),
                towerwork.pinnacle((u, .681, .073), .434 if j in (0, count) else .292),
            ]
    return group((origin, rise+.294, 0), a)


def folded(width, rise):
    """Close the old gutter with a rolled copper bead and standing seams."""
    parts = [
        turn("verdigris", (-width/2-.022, .081, 4.343), [(.082, 0), (.082, width+.044)],
             9, rotate=(0, 0, -90)),
        block("calcite", (0, -.136, 4.115), (width-.089, .079, .241), .018),
        block("plinth", (0, -.247, 4.043), (width-.251, .102, .424), .018),
    ]
    for sign in (-1, 1):
        x = sign*(width/2-.022)
        parts += [
            block("copper", (x, .056, 4.26), (.11, .248, .414), .024),
            turn("verdigris", (x, -.056, 4.289), [(.086, -.123), (.116, .016),
                 (.074, .117)], 7),
            line("iron", (x, 0, 0), [(0, -.346, 4.007), (0, -.19, 4.114),
                 (0, -.121, 4.312), (0, .017, 4.354)], .048, 7, cubic=7),
        ]
    for j in range(17):
        x = (j-8)*(width-.539)/16
        parts += [
            turn("copper", (x, .076, 4.342), [(.103, -.047), (.106, .051)], 9,
                 rotate=(0, 0, -90)),
            line("iron", (x, 0, 0), [(0, -.353, 4.001), (0, -.292, 4.253),
                 (0, -.132, 4.456), (0, .086, 4.434)], .034, 6, cubic=6),
        ]
    return [*parts, saddle(), comb(width, rise)]


def hood(h, span, rise):
    """The stone undercloak closes the little gap above the wall plate."""
    a = [
        piece("panel", "courses", (0, 6.622, .672), depth=.583, bevel=.033,
              points=[(-1.939, 0), (1.939, 0), (0, 1.389)]),
        piece("arch", "plinth", (0, h, 1.185), span=span, rise=rise,
              offset=.239, thickness=.276, depth=.442, stones=17,
              joint=.012, bevel=.017, wear=.81),
        piece("arch", "lapis", (0, h, 1.012), span=span, rise=rise,
              offset=.482, thickness=.105, depth=1.083, stones=28,
              joint=.004, bevel=.011, wear=.65),
        piece("arch_rail", "nosing", (0, h, 1.524), span=span, rise=rise,
              offset=.537, radius=.063, sides=8),
        piece("arch_rail", "copper", (0, h, 1.599), span=span, rise=rise,
              offset=.508, radius=.034, sides=7),
        piece("arch_rail", "calcite", (0, h, 1.448), span=span, rise=rise,
              offset=.406, radius=.084, sides=8),
        piece("arch_rail", "copper", (0, h, 1.542), span=span, rise=rise,
              offset=.381, radius=.023, sides=7),
        piece("arch_rail", "calcite", (0, h, 1.238), span=span, rise=rise,
              offset=.123, radius=.044, sides=6),
        piece("arch_rail", "copper", (0, h, 1.037), span=4.5, rise=3.001,
              offset=.411, radius=.027, sides=7),
        piece("arch_rail", "calcite", (0, h, 1.081), span=4.5, rise=3.001,
              offset=.32, radius=.046, sides=7),
    ]
    # Two cropped branches fill the spandrel behind the key.
    a += [
        piece("arch_rail", "plinth", (0, h, .987), span=4.5, rise=3.001,
              offset=.657, radius=.063, sides=8),
        piece("arch_rail", "calcite", (0, h, 1.028), span=4.5, rise=3.001,
              offset=.694, radius=.041, sides=7),
        turn("nosing", (0, 7.174, 1.032),
             [(.197, -.147), (.24, .017), (.192, .048), (.168, .072)], 8,
             rotate=(90, 0, 0)),
        carving.pear((0, 7.031, 1.101), "copper", .318, (0, 0, 4), sides=9),
    ]
    for s in (-1, 1):
        a += [
            line("nosing", (0, 7.176, 1.041), [(s*.091, 0, 0), (s*.336, -.146, .086),
                 (s*.771, -.147, -.011), (s*.992, -.426, -.083)], .058, 7,
                 cubic=8, end_radius=.038),
            carving.leaf("calcite", (s*.145, 7.123, 1.063), .531, -s*89, .089),
            carving.leaf("nosing", (s*.347, 7.048, 1.032), .489, -s*119, .151),
            carving.leaf("calcite", (s*.654, 6.949, 1.004), .364, -s*99, .106),
        ]
    # The stone tips become larger and denser towards the keystone.
    centre = ((span/2)**2-rise**2)/span
    r = span/2-centre+.561
    limit = atan2(sqrt(r*r-centre*centre), -centre)
    for s in (-1, 1):
        for j in range(10):
            t = (.363+.062*j)*limit
            x, y = s*(centre+r*cos(t)), h+r*sin(t)
            width = .77 + .032*j
            a.append(dict(at=(x, y, 1.412), rotate=(0, 0, -s*(90-degrees(t))),
                          scale=width, items=[
                turn("nosing", (0, 0, 0), [(.108, -.076), (.117, .021), (.059, .123),
                     (.076, .207), (.016, .291)], 7, smooth=False),
                carving.leaf("calcite", (0, -.046, .078), .329, -11*s, .124),
                carving.leaf("plinth", (-s*.043, .071, .051), .198, 43*s, .122),
                turn("copper", (0, .107, .087),
                     [(.034, -.029), (.047, .028), (.021, .049)], 6, rotate=(90, 0, 0)),
            ]))
    return a


def boss():
    """A carved intrados key backed against the joint, pinned under the fleuron."""
    a = [
        piece("panel", "nosing", (0, 0, 0), depth=.289, bevel=.017,
              points=[(-.214, .269), (0, -.111), (.214, .269),
                      (.139, .53), (0, .626), (-.139, .53)]),
        turn("plinth", (0, .426, -.083),
             [(.216, .043), (.194, .139), (.263, .182), (.201, .236), (.156, .327)], 8),
        piece("rim", "copper", (0, .227, .168), orbit=.108, radius=.032, segments=14, sides=6),
        carving.pear((0, .129, .165), "gilt", .193, (0, 0, -6), sides=9),
        carving.relief("calcite", (0, .346, .153), .211, False),
    ]
    return group((0, 7.438, 1.547), a)


def niche(s):
    """Set one slender shaft and a recessed field into the tall square pier."""
    x = s*3.411
    a = [
        block("plinth", (x, 4.141, 1.467), (.343, 2.295, .159), .031),
        piece("panel", "shade", (x, 3.652, 1.551), depth=.031,
              points=[(-.107, 0), (.107, 0), (.107, 1.201), (0, 1.476), (-.107, 1.201)]),
        line("nosing", (x, 3.617, 1.574), [(-.123, 0, 0), (-.132, 1.246, 0),
             (0, 1.553, 0), (.132, 1.246, 0), (.123, 0, 0)], .034, 7),
        turn("calcite", (x, 4.683, 1.591), [(.024, -.981), (.039, -.611), (.047, .071),
             (.061, .113), (.029, .216)], 7),
        block("nosing", (x, 3.478, 1.461), (.621, .184, .423), .024),
        block("copper", (x, 3.565, 1.464), (.662, .057, .454), .012),
        turn("nosing", (x, .342, 1.412), [(.119, .061), (.13, .207), (.081, .366),
             (.087, 2.617), (.143, 2.789), (.117, 3.063)], 10, flutes=3, groove=.137),
        block("nosing", (x, 5.333, 1.47), (.646, .192, .423), .022),
        block("calcite", (x, 5.425, 1.492), (.686, .091, .471), .018),
        turn("copper", (s*3.589, 5.303, 1.361), [(.149, -.396), (.156, -.299),
             (.14, -.265), (.151, -.212), (.132, -.161)], 10),
    ]
    for j in range(4):
        y = 3.791+j*.233
        sign = s*(-1)**j
        a.append(carving.leaf("copper" if j%2 else "calcite", (x, y, 1.594),
                              .183, 21*sign, .027))
    return a


def leader():
    """The small scupper returns to the wall below the belt course."""
    x = 3.854
    parts = [
        # Collect the sloping run behind the returned pier.
        line("verdigris", (x, 7.279, 0), [(-.016, .102, -1.094), (-.036, .081, -.879),
             (.052, .044, -.527), (.069, .019, -.227), (.107, .003, .233),
             (.081, -.038, .659), (.048, -.081, 1.516)], .108, 8),
        block("plinth", (x, 7.083, .204), (.314, .193, 2.354), .036),
        block("calcite", (x, 6.984, .117), (.279, .071, 2.384), .021),
        turn("copper", (x+.094, 7.31, .273),
             [(.135, -.069), (.14, .079)], 9, rotate=(90, 0, 0)),
        turn("verdigris", (x, 6.684, 1.476),
             [(.127, -.111), (.165, .023), (.223, .141), (.237, .293),
              (.267, .368), (.242, .419), (.281, .481), (.274, .561)], 12),
        turn("copper", (x, 7.073, 1.476),
             [(.25, -.089), (.281, -.051), (.271, .011)], 12),
        turn("iron", (x, 7.247, 1.476),
             [(.238, -.051), (.24, .01)], 12),
        carving.relief("copper", (x, 6.748, 1.686), .272),
        turn("copper", (x, 6.682, 1.466),
             [(.126, -.126), (.158, -.112), (.158, -.038), (.131, .003)], 11),
        turn("verdigris", (x, 0, 1.466),
             [(.123, 3.837), (.127, 6.558), (.118, 6.645)], 14),
        line("verdigris", (x, 3.947, 1.466), [(0, 0, 0), (0, -.286, 0),
             (-.006, -.391, -.062), (-.012, -.586, -.073)], .124,
             12, cubic=6, end_radius=.086),
        turn("verdigris", (x-.012, 0, 1.393),
             [(.087, .729), (.093, 1.484), (.089, 3.398)], 13),
        turn("copper", (x-.012, .629, 1.393),
             [(.114, -.035), (.137, .042), (.131, .078), (.092, .171)], 9),
        block("nosing", (x-.076, .551, 1.277), (.332, .195, .49), .025),
    ]
    for y in (1.091, 2.387, 3.324, 4.141, 5.263, 6.268):
        high = y>3.5
        u, z = (x, 1.466) if high else (x-.012, 1.393)
        r = .127 if high else .092
        parts += [
            turn("verdigris", (u, y, z), [(r, -.147), (r+.019, -.111),
                 (r+.022, -.091), (r+.014, .061), (r+.019, .089), (r, .147)], 12),
            turn("copper", (u, y, z), [(r+.012, -.057), (r+.033, -.047),
                 (r+.034, .023), (r+.018, .046)], 12),
            block("iron", (x-.123, y-.011, z-.044), (.311, .087, .113), .01),
            turn("copper", (u, y-.007, z+r+.019), [(.034, -.021), (.043, .013),
                 (.029, .042)], 6, rotate=(90, 0, 0)),
        ]
    return parts


def courses():
    """Lap the four slopes of the small spire around its stone core."""
    profile = []
    for y0, y1, r0, r1, rows in ((1.205, 1.526, .562, .391, 3),
                                  (1.526, 2.324, .391, .282, 7),
                                  (2.324, 2.717, .282, .124, 4)):
        h, dr = (y1-y0)/rows, (r1-r0)/rows
        for j in range(rows):
            r, y = r0+dr*j, y0+h*j
            profile += [(r+.032, y), (r+.031, y+.018), (r+dr, y+h-.011)]
    return [
        turn("lapis", (0, 0, 0), profile, 4, smooth=False, rotate=(0, 45, 0)),
        turn("copper", (0, 1.49, 0), [(.443, -.039), (.451, .01),
             (.441, .038)], 4, smooth=False, rotate=(0, 45, 0)),
        turn("copper", (0, 2.32, 0), [(.308, -.042), (.322, -.009),
             (.317, .028), (.296, .041)], 4, smooth=False, rotate=(0, 45, 0)),
        turn("gilt", (0, 2.71, 0), [(.164, -.088), (.163, -.018),
             (.121, .041)], 4, smooth=False, rotate=(0, 45, 0)),
    ]


def shoulder(s):
    """The old square cap takes a pair of angle shafts and crocketed arrises."""
    a = [
        block("plinth", (0, .371, .364), (.516, .66, .067), .023),
        piece("arch_rail", "nosing", (0, .461, .401),
              span=.503, rise=.347, radius=.049, sides=6, segments=8),
        block("copper", (0, 1.031, 0), (.968, .056, 1.014), .018),
        *courses(),
    ]
    for sign in (-1, 1):
        a += [
            turn("nosing", (sign*.306, 0, .346), [(.116, -.054),
                 (.128, .043), (.087, .124), (.076, .524), (.101, .616),
                 (.142, .741), (.108, .863)], 9, smooth=False),
            turn("calcite", (sign*.306, .609, .346), [(.101, -.033),
                 (.129, -.011), (.136, .047), (.119, .056)], 9),
        ]
        for face in (-1, 1):
            a += [
                line("calcite", (0, 0, 0), [(sign*r, y, face*r) for r, y in (
                     (.451, 1.076), (.373, 1.264), (.269, 1.523),
                     (.19, 2.298), (.058, 2.784))], .047, 6, end_radius=.026),
                turn("nosing", (sign*.391, 1.052, face*.385),
                     [(.089, -.046), (.112, .073), (.104, .154),
                      (.069, .186), (.013, .51)], 7, smooth=False),
                carving.leaf("calcite", (sign*.287, 1.486, face*.286), .26, -22*sign, .144),
                carving.leaf("nosing", (sign*.213, 2.011, face*.211), .187, -26*sign, .128),
            ]
    return group((s*3.377, 6.807, 1.124), a)


def surround(h, span, rise):
    return [*hood(h, span, rise), boss(), *niche(-1), *niche(1),
            shoulder(-1), shoulder(1), *leader()]
