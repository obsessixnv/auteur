"""Expedition kit from the Sonnenpass left-luggage counter, in metres."""

from math import atan2, cos, hypot, pi, sin, tau


def _buckle(p, x, y, z, width):
    """Brass hardware sunk into the front face of a vertical belt."""
    p.box("gold", (x, y, z), (width, width * .76, width * .21), width * .075)
    p.box("wood", (x, y, z + width * .096), (width * .71, width * .46, width * .13), width * .05)
    p.box("gold", (x, y + width * .08, z + width * .15),
          (width * .10, width * .46, width * .09), width * .035)


def _badge(p, x, y, z, r):
    """The station's two summits and setting sun."""
    p.disc("gold", (x, y, z), r, .18 * r, "z")
    p.disc("cream", (x, y, z + .10 * r), r * .88, .11 * r, "z")
    peaks = [(-.73, -.39), (.71, -.39), (.36, .12), (.17, -.06), (-.18, .49)]
    p.prism("blue", [(x + u * r, y + v * r) for u, v in peaks], z + .13 * r, z + .22 * r)
    p.disc("red", (x + .36 * r, y + .39 * r, z + .16 * r), r * .15, r * .10, "z", 16)


def rucksack(p):
    p.box("blue", (0, .252, 0), (.366, .442, .244), .061)
    p.box("wood", (0, .065, 0), (.361, .103, .246), .039)
    for side in (-1, 1):
        x = side * .107
        p.tube("wood", [(x, .427, -.083), (x, .438, -.157), (x, .404, -.194),
                        (x, .318, -.215), (x, .192, -.201), (x, .115, -.092)], .019)
        # Cinched bottle pockets and their press studs.
        sx = side * .188
        p.box("cream", (sx, .190, .008), (.091, .203, .156), .031)
        p.box("blue", (sx, .278, .008), (.099, .060, .163), .022)
        p.box("red", (side * .234, .256, .010), (.016, .073, .045), .007)
        p.disc("gold", (side * .242, .235, .010), .011, .009, "x", 16)

    # The lid hangs over a separate, pleated front pocket.
    p.box("blue", (0, .204, .136), (.281, .184, .100), .029)
    p.box("cream", (0, .271, .155), (.284, .067, .082), .022)
    p.box("wood", (0, .248, .197), (.036, .081, .016), .007)
    p.disc("gold", (0, .224, .206), .010, .007, "z", 16)
    p.box("red", (0, .413, .014), (.392, .152, .290), .047)
    p.box("cream", (0, .375, .158), (.287, .008, .008), .003)
    _badge(p, 0, .427, .160, .045)
    for x in (-.105, .105):
        p.box("wood", (x, .386, .161), (.036, .160, .016), .007)
        p.box("wood", (x, .315, .141), (.035, .023, .054), .008)
        _buckle(p, x, .363, .170, .052)
        for y in (.402, .424, .446):
            p.disc("cream", (x, y, .169), .0033, .003, "z", 10)
    p.tube("wood", [(-.074, .471, 0), (-.069, .519, 0), (-.050, .539, 0),
                    (.050, .539, 0), (.069, .519, 0), (.074, .471, 0)], .013)


