"""Dining car and picnic provisions for the Sonnenpass lost property office."""

from math import cos, pi, sin, tau


def _rosette(p, color, x, y, z, radius, depth, petals=8):
    points = []
    for i in range(2 * petals):
        angle = pi * i / petals
        r = radius * (.48 if i % 2 else 1)
        points.append((x + r * cos(angle), y + r * sin(angle)))
    p.prism(color, points, z - depth, z)


def _bead(p, color, height, radius, wire, n=32):
    circle = [(radius * cos(tau * i / n), height, radius * sin(tau * i / n))
              for i in range(n)]
    p.tube(color, circle, wire, n=8, loop=True)


def _hoop(x, bottom, top, bend, z=0):
    """Upright bail with a straight run at the crown for a grip."""
    left = [(-x, bottom, z)]
    for i in range(6):
        a = i * pi / 10
        left.append((-x + bend * (1 - cos(a)), top - bend * (1 - sin(a)), z))
    return left + [(-u, v, w) for u, v, w in reversed(left)]


def moka(p):
    # The same flats run through both chambers, gasket and lid.
    turn = (0, pi / 8, 0)

    def shell(color, *profile):
        p.lathe(color, (0, 0, 0), profile, n=8, rot=turn)

    shell("cream", (.002, .051), (.006, .058), (.014, .059),
          (.072, .043), (.080, .040))
    shell("gold", (0, .051), (.003, .057), (.008, .059))
    shell("black", (.076, .042), (.085, .043))
    shell("red", (.083, .040), (.091, .043), (.152, .061), (.169, .062))
    shell("gold", (.084, .044), (.087, .046), (.093, .045))
    shell("cream", (.148, .061), (.152, .062))
    shell("gold", (.166, .064), (.171, .064))
    shell("red", (.169, .062), (.173, .058), (.181, .021))
    p.disc("gold", (0, .181, 0), .014, .005)
    p.lathe("black", (0, .182, 0), [(0, .008), (.009, .011), (.015, .016),
                                          (.020, .015), (.022, .012)], n=12)
    # Pinched pouring lip, sprung hinge, and the long free end of the handle.
    p.prism("red", [(-.081, .173), (-.049, .135), (-.040, .165),
                    (-.055, .172)], -.016, .016)
    p.box("gold", (.061, .160, 0), (.024, .022, .029), .003)
    p.prism("black", [(.065, .151), (.082, .149), (.091, .139),
                      (.080, .094), (.084, .085), (.095, .088),
                      (.109, .143), (.105, .156), (.090, .168),
                      (.065, .169)], -.011, .011)
    p.disc("black", (.063, .163, 0), .007, .034, axis="z", n=16)
    p.disc("gold", (0, .046, .044), .008, .011, axis="z", n=6)
    p.disc("black", (0, .046, .050), .003, .004, axis="z", n=12)
    _rosette(p, "cream", 0, .121, .053, .013, .010)
    p.disc("gold", (0, .121, .053), .004, .003, axis="z", n=12)


def grinder(p):
    for x in (-.053, .053):
        for z in (-.048, .048):
            p.disc("black", (x, .007, z), .011, .014, n=16)
    p.box("wood", (0, .020, 0), (.150, .021, .136), .005)
    p.box("gold", (0, .029, 0), (.141, .006, .128), .002)
    p.box("wood", (0, .079, 0), (.126, .101, .116), .005)
    p.box("blue", (0, .075, .058), (.104, .068, .010), .004)
    p.box("wood", (0, .075, .064), (.095, .058, .009), .003)
    p.lathe("gold", (0, .075, .067), [(0, .015), (.004, .014), (.008, .006),
                                        (.014, .008), (.018, .013), (.023, .012)],
            axis="z", n=20)
    for x in (-.055, .055):
        p.box("gold", (x, .079, .058), (.005, .095, .004), .001)
    p.box("blue", (0, .127, 0), (.140, .012, .130), .003)
    p.box("wood", (0, .138, 0), (.149, .017, .137), .005)
    p.disc("gold", (0, .148, 0), .041, .009)
    # Fold the hopper wall back down to leave the burr and spindle visible.
    p.lathe("blue", (0, 0, 0), [(.150, .027), (.161, .029), (.179, .048),
                                  (.194, .060), (.201, .062), (.201, .056),
                                  (.191, .052), (.171, .030)], n=32)
    _bead(p, "gold", .201, .060, .0035)
    p.disc("black", (0, .176, 0), .038, .009)
    p.disc("gold", (0, .201, 0), .008, .049, n=12)
    p.prism("gold", [(-.012, .219), (.033, .219), (.053, .231), (.116, .231),
                     (.116, .241), (.050, .241), (.030, .229), (-.012, .229)],
            -.009, .009)
    p.disc("black", (0, .230, 0), .011, .009, n=6)
    p.disc("gold", (.108, .246, 0), .008, .027, n=16)
    p.lathe("wood", (.108, .250, 0), [(0, .012), (.004, .016), (.021, .020),
                                        (.032, .018), (.038, .011)], n=20)
    p.disc("gold", (.108, .288, 0), .006, .004, n=16)


