"""The ash Wardens. Tunics, pennons and shields carry the weights of three pears."""
from math import cos, sin, pi, tau
from random import Random
from .cut import X, Y, Z, along, frame, band, hoop, smooth, lin, locus, ry, pair
from .palette import (SABLE, HONE, FROST, OLD, BRASS, HIDE, INK, MILK, SLATE, WHEAT, GLOVE, VOID,
                      CORD, filets, dash, stroke, nail, score)
from . import portrait, steel, belts, legs, arms, mantle

ASH = dict(name="cloth", colour=(177, 161, 134), weft=(167, 150, 123), weave="twill",
           pitch=.0015, relief=.51, wrinkle=1.28, fuzz=.6, fade=.29, grime=.86, rough=.87,
           mud=dict(level=.77, depth=.44, amount=.69, colour=(68, 54, 39)),
           damp=dict(level=.64, depth=.24, amount=.69, sky=.22))
SHROUD = dict(ASH, colour=(210, 197, 173), weft=(198, 188, 153), weave="plain")
DUN = dict(ASH, colour=(108, 87, 68), weft=(97, 81, 69), weave="herringbone", grime=.76)
BIND = dict(ASH, colour=(44, 36, 32), weft=(47, 39, 33), weave="plain", fade=.077)
IRON = dict(name="metal", tint=(129, 120, 99), coat=dict(colour=(65, 57, 51), rough=.46, metal=.72),
            rough=.46, wear=.59, hammer=.00018, patina=dict(amount=.51, bloom=(112, 59, 37), deep=(46, 30, 20)))
WAX = dict(name="plain", colour=MILK, rough=.48, metal=.16, vary=.31, bump=.00016)
WHITE = dict(WAX, colour=(247, 227, 186))
BARK = dict(name="wood", colour=(67, 47, 37), board=.083, rough=.71, grime=.73)
BLACK = dict(name="paint", ground=BARK, colour=(34, 33, 36), chip=.29, soil=.44, rough=.48)


def _depth(x):
    return -140.+60.*(x/350.)**2


def _fruit(h, x, y, tilt, size):
    """Lost-wax pear relief attached to the curved shield, including an
    engraved vein, stalk, and turned volume to catch a grazing light."""
    def leaf_pos(u, v, depth=0):
        xx = x+size*(u*cos(tilt)-v*sin(tilt))
        yy = y+size*(u*sin(tilt)+v*cos(tilt))
        return xx, yy, _depth(xx)+depth
    sections = [(-68, 0, 0), (-65, 24, 6), (-58, 44, 13), (-46, 56, 18),
                (-27, 60, 19), (-7, 56, 18), (13, 43, 16), (35, 29, 11),
                (54, 23, 10), (63, 18, 8), (72, 10, 4), (74, 0, 0)]
    pear = h.loft(WHITE, sections, 20, warp=lambda p, a, t: leaf_pos(p[0], p[1], p[2]*size-2.),
                  free="v0 v1", density=1.34)
    for sign in (-1, 1):
        stroke(pear, [(.5+sign*d, t) for d, t in ((.01, .066), (.023, .15), (.028, .29),
                                                (.024, .58), (.016, .86), (.011, .941))],
               1.1, WHEAT, smooth=9, depth=-.0002, taper=.028)
    h.pipe(OLD, [(*leaf_pos(dx, dy, -5), width*size)
                 for dx, dy, width in ((0, 68, 6), (4, 84, 5), (21, 104, 2))], n=7, steps=7)
    for sign in (-1, 1):
        points = []
        for t in lin(9):
            mid = sign*(2+61*t)
            spread = .58+13*sin(t*pi)
            level = 83+t*12+sin(pi*t)*10
            points.append([leaf_pos(mid, level-spread, -3), leaf_pos(mid, level, -3-5*sin(t*pi)),
                           leaf_pos(mid, level+spread, -3)])
        h.sheet(points, WAX, flip=sign<0, free="u0 u1")
        h.pipe(OLD, [p[1] for p in points], r=1.25, n=5, guide=Z)


