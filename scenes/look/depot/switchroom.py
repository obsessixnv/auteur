"""Equipment from the Sonnenpass booking office and its upstairs flat."""

from math import cos, pi, sin, sqrt, tau


def _glass(p, x, y, z, radius):
    """Convex coated glass, with a window reflected at the top left."""
    p.ball("blue", (x, y, z), (radius, radius, .29 * radius), n=24)
    p.ball("cream", (x - .36 * radius, y + .42 * radius, z + .225 * radius),
           (.16 * radius, .095 * radius, .054 * radius), n=10, rot=(0, 0, .5))


def camera(p):
    # Leatherette body, metal end caps, finder and two winders.
    p.box("blue", (0, .055, -.038), (.173, .099, .052), .009)
    for y in (.008, .103):
        p.box("gold", (0, y, -.038), (.175, .010, .054), .004)
    p.box("cream", (0, .106, -.038), (.167, .011, .051), .004)
    p.box("black", (-.029, .115, -.038), (.043, .025, .049), .005)
    p.box("gold", (-.029, .116, -.013), (.033, .018, .006), .002)
    p.box("blue", (-.029, .116, -.009), (.026, .012, .004), .0015)
    for x in (-.066, .061):
        p.disc("black", (x, .113, -.038), .014, .009)
        p.disc("gold", (x, .117, -.038), .012, .006)
    p.disc("red", (.061, .121, -.038), .007, .005)
    p.box("red", (.066, .077, -.011), (.024, .012, .004), .0015)
    for i in range(3):
        p.box("cream", (.060 + .006 * i, .077, -.0088), (.003, .007, .002),
              rot=(0, 0, -.38))

    # Drop bed and nested folds. Each of the square ridges narrows toward the lens.
    p.box("wood", (0, .010, .033), (.120, .014, .108), .005)
    folds = []
    for i in range(17):
        half = .039 - .00055 * i - .005 * (i % 2)
        folds.append((-.018 + .0055 * i, sqrt(2) * half))
    p.lathe("black", (0, .056, 0), folds, axis="z", n=4, rot=(0, 0, pi / 4))
    for z, outer in folds[2:-1:2]:
        p.lathe("blue", (0, .056, z), [(-.0018, outer - .003), (-.0005, outer + .0007),
                (.0005, outer + .0007), (.0018, outer - .003)], "z", n=4, rot=(0, 0, pi / 4))
    p.box("gold", (0, .055, .071), (.075, .082, .012), .0045)
    p.box("blue", (0, .055, .077), (.069, .074, .008), .003)
    for s in (-1, 1):
        p.box("gold", (.048 * s, .017, .035), (.005, .006, .095), .001)
        p.rod("gold", (.048 * s, .083, -.018), (.048 * s, .018, .069), .003)
        p.rod("gold", (.044 * s, .018, -.017), (.044 * s, .068, .069), .003)
        p.disc("blue", (.046 * s, .046, .032), .006, .012, "x", n=12)
        p.disc("gold", (.039 * s, .068, .069), .005, .014, "x", n=12)

    # Screwed-in shutter and a turned brass lens hood.
    p.lathe("black", (0, .056, 0), [(.079, .032), (.085, .033), (.090, .030),
            (.095, .030), (.098, .026)], "z", n=32)
    p.lathe("gold", (0, .056, 0), [(.096, .0275), (.100, .0275), (.101, .023),
            (.108, .023), (.111, .026), (.115, .026), (.115, .022),
            (.107, .020)], "z", n=32)
    p.disc("black", (0, .056, .107), .0202, .005, "z", n=32)
    _glass(p, 0, .056, .109, .0175)
    p.rod("red", (.016, .081, .085), (.025, .094, .085), .003)


