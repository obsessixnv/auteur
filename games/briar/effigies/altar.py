"""Stepped funerary plinths in dark limestone with chased, legible name tags."""
from math import pi
from random import Random

from atelier.cut import Z, mix, mul, ry
from .tallow import BRASS, IRON, run


def stone(colour, ground, rough=.79):
    base = dict(name="plain", colour=ground, rough=.87, vary=.48, bump=.00051, grime=.86)
    return dict(name="paint", colour=colour, ground=base, chip=.33, soil=.84,
                dirt=(35, 32, 28), rough=rough)


BASALT = stone((75, 75, 73), (58, 56, 52))
CARVED = stone((113, 111, 102), (78, 82, 81))
TRIM = stone((142, 133, 117), (107, 103, 92))
GROOVE = stone((41, 39, 42), (44, 43, 43))
TAG = dict(name="metal", tint=(104, 81, 62), rough=.43, grime=.64, wear=.28,
           coat=dict(colour=(44, 36, 35), rough=.51, hold=.14))


def weather(chart, key):
    r = Random(318+key*11)
    area = chart.w*chart.h
    for _ in range(round(126*area)):
        x, y = chart.w*r.random(), chart.h*r.random()
        radius = r.uniform(.002, .042)
        chart.mark("blot", x=x, y=y, r=radius, detail=75, run=r.uniform(.5, 2.4),
                   colour=r.choice([(65, 63, 54), (124, 113, 99), (44, 46, 43), (83, 80, 54)]),
                   opacity=r.uniform(.14, .46), hard=.26, h=r.uniform(-.00041, .00038), rough=.82)
    for _ in range(round(112*area)):
        chart.mark("dent", x=chart.w*r.random(), y=chart.h*r.random(),
                   r=r.uniform(.0018, .011), depth=r.uniform(.00034, .0028))
    for j in range(round(12*area)):
        x, y = chart.w*r.random(), chart.h*r.random()
        a, b = r.uniform(-.02, .02), r.uniform(-.023, .023)
        pts = [(x, y)]
        for k in range(7):
            x += a+r.uniform(-.014, .014)
            y += b+r.uniform(-.009, .009)
            pts.append((x, y))
        run(chart, pts, .0017, (46, 43, 41), depth=-.00115, opacity=.72, taper=.019)
    return chart


def mitre(w, d, b):
    # A shallow arris at either side of the forty-five degree facets gives each
    # large plane a flat normal. The seam faces away from the visitor.
    points = [(-w, -d+b), (-w, d-b), (-w+b, d), (w-b, d),
              (w, d-b), (w, -d+b), (w-b, -d), (-w+b, -d)]
    rim = []
    for i, (x, z) in enumerate(points):
        for j in [i-1, (i+1)%8]:
            u, v = points[j]
            f = min(.16, 3.2/max(abs(u-x), abs(v-z)))
            rim.append((mix(x, u, f), mix(z, v, f)))
    return [*rim, rim[0]]


def course(form, mat, sections, key, *, density=1., caps="", cut=74):
    rows = [[(x, y, z) for x, z in mitre(w, d, cut)] for y, w, d in sections]
    chart = form.sheet(rows, mat, wrap=True, free="v0 v1", density=density)
    for end, row, flip in [("l", rows[0], True), ("h", rows[-1], False)]:
        if end in caps:
            cap = form.part.fan([mul(form.at(p), .001) for p in row[:-1]], mat,
                              flip=flip, density=.78)
            weather(cap, key+12)
    return weather(chart, key)