def shield(b, *, facing=BLACK, emblem=None):
    h = b.form(17)
    # The crest rises above the two sloping upper corners. The inside of
    # the shell is braced by unpainted boards and two hand-forged straps.
    shape = [(-590, 9), (-580, 24), (-556, 42), (-499, 78), (-431, 115),
             (-358, 151), (-281, 188), (-193, 224), (-106, 256), (-15, 285),
             (99, 314), (200, 333), (306, 346), (399, 350), (477, 348),
             (520, 344), (543, 336)]
    rows = []
    for j, (y, w) in enumerate(shape):
        points = []
        for u in locus(-1., 1., 25):
            x = w*u
            raised = 47*(1.-abs(u))*smooth(j, 11, 16)
            points.append((x, y+raised, _depth(x)))
        rows.append(points)
    hull = h.sheet(rows, facing, flip=True, density=1.03, free="u0 u1 v0 v1")
    # Transfer the face to an orthogonal layout for thin ornamental borders.
    for side in (-1, 1):
        u = .5+side*.465
        stroke(hull, [(u, .051), (u, .98)], 2.56, (137, 113, 80), depth=.00028)
        for t in locus(.126, .948, 14):
            nail(hull, u-side*.024, t, 4.7, WHEAT)
        for t in (.26, .33, .62, .825):
            h.pin(hull, OLD, u-side*.065, t, r=6.6)
    for u in (.166, .337, .5, .663, .834):
        stroke(hull, [(u, .012), (u, .987)], 1.89, (24, 19, 17), depth=-.00083)
    rng = Random(31907)
    for _ in range(54):
        u, v = rng.uniform(.04, .96), rng.uniform(.09, .95)
        rng_len = rng.uniform(.013, .083)
        hue = rng.choice(((93, 68, 46), (126, 94, 58), (43, 38, 33)))
        hull.mark("scrape", x0=u*hull.w, y0=v*hull.h,
                  x1=u*hull.w+rng_len, y1=v*hull.h+rng_len*rng.uniform(-1.6, .6),
                  width=rng.uniform(.0007, .0086), colour=hue, under=(31, 25, 24), opacity=.49)
    back = [[along(p, Z, 26.) for p in row] for row in rows]
    wood = h.sheet(back, BARK, density=.64)
    for u in (.18, .39, .61, .82):
        stroke(wood, [(u, .02), (u, .98)], 3.2, INK, depth=-.00054)
    border = rows[0]+[r[-1] for r in rows[1:]]+list(reversed(rows[-1][:-1]))+[r[0] for r in reversed(rows[1:-1])]
    h.sheet([border+[border[0]], [along(p, Z, 26.) for p in border+[border[0]]]], IRON, wrap=True, flip=True)
    # Independent rim bars meet at the corners. The points are trimmed
    # underneath the turn of the rim, so the sharp end is never singular.
    for points in (rows[-1], [r[0] for r in rows], [r[-1] for r in rows]):
        h.pipe(IRON, [along(p, Z, 7) for p in points], r=13., n=8, guide=Z, caps="lh")
        h.pipe(BRASS, [along(p, Z, -5.) for p in points], r=3.35, n=6, guide=Z, caps="lh")
    h.bead(OLD, (0, -580, -131), (21, 25, 18), n=14)
    # Handle at the world guard origin, where the fist is solved.
    h.loft(HIDE, [(-135, 16, 15), (-113, 17, 17), (-69, 15, 16), (72, 15, 16), (105, 17, 17), (132, 15, 15)],
           14, caps="lh")
    for sign in (-1, 1):
        h.pipe(IRON, [(0, sign*111, 0, 17), (0, sign*133, -17, 16), (0, sign*146, -58, 14),
                     (0, sign*161, -96, 17), (0, sign*170, -119, 22)], n=11, steps=9, guide=X)
        h.pipe(IRON, [(x, sign*166, _depth(x)+29., 11, 23) for x in locus(-203, 203, 13)],
               n=9, guide=Z, caps="lh")
        for x in (-176, -95, 95, 176):
            h.bead(OLD, (x, sign*166, _depth(x)+42.), (7, 7, 5), n=8, steps=4)
        band(h, OLD, sign*78, 17, 17, 11, n=13)
    if emblem:
        emblem(h, hull)
        return
    for x, y, tilt, s in ((0, 294, -.034, 1.04), (-111, 110, -.172, 1.), (111, 110, .172, 1.)):
        _fruit(h, x, y, tilt, s)