def suitcase(p):
    # Two radiused shells meet at a narrow brass reveal.
    for side in (-1, 1):
        p.box("wood", (0, .181, side * .046), (.535, .340, .091), .028)
    p.box("gold", (0, .181, 0), (.533, .337, .041), .018)
    for side in (-1, 1):
        x = side * .173
        p.box("blue", (x, .181, 0), (.041, .352, .195), .015)
        p.box("cream", (x, .181, .097), (.006, .314, .005), .002)
        _buckle(p, x, .267, .100, .055)
        p.box("black", (x, .011, 0), (.074, .021, .133), .008)
        for y in (.053, .309):
            p.box("black", (.235 * side, y, 0), (.078, .094, .190), .026)
            p.disc("gold", (.237 * side, y, .096), .009, .008, "z", 16)
            p.disc("gold", (.273 * side, y, .046), .007, .007, "x", 16)
        p.box("gold", (.090 * side, .351, 0), (.046, .021, .058), .007)
        p.box("gold", (.130 * side, .351, .002), (.028, .016, .087), .005)
        p.box("red", (.130 * side, .359, .023), (.017, .009, .026), .004)
    p.tube("black", [(-.091, .355, 0), (-.087, .392, 0), (-.068, .413, 0),
                     (.068, .413, 0), (.087, .392, 0), (.091, .355, 0)], .013)
    p.rod("wood", (-.062, .413, 0), (.062, .413, 0), .017, 16)

    _badge(p, -.060, .210, .093, .064)
    # A skewed, two-colour express ticket.
    p.box("cream", (.069, .130, .094), (.106, .067, .008), .003, rot=(0, 0, -.26))
    p.box("red", (.069, .130, .098), (.094, .055, .006), .002, rot=(0, 0, -.26))
    for k in (-1, 0, 1):
        x, y = .069 + k * .023, .130 - k * .006
        p.prism("cream", [(x - .014, y - .011), (x + .001, y - .015),
                          (x + .014, y + .011), (x - .001, y + .015)], .100, .103)


def firstaid(p):
    p.lathe("red", (0, 0, 0), [(.008, .063), (.011, .073), (.018, .077),
                               (.124, .077), (.129, .074), (.137, .074)], n=32)
    p.lathe("black", (0, 0, 0), [(.003, .064), (.005, .075), (.013, .079), (.018, .076)])
    p.disc("gold", (0, .025, 0), .078, .005, n=32)
    p.disc("blue", (0, .129, 0), .078, .013, n=32)
    p.lathe("cream", (0, 0, 0), [(.132, .080), (.141, .081), (.150, .073), (.152, .060)], n=32)
    p.disc("gold", (0, .135, 0), .082, .004, n=32)
    for side in (-1, 1):
        p.box("gold", (.077 * side, .121, 0), (.012, .054, .027), .004)
        p.disc("blue", (.083 * side, .107, 0), .007, .005, "x", 16)
        p.box("gold", (.048 * side, .151, -.003), (.021, .013, .032), .005)
    p.tube("blue", [(-.048, .154, 0), (-.045, .178, 0), (-.033, .188, 0),
                    (.033, .188, 0), (.045, .178, 0), (.048, .154, 0)], .006)
    p.disc("gold", (0, .076, .075), .044, .013, "z", 32)
    p.disc("red", (0, .076, .082), .039, .006, "z", 32)
    cross = [(-1, -3), (1, -3), (1, -1), (3, -1), (3, 1), (1, 1),
             (1, 3), (-1, 3), (-1, 1), (-3, 1), (-3, -1), (-1, -1)]
    p.prism("cream", [(.010 * x, .076 + .010 * y) for x, y in cross], .084, .089)