def binoculars(p):
    # The rear oculars sit closer together than the objective lenses.
    for s in (-1, 1):
        x = .045 * s
        p.box("black", (.038 * s, .042, -.028), (.070, .075, .076), .016)
        p.box("blue", (.038 * s, .042, -.028), (.073, .077, .035), .011)
        p.lathe("gold", (.032 * s, .049, 0), [(-.079, .021), (-.069, .024),
                (-.062, .024)], "z")
        p.lathe("black", (.032 * s, .049, 0), [(-.099, .022), (-.094, .024),
                (-.088, .024), (-.084, .019), (-.076, .019)], "z")
        p.lathe("blue", (x, .037, 0), [(.003, .027), (.024, .029), (.055, .036),
                (.069, .036), (.073, .033)], "z", n=28)
        p.disc("cream", (x, .037, .025), .0305, .004, "z", n=28)
        p.disc("black", (x, .037, .062), .038, .016, "z", n=28)
        p.lathe("gold", (x, .037, 0), [(.068, .036), (.073, .037), (.077, .035),
                (.077, .031), (.072, .029)], "z", n=28)
        p.disc("black", (x, .037, .072), .0295, .006, "z", n=28)
        _glass(p, x, .037, .074, .025)
        p.tube("gold", [(.070 * s, .052, -.033), (.080 * s, .052, -.033),
                        (.084 * s, .048, -.033), (.084 * s, .035, -.033),
                        (.080 * s, .031, -.033), (.070 * s, .031, -.033)], .0028)
        p.box("gold", (.038 * s, .0803, -.028), (.020, .003, .011), .001)
    # Hinge, axle cap and fluted thumbwheel.
    p.disc("gold", (0, .047, -.021), .010, .094, "z")
    p.disc("red", (0, .047, .026), .0075, .005, "z")
    p.disc("black", (0, .062, -.029), .021, .034, "z")
    for i in range(8):
        a = (i + .5) * pi / 8
        p.disc("blue", (.0207 * cos(a), .062 + .0207 * sin(a), -.029),
               .002, .029, "z", n=8)


def telephone(p):
    p.box("black", (0, .008, 0), (.192, .016, .176), .006)
    p.box("red", (0, .022, 0), (.204, .035, .184), .012)
    p.box("red", (0, .060, -.061), (.181, .082, .062), .016)
    angle = .47
    tilt = (angle, 0, 0)

    def slope(x, h, z):
        return x, .069 + h * cos(angle) - z * sin(angle), .021 + z * cos(angle) + h * sin(angle)

    p.box("red", slope(0, -.016, 0), (.188, .032, .149), .011, rot=tilt)
    for x in (-.048, .048):
        p.box("red", (x, .108, -.059), (.022, .041, .052), .008)
        p.box("gold", (x, .128, -.059), (.021, .009, .044), .004)
    # Finger holes cover only ten twelfths of the dial. The stop fills the gap.
    for finish, h, r, depth in (("black", .001, .064, .009), ("gold", .006, .059, .005),
                                ("cream", .009, .055, .005), ("black", .012, .026, .004),
                                ("gold", .014, .023, .004), ("cream", .016, .019, .004)):
        p.disc(finish, slope(0, h, 0), r, depth, n=40, rot=tilt)
    for i in range(10):
        a = (i + 1) * tau / 12
        p.disc("black", slope(.041 * cos(a), .0115, -.041 * sin(a)),
               .0083, .003, n=16, rot=tilt)
    p.box("gold", slope(.049, .016, .016), (.033, .011, .009), .0025, rot=tilt)
    p.box("red", slope(0, .018, 0), (.021, .003, .005), .001, rot=tilt)

    # One curved handset, with banded screw caps over both capsules.
    p.tube("red", [(-.094, .122, -.061), (-.085, .136, -.061), (-.070, .145, -.061),
                   (-.042, .150, -.061), (.042, .150, -.061), (.070, .145, -.061),
                   (.085, .136, -.061), (.094, .122, -.061)], .019, n=16)
    for x in (-.096, .096):
        p.lathe("red", (x, 0, -.061), [(.090, .032), (.096, .035), (.106, .035),
                (.110, .032), (.125, .031), (.137, .026), (.144, .016), (.146, .009)])
        p.disc("gold", (x, .105, -.061), .036, .005)
        p.disc("black", (x, .090, -.061), .028, .006)
    # Slack in the cord winds forward along the right side.
    wire = [(.116, .118, -.060), (.142, .114, -.060), (.157, .092, -.057),
            (.157, .062, -.054), (.152, .045, -.049)]
    for i in range(91):
        a = i * tau / 10
        wire.append((.137 + .011 * cos(a), .033 - .011 * sin(a), -.039 + .0012 * i))
    wire.extend([(.141, .041, .079), (.123, .043, .082), (.097, .034, .068)])
    p.tube("black", wire, .0036, n=8)