def sword(b):
    h = b.form(16)
    steel.handle(h, 144, 72, 15, rich=False)
    h.loft(IRON, [(52, 18, 14), (74, 23, 16), (105, 25, 18), (137, 31, 16), (165, 27, 13)],
           14, power=.7, caps="lh", free="v0 v1")
    sections = [(124, -25, 24, 12), (165, -31, 25, 11), (207, -29, 25, 9), (365, -23, 24, 7),
                (516, -24, 23, 6), (676, -26, 24, 5), (747, -27, 22, 4), (808, -22, 17, 3.8),
                (848, -13, 11, 2.), (880, 0, 0, 0)]
    for sign in (-1, 1):
        for i, (start, end, d1, d2) in enumerate(((0, .18, 0, .91), (.18, .37, .91, 1),
                                               (.37, .515, 1, .84), (.515, .78, .84, .69), (.78, 1, .69, 0))):
            rows = [[(l+(r-l)*t, y, d*depth*sign) for t, depth in ((start, d1), (end, d2))]
                  for y, l, r, d in sections]
            blade = h.sheet(rows, FROST if i in (1, 3) else SABLE if i==2 else HONE,
                          flip=sign<0, free="v1")
            if i==2:
                stroke(blade, [(.5, .07), (.5, .714)], 1.1, WHEAT, depth=-.00035)
            if i==4:
                for t in (.113, .147, .311, .319, .686):
                    score(blade, (1., t), (.31, t+.005), 2.1)
    # Low, bent quillons shaped like the moustaches of a root cutting.
    for side in (-1, 1):
        h.pipe(IRON, [(side*x, y, 0, r, d) for x, y, r, d in
                      ((12, 86, 17, 18), (51, 84, 12, 16), (94, 77, 8, 14), (131, 55, 11, 15), (149, 42, 3, 6))],
               n=10, steps=14, guide=Z, caps="h")
        h.bead(OLD, (side*128, 58, 0), (14, 13, 13), n=10, steps=5)
        portrait.boss(h, (0, 95, 14*side), (0, 0, side), 16., n=12)
    h.loft(OLD, [(-133, 3, 4), (-125, 15, 16), (-107, 24, 22), (-92, 23, 21), (-80, 18, 16), (-66, 15, 15)],
           11, caps="lh")
    band(h, IRON, -98, 25, 24, 11., n=11)


