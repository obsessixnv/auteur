"""The counters of the royal bell. On the way in, the names are struck
into copper drops. From the dial the larger drops hang above the living wood.
"""

from math import cos, radians, sin
from random import Random

from .mason import block, group, line, piece, turn
from .obit import INITIALS


def medal(at, letter, patina):
    """The lower tip is rolled over the edge of a shield-shaped copper die."""
    outline = [(-.011, -.162), (-.102, -.084), (-.115, .052), (0, .183),
               (.114, .039), (.093, -.071)]
    return group(at, [
        piece("panel", patina, (0, 0, 0), points=outline, depth=.028, bevel=.006, wear=.37),
        line("copper", (0, 0, .013), [(.881*x, .889*y, 0) for x, y in outline],
             .009, 5, closed=True),
        line("gilt", (0, 0, .015), [(.013*x, .012*y, 0) for x, y in INITIALS[letter]], .006, 5),
        turn("gilt", (0, .114, .008), [(.021, 0), (.019, .013), (.007, .019)], 7,
             rotate=(90, 0, 0)),
    ])


def register(seed):
    """Iron head and tail clamps hold eight names in two rows between them."""
    rng = Random(seed)
    a = [
        line("copper", (0, 0, .079), [(0, .803, 0), (-.016, 1.327, .007),
             (.009, 2.094, 0), (-.009, 2.816, .006), (0, 3.478, 0)], .034, 8,
             end_radius=.018),
        turn("iron", (0, .787, .082), [(.081, 0), (.081, .079), (.098, .131),
             (.071, .192), (.047, .239)], 10, smooth=False),
        turn("gilt", (0, .844, .081), [(.077, 0), (.089, .014), (.083, .037)], 10),
    ]
    first = rng.choice((-1, 1))
    for j, letter in enumerate(rng.sample(range(len(INITIALS)), 8)):
        s = (-1)**j*first
        y = 1.167 + j*.279 + rng.uniform(-.031, .031)
        x = s*(.188 + rng.uniform(-.022, .022))
        a += [
            line("copper", (0, y, .077), [(0, -.206, 0), (x*.431, -.113, .018),
                 (x*.966, -.089, .009), (x, .056, .005)], .024, 6, cubic=7, end_radius=.013),
            medal((x, y, .099), letter, ("copper", "iron", "verdigris")[rng.randrange(3)]),
        ]
    for y in (1.076, 2.39, 3.407):
        a.append(turn("copper", (0, y, .019), [(.072, 0), (.081, .011), (.045, .101),
                      (.016, .121)], 8, rotate=(90, 0, 0)))
    return a


def boss(at, radius, count):
    """Rolled eyes around a dark central pin. Each blade clenches the inner ring."""
    spokes = [
        piece("rim", "nosing", (0, 0, .052), orbit=radius+.028, radius=.041,
              segments=20, sides=6),
        piece("rim", "copper", (0, 0, .088), orbit=radius, radius=.027,
              segments=20, sides=6),
        turn("iron", (0, 0, -.014), [(.148, 0), (.151, .058), (.123, .117), (.076, .159)],
             10, rotate=(90, 0, 0)),
        turn("gilt", (0, 0, .127), [(.094, 0), (.062, .038), (.028, .071)],
             8, rotate=(90, 0, 0), smooth=False),
    ]
    for j in range(count):
        a = 360*j/count
        spokes.append(piece("blade", "verdigris" if j%2 else "copper", (0, 0, .076),
                            profile=[(.014, .039), (.079, radius*.557), (.058, radius*.733),
                                     (.011, radius+.014)], keel=.057, curl=.021,
                            rotate=(0, 0, a)))
    return group(at, spokes)


