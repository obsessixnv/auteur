"""Forged spar and halyards. All pattern measurements are millimetres."""
from math import cos, sin, pi
from random import Random

from atelier.cut import X, Y, Z, band, hoop, lin, locus, mix, rz
from atelier.palette import BRASS, GILT, HIDE, SABLE, WHEAT, dash, filets, nail, stroke

YEW = dict(name="wood", colour=(89, 49, 31), board=.217, rough=.511, grime=.8)
BLACK = dict(SABLE, coat=dict(colour=(44, 43, 46), metal=.72, rough=.44, hold=.27),
             film=.74, scratch=.86)
METAL = dict(BRASS, tint=(191, 131, 57), rough=.445, film=.74, wear=.81,
             patina=dict(bloom=(63, 107, 89), deep=(33, 53, 47), amount=.49))
LIGHT = dict(METAL, tint=(222, 169, 79), rough=.377, film=.51, wear=.66)
LINE = dict(name="plain", colour=(153, 111, 63), second=(91, 61, 37), twist=.0147,
            rough=.68, lay=.43, bump=.00037)
THONG = dict(HIDE, colour=(72, 39, 27), raw=(138, 91, 55), rough=.49)
LOOPS = (.043, .193, .347, .5, .653, .807, .957)


def socket(f):
    skirt = f.loft(BLACK, [(-52, 74, 74), (1, 84, 84), (5, 104, 104), (24, 104, 104),
                           (36, 96, 96), (42, 87, 87), (57, 78, 78), (94, 73, 73),
                           (149, 67, 67), (156, 71, 71), (168, 71, 71), (174, 64, 64),
                           (189, 57, 57), (211, 51, 51), (213, 37, 37)],
                   16, caps="lh", free="v1", density=1.21)
    skirt.zone(METAL, v0=skirt.vs[2], v1=skirt.vs[3])
    skirt.zone(METAL, v0=skirt.vs[9], v1=skirt.vs[10])
    for k in range(8):
        u = (k+.5)/8
        f.pin(skirt, LIGHT, u, .429, 9.2, n=7)
        stroke(skirt, [(u, .471), (u, .706)], 7.3, (87, 72, 59), depth=.00135)
    stock = f.loft(YEW, [(93, 46, 46), (188, 46, 46), (516, 45, 45), (1168, 41, 41),
                         (1703, 41, 41), (2434, 39, 39), (2986, 39, 39), (3534, 35, 35)],
                   14, density=1.13)
    for k in range(14):
        u = k/14
        stroke(stock, [(u, .018), (u, .98)], 1.97, (57, 36, 24), depth=-.00077)
    rng = Random(8631)
    for _ in range(55):
        u, v = rng.random(), rng.random()
        stroke(stock, [(u, v), (u+.0017, v+rng.uniform(.005, .029))], 2.23,
               (137, 87, 49), depth=.00071, opacity=.6)
    for y, r, h in ((268, 51, 72), (802, 49, 37), (2191, 45, 41), (3077, 45, 53)):
        ring = band(f, BLACK, y, r, r, h, n=12, lip=4)
        filets(ring, count=6, width=2.28)
        dash(ring, "v", 8.7, 9.7, WHEAT, width=1.57)


def crown(f):
    # A spear between two smaller leaves repeats the device over the gate.
    shaft = f.loft(BLACK, [(3137, 39, 39), (3147, 49, 49), (3171, 52, 52),
                           (3224, 51, 51), (3257, 57, 57), (3334, 57, 57),
                           (3358, 48, 48), (3477, 44, 44), (3484, 51, 51),
                           (3513, 52, 52), (3528, 41, 41), (3542, 34, 34)],
                   12, free="v0 v1")
    filets(shaft, count=6, width=3.21)
    shaft.zone(METAL, v0=shaft.vs[8], v1=shaft.vs[9])
    globe = f.loft(METAL, [(3516, 28, 28), (3551, 51, 51), (3588, 64, 64),
                           (3619, 64, 64), (3643, 46, 46), (3652, 21, 21),
                           (3674, 16, 16)], 12)
    for k in range(6):
        nail(globe, (k+.5)/6, .571, 9.44, colour=GILT)
    f.loft(LIGHT, [(3661, 15, 15), (3677, 26, 21), (3743, 47, 28),
                   (3793, 39, 25), (3869, 14, 11), (3930, 0, 0)],
           6, power=.64, density=1.32)
    for s in (-1, 1):
        f.pipe(BLACK, [(0, 3649, 17*s, 4), (0, 3743, 28*s, 6),
                       (0, 3793, 25*s, 4), (0, 3891, 6*s, 1.27)], n=5, caps="h")
        f.pipe(LIGHT, [(32*s, 3606, 0, 18, 19), (61*s, 3642, 0, 14, 11),
                       (89*s, 3673, 0, 26, 16), (119*s, 3692, 0, 21, 13),
                       (151*s, 3708, 0, 0, 0)], n=6, guide=Y)
    band(f, BLACK, 3598, 68, 68, 14, n=12)