def hood(h, fabric, lining, *, slouch=0.):
    """Standing fabric hood. Opening contracts toward the forehead and
    closes into a seam before the crown. Fold ridges converge on the nape."""
    profile = [(-172, 137, 123, 20, .518), (-157, 140, 126, 14, .536), (-127, 131, 117, 6, .533),
               (-94, 116, 124, 3, .534), (-55, 110, 128, 0, .546), (-21, 108, 137, 0, .573),
               (27, 109, 142, 0, .56), (58, 109, 142, 1, .492), (83, 107, 139, 3, .374),
               (102, 102, 135, 4, .245), (119, 94, 126, 6, .132), (130, 85, 113, 8, 0.),
               (148, 68, 91, 14, 0.), (162, 51, 70, 19, 0.), (174, 30, 39, 26, 0.),
               (180, 18, 22, 32, 0.), (183, 0., 0., 34, 0.)]
    surface = []
    for y, width, depth, offset, gap in profile:
        row = []
        for u in lin(37):
            a = gap+u*(tau-2*gap)
            brim = max(0., cos(a))**4*smooth(y, 183., 132.)
            height = smooth(y, 59, 184)
            stripe = 1.+(.059-.038*height)*sin(a*9+y*.013)+.029*cos(4*a+y*.019)
            x = sin(a)*width*stripe + slouch*52*height**2
            z = -cos(a)*depth*stripe + offset - (14+14*height)*brim
            z += slouch*61*height**2
            rise = 7*sin(3*a)*smooth(y, 146, -49)-6*brim
            row.append((x, y+rise, z))
        surface.append(row)
    shell = h.sheet(surface, fabric, flip=True, density=1.28, free="u0 u1 v0")
    h.lining(shell, lining, density=.63)
    dash(shell, side="u", pitch=5., width=1.3, inset=9., colour=(115, 78, 43))
    for sign in (-1, 1):
        u = .5+.5*sign
        line = [surface[i][0 if sign<0 else -1] for i in range(12)]
        h.pipe(lining, line, r=4.5, n=7, guide=X)
        stroke(shell, [(u-.033*sign, .051), (u-.033*sign, .837)],
               2.4, (98, 72, 48), depth=.00056)
    h.pipe(lining, [p[0] for p in surface[11:]], r=2.3, n=6)
    return shell


def head(b):
    h = b.form(3)
    h.loft(VOID, [(-147, 69, 76), (-113, 77, 88), (-56, 86, 106), (-8, 91, 114),
                 (36, 91, 119), (88, 82, 97), (133, 52, 64), (159, 0, 0)], 26, caps="l")
    h.loft(IRON, [(-108, 56, 86, 0, -13), (-96, 69, 98, 0, -6), (-58, 79, 112, 0, -4),
                  (-16, 84, 119, 0, -1), (46, 84, 113)], 24, caps="lh", density=1.24)
    mask = h.loft(IRON, [(-99, 61, 83, 0, -25), (-89, 64, 88, 0, -21), (-52, 75, 94, 0, -25),
                      (-28, 77, 99, 0, -28), (-10, 83, 101, 0, -23)],
                20, span=(-1.061, 1.061),
                warp=lambda p, a, t: (p[0], p[1]-16*cos(a)**6, p[2]-14*cos(a)**12))
    h.trim(mask, OLD, v=0., r=2.)
    for u in locus(.147, .853, 9):
        x, y = mask.xy(u, .46)
        mask.mark("hole", x=x, y=y, r=.0041, sy=3.31, depth=.0032, rim=(163, 125, 71))
    # A strip of dark, resin-soaked linen wraps over two layers of gauze.
    # No visible eyes. The knots and the torn ends are under the hood.
    for i, mat in enumerate((DUN, BIND, BIND)):
        def winding(p, a, t):
            x, y, z = p
            rib = 1.-.023*cos(2*pi*t)+.014*sin(a*8+t)
            return x*rib, y+(13-13*i)*sin(a)+6*sin(3*a+t), z*rib-12*max(0., cos(a))**7
        blind = h.loft(mat, [(y, 89+i*3-2*cos(t*tau), 119+i*3-3*cos(t*tau)) for t, y in
                           zip(lin(7), locus(-32+i*13, 36+i*11, 7))], 30, warp=winding,
                     density=1.54, free="v0 v1")
        dash(blind, inset=4., pitch=5.1, colour=(145, 108, 79))
    for y in (.22, .791):
        stroke(blind, [(.369, y), (.64, y+.038)], 1.5, (75, 55, 42), depth=.00067)
    for u in (.456, .50, .544):
        nail(blind, u, .468, 3., WHEAT)
    hood(h, SHROUD, DUN)