def head(width, foot, spring, rise):
    """Pointed slate fields lie behind an archivolt dressed to two orders."""
    span = width-.228
    shape = [(-span*.5, foot), (span*.5, foot), (span*.5, spring),
             (span*.339, spring+.565*rise), (0, spring+rise),
             (-span*.339, spring+.565*rise), (-span*.5, spring)]
    a = [
        piece("panel", "slate", (0, 0, -.032), depth=.143, points=shape, bevel=.023, wear=.51),
        block("plinth", (0, foot-.059, -.031), (width+.126, .198, .283), .034),
        block("nosing", (0, foot+.016, .004), (width+.083, .086, .291), .015),
        piece("arch", "nosing", (0, spring, .009), span=span, rise=rise,
              thickness=.146, depth=.227, stones=6, joint=.006, bevel=.009, wear=.766),
        piece("arch_rail", "calcite", (0, spring, .124), span=span, rise=rise,
              offset=.105, radius=.04, segments=11, sides=7),
        piece("arch_rail", "copper", (0, spring, .115), span=span, rise=rise,
              offset=.017, radius=.023, segments=10, sides=6),
    ]
    h = spring-foot
    for s in (-1, 1):
        a += [
            turn("nosing", (s*(span/2+.061), foot, .054),
                 [(.099, .005), (.11, .069), (.076, .144), (.067, h-.174), (.096, h-.099),
                  (.112, h+.014)], 10, flutes=3, groove=.133),
            turn("copper", (s*(span/2+.061), spring-.139, .051),
                 [(.073, 0), (.092, .021), (.097, .054)], 9),
            line("nosing", (s*span/2, spring, .103),
                 [(0, 0, 0), (-s*.044*span, .221*rise, .024), (-s*.243*span, .284*rise, .021),
                  (-s*.235*span, .012, .012)], .041, 6, cubic=7, end_radius=.023),
        ]
    return a


def ledger(seed):
    return [*head(1.079, .805, 3.671, 1.24),
            *register(seed), boss((0, 3.768, .007), .324, 8),
            block("plinth", (0, .394, -.049), (1.176, .821, .287), .033),
            block("nosing", (0, .176, .009), (1.223, .362, .324), .048),
            block("copper", (0, .678, .04), (1.184, .048, .172), .014)]


def sill(width, foot, high):
    """Two upper reliefs leave the flowering tips of the espalier in the light."""
    upper = 4.408 if high else 4.139
    scale = .444 if high else .386
    at = (foot+upper)/2 + (.08 if high else .174)
    a = [*head(width, foot, upper, 1.061),
         boss((0, at, .085), scale, 10),
         block("copper", (0, foot-.115, .127), (width+.077, .081, .11), .017),
         piece("blade", "calcite", (0, at+scale, .083), keel=.064,
               profile=[(.017, 0), (.136, .191), (.095, .347), (.014, .583)])]
    for s in (-1, 1):
        a += [
            line("calcite", (0, 0, .076), [(s*(width/2-.138), foot+.041, 0),
                 (s*.416, foot+.042, .027), (s*.643, at-.261, .052),
                 (s*scale*.729, at-.351, .026)], .038, 7, cubic=7),
            line("copper", (0, 0, .083),
                 [(s*scale*.673, at+.32, .086), (s*.478, upper+.253, .038),
                  (s*.253, upper+.376, .023), (0, upper+.552, .009)], .026, 6, cubic=7),
        ]
    return a


def springer(x, foot):
    """A rib rises out of each corbel to carry the outer edge of the balcony."""
    h = 6.074-foot
    return group((x, foot, 0), [
        turn("plinth", (0, 0, .041), [(.04, -.11), (.169, .203), (.157, .317),
             (.127, .354), (.115, h-.56), (.223, h-.213), (.228, h)],
             9, smooth=False),
        turn("nosing", (0, 0, .102), [(.055, -.047), (.109, .084), (.101, .141),
             (.078, .184), (.089, h-.363)], 9),
        block("nosing", (0, h-.099, .241), (.529, .203, .93), .033),
        line("nosing", (0, h, .066),
             [(0, -1.047, 0), (0, -.62, .076), (0, -.397, .318), (0, -.139, .53)],
             .119, 8, cubic=9),
        line("copper", (0, h, .136),
             [(0, -.924, 0), (0, -.531, .119), (0, -.372, .413), (0, -.173, .571)],
             .057, 6, cubic=8),
        piece("blade", "calcite", (0, h-.816, .176), keel=.111, curl=.371,
              profile=[(.021, 0), (.128, .312), (.146, .421), (.061, .652)]),
        turn("copper", (0, .21, .044), [(.167, 0), (.179, .04), (.166, .078)], 9),
    ])


def elevation(sign, centre, depth):
    """The long middle stone follows the differing height of the trained wood."""
    def x(distance):
        return sign*(centre-distance)
    outer = 3.405 if sign < 0 else 3.142
    bays = [
        group((x(4.898), 0, 0), ledger(428+sign)),
        group((x(6.357), 0, 0), sill(1.603, 2.517, False)),
        group((x(8.442), 0, 0), sill(1.924, outer, True)),
        springer(x(4.315), 2.676),
        springer(x(5.539), 2.489),
        springer(x(7.322), 2.872),
        springer(x(9.582), 3.047),
    ]
    return group((0, 0, -depth/2), bays, 180)


