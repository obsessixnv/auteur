"""Working blades are charted in weapon space. +X cuts, +Y points up the grip."""
from math import cos, sin, pi, tau
from .cut import X, Z, band, hoop, lin
from .palette import (BLUE, SABLE, FROST, HONE, OLD, BRASS, HIDE, INK, GILT, WHEAT, GLOVE, stroke,
                      nail, score)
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
    handle(h, length=136, top=76)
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
    # The single remaining finger ring sits behind the edge. The open
    # bow on the other side is elevated so it clears the turning cuff.
    hoop(h, BLUE, (72, 91, 0), (30, 31), 7.94, normal=Z, n=31, k=10)
    for side in (-1, 1):
        hoop(h, OLD, (72, 91, side*6.4), (30, 31), 1.86, normal=Z, n=29, k=5)
    bud(h, [(14, 84, 0, 15), (33, 83, 0, 12), (47, 98, 0, 8),
            (50, 119, 0, 6), (57, 134, 0, 1)], mat=SABLE, steps=14, sides=9)
    bud(h, [(15, 112, 0, 11), (32, 113, 0, 9), (50, 120, 0, 7),
            (67, 123, 0, 5), (85, 121, 0, 1)], mat=OLD, steps=12)
    hinge = [(-12, 91, 0, 12), (-38, 95, 0, 11), (-52, 114, 0, 8),
             (-74, 136, 0, 7), (-98, 134, 0, 6.5), (-112, 113, 0, 6),
             (-106, 91, 0, 5), (-88, 82, 0, 4), (-78, 91, 0, 1)]
    bud(h, hinge, mat=BLUE, sides=10, steps=31)
    for side in (-1, 1):
        bud(h, [(x, y, side*r*.9, .272*r) for x, y, z, r in hinge],
            mat=OLD, sides=6, steps=30)
    bud(h, [(-19, 122, 0, 14), (-36, 124, 0, 10), (-50, 116, 0, 6),
            (-63, 117, 0, 3), (-77, 134, 0, 1)], mat=OLD, sides=8, steps=13)
    # Shallow, peened pommel under the little finger. A long tail here
    # would enter the sleeve on a downward cut or a two-handed salute.
    h.loft(BLUE, [(-60, 11, 11), (-59, 17, 17), (-56, 20, 19),
                  (-53, 21, 20), (-51, 18, 18), (-49, 17, 17)],
           18, caps="lh", free="v0 v1")
    band(h, OLD, -55, 21.8, 20.8, 6.8, n=16, lip=1.5)
    h.bead(BRASS, (0, -60, 0), (8, 3, 8), n=10, steps=4)
