"""Build the clock house and landing from timber, dressed stone and tiled roofs."""
from math import sin, cos, pi, hypot, atan2
from random import Random
from forms import Mesh, SEED, turn_y, turn_z, turn_x

IRON = "262A32"
PINE = "1C4949"
TEAL = "32827A"
RED = "B74028"
BONE = "FFE5AB"
BRASS = "DE963C"
BEAM = "553425"
OAK = "915339"


def disk(name, r, h, n=36):
    m = Mesh()
    rings = [[(r*cos(i*2*pi/n), r*sin(i*2*pi/n), z) for i in range(n)] for z in (-h/2, h/2)]
    back, front = rings
    for i in range(n):
        m.face(((0, 0, h/2), front[i-1], front[i]))
        m.face(((0, 0, -h/2), back[i], back[i-1]))
        m.face((back[i-1], back[i], front[i], front[i-1]))
    m.save(name)


def clock(w):
    # The hands stand just clear of the face. The longer hand tilts left.
    for i, (r, c) in enumerate(((.722, IRON), (.67, BRASS), (.622, BEAM), (.585, BONE))):
        name = f"clock{i}"
        disk(name, r, .075, 48)
        w.body((0, 0, .053*i), (r*2, r*2, .075), c, model=name, rough=.44)
    for i in range(12):
        t = i*pi/6
        w.body((.49*sin(t), .49*cos(t), .204), (.045, .15 if i%3 == 0 else .094, .02), BEAM, turn_z(-t))
    for reach, t in ((.42, -.98), (.304, 1.26)):
        w.body((reach*.4*sin(t), reach*.4*cos(t), .23), (.047, reach*1.2, .047), IRON, turn_z(-t))
    w.body((0, 0, .269), (.14, .14, .04), RED, turn_z(pi/4))


def window(w, flower, rand):
    w.body((0, 0, .017), (1.2, 1.51, .086), BEAM)
    w.timber((0, 0, .08), (.96, 1.24, .035), finish="glass")
    for d in (-1, 1):
        w.body((d*.528, 0, .127), (.1, 1.48, .1), BONE)
        w.body((0, d*.66, .13), (1.08, .08, .105), BONE)
        w.body((0, d*.201, .119), (.982, .041, .046), OAK)
        w.body((d*.756, 0, .098), (.346, 1.35, .098), PINE)
        for i in range(3):
            w.body((d*(.643+i*.113), 0, .153), (.099, 1.306, .026),
                   rand.choice(("3E716A", "568577", "366B64")))
        for y in (-.43, .43):
            w.body((d*.757, y, .187), (.349, .081, .05), PINE)
            w.body((d*.662, y, .222), (.167, .041, .029), IRON)
    w.body((0, 0, .121), (.052, 1.28, .05), OAK)
    w.body((0, -.725, .18), (1.32, .1, .326), BONE)
    w.body((0, .77, .14), (1.34, .126, .286), OAK)
    if flower:
        w.timber((0, -.74, .317), (1.23, .23, .287), "E5C489")
        w.body((0, -.66, .319), (1.266, .057, .313), BEAM)
        for i in range(21):
            x = rand.uniform(-.57, .57)
            y = rand.uniform(-.625, -.44)
            w.body((x, y, .343+rand.uniform(-.11, .12)), (.128, .151, .117),
                   rand.choice(("5C6928", "ADA437", "42522A", "344F24", "BB3D21", "E34F20", "EC681F")),
                   turn_z(rand.uniform(0, pi)))


def door(w):
    w.body((0, 2.13, .027), (1.53, 2.36, .1), BEAM)
    w.body((0, 2.12, .09), (1.23, 2.29, .1), PINE)
    for x in (-.675, .675):
        w.body((x, 2.14, .136), (.11, 2.37, .16), BONE)
    w.body((0, 3.257, .16), (1.4, .109, .133), BONE)
    w.body((0, 1.508, .139), (.984, .752, .044), TEAL)
    for i in range(4):
        w.body((-.346+.23*i, 1.52, .166), (.202, .671, .028), "28615F")
    w.timber((0, 2.552, .135), (.915, .962, .042), finish="glass")
    for x in (-.15, .15):
        w.body((x, 2.55, .177), (.042, 1.11, .04), PINE)
    w.body((0, 2.55, .178), (1, .05, .04), PINE)
    w.body((.495, 1.96, .21), (.132, .212, .049), BRASS)
    w.body((.478, 1.983, .264), (.104, .101, .078), BONE)
    w.body((0, 1.018, .26), (1.656, .124, .57), OAK)