def boot(p):
    sole = [(-.143, .016), (-.048, .016), (-.028, .026), (.003, .026),
            (.031, .016), (.127, .016), (.157, .033), (.157, .054),
            (.115, .048), (-.143, .048)]
    p.prism("black", sole, -.055, .055)
    for x in (-.127, -.095, -.063, .039, .065, .091, .117):
        p.box("black", (x, .012, 0), (.020, .022, .108), .005, rot=(0, .10, 0))
    p.box("cream", (-.003, .048, 0), (.291, .013, .115), .005)
    upper = [(-.138, .051), (.111, .051), (.111, .073), (.105, .092), (.076, .097),
             (.038, .114), (.010, .146), (-.007, .191), (-.129, .192), (-.139, .148)]
    p.prism("wood", upper, -.052, .052)
    cap = [(.078, .052), (.139, .052), (.141, .074), (.127, .090),
           (.108, .099), (.091, .099)]
    p.prism("black", cap, -.055, .055)
    p.ball("black", (.124, .065, 0), (.038, .034, .057), n=20)
    p.box("black", (-.116, .079, 0), (.058, .070, .110), .011)
    p.lathe("cream", (-.074, 0, 0), [(.160, .051), (.182, .065), (.205, .067),
                                     (.217, .063), (.225, .068), (.256, .064), (.261, .067)])
    p.lathe("blue", (-.074, 0, 0), [(.239, .067), (.251, .072), (.268, .072), (.273, .062),
                                    (.273, .054), (.266, .050), (.258, .050)])
    p.disc("red", (-.074, .254, 0), .073, .008)
    p.disc("black", (-.074, .262, 0), .051, .003)
    p.tube("wood", [(-.137, .219, 0), (-.158, .233, 0), (-.159, .277, 0),
                    (-.146, .288, 0), (-.132, .282, 0), (-.128, .258, 0)], .006)
    # Piped seams and two interleaved runs of cord over the instep.
    for side in (-1, 1):
        p.tube("gold", [(-.126, .134, .0523 * side), (-.093, .122, .0523 * side),
                        (-.066, .100, .0523 * side), (-.051, .077, .0523 * side),
                        (.061, .077, .0523 * side)], .0018, n=8)
    hooks = [(.064, .087), (.029, .104), (.003, .129), (-.014, .162)]
    ridge = [(.071, .101), (.040, .117), (.013, .148), (0, .177)]
    for side in (-1, 1):
        p.disc("gold", (-.083, .147, side * .052), .017, .006, "z", 20)
        p.disc("blue", (-.083, .147, side * .055), .012, .004, "z", 16)
        for x, y in hooks:
            p.disc("gold", (x, y, side * .053), .0075, .006, "z", 12)
        for k in range(3):
            lift = .003 * side
            p.tube("red", [(*hooks[k], side * .056), (*ridge[k], side * .049),
                           (ridge[k+1][0] + lift, ridge[k+1][1] + lift, -side * .047),
                           (*hooks[k+1], -side * .056)], .0036, n=8)


def goggles(p):
    # Broad woven strap with a single ivory stripe around the back of the head.
    arc = [(.081, .006), (.085, -.047), (.080, -.085), (.066, -.111),
           (.038, -.130), (0, -.136)]
    for side in (-1, 1):
        for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
            x, z = side * (x0 + x1) / 2, (z0 + z1) / 2
            length = hypot(x1 - x0, z1 - z0)
            yaw = atan2(side * (x1 - x0), z1 - z0)
            p.box("red", (x, 0, z), (.005, .025, length + .002), .0015, rot=(0, yaw, 0))
            p.box("cream", (x, 0, z), (.006, .005, length + .001), .0008, rot=(0, yaw, 0))
        p.box("gold", (.084 * side, 0, -.033), (.010, .032, .012), .002)
        p.box("blue", (.080 * side, 0, .007), (.012, .028, .023), .004)
        p.disc("gold", (.086 * side, 0, .007), .006, .004, "x", 16)
        eye = .042 * side
        p.lathe("black", (eye, 0, 0), [(-.016, .037), (-.010, .040), (.003, .036),
                                        (.012, .036)], "z", 32)
        p.disc("red", (eye, 0, .010), .038, .015, "z", 32)
        p.lathe("gold", (eye, 0, 0), [(.014, .037), (.019, .038), (.024, .034),
                                       (.024, .030), (.021, .029)], "z", 32)
        p.lathe("blue", (eye, 0, 0), [(.020, .031), (.024, .029), (.028, .020),
                                       (.030, .009), (.0304, .003)], "z", 32)
        p.ball("cream", (eye - .011, .012, .0287), (.003, .008, .0013),
               n=12, rot=(0, 0, -.58))
    p.tube("gold", [(-.015, .011, .015), (-.006, .015, .020),
                    (.006, .015, .020), (.015, .011, .015)], .004)
    p.box("wood", (0, .002, .005), (.026, .016, .012), .005)


