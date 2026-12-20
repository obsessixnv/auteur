"""One knife and one sickle, inlaid on both faces. The two halves of the
cup fit around the woody spindle. The Grafter's actual edge passes down
the narrow opening between them.
"""
from math import cos, sin, pi
from random import Random

from atelier.cut import Z, add, arc, lin, locus, mesh, rx
from atelier.palette import FROST, HONE, MILK, OLD, WHEAT, chase, nail, score, stroke
from .grain import AGED, GOLD, IRON, PALE, SILK, VERDIGRIS, grow, welt

BLUED = dict(IRON, rough=.438, tint=(124, 129, 128),
             coat=dict(colour=(65, 60, 53), hold=.161, metal=.57, rough=.52))
FILED = dict(IRON, tint=(202, 202, 185), rough=.33, film=.32)
PEARL = dict(SILK, colour=(234, 213, 168), rough=.37, metal=.17, bump=.000074)
GREY = (65, 68, 61)
BRIGHT = (223, 183, 101)


def pitting(c, seed, *, amount=1., green=False):
    r = Random(9348+seed*3)
    for i in range(round(129*c.w*c.h*amount)):
        x, y = r.uniform(0., c.w), r.uniform(0., c.h)
        wide = r.uniform(.0028, .017)
        for k in range(7):
            a, b = x+r.gauss(0, wide*.41), y+r.gauss(0, wide*1.41)
            radius = wide if k==0 else r.uniform(.00096, .00343)
            hue = (73, 92, 63) if green else (117, 60, 28)
            if k%3==0:
                hue = (43, 35, 29)
            c.mark("blot", x=a, y=b, r=radius, run=r.uniform(.71, 2.71), colour=hue,
                   opacity=r.uniform(.16, .53), rough=.74, metal=.21, detail=161, hard=.46)
            if k and k%2:
                c.mark("dent", x=a, y=b, r=radius, depth=radius*.371)
    return c


def head(f, x, y, z, size, bright=True):
    """Slightly battered hexagonal gilt rosette on the exposed surface."""
    g = f.turn((x, y, z), rx(pi/2))
    seq = [(-.62, .83), (-.21, 1.), (0, .91), (.11, .96), (.18, .71), (.37, .52), (.42, 0)]
    g.loft(GOLD if bright else VERDIGRIS, [(size*d, size*t, size*t) for d, t in seq], 8,
           density=.93)
    g.loft(BLUED, [(.35*size, .421*size, .421*size), (.47*size, .32*size, .32*size),
                    (.49*size, 0, 0)], 6, density=.79)