def _shawl(h):
    def folds(p, a, t):
        x, y, z = p
        drape = (1-t)
        center = abs(cos(a))
        s = 1.+(.04+.042*drape)*sin(11*a+.57*t)+.035*sin(6*a-2*t)
        return x*s, y-105*center**6*drape-11*cos(a*3+1.4)*drape, z*s
    cowl = h.loft(ASH, [(43, 216, 159), (51, 219, 161), (73, 214, 158),
                     (102, 211, 153), (123, 200, 147), (142, 184, 139),
                     (157, 170, 135), (181, 153, 132), (194, 142, 126)],
                48, warp=folds, free="v0 v1", density=1.22)
    h.lining(cowl, DUN)
    dash(cowl, inset=9., pitch=5., colour=(91, 66, 34))
    h.trim(cowl, DUN, v=.028, r=3.7)
    for a in range(15):
        u = (a+.5)/15
        stroke(cowl, [(u-.012, .048), (u, .166), (u+.012, .048)],
               1.67, (122, 97, 64), depth=.00032)
    for i in range(3):
        y = 114+i*24
        r = 178-i*13
        wrap = h.loft(SHROUD, [(y, r-7, 138-i*4), (y+5, r, 149-i*4),
                            (y+15, r+5, 158-i*4), (y+28, r, 152-i*4), (y+41, r-14, 136-i*4)],
                    42, warp=lambda p, a, t:(p[0]*(1.+.041*cos(8*a)),
                        p[1]+13*sin(3*a+i)-56*max(0., cos(a))**3,
                        p[2]*(1+.036*sin(11*a+i))), density=1.08)
        h.lining(wrap, DUN)
    for s in (-1, 1):
        h.pipe(CORD, [(s*147, 123, -68, 5), (s*124, 62, -122, 5),
                     (s*80, 14, -161, 6), (s*22, -33, -174, 5), (0, -47, -181, 5)], n=6, steps=17)
    portrait.boss(h, (0, -51, -176), (0, -.12, -1), 27, n=15)
    for i in range(4):
        hoop(h, OLD, (2*sin(i), -83-i*13, -176+i*1.6), (5, 9), 1.75,
             normal=(.91 if i%2 else .06, 0, 1), n=11, k=5)
    h.loft(OLD, [(-171, 8, 8, 0, -163), (-165, 13, 12, 0, -164),
                (-154, 14, 14, 0, -165), (-143, 11, 11, 0, -167), (-129, 5, 5, 0, -168)],
           12, caps="lh")


def chest(b):
    h = b.form(2)
    def folds(p, a, t):
        x, y, z = p
        f = 1.+.026*sin(14*a+.89*t)+.024*cos(6*a-2*t)
        return x*f, y+7*sin(3*a+t), z*f
    principal = h.loft(ASH, [(-266, 138, 101), (-251, 142, 107), (-218, 149, 112),
                     (-182, 157, 120), (-134, 163, 126), (-89, 166, 135), (-47, 178, 143),
                     (-14, 188, 144), (31, 190, 144), (63, 196, 141), (98, 204, 120),
                     (128, 191, 113), (153, 136, 84)],
                     44, warp=folds, caps="lh", density=1.09)
    dash(principal, side="u")
    # Two narrow tablet-woven bands of undyed hemp descend from the hood.
    for a in (.433, .567, .085, .915):
        principal.zone(BIND, u0=a-.025, u1=a+.025, h=.0017)
        stroke(principal, [(a, .012), (a, .952)], 2.3, (162, 126, 65), dash=.0062)
        for t in (.15, .277, .404, .531, .658):
            nail(principal, a, t, 3.8, WHEAT)
    _shawl(h)
    w = b.form(1)
    w.loft(BIND, [(-66, 151, 117), (-55, 158, 122), (-3, 158, 123), (49, 162, 125), (114, 157, 120)], 31)
    for i in range(5):
        y = -34+i*27
        r = 163+i*2
        belt = w.loft(DUN if i%2 else BIND, [(y, r-2, 126), (y+6, r+3, 129+i),
                     (y+22, r+3, 131+i), (y+36, r, 126+i)], 27,
                     warp=lambda p, a, t:(p[0], p[1]+(12-5*i)*sin(a+.3), p[2]),
                     density=.8)
        dash(belt, inset=6., pitch=7.)