def kettle(p):
    p.lathe("blue", (0, 0, 0), [(0, .074), (.004, .083), (.019, .096),
                                  (.038, .104), (.066, .105), (.087, .098),
                                  (.106, .082), (.119, .061), (.124, .056)], n=36)
    p.disc("gold", (0, .010, 0), .091, .006, n=36)
    p.disc("cream", (0, .053, 0), .106, .011, n=36)
    p.disc("cream", (0, .040, 0), .1055, .003, n=36)
    # The axis of the flared mouth also locates the dark throat and rolled rim.
    a, tilt = .72, .36
    turn = (tilt, 0, a)

    def spout(distance):
        d = distance * cos(tilt)
        return (-.073 - d * sin(a), .044 + d * cos(a), distance * sin(tilt))

    p.lathe("blue", spout(0), [(0, .034), (.042, .030), (.077, .018),
                                (.106, .014), (.118, .018)], rot=turn)
    p.disc("gold", spout(.118), .020, .007, rot=turn)
    p.disc("black", spout(.121), .014, .003, rot=turn)
    p.lathe("cream", (0, .119, 0), [(0, .064), (.006, .064), (.012, .049),
                                      (.016, .021)], n=32)
    p.disc("gold", (0, .125, 0), .065, .004, n=32)
    p.disc("black", (0, .140, 0), .010, .015)
    p.ball("wood", (0, .150, 0), (.022, .013, .022))
    for side in (-1, 1):
        p.disc("gold", (side * .081, .105, 0), .016, .037, axis="z")
        p.disc("black", (side * .081, .105, .019), .008, .008, axis="z")
    p.tube("gold", _hoop(.089, .102, .228, .045), .006)
    p.lathe("wood", (0, .228, 0), [(-.046, .010), (-.042, .014), (-.036, .015),
                                     (.036, .015), (.042, .014), (.046, .010)], axis="x")
    for x in (-.035, .035):
        p.disc("gold", (x, .228, 0), .016, .004, axis="x")


def picnic(p):
    p.box("wood", (0, .090, 0), (.320, .163, .209), .010)
    p.box("wood", (0, .013, 0), (.337, .026, .226), .009)
    # The vertical stakes pass in front of alternate courses of willow.
    courses = [.033 + .023 * i for i in range(6)]
    for y in courses:
        p.box("wood", (0, y, 0), (.329, .021, .216), .006)
    for side in (-1, 1):
        for i in range(-4, 5):
            path = [(i * .035, y, side * (.106 + .004 * (-1) ** (i + j)))
                    for j, y in enumerate(courses)]
            p.tube("wood", path, .005, n=8)
        for i in range(-2, 3):
            path = [(side * (.162 + .004 * (-1) ** (i + j)), y, i * .038)
                    for j, y in enumerate(courses)]
            p.tube("wood", path, .005, n=8)
    p.box("red", (0, .162, 0), (.342, .031, .230), .007)
    for i in range(-6, 7):
        p.box("cream", (.024 * i, .158, .115), (.012, .018, .003), .001)
    p.box("wood", (0, .183, 0), (.348, .020, .237), .006)
    p.box("wood", (0, .197, 0), (.344, .018, .033), .004)
    for side in (-1, 1):
        p.box("wood", (0, .196, side * .068), (.343, .017, .100), .005)
        for x in (-.094, .094):
            p.disc("gold", (x, .204, side * .017), .005, .045, axis="x", n=12)
        # Leather tabs over the lid turn down onto the front catches.
        x = side * .096
        p.box("red", (x, .204, .077), (.024, .006, .087), .002)
        p.box("red", (x, .179, .119), (.024, .054, .007), .003)
        p.box("gold", (x, .171, .123), (.034, .023, .008), .003)
        p.box("red", (x, .171, .127), (.021, .012, .004), .001)
        p.disc("gold", (x, .173, .129), .003, .005, axis="z", n=12)
        p.disc("gold", (side * .176, .182, 0), .021, .024, axis="x")
    p.tube("wood", _hoop(.180, .180, .341, .122), .011, n=12)
    p.disc("red", (0, .341, 0), .015, .099, axis="x")
    for x in (-.047, .047):
        p.disc("gold", (x, .341, 0), .016, .006, axis="x")