def passage(sign, half):
    """The backs of the memorials are set into the inner faces of the piers."""
    parts = [
        group((-.707, 0, 0), ledger(481+sign)),
        group((.707, 0, 0), ledger(556+sign)),
        block("nosing", (0, 5.283, -.007), (3.609, .221, .391), .038),
        block("plinth", (0, 5.486, -.013), (4.063, .224, .542), .027),
        block("copper", (0, 5.583, -.021), (4.117, .054, .597), .018),
    ]
    for i in (-1, 0, 1):
        x = i*1.413
        parts += [
            turn("nosing", (x, 0, .028), [(.151, 0), (.166, .329), (.142, .438),
                 (.13, .562), (.08, .641), (.076, 4.332), (.145, 4.829),
                 (.159, 4.964), (.166, 5.202)], 12, flutes=4, groove=.133),
            turn("copper", (x, .459, .031), [(.146, 0), (.148, .034), (.133, .081)], 10),
        ]
    return group((-sign*(half+.003), 0, -.801), parts, -90*sign)


def roller(x, z):
    """The pair of faces on this axle stand clear of the travelling comb."""
    return group((x, 0, z), [
        turn("iron", (0, 0, 0), [(.062, .169), (.058, 1.467), (.073, 1.597),
             (.067, 1.691), (.048, 1.728)], 10),
        turn("copper", (0, 0, 0), [(.069, .276), (.091, .329), (.073, .404),
             (.079, 1.067), (.093, 1.244), (.071, 1.337)], 10),
        turn("gilt", (0, 0, 0), [(.068, 1.637), (.079, 1.652), (.075, 1.678)], 10),
    ])


def cheek():
    """The clutch is turned into the room so a bronze eye reads from the dial."""
    parts = [
        block("nosing", (0, .736, .02), (.612, 1.437, .171), .036, .893),
        block("iron", (0, .792, .095), (.439, 1.121, .062), .021),
        piece("panel", "copper", (0, .783, .134), depth=.043, bevel=.006,
              points=[(0, -.461), (.184, -.176), (.188, .16), (0, .533),
                      (-.188, .16), (-.184, -.176)]),
        piece("rim", "iron", (0, .722, .141), orbit=.144, radius=.033, segments=17, sides=6),
        turn("gilt", (0, .722, .156), [(.092, -.024), (.112, .024), (.084, .052),
             (.041, .056)], 10, rotate=(90, 0, 0), smooth=False),
        turn("iron", (0, .722, .184), [(.054, .009), (.034, .035)], 7, rotate=(90, 0, 0)),
        piece("blade", "gilt", (0, .885, .148), keel=.031,
              profile=[(.016, 0), (.081, .112), (.063, .199), (.004, .347)]),
    ]
    for s in (-1, 1):
        parts += [
            turn("copper", (s*.223, 0, .107),
                 [(.081, .054), (.079, .276), (.06, .364), (.063, 1.175),
                  (.081, 1.212), (.083, 1.428)], 8, smooth=False),
            block("iron", (0, .826+s*.533, .158), (.562, .098, .069), .015),
        ]
        for y in (.293, 1.359):
            parts.append(turn("gilt", (s*.21, y, .181), [(.044, 0), (.037, .025), (.021, .036)],
                              7, rotate=(90, 0, 0)))
    return parts


def ratchet():
    """Five-spoke lifting wheel and pawl on the returned face of the rack."""
    a = [
        block("iron", (0, 0, .014), (.872, .889, .091), .038),
        piece("rim", "copper", (0, 0, .056), orbit=.392, radius=.061, sides=8, segments=24),
        piece("rim", "gilt", (0, 0, .088), orbit=.346, radius=.018, sides=5, segments=24),
        turn("iron", (0, 0, .019), [(.142, 0), (.161, .052), (.127, .091),
             (.096, .112)], 10, rotate=(90, 0, 0)),
        turn("gilt", (0, 0, .103), [(.088, 0), (.103, .023), (.061, .041)],
             8, rotate=(90, 0, 0), smooth=False),
    ]
    for j in range(5):
        angle = radians(72*j)
        a.append(line("copper", (0, 0, .066), [(0, .072, .009), (.043, .176, .021),
                      (.037, .311, .037), (.013, .395, .026)], .042, 6, cubic=6,
                      rotate=(0, 0, 72*j), end_radius=.023))
        a.append(turn("gilt", (-.397*sin(angle), .397*cos(angle), .097),
                      [(.028, 0), (.034, .012), (.02, .031)], 6, rotate=(90, 0, 0)))
    for j in range(15):
        angle = radians(j*24+12)
        a.append(block("iron", (-.455*sin(angle), .455*cos(angle), .056),
                       (.081, .101, .083), .007, .184, rotate=(0, 0, j*24+4)))
    return a