def elbow(h, side, color=ASH):
    # Slashed over-sleeve around a profiled hammered-iron vambrace.
    shape = [(-293, 43, 43), (-271, 44, 44), (-201, 50, 48), (-148, 54, 51),
           (-112, 60, 55), (-78, 65, 58), (-57, 67, 61), (-37, 66, 64), (-12, 61, 60),
           (10, 61, 61), (27, 52, 52), (39, 37, 37), (51, 17, 17), (54, 0, 0)]
    sock = h.loft(color, shape, 24, warp=lambda p, a, t:(p[0]*(1+.05*sin(7*a+t)),
        p[1]+7*sin(4*a+1.9*t)*smooth(t, 1., .79), p[2]*(1.+.054*cos(11*a-t))), caps="l")
    dash(sock)
    # The upper row swivels with the crook of the arm. Keep broad
    # cover over the back of the elbow at the full extension of a guard.
    center = side*2.52
    fan = h.loft(IRON, [(-70, 68, 67), (-62, 73, 71), (-42, 71, 75), (-21, 74, 78),
               (4, 78, 82), (26, 74, 76), (42, 64, 69), (59, 48, 55), (69, 31, 34)],
               17, span=(center-1.78, center+1.78), free="u0 u1 v0 v1")
    h.lining(fan, GLOVE)
    h.trim(fan, OLD, v=.042, r=2.3)
    h.trim(fan, IRON, v=1., r=3.)
    filets(fan, count=9)
    for u in (.172, .828):
        h.pin(fan, OLD, u, .58, 5.2)
    for i in range(5):
        a = side*1.71+(i-2)*.658
        def round_tip(p, angle, t):
            return p[0], p[1]+29*cos(4*(angle-a))*t**2, p[2]
        guard = h.loft(IRON, [(-265, 46, 46), (-257, 49, 49), (-196, 54, 53),
                           (-128, 63, 59), (-79, 72, 66), (-63, 74, 68)],
                     7, span=(a-.299, a+.299), warp=round_tip, free="u0 u1 v0 v1")
        h.lining(guard, GLOVE)
        filets(guard, count=2, width=1.21)
        stroke(guard, [(.5, .124), (.5, .91)], 2., (93, 64, 34), depth=-.00047)
        for t in (.28, .84):
            h.pin(guard, OLD, .5, t, 3.5)
    for y, r in ((-267, 51), (-140, 65)):
        tie = band(h, HIDE, y, r, r-2, 21, n=19)
        dash(tie)
        hoop(h, OLD, (side*r, y, 0), (14, 13), 2.7, normal=X, guide=Y, n=11, k=5)
    band(h, IRON, -292, 46, 48, 29, n=19, flare=3.)
    band(h, DUN, -316, 42, 45, 24, n=17, flare=2.)
    for i in range(3):
        band(h, CORD, -321+i*9, 45, 46, 7, n=15, lip=2.)


def shoulder(h, side):
    def folds(p, a, t):
        x, y, z = p
        rr = 1.+.054*cos(11*a+.76*t)
        return x*rr, y+8*sin(4*a+t)*smooth(t, 1., .76), z*rr
    h.loft(DUN, [(-294, 56, 56), (-277, 65, 63), (-266, 68, 64), (-252, 63, 63),
                (-236, 68, 65), (-212, 71, 68), (-176, 71, 71), (-112, 75, 77),
                (-55, 81, 85), (-24, 91, 92), (14, 89, 88), (61, 74, 69),
                (81, 44, 38), (91, 0, 0)], 22, warp=folds, caps="l")
    band(h, HIDE, -246, 72, 71, 26, n=20)
    cap = h.loft(ASH, [(-175, 89, 93), (-154, 86, 93), (-126, 87, 98),
                    (-85, 95, 101), (-43, 103, 109), (-9, 100, 106),
                    (24, 98, 101), (55, 78, 78), (82, 41, 44), (87, 0, 0)],
                28, warp=folds, free="v0")
    h.lining(cap, DUN)
    dash(cap, inset=8.)
    for k in range(5):
        u = .5+side*.25+(k-2)*.063
        nail(cap, u, .11, 4.7, OLD["tint"])
    # Faceted "bark" splints over the sword shoulder.
    if side>0:
        for i in range(5):
            a = side*pi/2+(i-2)*.718
            low = -136.+8*(i-2)**2
            p = h.loft(IRON, [(low, 97, 105), (low+8, 99, 108), (-39, 109, 115),
                           (0, 106, 114), (40, 98, 103), (76, 73, 71), (96, 36, 33)],
                     7, span=(a-.34, a+.34), free="u0 u1 v0")
            h.lining(p, HIDE)
            filets(p, count=2, tint=SLATE)
            h.pin(p, BRASS, .5, .844, 4.7)
            h.trim(p, FROST, u=.5, r=1.6)
        band(h, HIDE, -84, 107, 114, 19, n=18)
    else:
        cap.zone(BIND, v0=.08, v1=.157, h=.0019)
        stroke(cap, [(0., .122), (1., .122)], 1.5, WHEAT, dash=.0062)