def bedroll(p):
    # A roll pinched slightly by two belts. A cord traces the exposed wool at each end.
    shoulder = [(0, .118), (.105, .116), (.135, .107), (.167, .107),
                (.194, .115), (.241, .115), (.261, .110), (.270, .099)]
    profile = [(-x, r) for x, r in shoulder[:0:-1]] + shoulder
    p.lathe("cream", (0, 0, 0), profile, "x", 32)
    p.box("cream", (0, -.017, .113), (.432, .028, .015), .006)
    p.box("blue", (0, -.011, .121), (.413, .007, .005), .002)
    for side in (-1, 1):
        for x, w in ((.215, .007), (.235, .017)):
            p.disc("red", (side * x, 0, 0), .117, w, "x", 32)
        spiral = []
        for i in range(63):
            r, angle = .015 + .081 * i / 62, tau * i / 23
            spiral.append((side * .271, r * cos(angle), r * sin(angle)))
        p.tube("wood", spiral, .0045, n=8)
        x = .151 * side
        p.disc("wood", (x, 0, 0), .115, .042, "x", 32)
        _buckle(p, x, .006, .116, .068)
        p.box("gold", (x, .115, 0), (.039, .017, .051), .006)
    p.tube("wood", [(-.151, .119, 0), (-.138, .151, 0), (-.105, .162, 0),
                    (.105, .162, 0), (.138, .151, 0), (.151, .119, 0)], .012)
    p.rod("blue", (-.079, .162, 0), (.079, .162, 0), .016, n=16)


def ski(p):
    # One long laminated ash ski with a flared, turned-up shovel.
    edge = [(.046, 0), (.055, .012), (.053, .231), (.045, .680),
            (.047, .940), (.063, 1.345), (.063, 1.414)]
    p.prism("wood", [(-x, y) for x, y in reversed(edge)] + edge, -.014, .012)
    face = [(x - .004, y) for x, y in edge]
    p.prism("red", [(-x, y) for x, y in reversed(face)] + face, .010, .016)
    for side in (-1, 1):
        p.tube("cream", [(side * (x - .012), y, .016) for x, y in edge[1:]], .003, n=8)
    p.box("red", (0, 1.443, .015), (.126, .099, .031), .012, rot=(.31, 0, 0))
    p.box("red", (0, 1.512, .055), (.108, .081, .030), .014, rot=(.82, 0, 0))
    p.box("blue", (0, 1.539, .091), (.081, .051, .031), .014, rot=(1.03, 0, 0))
    p.box("black", (0, .023, .001), (.112, .046, .037), .009)
    for y in (.166, 1.222):
        for dy, mat in ((0, "blue"), (.052, "cream")):
            arrow = [(-.041, 0), (0, .034), (.041, 0), (.041, .032), (0, .066), (-.041, .032)]
            p.prism(mat, [(x, y + dy + v) for x, v in arrow], .015, .020)
    _badge(p, 0, 1.100, .018, .040)
    p.box("gold", (0, .703, .018), (.086, .384, .013), .005)
    p.box("blue", (0, .703, .027), (.078, .330, .011), .004)
    for y in (.609, .651, .693, .735, .777):
        p.box("wood", (0, y, .033), (.069, .034, .008), .003)
    for y in (.545, .866):
        p.box("black", (0, y, .039), (.102, .066, .027), .011)
        for side in (-1, 1):
            p.box("gold", (side * .047, y, .051), (.024, .053, .062), .008)
            p.disc("cream", (side * .048, y, .082), .008, .006, "z", 12)
    p.box("blue", (0, .540, .079), (.074, .059, .037), .009, rot=(-.23, 0, 0))
    p.tube("gold", [(-.047, .858, .064), (-.043, .828, .096), (-.026, .818, .110),
                    (.026, .818, .110), (.043, .828, .096), (.047, .858, .064)], .011)
    p.rod("black", (-.027, .818, .110), (.027, .818, .110), .014)