def guide(sign, reach):
    """The rack runs through the gap between the cheeks, then drops below the floor."""
    edge = -reach/2
    work = [
        group((0, 0, edge-.122), cheek(), 180),
        block("nosing", (0, .122, .192), (.673, .254, reach-.028), .037),
        block("iron", (0, 1.506, -.69), (.727, .263, .114), .024),
        block("iron", (0, 1.484, .237), (.728, .234, .091), .022),
        block("copper", (0, 1.183, edge-.138), (.621, .163, .25), .019),
        group((-sign*.247, .79, edge+.747), ratchet(), -90*sign),
        group((sign*.247, .79, edge+.747), ratchet(), 90*sign),
    ]
    for s in (-1, 1):
        x = s*.253
        work += [
            roller(x, edge+.252),
            turn("iron", (x*.885, .107, edge+.178), [(.051, -.045), (.073, .024), (.062, .091)],
                 8, rotate=(90, 0, 0)),
            line("copper", (x, 0, 0), [(0, .276, .887), (s*.067, .459, .731),
                 (s*.097, .982, .556), (s*.069, 1.351, .511)], .055, 7, cubic=7),
            line("iron", (x, 0, 0), [(0, .299, .231), (s*.099, .623, .419),
                 (s*.111, .916, .683), (0, 1.283, .747)], .041, 6, cubic=7),
        ]
        for z in (-.69, .237):
            work.append(turn("gilt", (s*.346, 1.522, z), [(.043, 0), (.051, .027),
                             (.027, .049)], 7, rotate=(0, 0, -s*90)))
    return work


def yoke(z):
    """Trunnion caps fixed to the bearing blocks. The bell turns inside them."""
    a = []
    for s in (-1, 1):
        angle = (0, 0, -s*90)
        a += [
            turn("iron", (s*.488, 0, 0), [(.151, 0), (.193, .056), (.184, .097),
                 (.137, .136), (.111, .162)], 12, rotate=angle, smooth=False),
            turn("copper", (s*.527, 0, 0), [(.171, 0), (.198, .021), (.199, .043),
                 (.181, .063)], 16, rotate=angle),
            turn("gilt", (s*.611, 0, 0), [(.087, 0), (.107, .044), (.063, .095),
                 (.028, .116)], 9, rotate=angle, smooth=False),
            block("iron", (s*.557, .181, -.018), (.096, .337, .193), .016),
            block("iron", (s*.881, .313, 0), (.179, .318, .419), .018),
            block("iron", (s*.591, 3.965, 1.01), (.121, .183, 2.532), .019),
            line("iron", (0, 0, 0), [(s*.916, .283, .081), (s*1.467, 1.91, .142),
                 (s*.837, 3.697, .871), (s*.479, 3.943, 2.092)], .077, 9, cubic=16),
            line("copper", (0, 0, .076), [(s*.926, .326, .093), (s*1.5, 1.844, .114),
                 (s*.849, 3.743, .859), (s*.462, 3.939, 2.121)], .037, 7, cubic=16),
            line("iron", (0, 0, 0), [(s*.591, 3.91, -.174), (s*.594, 3.244, -.114),
                 (s*.903, 3.043, .358), (s*.776, 3.496, 1.271)], .046, 7, cubic=10),
            line("iron", (0, 0, 0), [(s*.181, 3.837, -.03), (s*.717, 3.064, .071),
                 (s*.932, 2.711, .243), (s*1.083, 2.368, .53)], .058, 7, cubic=9),
        ]
        for face in (-1, 1):
            a += [
                turn("copper", (s*.884, .284, face*.194), [(.093, 0), (.111, .016),
                     (.095, .041), (.067, .055)], 12, rotate=(face*90, 0, 0)),
                turn("gilt", (s*.884, .284, face*.234), [(.067, 0), (.072, .029),
                     (.036, .081)], 7, rotate=(face*90, 0, 0), smooth=False),
                line("copper", (0, 0, face*.19), [(s*1.027, .327, -.024*face),
                     (s*.708, .428, .011*face), (s*.554, .219, .013*face),
                     (s*.406, .291, -.017*face)], .037, 6, cubic=8),
            ]
        for j in range(5):
            a.append(turn("gilt", (s*.577, .13*cos(j*1.2566), .13*sin(j*1.2566)),
                          [(.025, 0), (.029, .028), (.013, .054)], 7, rotate=angle))
    for height in (.298, 3.962):
        a.append(block("iron", (0, height, -.036), (1.317, .137, .317), .017))
    return group((0, 4.717, z), a)