def gable(w):
    m = Mesh()
    for z, side in ((0, 1), (-6.48, -1)):
        pts = ((-2.91, 4.27, z), (2.91, 4.27, z), (0, 6.689, z))
        m.face(pts[::side], [(0, 1), (3, 1), (1.5, -1)])
    for d in (-1, 1):
        m.face(((d*2.91, 4.27, 0), (d*2.91, 4.27, -6.48), (0, 6.689, -6.48), (0, 6.689, 0))[::d])
    m.save("gable", "wood")
    w.body((0, 0, 0), (5.8, 2.3, 6.48), "EFB06C", model="gable")
    for i in range(13):
        x = (i-6)*.401
        h = 2.21-.825*abs(x)
        w.body((x, 4.26+h/2, .025), (.049, h, .054), OAK)
    for d in (-1, 1):
        w.beam((d*.71, 4.32, .06), (d*1.68, 5.151, .06), .143, BEAM)
        w.body((d*1.733, 4.728, .062), (.105, .909, .126), BEAM)
        for i in range(3):
            w.body((d*(1.06+i*.25), 4.477, .094), (.108, .108, .056), BONE, turn_z(.785))
    clock(w.child((0, 5.154, .152)))


def roof(w):
    reach = 3.45
    pitch = .831
    length = reach*hypot(1, pitch)
    peak = 6.82
    for d in (-1, 1):
        slope = w.child((d*reach/2, peak-reach*pitch/2, -3.22), turn_z(-d*atan2(pitch, 1)))
        slope.timber((0, 0, 0), (length, .216, 8.122), finish="tile")
        slope.timber((0, -.158, .02), (length, .19, 8.136), "99634C")
        for i in range(15):
            slope.body((0, .117, -3.896+.555*i), (length+.022, .044, .043), RED)
        slope.timber((0, -.073, 4.135), (length+.16, .351, .159), "BC6B42")
        slope.body((0, .08, 4.22), (length+.18, .068, .036), BONE)
        slope.body((0, -.108, 4.222), (length+.178, .048, .045), BRASS)
        for i in range(15):
            slope.body((-.46*length+i*.066*length, -.231, 4.21), (.108, .108, .063), BONE, turn_z(pi/4))
        for i in range(10):
            slope.body((d*(length/2-.486), -.293, -3.32+i*.811), (.921, .22, .154), BEAM)
    w.timber((0, 6.907, -3.212), (.241, .208, 8.291), "DB7041")
    w.body((0, 6.793, 1.083), (.297, .304, .135), BONE, turn_z(pi/4))
    # Stone chimney with a louvred rain hood.
    w.timber((1.37, 5.83, -3.617), (.639, 2.32, .716), finish="rock")
    w.body((1.37, 7.012, -3.617), (.8, .106, .83), BEAM)
    for side in (-1, 1):
        w.body((1.37+side*.264, 7.188, -3.617), (.091, .302, .616), IRON)
    w.body((1.37, 7.38, -3.617), (.91, .142, .925), RED)
    w.body((1.37, 7.472, -3.617), (.645, .06, .687), IRON)


def porch(w):
    w.timber((0, .533, .84), (6.453, .725, 2.42), finish="rock")
    for i in range(7):
        w.timber((0, .928, .168+i*.295), (6.51, .112, .289))
    for d in (-1, 1):
        for x in (1.076, 2.856):
            w.timber((d*x, 2.238, 1.661), (.174, 2.5, .191), "C99676")
            w.body((d*x, 1.249, 1.661), (.271, .52, .288), BEAM)
            for y in (1.517, 2.865, 3.151):
                w.body((d*x, y, 1.661), (.243, .087, .257), BRASS)
            for s in (-1, 1):
                w.beam((d*x, 2.699, 1.663), (d*x+.549*s, 3.34, 1.663), .127, OAK)
        for i in range(8):
            w.body((d*(1.211+i*.21), 1.409, 1.735), (.104, .783, .093), OAK)
        w.body((d*1.945, 1.814, 1.723), (1.84, .113, .185), BEAM)
        w.body((d*1.945, 1.871, 1.723), (1.874, .043, .202), BRASS)
        w.beam((d*2.865, 2.674, .093), (d*2.865, 3.38, 1.286), .143, BEAM)
    w.timber((0, 3.363, 1.66), (6.513, .209, .223), "C2764B")
    w.timber((0, 3.689, 1.005), (6.641, .16, 2.24), q=turn_x(.287), finish="tile")
    w.body((0, 3.385, 2.113), (6.705, .16, .135), BEAM)
    w.body((0, 3.44, 2.188), (6.73, .049, .043), BONE)
    for i in range(14):
        w.body((-3.066+i*.465, 3.337, 1.735), (.102, .142, .76), OAK, turn_x(.29))


def house(w):
    rnd = Random(SEED+7)
    w.timber((0, .444, -3.24), (6.023, .983, 6.538), finish="rock")
    w.body((0, 2.59, -3.254), (5.702, 3.37, 6.36), BEAM)
    for i in range(16):
        w.timber((0, 1.03+.209*i, -3.241), (5.806, .202, 6.48),
                 rnd.choice(("EDC7A3", "E8C599", "FFDFAD", "E7C3A8")))
    for d in (-1, 1):
        w.timber((d*2.795, 2.59, -.017), (.216, 3.37, .203), "B98866")
        window(w.child((d*1.773, 2.285, .033)), True, rnd)
    w.timber((0, 4.215, .041), (6.391, .203, .269), "C9854C")
    side = w.child((2.933, 0, -3.24), turn_y(pi/2))
    for i in range(3):
        window(side.child(((i-1)*2.036, 2.422, 0)), i == 1, rnd)
    door(w)
    gable(w)
    roof(w)
    porch(w)