def lantern(p):
    # Rolled tank and wick adjuster.
    p.lathe("red", (0, 0, 0), [(.003, .073), (.008, .079), (.015, .079),
            (.018, .074), (.044, .068), (.055, .059), (.059, .043),
            (.068, .040), (.073, .045)], n=32)
    p.disc("cream", (0, .033, 0), .0725, .009, n=32)
    p.disc("gold", (0, .071, 0), .047, .009, n=28)
    p.disc("gold", (0, .062, .052), .005, .043, "z")
    p.disc("black", (0, .062, .074), .012, .010, "z", n=16)
    p.disc("gold", (0, .062, .079), .007, .004, "z", n=12)

    p.lathe("cream", (0, 0, 0), [(.073, .038), (.083, .050), (.101, .058),
            (.118, .059), (.141, .053), (.176, .042), (.188, .043)], n=32)
    p.lathe("red", (0, 0, 0), [(.183, .058), (.189, .060), (.193, .058),
            (.203, .041), (.217, .040), (.219, .046), (.224, .046),
            (.234, .030), (.238, .016)], n=32)
    p.disc("gold", (0, .187, 0), .061, .004, n=32)
    for i in range(14):
        a = tau * i / 14
        p.box("black", (.040 * sin(a), .210, .040 * cos(a)), (.010, .009, .003),
              .001, rot=(0, a, 0))

    # A crossing guard on each side follows the bulge of the globe.
    for s in (-1, 1):
        p.tube("red", [(.056 * s, .037, 0), (.075 * s, .057, 0),
                       (.080 * s, .077, 0), (.080 * s, .162, 0), (.075 * s, .183, 0),
                       (.062 * s, .199, 0), (.033 * s, .207, 0)], .010, n=12)
        p.disc("gold", (.082 * s, .165, 0), .014, .023, "x")
        p.disc("black", (.093 * s, .165, 0), .007, .006, "x")
        for face in (-1, 1):
            p.tube("gold", [(.078 * s, .067, 0), (.060 * s, .080, .036 * face),
                            (.030 * s, .103, .059 * face), (-.032 * s, .147, .053 * face),
                            (-.060 * s, .169, .035 * face), (-.077 * s, .181, 0)], .003, n=8)
    p.tube("black", [(-.091, .164, 0), (-.097, .234, 0), (-.090, .265, 0),
                     (-.073, .289, 0), (-.049, .302, 0), (.049, .302, 0),
                     (.073, .289, 0), (.090, .265, 0), (.097, .234, 0), (.091, .164, 0)], .004)
    p.lathe("wood", (0, .302, 0), [(-.049, .008), (-.043, .012), (-.034, .010),
            (0, .009), (.034, .010), (.043, .012), (.049, .008)], "x", n=16)