def weight(x, foot, span, extension):
    """Cut the jamb with the same pear drop as the cast ears of the bell."""
    centre = foot+span*.428
    a = [
        piece("panel", "plinth", (x, foot, .423), points=[(-.159, .146), (0, 0), (.159, .146),
              (.172, span-.156), (0, span), (-.172, span-.156)], depth=.094, bevel=.016),
        block("copper", (x, foot+span*.621, .472), (.061, span*.694, .044), .011),
        piece("blade", "calcite", (x, centre-.207, .46),
              profile=[(.022, 0), (.117, .135), (.081, .247), (.014, .439)], keel=.076),
        piece("rim", "copper", (x, centre, .492),
              orbit=.161, radius=.022, segments=17, sides=6),
        turn("copper", (x, foot+.075, .472), [(.061, -.018), (.072, .023), (.034, .057)],
             8, smooth=False, rotate=(90, 0, 0)),
    ]
    for side in (-1, 1):
        a += [
            line("nosing", (x, 0, .471), [(side*.163, foot+.112, 0),
                 (side*.081, centre-.177, .02), (side*.183, centre+.117, .018),
                 (side*.121, foot+span-.112, .004)], .026, 6, cubic=7),
            line("copper", (x, 0, .476), [(0, centre+.109, .037),
                 (side*.109, centre+.197, .029), (side*.119, centre+.294, .011),
                 (side*.024, centre+.377, 0)], .017, 6, cubic=6),
        ]
    for j in range(extension):
        h = foot+span-.211-.138*j
        a.append(turn("copper", (x, h, .472), [(.038, 0), (.043, .021), (.024, .044)],
                      8, rotate=(90, 0, 0)))
    return a


def pier(sign):
    """A pair of copper straps transfers the two spring loads into the octagon."""
    parts = [
        group((0, 0, 0), weight(0, 1.669, 1.658, 2), 180),
        group((0, 0, 0), weight(0, 1.637, 2.162, 5), -90*sign),
        turn("copper", (0, 0, 0), [(.533, 3.998), (.566, 4.036), (.555, 4.138),
             (.538, 4.183)], 8, smooth=False, rotate=(0, 22.5, 0)),
        turn("nosing", (0, 0, 0), [(.54, 4.146), (.59, 4.204), (.588, 4.284),
             (.617, 4.36), (.597, 4.551)], 8, smooth=False, rotate=(0, 22.5, 0)),
    ]
    for s in (-1, 1):
        parts += [
            turn("copper", (s*.359, 0, -.386),
                 [(.106, 3.485), (.131, 3.517), (.124, 3.611), (.107, 3.648)], 10),
            turn("nosing", (s*.359, 0, -.386),
                 [(.107, 3.626), (.141, 3.672), (.143, 3.713), (.109, 3.755)], 10),
            group((s*.359, 3.616, -.465), [
                piece("blade", "calcite", (0, 0, 0),
                      profile=[(.016, 0), (.108, .181), (.091, .349), (.036, .416),
                               (.009, .507)], keel=.097, curl=.129),
                line("copper", (0, 0, .036), [(0, .027, .013), (0, .224, .104),
                     (0, .323, .163), (0, .434, .091)], .022, 6, cubic=7),
            ], 180),
        ]
    # The outer stones carry projecting ribs over the old passage.
    for i in range(5):
        h = -90*sign + i*45*sign
        parts.append(group((0, 0, 0), [
            line("nosing", (0, 0, 0), [(0, 4.136, .467), (0, 4.289, .571),
                 (0, 4.413, .66), (0, 4.591, .682)], .086, 7, cubic=6),
            turn("copper", (0, 4.348, .667),
                 [(.073, -.093), (.081, 0), (.036, .051)], 8, rotate=(90, 0, 0)),
        ], h))
    return parts