def quay(w):
    rnd = Random(SEED+4)
    for i in range(39):
        z = 2.225+i*.261
        w.timber((0, .921, z), (2.29, .116, .253),
                 rnd.choice(("FFDDB9", "EEC2A1", "E0B99F", "D2B9A5", "FCDECB")), finish="worn")
        for d in (-1, 1):
            w.body((d*.828, .982, z), (.041, .009, .041), IRON)
    lifebelt(w.child((1.221, 1.31, 7.96), turn_y(.99)))
    disk("post", .102, 2.12, 12)
    disk("cap", .119, .09, 12)
    for d in (-1, 1):
        w.timber((d*.862, .764, 7.18), (.167, .22, 10.36), "BDAA96")
        for i in range(6):
            z = 2.29+i*1.89
            x = d*1.064
            w.body((x, .731, z), (.204, 2.12, .204), BEAM, turn_x(pi/2), "post")
            w.body((x, 1.798, z), (.234, .09, .234), BRASS, turn_x(pi/2), "cap")
            for y in (1.481, 1.689):
                w.body((x, y, z), (.225, .07, .225), IRON, turn_x(pi/2), "cap")
            if i:
                def rope(t):
                    return x, 1.61-.97*t*(1-t), z-1.89*t
                for j in range(6):
                    w.beam(rope(j/6), rope((j+1)/6), .037, "AC8758")


def skiff(w):
    # Build the clinker hull one strake at a time around the keel, with
    # a cream waterline and a red rubbing strip under the gunwale.
    m = Mesh()
    for side in (-1, 1):
        previous = None
        for station in range(25):
            t = station/12-1
            r = .668*(1-abs(t)**2.4)
            sheer = .203*t*t+.041*t
            z = 2.06*t
            def point(x, y):
                return side*x*r, y+sheer, z*(.94+.14*y)
            ring = [point(x, y) for x, y in (
                (0, -.28), (.54, -.216), (.83, .038), (.86, .114), (.936, .227),
                (.956, .281), (.99, .33), (1, .401), (.916, .401), (.91, .325),
                (.856, .247), (.771, .146), (.657, .044), (0, .037))]
            if previous:
                for j, (pigment, value) in enumerate(((15, .16), (11, .16), (11, .205), (11, .32),
                                   (14, .94), (9, .71), (10, .36), (10, .83), (6, .51),
                                   (12, .51), (12, .37), (12, .49), (6, .56))):
                    pts = (previous[j], previous[j+1], ring[j+1], ring[j])
                    if j in (0, 7, 12) and station in (1, 24):
                        pts = pts[1:] if station == 1 else pts[:-1]
                    m.wash(pts[::side], pigment, value)
            previous = ring
    # Weld the bow and stern profiles of both sides together.
    m.save("skiff", "wash")
    w.body((0, 0, 0), (1.32, .71, 4.12), model="skiff")
    for z, b in ((-1.22, .84), (-.36, 1.19), (.72, 1.12), (1.54, .374)):
        w.timber((0, .313+.046*z*z, z), (b, .066, .235), "FFD890")
        for d in (-1, 1):
            w.body((d*b*.4, .275+.046*z*z, z), (.066, .112, .062), OAK)
    for d in (-1, 1):
        w.beam((d*.295, .365, -.46), (d*.167, .545, 1.426), .044, "B9783C")
        w.body((d*.167, .55, 1.449), (.159, .038, .472), BONE, turn_x(-.105))
        w.body((d*.295, .372, -.46), (.064, .056, .237), BEAM, turn_x(-.105))
    w.body((0, .549, -1.964), (.096, .224, .103), BEAM)


def lifebelt(w):
    # Four white bands over cork and a braided line tied around the rim.
    m = Mesh()
    cork = None
    for radius, width, rope in ((.304, .073, False), (.394, .014, True)):
        rows = []
        for i in range(64):
            a = 2*pi*i/64
            row = []
            for j in range(10):
                b = 2*pi*j/10
                d = radius+width*cos(b)
                if rope:
                    d -= .017*cos(4*a)
                row.append((d*cos(a), d*sin(a), width*sin(b)))
            if rope and i%16 == 0:
                row[5] = cork[i][0]
            rows.append(row)
        if not rope:
            cork = rows
        for i in range(64):
            for j in range(10):
                a, b = rows[i-1], rows[i]
                band = (i+1)%16 < 4
                m.wash((a[j-1], b[j-1], b[j], a[j]), 14 if rope or band else 9, .67 if rope else .91)
    m.save("lifebelt", "wash")
    w.body((0, 0, 0), (.82, .82, .146), model="lifebelt")
    w.body((0, .332, -.04), (.074, .21, .24), BEAM)
    w.body((0, .372, .075), (.08, .197, .045), IRON)
