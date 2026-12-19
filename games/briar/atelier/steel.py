"""Working blades are charted in weapon space. +X cuts, +Y points up the grip."""
from math import cos, sin, pi, tau
from .cut import (X, Y, Z, O, add, sub, mul, along, frame, band, hoop, pulse,
                  smooth, arc, lin, locus, mesh, compose, rx, ry, rz)
from .palette import (BLUE, SABLE, FROST, HONE, OLD, BRASS, RUSSET, HIDE, INK,
                      GILT, SLATE, EDGE, WHEAT, SOLE, GLOVE, filets, dash, stroke, nail, score, chase)
from .portrait import boss, bud


def handle(h, length=154, top=76, r=15.5, rich=True):
    core = h.loft(HIDE, [(top-length, r, r), (top-length+13, r+1.1, r+1),
                          (top-length*.46, r-1., r-1.), (top-17, r+1, r+1), (top, r, r)],
                  14, caps="lh", free="v0 v1")
    for y in (top-length+5, top-6):
        band(h, OLD, y, r+2, r+2, 11., n=16)
    if rich:
        turns = round(length/11.)
        for direction in (-1, 1):
            path = []
            for t in lin(turns*10):
                a = t*tau*turns
                rad = r+1.65-1.11*sin(t*pi)
                path.append((rad*cos(a), top-length+11+(length-22)*t, direction*rad*sin(a)))
            h.pipe(BRASS if direction < 0 else GLOVE, path, r=1.04, n=5)
    else:
        for i in range(6):
            stroke(core, [(0., .11+i*.131), (1., .241+i*.131)], 1.95, INK, depth=-.00089)


def _backsword(h, length):
    """An uninterrupted polished edge, a hollow-ground fuller and a thick
    false edge end together in a swept point at exactly Y = length."""
    profile = [(151, -33, 25, 16.), (165, -34, 26, 14.5),
               (187, -31, 26, 11.5), (226, -29, 25, 9.5),
               (291, -28, 24, 8.3), (429, -27, 24, 7.3),
               (626, -25, 23, 6.1), (788, -23, 21, 5.),
               (936, -21, 19, 4.1), (1024, -18, 16, 3.4),
               (1088, -14, 11, 2.6), (1121, -8, 7, 1.9),
               (1142, -3, 2.8, .97), (1150, 0., 0., 0.)]
    ys = [(151+(y-151)*(length-151)/999., l, r, d) for y, l, r, d in profile]
    sections = [(0., .51), (.081, .94), (.171, .99), (.26, .79),
                (.345, .74), (.427, .89), (.661, .65), (.805, .48), (.95, .18), (1., 0.)]
    for side in (-1, 1):
        def row(index, y, l, r, d):
            t, v = sections[index]
            return l+(r-l)*t, y, v*d*side
        for start, end, mat in ((0, 1, HONE), (1, 2, FROST), (2, 5, SABLE),
                                (5, 7, FROST), (7, 8, HONE), (8, 9, HONE)):
            rows = [[row(i, *values) for i in range(start, end+1)] for values in ys]
            c = h.sheet(rows, mat, flip=side < 0, free="u0 u1 v1" if start in (0, 8) else "v1",
                        density=1.22)
            if start == 2:
                for u in (.184, .842):
                    stroke(c, [(u, .008), (u, .746), (.5, .884)], 1.36, WHEAT, depth=-.00024,
                           taper=.075, shade=.13)
                for i in range(4):
                    nail(c, .5, .023+i*.014, 1.5, GILT)
            if start == 5:
                for i, t in enumerate((.019, .025, .049, .322, .49, .671)):
                    score(c, (.97, t), (.42-i*.049, t+.009), 1.1)
    back = [[(left, y, -.51*d), (left, y, .51*d)] for y, left, _, d in ys]
    h.sheet(back, BLUE, density=.84, free="u0 u1")


def grafter(b):
    h = b.form(16)
    _backsword(h, 1150.)
    handle(h)
    # Forged heel, carrying the pivot that would have joined the missing
    # half of these shears. No part of the grip projects into its ring.
    h.loft(SABLE, [(61, 18, 16), (69, 24, 18), (86, 28, 18),
                   (106, 28, 16, -5), (128, 35, 18, -5),
                   (148, 32, 18, -6), (167, 32, 16, -5), (183, 28, 12, -3)],
           18, power=.6, caps="lh", density=1.3, free="v0 v1")
    for side in (-1, 1):
        boss(h, (-7, 127, 17*side), (0, 0, side), 22., n=15)
        h.pipe(BRASS, [(-17, 80, 14*side), (-24, 101, 16*side), (-26, 142, 17*side),
                       (-25, 168, 15*side), (-22, 201, 9*side)],
               1.8, n=6, steps=13, guide=X)
    # The long lower bow leaves a clear opening in silhouette.
    hoop(h, OLD, (-80, 58, 0), (34, 47), 8.4, normal=Z, n=28, k=9)
    for side in (-1, 1):
        hoop(h, BRASS, (-80, 58, side*6), (35, 47), 2.25, normal=Z, n=26, k=5)
    bud(h, [(-7, 94, 0, 16), (-33, 111, 0, 14), (-55, 105, 0, 13),
            (-77, 107, 0, 11), (-110, 97, 0, 3.2)], mat=BLUE, sides=9, steps=14)
    bud(h, [(-8, 79, 0, 15), (-32, 78, 0, 10), (-45, 55, 0, 8),
            (-57, 30, 0, 6), (-81, 13, 0, 2)], mat=BRASS, steps=10)
    # A short, curled stop along the cutting side.
    bud(h, [(13, 72, 0, 15), (34, 83, 0, 13), (56, 90, 0, 10),
            (86, 79, 0, 8), (94, 52, 0, 7), (84, 36, 0, 4), (72, 35, 0, 0)],
        mat=BRASS, steps=20, sides=10)
    bud(h, [(45, 89, 0, 9), (57, 112, 0, 6), (68, 139, 0, 0)],
        mat=OLD, steps=7)
    h.loft(BLUE, [(-142, 2, 2), (-133, 16, 16), (-121, 24, 23), (-107, 27, 25),
                  (-95, 22, 20), (-85, 18, 17), (-75, 17, 17)], 14, caps="lh",
           free="v0 v1")
    band(h, BRASS, -109, 28, 26, 11., n=14)
    h.bead(BRASS, (0, -139, 0), (8, 7, 8), n=10, steps=4)