def skirts(b):
    for sign, leg in ((-1, 10), (1, 13)):
        def draped(p):
            x, y, z = p
            return pair(0, leg, smooth(y, 15, -247)) if y>-280 else pair(leg, leg+1, .89*smooth(y, -352, -568))
        cloth = b.seam(leg, draped)
        def hang(p, a, t):
            x, y, z = p
            hem = 1-t
            f = 1.+(.057+.046*hem)*sin(9*a+.76*t)+.021*cos(15*a-1.11*t)
            y += hem*(18*sin(5*a)+43*cos(a)+29*sin(a)*sign)
            if sign < 0:
                # The leading panel has been taken up above the shield point.
                tuck = smooth(cos(a), -.24, .69)*smooth(y, -31., -603.)
                x -= 32.*tuck
                y += 122.*tuck
                z += 33.*tuck
            return x*f, y, z*f
        rows = [(-625, 141, 175), (-609, 143, 176), (-553, 144, 177), (-506, 142, 171),
              (-449, 138, 169), (-396, 136, 168), (-329, 131, 165), (-257, 126, 159),
              (-191, 120, 155), (-121, 115, 151), (-58, 108, 141), (-12, 95, 133), (31, 67, 93)]
        skirt = cloth.loft(ASH, rows, 31, warp=hang, span=(sign*pi/2-2.27, sign*pi/2+2.27),
                         free="u0 u1 v0", density=.95)
        cloth.lining(skirt, DUN, density=.38)
        skirt.zone(BIND, v0=.036, v1=.069, h=.00063)
        for u in (.043, .957):
            stroke(skirt, [(u, .012), (u, .94)], 2.3, (88, 66, 39), depth=-.00031)
        dash(skirt, pitch=6., inset=12.)
        mantle._distress(skirt, 191+sign)
        leg_form = b.form(leg)
        for y, r in ((-172, 89), (-312, 77)):
            band(leg_form, HIDE, y, r, r+3, 46, n=16, flare=3.)
        # An exterior strap carries the side of the bell skirt.
        c = leg_form.loft(IRON, [(-178, 124, 159), (-169, 129, 161), (-87, 123, 152),
                              (-56, 122, 144), (-28, 118, 142)],
                         9, span=(sign*pi/2-.414, sign*pi/2+.414), free="u0 u1 v0")
        leg_form.lining(c, HIDE)
        filets(c, count=3)
        leg_form.trim(c, OLD, v=.033, r=2.6)
        for t in (.31, .69):
            leg_form.pin(c, BRASS, t, .371, r=5.1)
    for back in (-1, 1):
        # A long scapular hangs over the split. Its centre has one set
        # of weights across the width, avoiding a tear between the legs.
        def hanging(p):
            k = smooth(p[1], 0, -286)
            # A quarter of the front hangs from the belt in a shield ram.
            if back < 0:
                k *= .76
            return [(0, 1.-k), (10, .5*k), (13, .5*k)]
        tab = b.seam(0, hanging)
        rows = []
        for t in lin(16):
            row = []
            for u in lin(13):
                x = (u-.5)*(173-31*t)
                y = -583+606*t-44*sin(u*pi)*(1-t)
                z = back*(225-92*t+(16*sin(4*pi*u+t)-8*cos(2*tau*t))*smooth(t, 1., .84))
                row.append((x, y, z))
            rows.append(row)
        c = mantle._cloth(tab, rows, BIND, reverse=back<0, density=.83)
        c.zone(DUN, v0=.062, v1=.123, h=.00073)
        dash(c, "u", inset=7., pitch=6.)
        for t in (.11, .23, .35, .47):
            stroke(c, [(.34, t), (.5, t+.042), (.66, t)], 3.3, (147, 112, 66), depth=.00041)
        mantle._distress(c, 91+back)


