"""The years of Castle Ilex, each name stitched into one copper leaf."""

from math import cos, radians, sin
from random import Random

from .mason import block, group, line, piece, turn


# The smith hammers one length of wire into each leaf.
INITIALS = (
    ((-3, 5), (-1, 4), (0, -4), (1, -5), (3, -3)),
    ((-3, -4), (-3, 4), (-2, 5), (0, -1), (2, 5), (3, 3), (3, -4)),
    ((-3, 5), (0, -5), (1, -4), (3, 4), (2, 5)),
    ((3, 3), (2, 5), (0, 5), (-3, 3), (-3, 0), (-1, -4), (1, -5), (3, -3)),
    ((-3, -4), (-3, 4), (3, -5), (3, 4), (2, 5)),
    ((3, 3), (1, 5), (-2, 4), (-3, 2), (3, -2), (2, -4), (0, -5), (-3, -3)),
    ((-3, 3), (-2, 5), (0, 4), (0, -4), (-2, -5), (-3, -3)),
    ((3, 4), (1, 5), (-3, 3), (-3, 1), (-1, 0), (-3, -1), (-3, -4), (1, -5), (3, -3)),
    ((-3, -5), (-3, 4), (-1, 5), (3, 3), (2, 1), (-1, 0), (3, -5)),
    ((-3, -4), (-3, 4), (-1, 5), (3, 2), (3, -2), (-1, -5), (-3, -4)),
    ((-3, 5), (-2, -4), (1, -5), (3, -4), (3, 2), (2, 5)),
    ((3, 3), (1, 5), (-1, 5), (-3, 3), (-3, -2), (-1, -5), (2, -4), (3, -1), (1, 0)),
)


def tablet(at, angle, metal, letter):
    """Cold-worked leaf with a rolled edge, punched shank and a raised initial."""
    rim = [(-.013, 0), (-.069, .084), (-.086, .176), (-.058, .261),
           (.004, .341), (.069, .232), (.081, .129), (.042, .027)]
    a = radians(angle)
    co, si = cos(a), sin(a)
    cx, cy = -.155*si, .155*co
    stroke = [(cx+.010*x, cy+.009*y, .015) for x, y in INITIALS[letter]]
    return group(at, [
        piece("panel", metal, (0, 0, 0), points=rim, depth=.026, bevel=.004,
              rotate=(0, 0, angle)),
        line("gilt", (0, 0, 0), [(x*.937, y*.955+.008, .012) for x, y in rim],
             .0041, 4, rotate=(0, 0, angle), closed=True),
        line("gilt", (0, 0, 0), stroke, .0048, 5),
        turn("gilt", (-.041*si, .041*co, .009), [(.016, 0), (.014, .009), (.007, .014)],
             7, rotate=(90, 0, 0)),
    ])


def twig(seed):
    """A clipped espalier riveted to a stele. Keep the two wings out of register."""
    rng = Random(seed)
    pole = [(0, .591, .123), (.019, .877, .138), (-.017, 1.179, .129),
            (.021, 1.537, .142), (-.009, 1.883, .126), (0, 2.179, .12)]
    body = [
        line("copper", (0, 0, 0), pole, .041, 9, end_radius=.011),
        turn("gilt", (0, .649, .128), [(.075, 0), (.08, .021), (.072, .029), (.074, .063),
             (.081, .069), (.078, .085), (.051, .119), (.046, .146)], 9, smooth=False),
        turn("copper", (0, 2.027, .069), [(.059, 0), (.074, .019), (.061, .046),
             (.052, .073), (.039, .088)], 9, rotate=(90, 0, 0)),
        turn("gilt", (0, 2.027, .145), [(.036, 0), (.025, .025), (.009, .038)],
             7, rotate=(90, 0, 0)),
    ]
    first = rng.choice((-1, 1))
    for j, letter in enumerate(rng.sample(range(len(INITIALS)), 6)):
        s = (-1)**j * first
        angle = -s * rng.uniform(34, 52)
        y = .811 + .176*j + rng.uniform(-.041, .041)
        metal = rng.choice(("verdigris", "copper", "iron", "copper"))
        body += [
            line("copper", (0, y, 0), [(0, -.048, .13), (s*.034, .027, .131),
                 (s*.093, .079, .148)], .021, 6, end_radius=.013),
            tablet((s*.027, y+.018, .147), angle, metal, letter),
        ]
    return body