def knife(f, sign):
    # Leading edge, spine, level, sweep, half thickness.
    if sign<0:
        body = [
            (54, 91, 677, 11, 12), (56, 121, 720, 5, 23), (80, 146, 779, -6, 25),
            (134, 212, 863, -14, 26), (197, 264, 958, -27, 24),
            (246, 301, 1050, -44, 18), (283, 337, 1159, -64, 15),
            (300, 354, 1273, -79, 14), (307, 355, 1376, -83, 13),
            (304, 345, 1467, -78, 12), (293, 324, 1553, -64, 9.5),
            (274, 302, 1624, -50, 7.5), (247, 264, 1696, -32, 5),
            (217, 226, 1762, -19, 3.3), (183, 183, 1820, -14, 0)]
    else:
        body = [
            (57, 91, 676, -31, 16), (64, 137, 708, -51, 26), (108, 237, 765, -118, 31),
            (167, 328, 852, -214, 36), (201, 358, 925, -299, 37),
            (242, 392, 1033, -407, 33), (267, 416, 1151, -515, 32),
            (277, 440, 1267, -572, 31), (281, 451, 1395, -609, 29),
            (270, 444, 1501, -647, 27), (245, 421, 1603, -665, 21),
            (212, 381, 1691, -678, 16), (182, 328, 1756, -687, 12),
            (148, 264, 1813, -689, 8), (109, 179, 1855, -689, 5), (72, 72, 1882, -683, 0)]
    knots = arc(body, 36)
    section = [(0., 0.), (.043, .21), (.216, .68), (.242, .72), (.327, .521), (.38, .923),
               (.419, 1.), (.622, .921), (.671, .891), (.774, .79), (.832, .811), (.91, .77),
               (.961, .701), (1., .32)]
    for face in (-1, 1):
        def at(i, j):
            inner, outer, y, z, d = knots[i]
            u, h = section[j]
            return sign*(inner+u*(outer-inner)), y, z+d*h*face
        for start, end, mat in (
            (0, 1, HONE), (1, 2, FILED), (2, 3, FROST), (3, 5, BLUED), (5, 6, GOLD),
            (6, 7, IRON if sign<0 else PEARL), (7, 8, GOLD if sign<0 else VERDIGRIS),
            (8, 10, IRON), (10, 11, OLD), (11, 13, BLUED)):
            rows = [[at(i, j) for j in range(start, end+1)] for i in range(len(knots))]
            c = f.sheet(rows, mat, flip=face*sign<0, density=1.48 if face==1 else 1.,
                        free="u0 v1" if start==0 else "v1")
            if start in (1, 3, 8):
                pitting(c, 2017+start+sign+face*4, amount=1.67)
            if start==1:
                for i, t in enumerate((.144, .159, .25, .284, .306, .43, .637, .648, .681, .809, .854)):
                    score(c, (0., t), (.57+.33*sin(i*7), t+.01*sin(i*21.)), 1.4, MILK)
            if start==3:
                stroke(c, [(.421, .05), (.391, .903)], 1.85, WHEAT, depth=.00047, rough=.28, metal=.87)
                for t in locus(.073, .872, 18):
                    nail(c, .47, t, 1.84, MILK)
            if start==6:
                t = (92, 59, 31) if sign>0 else WHEAT
                stroke(c, [(.5, .041), (.5, .938)], 1.52, t, depth=-.00043)
                for i, v in enumerate(locus(.068, .85, 16 if sign>0 else 13)):
                    chase(c, (.5, v), (.071 if i%2 else .921, v+.032), 9 if sign>0 else 4, t)
                    if i%3==0:
                        nail(c, .5, v, 2.1, t)
            if start==8:
                for t in (.23, .81):
                    stroke(c, [(t, .011), (t, .938)], 1.81, GREY, depth=-.00043)
                for t in locus(.181, .793, 10):
                    f.pin(c, GOLD, .51, t, 5.1 if sign>0 else 3.9)
    rows = [[(sign*b, y, z-d*.32), (sign*b, y, z+d*.32)] for a, b, y, z, d in knots]
    c = f.sheet(rows, VERDIGRIS, flip=sign>0, density=.86)
    pitting(c, 1627+sign, green=True)
    # A thin raised spine running partway up the outside of either blade.
    for i, mat in enumerate((GOLD, BLUED)):
        seq = []
        for j, (inner, spine, y, z, d) in enumerate(knots[1:28]):
            t = j/26
            seq.append((sign*(spine+.098*d), y, z+(.241-.48*i)*d,
                        1.2+(.18-.02*i)*d*sin(t*pi)**.57))
        f.pipe(mat, seq, n=7, density=1.08)


def bow(f, sign):
    """Finger bowls retain the wide cast reveal around their rims."""
    loop = [(-147, -5, -21), (-115, -76, -9), (-53, -101, 3), (31, -97, 8),
            (111, -64, 4), (157, -11, 0), (155, 44, -7), (106, 88, -11),
            (49, 99, -13), (-37, 91, -25), (-119, 49, -32)]
    p = [(sign*(290+x), 504+y-.247*x, z+(51 if sign<0 else -141)-x*(.12 if sign<0 else .39))
         for x, y, z in loop]
    path = arc([p[-1], *p, p[0], p[1]], 53)[4:-4]
    path[-1] = path[0]
    c = f.pipe(VERDIGRIS, path, r=19.7, n=13, loop=True, guide=Z, density=1.26)
    pitting(c, 4981+sign, green=True)
    for i, span in enumerate((.201, .362, .613, .814)):
        ring = [f.place(c, span, t)[0] for t in lin(45)]
        ring[-1] = ring[0]
        f.pipe(GOLD if i%2 else BLUED, ring, r=3.1, n=6, guide=Z, loop=True, density=1.12)
    start = (sign*76, 646, 9 if sign<0 else -31)
    knots = [(*start, 28.5), (sign*109, 617, mesh.mix(start[2], p[0][2], .28), 31),
             (sign*133, 579, mesh.mix(start[2], p[0][2], .69), 29), (*p[0], 19.5)]
    f.pipe(BLUED, knots, n=14, steps=14, caps="l", guide=Z)
    for side in (-1, 1):
        path = [(*add(a, (0, 0, a[3]*.92*side)), 5.2) for a in knots]
        f.pipe(GOLD, path, n=7, steps=14)
    # An outgrowth inside the crook takes the shape of the lost spur.
    spur = [(*p[7], 18), (*add(p[8], (-62*sign, 31, 16)), 21),
            (*add(p[8], (-126*sign, 64, 5)), 15), (sign*116, 659, start[2], 16)]
    f.pipe(VERDIGRIS, spur, n=11, steps=17)
    tip = [(*p[5], 19), (*add(p[5], (42*sign, -24, -6)), 24),
           (*add(p[5], (71*sign, -17, -9)), 16), (*add(p[5], (91*sign, 8, -14)), 0)]
    f.pipe(IRON, tip, n=11, steps=12)
    f.bead(GOLD, p[5], (29, 28, 26), n=10)
    head(f, *add(p[5], (0, 0, 20)), 16)