def radio(p):
    p.box("blue", (0, .098, 0), (.300, .174, .100), .020)
    p.box("gold", (0, .098, .036), (.290, .166, .034), .012)
    p.box("cream", (0, .098, .045), (.282, .158, .022), .009)
    for x in (-.099, .099):
        p.box("black", (x, .010, 0), (.035, .020, .067), .006)
    p.disc("gold", (-.062, .098, .056), .070, .009, "z", n=36)
    p.disc("blue", (-.062, .098, .060), .064, .007, "z", n=36)
    for i in range(-5, 6):
        dy = .011 * i
        width = 2 * sqrt(.063 ** 2 - dy ** 2)
        p.box("cream", (-.062, .098 + dy, .064), (width, .0045, .005), .0015)
    p.disc("gold", (-.062, .098, .067), .017, .006, "z")
    p.disc("red", (-.062, .098, .070), .013, .004, "z")
    # Two bands of shortwave stations under a sliding red cursor.
    p.box("gold", (.070, .134, .0573), (.111, .049, .008), .003)
    p.box("black", (.070, .134, .061), (.103, .041, .005), .002)
    p.box("cream", (.070, .131, .064), (.093, .0015, .002))
    for j in range(19):
        x = .025 + .005 * j
        h = .012 if j % 3 == 0 else .006
        p.box("cream", (x, .148 - h / 2, .064), (.0015, h, .002))
        if j % 2 == 0:
            p.box("gold", (x, .122, .064), (.0025, .007, .002))
    p.box("red", (.084, .134, .065), (.0035, .038, .004))
    for x, angle in ((.043, .84), (.099, -.50)):
        p.disc("gold", (x, .073, .058), .0235, .010, "z")
        p.disc("blue", (x, .073, .068), .020, .016, "z")
        p.disc("gold", (x, .073, .076), .0135, .005, "z")
        p.box("black", (x - .007 * sin(angle), .073 + .007 * cos(angle), .079),
              (.002, .010, .002), rot=(0, 0, angle))
    # Leather bail, pivot heads and a partly extended telescopic aerial.
    p.tube("wood", [(-.153, .139, 0), (-.148, .183, 0), (-.126, .209, 0),
                    (-.080, .225, 0), (-.036, .230, 0), (.036, .230, 0),
                    (.080, .225, 0), (.126, .209, 0), (.148, .183, 0), (.153, .139, 0)],
           .009, n=12)
    p.box("wood", (0, .230, 0), (.121, .021, .034), .008)
    for s in (-1, 1):
        p.disc("gold", (.154 * s, .138, 0), .014, .022, "x")
        p.disc("black", (.165 * s, .138, 0), .007, .005, "x")
        p.box("gold", (.050 * s, .230, 0), (.005, .022, .035), .002)
    p.disc("black", (-.081, .184, -.026), .012, .012)
    p.rod("gold", (-.081, .186, -.026), (-.122, .254, -.026), .004)
    p.rod("black", (-.120, .251, -.026), (-.158, .314, -.026), .0026)
    p.ball("red", (-.158, .314, -.026), (.005, .005, .005), n=10)


def clock(p):
    p.lathe("blue", (0, 0, 0), [(-.044, .130), (-.039, .153), (-.034, .162),
            (.020, .162), (.029, .159), (.034, .153), (.034, .148), (.025, .142)],
            "z", n=56)
    p.disc("gold", (0, 0, -.024), .163, .004, "z", n=56)
    p.disc("gold", (0, 0, .025), .150, .010, "z", n=56)
    p.disc("cream", (0, 0, .030), .143, .007, "z", n=56)
    for i in range(60):
        a = i * tau / 60
        w, h = (.012, .027) if i % 5 == 0 else (.003, .009)
        r = .135 - h / 2
        p.box("black", (r * sin(a), r * cos(a), .034), (w, h, .0024), rot=(0, 0, -a))

    def hand(finish, a, length, tail, width, z):
        blade = [(-width, -tail), (width, -tail), (width, .55 * length),
                 (.58 * width, length), (-.58 * width, length), (-width, .55 * length)]
        p.prism(finish, [(x * cos(a) + y * sin(a), y * cos(a) - x * sin(a))
                         for x, y in blade], z, z + .004)

    # The 10.09 departure, just before the second hand reaches the half-minute.
    p.disc("gold", (0, 0, .041), .014, .019, "z")
    hand("black", 10.15 * tau / 12, .086, .022, .009, .035)
    hand("black", 9 * tau / 60, .124, .027, .0065, .040)
    second = 26 * tau / 60
    hand("red", second, .107, .042, .0026, .045)
    p.disc("red", (.100 * sin(second), .100 * cos(second), .048), .014, .005, "z")
    p.disc("red", (0, 0, .051), .012, .005, "z")
    p.disc("gold", (0, 0, .053), .005, .004, "z", n=16)