def lancet(pitch, seed):
    spring = 2.163
    span = pitch - .128
    rise = .661
    slab = [(-span*.5, .537), (span*.5, .537), (span*.5, spring),
            (span*.343, spring+.371), (0, spring+.663), (-span*.343, spring+.371),
            (-span*.5, spring)]
    details = [
        piece("panel", "slate", (0, 0, .055), points=slab, depth=.055,
              bevel=.014, wear=.61),
        piece("arch_rail", "nosing", (0, spring, .1), span=span, rise=rise,
              offset=.036, radius=.063, segments=9, sides=8),
        piece("arch_rail", "calcite", (0, spring, .154), span=span, rise=rise,
              offset=.074, radius=.026, segments=11, sides=7),
        piece("arch_rail", "copper", (0, spring, .14), span=span, rise=rise,
              radius=.015, segments=10, sides=6),
        piece("rim", "calcite", (0, 2.366, .113), orbit=.186, radius=.037,
              segments=16, sides=6),
        piece("rim", "gilt", (0, 2.366, .122), orbit=.152, radius=.012,
              segments=16, sides=5),
        piece("blade", "verdigris", (0, 2.176, .123),
              profile=[(.016, 0), (.119, .159), (.063, .277), (.009, .362)], keel=.047),
        piece("blade", "gilt", (0, 2.195, .133),
              profile=[(.013, 0), (.032, .139), (.011, .276)], keel=.077),
        block("nosing", (0, .224, .155), (pitch-.041, .313, .056), .017),
        turn("copper", (0, .224, .17), [(.126, 0), (.135, .016), (.101, .032),
             (.084, .035), (.076, .04)], 10, rotate=(90, 0, 0), smooth=False),
        turn("nosing", (0, .224, .181), [(.071, 0), (.061, .044), (.029, .073)],
             8, rotate=(90, 0, 0)),
        *twig(seed),
    ]
    for s in (-1, 1):
        details += [
            line("calcite", (0, 0, 0), [(s*span*.5, 2.149, .111), (s*.226, 2.312, .141),
                 (s*.237, 2.096, .153), (s*.181, 2.043, .137)], .043, 6,
                 cubic=6, end_radius=.024),
            line("nosing", (0, 0, 0), [(0, 2.182, .121), (s*.098, 2.134, .137),
                 (s*.144, 2.067, .147), (s*.215, 2.036, .139)], .027, 6, cubic=5),
        ]
    return details


def mullion(x):
    return group((x, 0, 0), [
        turn("nosing", (0, 0, .142), [(.113, .494), (.119, .621), (.101, .689),
             (.072, .756), (.068, 1.984), (.095, 2.071), (.112, 2.121), (.109, 2.165)],
             12, flutes=4, groove=.154),
        turn("copper", (0, 0, .143), [(.103, .671), (.117, .68), (.114, .701),
             (.085, .72)], 10),
        block("calcite", (0, 2.151, .119), (.247, .071, .281), .014),
        line("nosing", (0, 0, .097), [(0, 2.166, 0), (0, 2.526, 0),
             (0, 2.836, .013)], .049, 7, end_radius=.025),
        piece("blade", "calcite", (0, 2.373, .121), keel=.064, curl=.032,
              profile=[(.024, 0), (.126, .145), (.089, .233), (.009, .411)]),
        turn("gilt", (0, 2.381, .136), [(.046, 0), (.061, .041), (.047, .093),
             (.009, .147)], 7),
    ])


def screen(length, seed):
    pitch = (length-.627)/3
    work = [
        block("plinth", (0, .257, .024), (length-.183, .533, .276), .042, .811),
        block("nosing", (0, .448, .086), (length-.248, .117, .223), .022),
        block("calcite", (0, .551, .069), (length-.261, .132, .291), .028),
        block("copper", (0, .616, .099), (length-.22, .038, .269), .011),
        block("plinth", (0, 1.791, -.019), (length-.227, 2.553, .121), .032),
        block("nosing", (0, 2.92, .051), (length-.208, .184, .214), .025),
        block("calcite", (0, 3.049, .078), (length-.214, .116, .247), .023),
    ]
    for j in range(3):
        work.append(group(((j-1)*pitch, 0, 0), lancet(pitch, seed+j)))
    for j in range(4):
        work.append(mullion((j-1.5)*pitch))
    return work