def _net(p, frame):
    """Clip the diagonal rawhide strands against the curved ash frame."""
    for slope in (-1, 1):
        for k in range(-6, 8):
            line = k * .056 + .009
            hits = []
            for (x, y), (a, b) in zip(frame, frame[1:] + frame[:1]):
                f, g = y - slope * x - line, b - slope * a - line
                if (f >= 0) != (g >= 0):
                    u = f / (f - g)
                    hits.append((x + (a - x) * u, y + (b - y) * u, slope * .002))
            if len(hits) == 2:
                p.rod("cream", hits[0], hits[1], .004, n=8)


def snowshoe(p):
    side = [(.012, -.313), (.029, -.262), (.066, -.197), (.116, -.093),
            (.147, .022), (.154, .145), (.143, .226), (.118, .288),
            (.085, .322), (.045, .342)]
    frame = [(0, -.321), *side, (0, .348), *((-x, y) for x, y in reversed(side))]
    p.tube("wood", [(x, y, 0) for x, y in frame], .014, n=12, loop=True)
    _net(p, frame)
    p.box("wood", (0, -.333, 0), (.046, .162, .025), .010)
    for y in (-.375, -.296):
        p.box("red", (0, y, 0), (.054, .034, .033), .009)
    # Spreader bars, lashings and bronze rivets.
    for y, span in ((-.075, .122), (.176, .150)):
        p.rod("wood", (-span, y, .004), (span, y, .004), .013)
        for sign in (-1, 1):
            p.box("red", (sign * span, y, 0), (.039, .049, .035), .011)
            p.disc("gold", (sign * span, y, .018), .010, .006, "z", 12)
    p.box("blue", (0, .043, .016), (.101, .301, .024), .010)
    for y in (-.070, -.037, -.004, .029, .062, .095, .128, .161):
        p.box("wood", (0, y, .028), (.092, .021, .010), .004)
    # A raised toe loop and crossed straps hold the shoe clear of the web.
    p.tube("wood", [(-.045, .136, .020), (-.058, .143, .062), (-.036, .153, .091),
                    (.036, .153, .091), (.058, .143, .062), (.045, .136, .020)], .013)
    for sign in (-1, 1):
        p.tube("blue", [(sign * .046, -.060, .020), (sign * .057, -.056, .061),
                        (sign * .032, -.026, .085), (-sign * .040, .057, .086),
                        (-sign * .053, .076, .058), (-sign * .043, .077, .018)], .011)
    _buckle(p, 0, .012, .094, .046)


def helmet(p):
    shell = [(.108, .125), (.122, .136), (.160, .134), (.195, .123),
             (.226, .103), (.249, .073), (.262, .045), (.268, .019), (.269, .004)]
    p.lathe("red", (0, 0, 0), shell, n=36)
    p.lathe("black", (0, 0, 0), [(.101, .125), (.104, .138), (.115, .142), (.120, .135)], n=36)
    p.ball("red", (0, .118, .097), (.110, .012, .075), n=24)
    p.disc("cream", (0, .148, 0), .137, .023, n=36)
    p.disc("gold", (0, .148, 0), .138, .006, n=36)
    # A rolled rib follows the crown from front to back.
    crest = [(0, y, r) for y, r in shell[2:-1]]
    p.tube("red", [*crest, (0, .269, 0), *((0, y, -z) for _, y, z in reversed(crest))], .009)
    for sign in (-1, 1):
        for angle in (.63, .99, 1.35, 1.71, 2.07, 2.43):
            a = sign * angle
            for finish, r, h, hole in (("gold", .123, .195, .010), ("black", .125, .196, .007)):
                p.disc(finish, (r * sin(a), h, r * cos(a)), hole, .004,
                       "z", 12, rot=(-.46, a, 0))
        p.disc("gold", (.137 * sign, .131, 0), .012, .012, "x", 16)
    # Battery lamp with a stepped brass bezel.
    p.box("blue", (0, .158, .133), (.083, .050, .025), .010)
    p.lathe("blue", (0, .168, 0), [(.131, .027), (.147, .034), (.170, .034)], "z")
    p.lathe("gold", (0, .168, 0), [(.162, .035), (.172, .036), (.178, .032)], "z")
    p.ball("cream", (0, .168, .176), (.028, .009, .028), n=20, rot=(pi / 2, 0, 0))
    p.tube("wood", [(-.123, .113, 0), (-.102, .068, .013), (-.063, .023, .034),
                    (-.034, .012, .039), (.034, .012, .039), (.063, .023, .034),
                    (.102, .068, .013), (.123, .113, 0)], .010)
    p.box("black", (0, .015, .040), (.094, .029, .028), .012)
    _buckle(p, .074, .039, .035, .031)