def soda(p):
    # Returnable mineral water bottle with pressed flutes and a swing stopper.
    p.lathe("blue", (0, 0, 0), [(0, .031), (.005, .037), (.013, .040),
                                  (.153, .040), (.163, .039), (.174, .035),
                                  (.195, .022), (.207, .018), (.247, .016),
                                  (.251, .020), (.258, .019)], n=32)
    for i in range(16):
        a = i * tau / 16
        p.lathe("blue", (.039 * cos(a), .016, .039 * sin(a)),
                [(0, .0015), (.006, .0035), (.054, .0035), (.060, .0015)], n=8)
    p.disc("gold", (0, .080, 0), .041, .005, n=32)
    p.disc("cream", (0, .116, 0), .0412, .059, n=32)
    p.disc("gold", (0, .152, 0), .041, .005, n=32)
    p.box("red", (0, .116, .039), (.033, .033, .008), .003, rot=(0, 0, pi / 4))
    _rosette(p, "cream", 0, .116, .044, .014, .003, petals=6)
    p.disc("red", (0, .258, 0), .021, .007)
    p.lathe("cream", (0, .260, 0), [(0, .016), (.005, .018), (.015, .016),
                                      (.020, .012)])
    p.disc("gold", (0, .222, 0), .0195, .006)
    p.disc("gold", (0, .271, 0), .0025, .050, axis="x", n=10)
    for side in (-1, 1):
        x = .023 * side
        p.tube("gold", [(x, .271, 0), (x, .268, .010), (x, .257, .014),
                        (x, .234, .012), (x, .225, .007), (side * .016, .222, 0)],
               .002, n=8)
    p.tube("gold", [(-.023, .243, .013), (-.021, .237, .022), (-.016, .236, .026),
                    (.016, .236, .026), (.021, .237, .022), (.023, .243, .013)],
           .002, n=8)


def stockpot(p):
    p.lathe("red", (0, 0, 0), [(.002, .094), (.004, .102), (.010, .110),
                                 (.022, .114), (.113, .114), (.119, .117)], n=36)
    p.disc("black", (0, .003, 0), .100, .006, n=36)
    p.disc("cream", (0, .037, 0), .115, .014, n=36)
    p.disc("cream", (0, .054, 0), .115, .004, n=36)
    for side in (-1, 1):
        grip = [(side * (.104 + y), .092, x)
                for x, y, _ in _hoop(.034, 0, .061, .016)]
        p.tube("black", grip, .009, n=12)
        for z in (-.034, .034):
            p.disc("gold", (side * .111, .092, z), .014, .016, axis="x", n=16)
        p.disc("wood", (side * .165, .092, 0), .012, .040, axis="z", n=16)
    p.disc("black", (0, .119, 0), .119, .007, n=36)
    p.lathe("red", (0, .121, 0), [(0, .117), (.006, .119), (.011, .107),
                                    (.019, .064), (.021, .030)], n=36)
    p.disc("gold", (0, .126, 0), .120, .004, n=36)
    p.tube("black", _hoop(.039, .135, .173, .013), .007, n=12)
    p.disc("wood", (0, .173, 0), .011, .053, axis="x")
    for side in (-1, 1):
        p.disc("gold", (side * .039, .141, 0), .012, .008, n=16)
    p.disc("gold", (.073, .138, .025), .009, .008, n=16)
    p.disc("black", (.073, .142, .025), .005, .003, n=12)