def gaiter(h, side):
    h.loft(HIDE, [(-398, 45, 53), (-378, 48, 54), (-342, 53, 56), (-316, 53, 56),
                 (-281, 53, 53), (-234, 54, 57), (-205, 63, 63, 0, 6), (-156, 66, 68, 0, 9),
                 (-119, 67, 75, 0, 9), (-78, 68, 72, 0, 5), (-34, 66, 65), (14, 59, 61)],
           21, caps="lh")
    for i in range(7):
        y = -364+29*i
        r = 56.+.36*i+.14*i*i
        c = band(h, DUN if i<5 else HIDE, y, r, r+3, 36, n=18,
               warp=lambda p, a, t:(p[0], p[1]+12*sin(a+.45*i), p[2]))
        stroke(c, [(0., .122), (1., .122)], 1.15, WHEAT, dash=.0068)
    for y, r in ((-295, 61), (-192, 68)):
        band(h, HIDE, y, r, r+5, 18, n=18)
        hoop(h, OLD, (r*side, y, 0), (14, 11), 2.7, normal=X, guide=Z, n=10, k=6)


def ensemble(b):
    head(b)
    chest(b)
    skirts(b)
    belts.belt(b.form(0), False)
    votes(b.form(13))
    belts.pouch(b.form(0), (-139, -48, 107), ry(-.78), 68, 119, 37)
    for side, arm, leg in ((-1, 4, 10), (1, 7, 13)):
        shoulder(b.form(arm), side)
        elbow(b.form(arm+1), side)
        arms.gauntlet(b.form(arm+2), side, rich=False, bare=True)
        gaiter(b.form(leg+1), side)
        legs.last(b.form(leg+2), side, armored=False)
    sword(b)
    shield(b)

def votes(h):
    """Three little pewter seals threaded on a hemp tether around the flank."""
    line = []
    for t in lin(23):
        a = .21+2.72*t
        p = (142*sin(a)+3, -9-113*sin(t*pi)+7*t, -179*cos(a)+1)
        line.append(p)
    h.pipe(CORD, line, r=4.6, n=7, guide=Y)
    for i in (4, 11, 18):
        x, y, z = line[i]
        n = (x/142., 0, z/179.)
        h.pipe(CORD, [(x, y+3, z, 3.8), (x+3, y-17, z, 3.6), (x+4, y-29, z, 3.4)],
               n=6, guide=X)
        ring = h.turn((x+4, y-34, z), frame(n))
        ring.loft(OLD, [(-5, 17, 17), (-3, 21, 21), (2, 23, 23), (5, 20, 20), (6, 16, 16)], 16, caps="lh")
        for a in range(8):
            angle = tau*a/8.
            ring.bead(BRASS, (sin(angle)*16, 5.3, cos(angle)*16), (2.3, 1.8, 2.3), n=5, steps=3)
        ring.bead(WAX, (0., 6., 0.), (7.5, 4., 10.), n=10, steps=6)
    for x, y, z in (line[0], line[-1]):
        portrait.boss(h, (x, y, z), (x, 0, z), 14, n=12)
        h.pipe(CORD, [(x, y, z, 4.6), (x*.79, y+11, z*.73, 4.6), (x*.63, y+22, z*.6, 4.6)], n=7)