def rope(p):
    # Offset the two layers of coils to seat each strand against its neighbours.
    for layer in (-1, 1):
        for course in range(4):
            rx = .109 + .015 * course + .003 * layer
            ry = .179 + .015 * course
            ring = []
            for i in range(36):
                a = tau * i / 36
                ring.append((rx * cos(a), ry * sin(a), .007 * layer + .003 * sin(3 * a + course)))
            p.tube("red", ring, .009, n=8, loop=True)
            if layer == 1:
                for k in range(course, 36, 5):
                    a, b = ring[k], ring[(k + 1) % len(ring)]
                    mid = tuple(.69 * u + .31 * v for u, v in zip(a, b))
                    p.rod("cream", a, mid, .0096, n=8)
    p.box("blue", (0, .201, 0), (.083, .077, .046), .013)
    for x in (-.032, .032):
        p.box("gold", (x, .201, 0), (.006, .074, .048), .002)
    _badge(p, 0, .201, .024, .023)
    p.tube("red", [(-.020, .210, .012), (-.033, .158, .025), (-.030, .115, .026),
                   (.010, .039, .020), (.014, -.013, .021), (.006, -.058, .026)], .009)
    p.rod("black", (.010, -.037, .024), (.004, -.075, .028), .011)

    # A pear-shaped brass clip hangs from a short tab on the lashings.
    p.box("blue", (.134, -.020, 0), (.077, .043, .048), .011)
    p.box("wood", (.110, -.033, .024), (.023, .059, .019), .008)
    p.disc("gold", (.110, -.022, .034), .006, .005, "z", 12)
    link = [(.109, -.047), (.123, -.052), (.129, -.065), (.125, -.086),
            (.095, -.144), (.080, -.154), (.059, -.155), (.043, -.144),
            (.037, -.126), (.041, -.110), (.092, -.054)]
    p.tube("gold", [(x, y, .039) for x, y in link], .007, n=10, loop=True)
    p.rod("black", (.050, -.100, .039), (.080, -.067, .039), .009)
    p.rod("gold", (.059, -.090, .039), (.067, -.081, .039), .010)


CATALOG = {
    "rucksack": ("Expedition rucksack with bottle pockets and a buckled storm flap", rucksack),
    "suitcase": ("Leather railway suitcase with metal locks and express stickers", suitcase),
    "firstaid": ("Pocket rescue tin with a raised cross and folding handle", firstaid),
    "boot": ("Lug-soled hiking boot with crossed laces and a wool gaiter", boot),
    "goggles": ("Glacier goggles with convex tinted lenses and a striped headband", goggles),
    "bedroll": ("Striped wool bedroll in a twin-belt carrier", bedroll),
    "ski": ("Single laminated alpine ski with a turned-up tip and metal binding", ski),
    "snowshoe": ("Wooden snowshoe with diamond webbing and crossed foot straps", snowshoe),
    "helmet": ("Climbing helmet with a chin strap and a metal-rimmed headlamp", helmet),
    "rope": ("Coiled climbing rope with contrasting tracers and a metal clip", rope),
}