def punch(p):
    # A desk ticket canceller. The open throat of the casting admits a card.
    p.box("wood", (.010, .012, 0), (.224, .024, .100), .009)
    p.box("gold", (.010, .023, 0), (.215, .007, .094), .003)
    p.box("blue", (.010, .030, 0), (.207, .012, .089), .004)
    p.prism("blue", [(-.006, .033), (.077, .033), (.058, .047), (.035, .059),
            (.024, .087), (.006, .102), (-.069, .102), (-.075, .096), (-.075, .076),
            (-.009, .076), (-.001, .069), (.001, .054)], -.027, .027)
    p.prism("gold", [(.007, .045), (.051, .045), (.028, .057), (.017, .085),
            (.002, .097), (-.065, .097), (-.065, .091), (-.001, .091), (.011, .080)],
            .026, .029)
    p.disc("gold", (-.051, .036, 0), .022, .006)
    p.disc("black", (-.051, .039, 0), .015, .004)
    p.disc("gold", (-.051, .088, 0), .018, .039)
    p.disc("black", (-.051, .088, 0), .010, .061)
    p.disc("gold", (-.051, .059, 0), .014, .010)
    for j in range(3):
        p.disc("gold", (-.051, .110 + j * .0035, 0), .012, .002)
    # Raised lever and rotating pin. The red moulding slips onto its long end.
    p.prism("gold", [(-.067, .117), (-.041, .109), (.001, .081), (.013, .080),
            (.115, .142), (.110, .155), (.006, .103), (-.040, .127), (-.065, .129)],
            -.013, .013)
    p.disc("gold", (.005, .092, 0), .014, .067, "z")
    p.disc("red", (.005, .092, .033), .009, .006, "z")
    p.box("red", (.099, .141, 0), (.082, .027, .045), .011, rot=(0, 0, .515))
    p.box("black", (.098, .153, 0), (.060, .006, .028), .002, rot=(0, 0, .515))
    # Fare card projecting out of the press, with fare bands and an inspection dot.
    p.box("cream", (-.051, .041, .028), (.067, .0028, .144), .001)
    for x in (-.079, -.023):
        p.box("red", (x, .0425, .032), (.004, .0015, .133))
    p.box("blue", (-.051, .0425, .076), (.049, .0015, .003))
    for i in range(6):
        p.box("black", (-.073 + .009 * i, .0425, .086), (.004, .0015, .002))
    p.disc("red", (-.051, .043, .055), .012, .002)
    p.disc("cream", (-.051, .044, .055), .006, .002, n=6)