def espresso(p):
    p.lathe("blue", (0, 0, 0), [(0, .027), (.001, .042), (.004, .052),
                                  (.013, .073), (.016, .076), (.018, .075),
                                  (.018, .071), (.008, .048), (.007, .035)], n=40)
    _bead(p, "gold", .018, .074, .0015, n=40)
    _bead(p, "cream", .014, .062, .0013, n=40)
    p.lathe("cream", (0, 0, 0), [(.005, .020), (.009, .023), (.015, .023),
                                   (.025, .034), (.043, .041), (.067, .043),
                                   (.071, .044), (.071, .039), (.045, .036),
                                   (.032, .029)], n=32)
    _bead(p, "red", .071, .042, .0025)
    p.disc("gold", (0, .012, 0), .024, .003)
    p.tube("cream", [(.039 + .024 * cos(t), .044 + .019 * sin(t), 0)
                     for t in (1.66 - i * .30 for i in range(13))], .0052, n=10)
    p.disc("black", (0, .062, 0), .0395, .006, n=32)
    _bead(p, "wood", .065, .037, .0015)
    # A long coffee spoon leans on the far lip.
    p.rod("gold", (-.016, .052, -.009), (-.053, .105, -.009), .002)
    p.ball("gold", (-.055, .108, -.009), (.0038, .009, .0026),
           n=12, rot=(0, 0, .61))
    _rosette(p, "red", 0, .046, .044, .014, .012)
    p.disc("gold", (0, .046, .044), .0045, .002, axis="z", n=16)


def cheese(p):
    p.box("wood", (.015, .012, 0), (.381, .024, .204), .010)
    for x in (-.122, .036):
        p.box("wood", (x, .039, -.028), (.038, .045, .103), .008)

    def arc(x, y, radius, start, end, steps):
        angles = [start + (end - start) * i / steps for i in range(steps + 1)]
        return [(x + radius * cos(a), y + radius * sin(a)) for a in angles]

    # Stand the uncut portion in its cradle. The paste projects slightly at
    # each end of the red wax, exposing ivory faces inside the missing sector.
    x, y = -.043, .139
    p.prism("red", [(x, y)] + arc(x, y, .118, .97, tau + .045, 38), -.068, .017)
    p.prism("cream", [(x, y)] + arc(x, y, .110, .94, tau + .075, 38), -.063, .020)
    p.disc("blue", (-.071, .148, .021), .044, .005, axis="z", n=32)
    p.disc("gold", (-.071, .148, .024), .039, .004, axis="z", n=32)
    p.disc("red", (-.071, .148, .026), .034, .003, axis="z", n=32)
    _rosette(p, "cream", -.071, .148, .029, .028, .003, petals=7)
    for u, v, r in [(-.112, .090, .011), (-.138, .144, .006), (-.050, .069, .015),
                    (-.022, .109, .007), (-.081, .215, .011), (-.030, .214, .005),
                    (.020, .097, .010), (-.017, .193, .007)]:
        p.disc("gold", (u, v, .020), r, .002, axis="z", n=16)
    # The slice lies on a cut edge with its own narrow strip of rind.
    x, y = .061, .022
    p.prism("cream", [(x, y)] + arc(x, y, .112, 0, .90, 8), .009, .082)
    rind = arc(x, y, .118, 0, .90, 8) + arc(x, y, .108, .90, 0, 8)
    p.prism("red", rind, .007, .084)
    for u, v, r in [(.040, .014, .007), (.073, .031, .012), (.078, .063, .007),
                    (.094, .013, .006)]:
        p.disc("gold", (x + u, y + v, .082), r, .003, axis="z", n=16)