def socket(f, sign):
    """A split cup with alternating lips. The axial opening is the only
    part spanned by wood and thread alone.
    """
    g = f.turn((0, 658, -7), rx(pi/2))
    outer = [(84, -46), (112, -16), (120, -8), (117, 1), (96, 11), (94, 16), (83, 27),
             (73, 27), (67, 18), (63, 9), (64, -19), (69, -39), (84, -46)]
    sweep = locus(-1.223, 1.223, 34)
    # Angular edges are cut back for the blade.
    def point(a, i):
        r, h = outer[i]
        t = a*(1.-max(0., (96-r)*.0046))
        return sign*r*cos(t), h+(7 if sign<0 else -5), r*sin(t)
    for i, mat in enumerate((BLUED, IRON, VERDIGRIS, BLUED, GOLD, OLD, IRON, GOLD, VERDIGRIS, BLUED, IRON, OLD)):
        c = g.sheet([[point(t, j) for j in (i, i+1)] for t in sweep], mat, flip=sign<0,
                    density=1.7)
        if i in (0, 3, 6, 9):
            stroke(c, [(.4, 0), (.4, 1)], 1.72, BRIGHT, depth=.00041)
            pitting(c, 76+i+sign, green=True)
    for a in (-1.223, 1.223):
        g.pipe(GOLD, [point(a, i) for i in range(len(outer))], 2.65, n=6, loop=True, guide=Z)
    for a in locus(-1., 1., 7):
        x, z = 78*sign*cos(a), 78*sin(a)
        head(f, x, 658-z, 25 if sign<0 else 14, 7.3)
    head(f, sign*122, 727, 22 if sign<0 else -21, 18)


def brackets(f, sign):
    # Each forged half is held high by two palm-like growths in the wood.
    if sign<0:
        branch = [
            [(-650, 787, -174, 102), (-524, 748, -86, 92), (-357, 707, -42, 64),
             (-255, 630, -18, 46), (-132, 653, 7, 31), (-21, 658, 0, 18)],
            [(-636, 829, -119, 79), (-496, 870, -41, 64), (-359, 813, 9, 47),
             (-267, 759, 10, 37), (-111, 703, 0, 16)],
            [(-674, 1036, -154, 67), (-511, 1146, -106, 55), (-409, 1265, -148, 43),
             (-335, 1361, -114, 29), (-321, 1462, -95, 11)],
        ]
    else:
        branch = [
            [(636, 726, -987, 101), (547, 819, -796, 87), (478, 824, -607, 76),
             (399, 748, -456, 66), (302, 667, -295, 64), (187, 631, -154, 44),
             (107, 637, -67, 36), (38, 661, -3, 14)],
            [(684, 907, -983, 87), (531, 944, -789, 75), (488, 947, -638, 57),
             (405, 918, -422, 42), (308, 806, -229, 27), (216, 756, -114, 9)],
            [(689, 1403, -918, 92), (530, 1414, -883, 66), (405, 1324, -718, 52),
             (349, 1236, -606, 33), (361, 1121, -509, 11)],
        ]
    for j, path in enumerate(branch):
        c = grow(f, path, 993+j+sign*7, n=18, steps=29, mat=PALE if j==0 else AGED,
                 twist=1.41, density=.87)
        welt(f, c, 892+j*7+sign, 6, max_radius=14)


def blades(b):
    from .names import thread
    for side in (0, 1):
        sign = 2*side-1
        f = b.form("knife" if side==0 else "hook", 1, 3+side)
        knife(f, sign)
        bow(f, sign)
        socket(f, sign)
        def hold(point):
            x, _, z = point
            t = mesh.smooth(x, -631, -414) if sign<0 else mesh.smooth(z, -941, -687)
            return [(1+side, 1-t), (3+side, t)]
        g = b.form("bind" if side==0 else "counter", 0, [3+side, 1+side, 5+side], hold)
        brackets(g, sign)
        thread(b, g, side)