def lamp(p):
    # Walnut foot, brass candlestick and sprung neck.
    foot = (-.051, 0, -.034)
    p.disc("black", (-.051, .005, -.034), .076, .010, n=32)
    p.lathe("wood", foot, [(.006, .078), (.012, .083), (.019, .080), (.025, .072),
            (.029, .042), (.034, .032)], n=32)
    p.disc("gold", (-.051, .014, -.034), .083, .004, n=32)
    p.lathe("gold", foot, [(.031, .032), (.039, .030), (.044, .019), (.054, .015),
            (.061, .016), (.065, .011), (.151, .010), (.157, .014),
            (.163, .014), (.168, .009)])
    p.disc("blue", (-.051, .103, -.034), .012, .076)
    p.disc("black", (-.051, .028, .016), .012, .009)
    p.disc("red", (-.051, .035, .016), .009, .009)
    p.tube("gold", [(-.051, .162, -.034), (-.078, .205, -.043), (-.089, .249, -.054),
                    (-.084, .288, -.059), (-.068, .318, -.056), (-.041, .334, -.051),
                    (-.010, .338, -.046), (.012, .325, -.035), (.034, .298, -.020)],
           .008, n=14)

    # Pitch the bell shade away from the stem and towards the writing surface.
    pitch, lean = -.50, .65
    tilt = (pitch, 0, lean)
    centre = (.065, .255, .010)

    def axis(t):
        return (.065 - t * sin(lean) * cos(pitch), .255 + t * cos(lean) * cos(pitch),
                .010 + t * sin(pitch))

    p.lathe("gold", centre, [(.040, .028), (.049, .029), (.055, .022),
            (.077, .021), (.083, .016)], rot=tilt)
    p.lathe("blue", centre, [(-.033, .087), (-.029, .088), (-.022, .083),
            (.003, .075), (.020, .064), (.034, .049), (.043, .033), (.046, .022)],
            n=36, rot=tilt)
    p.disc("gold", axis(-.032), .089, .006, n=36, rot=tilt)
    p.disc("cream", axis(-.035), .082, .006, n=36, rot=tilt)
    p.ball("cream", axis(-.037), (.034, .027, .034), n=24, rot=tilt)
    p.rod("gold", (.011, .249, .024), (.011, .138, .024), .0018)
    p.lathe("red", (.011, .139, .024), [(-.018, .004), (-.015, .009),
            (-.009, .010), (.003, .005), (.008, .004)], n=16)


def bell(p):
    # Cast bell suspended in a freestanding trestle.
    p.box("wood", (0, .014, 0), (.314, .028, .146), .010)
    p.box("gold", (0, .026, 0), (.293, .008, .123), .003)
    p.box("blue", (0, .235, 0), (.298, .035, .056), .008)
    for x in (-.117, .117):
        p.box("blue", (x, .044, 0), (.058, .035, .094), .006)
        p.box("wood", (x, .142, 0), (.036, .174, .048), .005)
        for y in (.061, .210):
            p.box("gold", (x, y, 0), (.043, .012, .056), .003)
        p.disc("gold", (x, .235, .029), .012, .010, "z", n=8)
        p.disc("red", (x, .235, .034), .006, .005, "z", n=12)
        p.ball("red", (x, .253, 0), (.014, .017, .014), n=14)
    p.disc("black", (0, .213, 0), .015, .035)
    p.disc("gold", (0, .219, 0), .024, .012)
    p.lathe("gold", (0, 0, 0), [(.093, .074), (.080, .083), (.081, .090),
            (.087, .091), (.091, .088), (.102, .077), (.120, .066),
            (.143, .058), (.168, .053), (.184, .048), (.192, .043),
            (.201, .030), (.205, .016)], n=36)
    p.disc("blue", (0, .107, 0), .076, .006, n=36)
    p.disc("red", (0, .175, 0), .054, .006, n=36)
    p.disc("gold", (0, .182, 0), .052, .004, n=36)
    p.rod("black", (0, .100, .010), (0, .057, .043), .008)
    p.ball("black", (0, .056, .044), (.017, .017, .017), n=16)
    p.tube("red", [(0, .057, .050), (.013, .055, .066),
                   (.035, .064, .086), (.040, .079, .091), (.033, .091, .089),
                   (.017, .091, .088), (.006, .081, .091), (.007, .063, .095),
                   (.022, .052, .097), (.045, .050, .098)], .004)
    p.ball("wood", (.047, .050, .098), (.011, .011, .011), n=12)