def spar(f):
    # The arm is tenoned through the post. A cable takes the outer load.
    q = f.turn((0, 3291, 0), rz(-pi/2))
    beam = q.loft(BLACK, [(-134, 0, 0), (-123, 32, 32), (-111, 39, 39),
                          (-88, 39, 39), (-71, 32, 32), (95, 32, 32),
                          (1792, 29, 29), (1817, 36, 36), (1841, 36, 36),
                          (1851, 31, 31), (1868, 21, 21), (1930, 0, 0)],
                  12, density=1.03)
    for a, b in ((1, 4), (7, 11)):
        beam.zone(METAL, v0=beam.vs[a], v1=beam.vs[b], h=.00084)
    for x in (132, 1771):
        band(q, METAL, x, 36, 36, 26, n=10)
    f.pipe(LINE, [(27, 3513, 16), (345, 3462, 11), (803, 3398, 8),
                  (1226, 3356, 11), (1561, 3331, 21), (1787, 3308, 27)],
           9.6, 7, steps=14)
    # Opposed diagonal lashings pass over the joint on each face.
    for face in (-1, 1):
        for turn in (-1, 1):
            f.pipe(LINE, [(-77, 3291-37*turn, face*6), (-53, 3291-61*turn, face*49),
                          (0, 3291, face*61), (61, 3291+49*turn, face*44),
                          (85, 3291+31*turn, face*6)], 9, 6)
        f.bead(METAL, (0, 3291, 63*face), (26, 26, 13), 9, 4)
    for t in LOOPS:
        x = mix(220, 1740, t)
        band(q, THONG, x, 37, 37, 57, n=10, lip=4)
        path = [(x, 3187, -13), (x, 3224, -26), (x, 3263, -37),
                (x, 3293, -35), (x, 3321, -22), (x, 3330, 0),
                (x, 3321, 22), (x, 3293, 35), (x, 3263, 37),
                (x, 3224, 26), (x, 3187, 13)]
        # Loops are flat plaited webbing rolled over the arm.
        strip = f.pipe(THONG, [(*p, 24, 5) for p in path], n=6, guide=X)
        for u in (.159, .337, .663, .841):
            stroke(strip, [(u, 0), (u, 1)], 3.04, WHEAT, dash=.0085, proud=.00047)
        for face in (-1, 1):
            f.bead(METAL, (x, 3204, 21*face), (11.4, 11.4, 6.7), 7, 4)


def fall(f):
    # A free end of the halyard tied down to the bronze cleat.
    line = [(31, 3476, 0), (97, 3342, 9), (111, 3016, 24),
            (104, 2219, 9), (91, 1558, 4), (79, 963, 4), (60, 827, 4)]
    f.pipe(LINE, line, 7.2, 6, steps=16)
    f.pipe(METAL, [(27, 797, 0, 15), (59, 812, 0, 14), (94, 813, 0, 10),
                   (109, 834, 0, 9), (105, 867, 0, 1.94)], n=7, caps="h")
    for i in range(2):
        hoop(f, LINE, (74+3*i, 737-8*i, 9*i), (27, 79), 5.3, normal=Z,
             n=14, k=5)
    cord = [(49*sin(t), 756 + 54*u, -49*cos(t)) for t, u in zip(locus(0, 6*pi, 33), lin(33))]
    f.pipe(LINE, cord, 5.4, 5, guide=Y)


def raise_pole(part):
    socket(part)
    crown(part)
    spar(part)
    fall(part)