def body(form, i):
    course(form, BASALT, [(0, 778, 558), (8, 789, 569), (16, 791, 571),
                          (54, 791, 571), (63, 787, 567), (73, 767, 547)], 100+i, caps="l")
    course(form, CARVED, [(72, 762, 542), (81, 762, 542), (89, 751, 531), (91, 737, 517),
                         (110, 723, 503), (125, 721, 501), (129, 715, 495), (141, 698, 478)], 112+i)
    course(form, TRIM, [(139, 704, 484), (149, 717, 497), (162, 717, 497),
                       (171, 699, 479), (174, 684, 464)], 301+i)
    course(form, BASALT, [(171, 660, 464), (192, 660, 464), (199, 655, 459),
                         (596, 655, 459), (622, 657, 461), (642, 673, 477)], 241+i, cut=55)
    course(form, GROOVE, [(632, 696, 493), (639, 712, 509), (663, 714, 511),
                         (687, 735, 525)], 198+i)
    course(form, CARVED, [(663, 706, 511), (679, 729, 533), (691, 736, 535),
                         (704, 737, 538), (713, 749, 543)], 609+i)
    course(form, BRASS, [(710, 748, 542), (715, 758, 550), (723, 759, 551),
                       (728, 754, 545)], 469+i, density=.72)
    course(form, CARVED, [(724, 747, 545), (734, 775, 564), (741, 778, 567),
                         (777, 778, 567), (781, 769, 560), (789, 764, 555)], 531+i)
    course(form, TRIM, [(784, 742, 541), (790, 750, 548), (812, 750, 548),
                       (818, 740, 538), (820, 731, 529)], 741+i, caps="h")
    for x in (-595, 595):
        for z in (-403, 403):
            q = form.turn((x, 173, z))
            p = q.loft(CARVED, [(0, 99, 93), (12, 98, 93), (19, 91, 85), (25, 83, 77),
                             (36, 80, 75), (46, 78, 73), (54, 69, 67), (384, 69, 67),
                             (392, 75, 72), (414, 77, 73), (422, 91, 84), (441, 94, 92),
                             (463, 101, 93)], 12, free="v0 v1", density=.84)
            weather(p, x+2*z+i)
            for y in [58, 373]:
                q.loft(BRASS, [(y, 69, 68), (y+5, 73, 71), (y+11, 71, 69)], 12, density=.88)


def niche(f, wide, metal):
    # Paired lancets around the ticket, echoed at quarter turns on each side.
    w = wide
    arch = [(-w, 0, 9), (-w, 191, 9), (-.986*w, 229, 9), (-.924*w, 252, 9),
            (-.81*w, 272, 9), (-.62*w, 295, 9), (-.35*w, 322, 9), (0, 356, 9)]
    loop = [*arch, *((-x, y, z) for x, y, z in reversed(arch[:-1]))]
    f.part.fan([mul(f.at((x, y, 1)), .001) for x, y, z in reversed(loop)], GROOVE,
               density=.81)
    f.pipe(CARVED, loop, 14.2, 8, guide=Z, caps="lh")
    f.pipe(TRIM, [(x*.917, y*.963, z+7) for x, y, z in loop], 5.4, 6, guide=Z)
    f.pipe(BRASS if metal else BASALT, [(x*.76, y*.89, z) for x, y, z in loop], 4.3, 6, guide=Z)
    for sign in (-1, 1):
        col = f.turn((sign*w, 0, 11))
        col.loft(TRIM, [(-9, 27, 24), (5, 30, 26), (14, 24, 21), (29, 19, 17),
                       (162, 19, 17), (174, 23, 21), (187, 31, 25), (201, 24, 20)], 8)
        f.pipe(CARVED, [(0, 36, 9, 10), (0, 141, 10, 9), (sign*w*.16, 188, 11, 8),
                       (sign*w*.48, 221, 11, 9), (sign*w*.53, 241, 10, 7),
                       (sign*w*.47, 260, 8, 5)], n=7, guide=Z)
        f.pipe(TRIM, [(sign*w*.1, 81, 13, 9), (sign*w*.31, 107, 14, 12),
                     (sign*w*.63, 112, 11, .5)], n=6)
    f.pipe(TRIM, [(0, 185, 10, 6), (0, 231, 10, 13), (0, 280, 10, .5)], n=7)
    f.bead(BRASS if metal else CARVED, (0, 57, 15), (16, 19, 11), 9, 5)