def saddle(reach):
    """Stop the projecting lip short of the slot for the upper crossbar."""
    return [
        block("nosing", (0, 1.443, 0), (.622, .133, reach+.521), .023),
        block("nosing", (0, 1.442, .221), (.732, .142, reach+.063), .027),
    ]


def bracket(sign):
    """Cut away the corner of the respond for the hook and the hot basket."""
    s = sign
    hook = -.422*s
    yoke = [
        block("courses", (0, .786, -.556), (1.135, 1.621, 1.117), .038),
        block("plinth", (0, 1.623, -.581), (1.113, .174, 1.118), .027),
        block("nosing", (0, 1.689, -.584), (1.177, .079, 1.159), .024),
        piece("panel", "courses", (0, 2.179, 0), depth=1.169, bevel=.033,
              points=[(-s*.554, -.002), (-s*.554, .407), (s*.137, 1.112),
                      (s*.563, 1.112), (s*.563, -.002)], rotate=(-90, 0, 0)),
        block("courses", (0, 3.477, -.556), (1.135, 1.275, 1.117), .034),
        block("nosing", (0, 2.79, -.574), (1.184, .137, 1.175), .037),
        turn("iron", (hook, 2.645, -.996), [(.018, -.132), (.018, .132)],
             9, rotate=(0, 0, 90)),
        block("iron", (hook, 2.738, -.996), (.333, .067, .163), .016),
        block("plinth", (0, .191, -.574), (1.146, .396, 1.148), .033),
        block("nosing", (0, .378, -.573), (1.153, .136, 1.177), .02),
        block("nosing", (0, 3.466, -.588), (1.178, .166, 1.177), .021),
    ]
    for side in (-1, 1):
        yoke += [
            turn("iron", (hook+side*.11, 2.629, -.996), [(.026, 0), (.034, .065), (.043, .096)], 7),
            turn("gilt", (hook+side*.106, 2.642, -.996), [(.026, 0), (.024, .053)],
                 8, rotate=(0, 0, -side*90)),
        ]
    for x in (-.424, .415):
        yoke.append(turn("nosing", (s*x, .361, -1.085),
                         [(.119, 0), (.134, .137), (.121, .225), (.073, .288),
                          (.074, .977), (.127, 1.119), (.132, 1.273)], 9))
    return yoke


def straps(s):
    """An iron strap braces the inner corner of the lamp niche."""
    x = s*.34
    a = [
        block("iron", (x, 2.178, -1.124), (.311, 1.087, .069), .015),
        turn("gilt", (x, 1.754, -1.157), [(.047, 0), (.042, .027), (.014, .039)],
             7, rotate=(-90, 0, 0)),
        turn("gilt", (x, 2.611, -1.153), [(.047, 0), (.039, .026), (.017, .042)],
             7, rotate=(-90, 0, 0)),
        piece("rim", "gilt", (x, 2.219, -1.164), orbit=.106, radius=.017, segments=14, sides=6),
        turn("iron", (x, 2.219, -1.136), [(.081, 0), (.088, .037), (.042, .069)],
             7, rotate=(-90, 0, 0), smooth=False),
        block("plinth", (0, 1.007, -1.106), (.694, 1.196, .072), .027),
        piece("arch_rail", "nosing", (0, 1.154, -1.144),
              span=.541, rise=.379, radius=.036, sides=7, segments=8),
        piece("rim", "iron", (0, .994, -1.146), orbit=.219, radius=.043, segments=18, sides=6),
        piece("rim", "gilt", (0, .994, -1.18), orbit=.18, radius=.018, segments=18, sides=6),
        piece("blade", "calcite", (0, .809, -1.122), keel=.094,
              profile=[(.016, 0), (.102, .106), (.041, .238), (.011, .375)], rotate=(0, 180, 0)),
    ]
    for q in (-1, 1):
        a += [
            line("gilt", (x, 2.219, -1.141), [(0, .126*q, -.032), (.054*s, .233*q, -.033),
                 (-.061*s, .307*q, -.047), (0, .392*q, -.027)], .014, 6, cubic=8),
            line("nosing", (0, 0, -1.137), [(q*.27, .421, 0), (q*.211, .528, -.018),
                 (q*.265, .676, -.032), (q*.268, 1.167, 0)], .043, 6, cubic=8),
        ]
    return a