def turntable(p):
    # Open travelling case with flush hardware, handle and lid stays.
    p.box("red", (0, .047, 0), (.348, .083, .282), .016)
    p.box("gold", (0, .080, 0), (.349, .010, .283), .004)
    p.box("cream", (0, .087, 0), (.318, .017, .255), .007)
    for x in (-.117, .117):
        p.box("gold", (x, .062, .142), (.032, .040, .012), .005)
        p.box("black", (x, .063, .1485), (.019, .024, .006), .002)
        p.box("gold", (x, .070, .152), (.016, .020, .006), .002)
        p.disc("gold", (x, .088, -.116), .014, .060, "x", n=16)
        for z in (-.095, .095):
            p.disc("black", (x, .008, z), .017, .016, n=16)
    p.tube("wood", [(-.058, .046, .135), (-.058, .046, .161), (-.047, .046, .172),
                    (.047, .046, .172), (.058, .046, .161), (.058, .046, .135)], .008)
    for s in (-1, 1):
        p.box("gold", (.058 * s, .046, .142), (.023, .027, .014), .004)
        p.rod("gold", (.153 * s, .084, -.010), (.153 * s, .177, -.124), .004)
    p.box("red", (0, .219, -.140), (.348, .272, .052), .016)
    p.box("gold", (0, .219, -.116), (.319, .243, .011), .005)
    p.box("cream", (0, .219, -.111), (.307, .231, .012), .005)
    # A two-colour panorama stitched inside the lid.
    p.disc("red", (.050, .250, -.104), .038, .005, "z", n=28)
    p.prism("blue", [(-.119, .181), (.119, .181), (.054, .233), (.025, .210),
            (-.030, .274), (-.062, .226), (-.078, .234)], -.107, -.100)
    p.prism("cream", [(-.053, .235), (-.037, .243), (-.026, .235), (-.019, .242),
            (-.001, .232), (-.030, .267)], -.102, -.098)
    for y, width in ((.170, .223), (.160, .158)):
        p.box("gold", (0, y, -.105), (width, .004, .004), .001)

    # Platter, raised record label and a cranked pickup on a pivot.
    for finish, y, radius, depth in (("gold", .096, .115, .009),
                                     ("black", .102, .111, .007),
                                     ("red", .106, .036, .003),
                                     ("cream", .108, .018, .003),
                                     ("gold", .111, .005, .012)):
        p.disc(finish, (-.037, y, 0), radius, depth, n=40)
    p.disc("blue", (.114, .105, -.081), .025, .026)
    p.disc("gold", (.114, .120, -.081), .018, .017)
    p.tube("gold", [(.129, .128, -.106), (.102, .128, -.057), (.093, .128, .006),
                    (.082, .128, .035), (.044, .128, .060)], .006, n=12)
    p.box("red", (.040, .122, .062), (.036, .021, .023), .005, rot=(0, .59, 0))
    p.disc("black", (.037, .110, .064), .004, .012, n=10)
    for z in (.057, .099):
        p.disc("black", (.122, .100, z), .015, .015)
        p.disc("gold", (.122, .108, z), .011, .006)


CATALOG = {
    "camera": ("A folding camera with square bellows and a brass lens hood", camera),
    "binoculars": ("Blue field glasses with a knurled focusing wheel", binoculars),
    "telephone": ("A cherry red dispatch telephone with a rotary dial", telephone),
    "lantern": ("A caged railway lantern with a walnut carrying grip", lantern),
    "radio": ("An ivory shortwave radio tuned to a mountain station", radio),
    "clock": ("A station clock showing the 10.09 departure", clock),
    "punch": ("A desktop ticket punch with a fare card in its jaws", punch),
    "lamp": ("A brass desk lamp with a tilted blue shade", lamp),
    "bell": ("A brass signal bell in a walnut trestle", bell),
    "turntable": ("A suitcase record player with a mountain scene in its lid", turntable),
}