# Strokes in a hundred-unit inscription square. Each stroke is let into
# the metal ticket, with a bright shoulder and a dark cut on the far side.
LETTERS = {
    "L": (70, [[(12, 99), (12, 2), (64, 2), (68, 17)], [(1, 98), (26, 98)]]),
    "I": (34, [[(17, 2), (17, 98)], [(3, 2), (31, 2)], [(3, 98), (31, 98)]]),
    "E": (71, [[(66, 80), (63, 98), (12, 98), (12, 2), (65, 2), (69, 21)],
              [(12, 52), (52, 52)], [(52, 46), (52, 59)]]),
    "N": (88, [[(9, 3), (9, 98), (16, 98), (78, 1), (78, 98)],
              [(1, 2), (20, 2)], [(68, 98), (86, 98)]]),
    "M": (104, [[(7, 2), (11, 98), (16, 98), (52, 15), (89, 98), (93, 98), (97, 2)],
               [(0, 2), (18, 2)], [(85, 2), (104, 2)]]),
    "A": (83, [[(6, 2), (40, 100), (44, 100), (78, 2)], [(23, 38), (61, 38)],
              [(0, 2), (18, 2)], [(65, 2), (82, 2)]]),
    "U": (84, [[(10, 98), (10, 32), (13, 19), (20, 9), (29, 4), (43, 2), (57, 5), (67, 13),
               (73, 23), (74, 34), (74, 98)], [(1, 98), (23, 98)], [(63, 98), (83, 98)]]),
    "D": (84, [[(10, 2), (10, 98), (35, 98), (53, 94), (67, 86), (75, 71), (78, 51),
               (75, 30), (67, 15), (53, 6), (35, 2), (2, 2)], [(2, 98), (14, 98)]]),
    "R": (85, [[(10, 2), (10, 98), (41, 98), (55, 95), (65, 87), (68, 75), (65, 62),
               (53, 54), (43, 51), (11, 51)], [(39, 51), (70, 7), (82, 2)],
              [(1, 2), (24, 2)], [(1, 98), (15, 98)]]),
    "H": (89, [[(12, 2), (12, 98)], [(77, 2), (77, 98)], [(12, 52), (77, 52)],
              [(1, 98), (24, 98)], [(65, 98), (88, 98)], [(1, 2), (24, 2)], [(65, 2), (88, 2)]]),
}


def legend(f, name):
    f = f.turn((0, 406, 478))
    corners = [(-273, -73), (-243, -100), (243, -100), (273, -73),
               (273, 73), (243, 100), (-243, 100), (-273, 73)]
    contour = [(x, y, 0) for x, y in corners]
    f.part.fan([mul(f.at((x, y, -3)), .001) for x, y in corners], BRASS, density=1.2)
    f.pipe(BRASS, contour, 8, 8, loop=True, guide=Z)
    for i in [0, 2, 4, 6]:
        x, y = corners[i]
        f.bead(BRASS, (x*.86, y*.83, 4), (8.2, 8.2, 4.2), 8, 5)
    w, h = 226, 77
    plate = f.sheet([[(-w, -h, 5), (w, -h, 5)], [(-w, h, 5), (w, h, 5)]], TAG, density=2.86)
    for low, length in [(0, .011), (.01, .004)]:
        pts = [plate.xy(u, v) for u, v in [(low, low), (1-low, low), (1-low, 1-low), (low, 1-low), (low, low)]]
        run(plate, pts, length, (184, 132, 62), depth=.00132, metal=.8, rough=.39, opacity=.91)
    letters = [LETTERS[c] for c in name.upper()]
    length = sum(w for w, _ in letters)+17*(len(letters)-1)
    scale = min(.97, 372/length)
    x0 = -length*scale*.5
    for width, strokes in letters:
        for i, stroke in enumerate(strokes):
            pts = [((x0+scale*u+w)/1000, (scale*(v-50)+h)/1000) for u, v in stroke]
            thick = .0097 if i==0 else .0067
            run(plate, pts, thick+.0036, (19, 15, 12), opacity=.94, depth=-.0021, metal=.52)
            run(plate, pts, thick, (255, 222, 151), opacity=.98, depth=.00172,
                rough=.51, metal=.115, soft=1.05)
        x0+=width*scale+17*scale
    # Two real hooks hold the ticket above the stone.
    for sign in [-1, 1]:
        f.pipe(IRON, [(sign*199, 94, -3), (sign*201, 138, -1), (sign*219, 167, -10),
                     (sign*228, 201, -15)], 8.7, 7, guide=Z)
        f.bead(BRASS, (sign*201, 92, 3), (12, 12, 7), 9, 5)
        f.pipe(BRASS, [(sign*15, 118, 1, 6), (sign*66, 128, 2, 7),
                      (sign*122, 151, -4, 4), (sign*177, 191, -12, .7)], n=6)
        for k in range(3):
            x = sign*(53+29*k)
            y = 121+13*k
            f.pipe(CARVED, [(x, y, 0, 4), (x+sign*16, y+28, 2, 11), (x+sign*17, y+46, -3, .5)], n=6)
    f.loft(BRASS, [(98, 0, 0), (117, 26, 17), (127, 27, 16), (143, 17, 14),
                  (154, 12, 9), (166, 0, 0)], 12)


def dais(cast):
    from .vessel import remains
    form = cast.rock
    body(form, cast.index)
    legend(form, cast.guest.name)
    for side in (-1, 1):
        niche(form.turn((side*402, 219, 461)), 98, True)
        for z in [-161, 161]:
            niche(form.turn((side*657, 219, z), ry(side*pi/2)), 135, False)
    remains(cast)