def churn(p):
    p.lathe("cream", (0, 0, 0), [(.008, .119), (.019, .130), (.273, .128),
                                   (.289, .125), (.306, .116), (.337, .077),
                                   (.351, .073), (.386, .073)], n=32)
    p.lathe("blue", (0, 0, 0), [(0, .128), (.004, .135), (.025, .135),
                                  (.031, .132)], n=32)
    for y, h in ((.058, .009), (.080, .019), (.234, .019), (.256, .009)):
        p.disc("red", (0, y, 0), .131, h, n=32)
    p.disc("gold", (0, .282, 0), .131, .010, n=32)
    for side in (-1, 1):
        p.disc("gold", (side * .131, .238, 0), .018, .013, axis="x")
        p.disc("gold", (side * .092, .326, 0), .018, .013, axis="x",
               rot=(0, 0, side * .90))
        loop = [(side * (.125 + y), .282 - x, 0)
                for x, y, _ in _hoop(.044, -.044, .056, .025)]
        p.tube("blue", loop, .010, n=12)
        p.disc("gold", (side * .181, .282, 0), .012, .043, n=16)
    # Dairy badge with the ridge and rising sun.
    p.disc("blue", (0, .157, .125), .051, .012, axis="z", n=32)
    p.disc("red", (.016, .176, .131), .013, .004, axis="z", n=20)
    p.prism("cream", [(-.041, .141), (-.016, .181), (.002, .154),
                      (.017, .166), (.040, .141)], .129, .135)
    p.box("gold", (0, .133, .131), (.055, .005, .005), .001)
    p.disc("gold", (0, .351, 0), .076, .010, n=32)
    p.lathe("blue", (0, 0, 0), [(.377, .080), (.384, .086), (.395, .086),
                                  (.400, .075), (.405, .057)], n=32)
    p.disc("gold", (0, .389, 0), .087, .006, n=32)
    p.tube("blue", _hoop(.042, .401, .443, .016), .008, n=10)
    p.disc("wood", (0, .443, 0), .012, .054, axis="x")


def scale(p):
    for x in (-.088, .088):
        for z in (-.061, .061):
            p.disc("black", (x, .009, z), .017, .018, n=16)
    p.box("red", (0, .031, 0), (.241, .042, .175), .012)
    p.box("gold", (0, .027, 0), (.243, .008, .177), .004)
    p.prism("red", [(-.099, .045), (.099, .045), (.061, .177),
                    (.036, .202), (-.036, .202), (-.061, .177)], -.067, .067)
    p.disc("blue", (0, .131, .065), .095, .037, axis="z", n=40)
    p.disc("gold", (0, .131, .084), .088, .012, axis="z", n=40)
    p.disc("cream", (0, .131, .090), .080, .006, axis="z", n=40)
    for i in range(-12, 13):
        a = i * pi / 16
        major = i % 4 == 0
        r = .062 if major else .066
        p.box("blue", (-r * sin(a), .131 + r * cos(a), .093),
              (.005 if major else .003, .019 if major else .010, .003),
              rot=(0, 0, a))
    p.prism("red", [(.039, .186), (-.015, .122), (-.011, .113)], .092, .097)
    p.disc("gold", (0, .131, .097), .011, .009, axis="z", n=20)
    p.disc("blue", (0, .131, .102), .006, .004, axis="z", n=16)
    _rosette(p, "red", 0, .084, .095, .013, .004, petals=6)
    p.disc("blue", (0, .218, 0), .026, .046)
    p.disc("gold", (0, .237, 0), .057, .013)
    # A shallow spun weighing pan with a rolled edge and a visible interior.
    p.lathe("gold", (0, 0, 0), [(.241, .061), (.248, .090), (.266, .125),
                                  (.286, .146), (.291, .146), (.291, .140),
                                  (.271, .120), (.254, .087), (.248, .060)], n=40)
    _bead(p, "gold", .291, .144, .004, n=40)


CATALOG = {
    "moka": ("Octagonal moka pot with a sprung lid and pressure valve", moka),
    "grinder": ("Walnut coffee mill with a brass crank and grounds drawer", grinder),
    "kettle": ("Blue enamel kettle with a flared spout and bent brass bail", kettle),
    "picnic": ("Woven picnic hamper with twin folding lids and checked linen", picnic),
    "soda": ("Fluted mineral water bottle with a porcelain swing stopper", soda),
    "stockpot": ("Cherry enamel soup pot with wooden grips and a steam vent", stockpot),
    "espresso": ("Demitasse of espresso with a saucer and brass spoon", espresso),
    "cheese": ("Red wax cheese wheel and cut wedge on a serving board", cheese),
    "churn": ("Striped dairy churn with a mountain seal and twin loop handles", churn),
    "scale": ("Dining car kitchen scale with a brass pan and enamel dial", scale),
}