def passage():
    """Back the blind arcade into the long walls between the three vault ribs."""
    work = []
    piers = (-.99, -4.133, -7.344)
    for s in (-1, 1):
        for i, (start, end) in enumerate(zip(piers, piers[1:])):
            work.append(group((s*2.228, 0, (start+end)/2),
                              screen(start-end, 479+64*s+17*i), -90*s))
        for z in piers:
            for t in (-1, 1):
                work.append(turn("nosing", (s*2.013, 0, z+t*.087),
                                 [(.043, .512), (.051, .629), (.027, .684), (.029, 2.619),
                                  (.044, 2.653), (.048, 2.728)], 7))
            work += [
                turn("nosing", (s*2.118, 0, z), [(.193, .327), (.194, .377),
                     (.185, .432), (.156, .491), (.148, .591)], 12),
                turn("copper", (s*2.118, 0, z), [(.171, .488), (.183, .504),
                     (.173, .556), (.156, .591), (.139, .653)], 12),
                turn("nosing", (s*2.118, 0, z), [(.149, 2.667), (.177, 2.716),
                     (.171, 2.739), (.197, 2.863)], 12),
            ]
    return work


def clasp(width, variant, spring):
    """Mortise the eye of each bronze clasp into a lozenge of pale stone."""
    height = .314
    stone = ("plinth", "slate", "basalt", "plinth", "basalt")[variant % 5]
    plate = [(-width/2, .172), (width/2, .172), (width/2, spring),
             (width*.353, spring+.179), (0, spring+height),
             (-width*.353, spring+.179), (-width/2, spring)]
    details = [
        piece("panel", stone, (0, 0, .612), points=plate, depth=.044, bevel=.01),
        piece("arch_rail", "nosing", (0, spring, .624), span=width, rise=height,
              offset=.023, radius=.042, segments=6, sides=6),
        piece("arch_rail", "copper", (0, spring, .651), span=width, rise=height,
              radius=.013, segments=5, sides=5),
    ]
    y = spring/2+.214
    metal = ("copper", "verdigris", "copper", "iron")[variant % 4]
    details += [
        piece("rim", metal, (0, y, .642), orbit=.147, radius=.021, segments=14, sides=5),
        piece("blade", "calcite", (0, y-.131, .628), keel=.035, curl=-.006,
              profile=[(.008, 0), (.063, .113), (.029, .214), (.006, .271)]),
    ]
    for s in (-1, 1):
        details += [
            line("nosing", (0, y, .637), [(0, .209, 0), (s*.152, .113, 0),
                 (s*.218, .008, -.003), (s*.176, -.117, .003), (0, -.219, 0)],
                 .027, 5),
            line("calcite", (0, 0, .639), [(s*width/2, spring+.019, 0),
                 (s*width*.391, spring+.212, .007), (0, y+.221, .009),
                 (0, y+.166, 0)], .017, 5, cubic=5),
        ]
    details.append(line(metal, (0, 0, .639),
                        [(0, y-.148, 0), (0, .223, 0)], .021, 5))
    return details


def dado(start, end, count, spring, bed=0):
    """Run the same stone tracery round the wall, terminating at each buttress."""
    length = end-start
    pitch = length/count
    ledge = (start+end)/2
    work = [
        block("plinth", (ledge, .108+bed, .566), (length+.174, .227, .204), .031),
        block("nosing", (ledge, .203+bed, .596), (length+.071, .069, .138), .016),
        block("nosing", (ledge, spring+.388, .582), (length+.052, .089, .171), .013),
        block("copper", (ledge, spring+.344, .638), (length+.044, .017, .044), .004),
    ]
    for j in range(count):
        details = clasp(min(.623, pitch-.134), j, spring)
        work.append(group((start+(j+.5)*pitch, 0, 0), details))
    for j in range(count+1):
        work.append(turn("nosing", (start+j*pitch, 0, .578),
                         [(.083, .211+bed), (.089, .262+bed), (.067, .313), (.063, spring-.093),
                          (.089, spring-.046), (.09, spring+.023)], 8, smooth=False))
    return work


def side(s, north, south):
    """Local positive X is north on the west wall and south on the east wall."""
    work = []
    for direction, span, cells in ((-s, north, 7), (s, south, 2)):
        ends = sorted((direction*3.147, direction*(span-.589)))
        work.extend(dado(*ends, cells, .752))
    return work


def standard(x):
    """Twin reliquaries in the narrow bays flanking the garden gate."""
    a = [
        block("plinth", (0, .401, .579), (.507, .187, .204), .033),
        block("nosing", (0, .472, .613), (.491, .056, .135), .013),
        group((0, .264, -.026), clasp(.397, 1, .783)),
        block("slate", (0, 2.493, .545), (.441, 2.403, .178), .019),
        piece("arch_rail", "calcite", (0, 3.249, .66), span=.376, rise=.379,
              radius=.044, segments=8, sides=7),
        block("nosing", (0, 1.493, .626), (.487, .141, .152), .022),
        block("copper", (0, 1.578, .637), (.42, .047, .129), .012),
        turn("gilt", (0, 1.593, .644), [(.062, 0), (.081, .056), (.063, .113),
             (.052, .169), (.021, .221), (.019, 1.377)], 8),
        piece("blade", "calcite", (0, 2.901, .625), keel=.082,
              profile=[(.026, 0), (.127, .226), (.086, .364), (.012, .578)]),
        piece("blade", "gilt", (0, 3.042, .694), keel=.041, curl=-.043,
              profile=[(.011, 0), (.042, .123), (.021, .22), (.004, .327)]),
        piece("panel", "slate", (0, 4.322, .479), points=[(-.665, 0), (.665, 0), (0, .761)],
              depth=.452, bevel=.022),
        turn("nosing", (0, 5.059, .537), [(.154, -.201), (.183, -.076),
             (.132, -.034), (.139, .061), (.053, .371), (.008, .466)], 7),
    ]
    for s in (-1, 1):
        a += [
            turn("calcite", (s*.191, 1.531, .639), [(.06, 0), (.047, .154),
                 (.044, 1.443), (.067, 1.539), (.053, 1.759)], 8),
            line("calcite", (0, 0, 0), [(s*.714, 4.318, .693), (s*.44, 4.567, .701),
                 (0, 5.105, .687)], .065, 7),
            line("copper", (0, 0, 0), [(s*.618, 4.328, .72), (s*.394, 4.543, .728),
                 (0, 5.035, .716)], .021, 7),
        ]
        for j in range(4):
            a.append(piece("blade", ("copper", "verdigris", "gilt", "copper")[j],
                           (0, 1.825+.259*j+s*.059, .652), keel=.038, curl=-.016,
                           profile=[(.013, 0), (.057, .123), (.044, .211), (.008, .297)],
                           rotate=(0, 0, -s*28)))
    return group((x, 0, 0), a)


def barge():
    """The slate projects past the two courses of stone under the eaves."""
    # Split the cornice round the rising iron spikes.
    a = []
    for z in (-.417, .417):
        for s in (-1, 1):
            a.append(piece("panel", "nosing", (0, 6.947, z), depth=.442, bevel=.014,
                           points=[(0, 3.337), (s*4.057, -.192),
                                   (s*4.057, .176), (0, 3.705)]))
    for s in (-1, 1):
        a += [
            line("copper", (0, 0, 0), [(s*4.014, 6.964, .648), (0, 10.468, .648)],
                 .049, 8),
            line("calcite", (0, 0, 0), [(s*3.84, 6.965, .559), (0, 10.312, .559)],
                 .066, 8),
        ]
        for j in range(8):
            x = .335+j*.471
            a.append(turn("gilt", (s*x, 10.468-.873*x, .665),
                          [(.071, 0), (.082, .039), (.056, .087), (.027, .12)],
                          7, rotate=(90, 0, 0), smooth=False))
    return a


def north(east):
    work = barge()
    pier = (east+3.86)/2 - 1.742
    for s in (-1, 1):
        work.append(standard(s*pier))
        work += dado(*sorted((s*3.75, s*(pier-.5135))), 2, .891)
        work += dado(*sorted((s*(pier+.5225), s*(east-.624))), 6, .891, bed=.004)
    return work
