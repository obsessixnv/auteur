"""The Regent's pole sickle. The inner arc is shared with the authored motion."""
from math import cos, sin, pi, tau
from .cut import X, Z, O, band, hoop, lin, locus, ry
from .palette import (HIDE, GLOVE, SABLE, FROST, HONE, BRASS, OLD, INK, WHEAT, GILT,
                      filets, stroke, nail, score, chase)
from .portrait import boss, bud

JET = dict(name="plain", colour=(30, 25, 23), rough=.195, metal=.28, vary=.11, bump=.000027)
GOLD = dict(BRASS, tint=(243, 185, 87), rough=.33, film=.41, wear=.37)
BONE = dict(name="plain", colour=(218, 196, 152), rough=.39, metal=.16, vary=.15, bump=.000039)
CREAM = dict(BONE, colour=(248, 235, 203), rough=.33, vary=.09)
ANTIQUE = dict(BONE, colour=(169, 137, 102), rough=.49, metal=.24, vary=.22)
TARNISH = (107, 75, 44)
ENAMEL = dict(name="metal", tint=(218, 186, 128), rough=.35, hammer=.000057,
              coat=dict(colour=(218, 196, 151), metal=.134, rough=.39, hold=.48),
              patina=dict(amount=.23, bloom=(93, 66, 34), deep=(56, 39, 23)),
              filmColour=(114, 87, 53), film=.28, scratch=.44, wear=.17, grime=.26)


def _hook(h):
    # Rows run heel to tip. The register keeps the inside edge intact as
    # a single compound curve across the two faces and all their bevels.
    shape = [
        # working edge     outer edge     half thickness
        (70, 840,             70, 840,            0.),
        (71, 875,             49, 885,            6.),
        (75, 913,              6, 954,           11.),
        (80, 956,            -33, 1010,          17.),
        (88, 1003,           -55, 1086,          22.),
        (103, 1051,          -53, 1164,          26.),
        (118, 1094,          -27, 1249,          27.),
        (139, 1134,           13, 1314,          27.),
        (160, 1170,           57, 1372,          26.),
        (195, 1213,          117, 1423,          25.),
        (233, 1251,          181, 1461,          23.),
        (284, 1288,          246, 1489,          22.),
        (334, 1315,          312, 1511,          21.),
        (379, 1331,          374, 1521,          19.),
        (420, 1340,          433, 1525,          18.),
        (474, 1345,          502, 1519,          17.),
        (522, 1344,          564, 1504,          16.),
        (576, 1336,          627, 1474,          15.),
        (624, 1318,          676, 1438,          14.),
        (672, 1292,          727, 1395,          13.),
        (710, 1260,          767, 1349,          12.),
        (748, 1224,          799, 1302,          10.),
        (786, 1185,          821, 1256,           8.),
        (817, 1148,          839, 1211,           6.),
        (839, 1113,          852, 1154,           4.),
        (853, 1087,          858, 1108,           2.),
        (860, 1070,          860, 1070,           0.)]
    section = [(0., 0.), (.043, .21), (.153, .67), (.192, .76), (.231, .83),
             (.292, .72), (.373, .89), (.447, 1.), (.635, .91), (.776, .73), (.802, .78),
             (.836, .669), (.95, .44), (1., .05)]
    def edge(i, j, s):
        x, y, a, b, d = shape[i]
        u, r = section[j]
        return x+(a-x)*u, y+(b-y)*u, s*r*d
    for side in (-1, 1):
        for start, end, mat in ((0, 1, HONE), (1, 3, FROST), (3, 4, HONE), (4, 6, SABLE),
                              (6, 7, GOLD), (7, 9, ENAMEL), (9, 10, GOLD), (10, 12, SABLE), (12, 13, BRASS)):
            c = h.sheet([[edge(i, j, side) for j in range(start, end+1)] for i in range(len(shape))],
                      mat, flip=side>0, density=1.42 if start in (4, 7) else 1.12,
                      free="u0 v0 v1" if start==0 else "v0 v1")
            if start==1:
                for v in (.068, .121, .135, .141, .32, .44, .644, .661, .886, .902):
                    score(c, (0., v), (.867, v+.006), 1.31)
            elif start==4:
                stroke(c, [(.5, .054), (.5, .91)], 1.86, WHEAT, rough=.32, depth=-.00043)
                for t in locus(.103, .86, 13):
                    nail(c, .5, t, 2.4, GILT)
            elif start==7:
                stroke(c, [(.43, .031), (.417, .916)], 2.8, TARNISH, rough=.62, depth=-.00073)
                for i, t in enumerate(locus(.173, .798, 13)):
                    chase(c, (.43, t), (.824, t+.018), 13., TARNISH)
                    chase(c, (.43, t+.014), (.083, t+.029), 10., TARNISH)
                    if i%2==0:
                        nail(c, .43, t+.011, 3.8, (143, 77, 26))
            elif start==10:
                for u in (.27, .651):
                    stroke(c, [(u, .051), (u, .931)], 1.4, WHEAT, depth=-.00047)
        # One gold rail crosses the widest part of the forged ridge.
        h.pipe(GOLD, [(*edge(i, 7, side), 3.7) for i in range(3, 22)], n=7, guide=Z, caps="lh")
    h.sheet([[edge(i, 13, s) for s in (-1, 1)] for i in range(len(shape))],
            OLD, flip=True)
    # A branch root, grown around the socket, breaks into thorns over
    # the outside of the blade. Protect the silhouette of the cutting edge.
    bud(h, [(-12, 851, 0, 20), (-45, 985, 0, 29), (-87, 1111, 0, 32),
           (-67, 1235, 0, 27), (3, 1355, 0, 21), (141, 1453, 0, 13),
           (285, 1512, 0, 8), (395, 1522, 0, 0)], sides=11, steps=34, mat=GOLD)
    bud(h, [(-53, 1187, 0, 24), (-119, 1221, 0, 19), (-168, 1281, 0, 11),
           (-171, 1343, 0, 5), (-149, 1381, 0, 0)], sides=10, steps=18, mat=BRASS)
    bud(h, [(-121, 1229, 0, 12), (-174, 1249, 7, 8), (-202, 1289, 18, 0)],
        steps=10, mat=CREAM)
    bud(h, [(-29, 1292, 0, 20), (-51, 1353, 0, 13), (-48, 1412, 0, 7),
           (-8, 1471, 0, 0)], steps=11, mat=BONE)
    bud(h, [(-41, 1381, 0, 9), (-76, 1407, -4, 7), (-89, 1451, -14, 0)], steps=9, mat=GOLD)
    for x, y, lean, size in ((53, 1402, -.33, 91.), (108, 1443, -.08, 153.),
                           (201, 1487, .17, 79.), (281, 1513, .32, 58.)):
        bud(h, [(x, y, 0, 17), (x+lean*size-.09*size, y+size*.54, 0, 10),
               (x+lean*size+.21*size, y+size, 0, 0)], sides=9, steps=10, mat=GOLD)
    # Pierced ornament. The negative space stays visible at a distance.
    hoop(h, OLD, (-96, 1308, 0), (46, 56), 6.1, n=27, k=7)
    hoop(h, GOLD, (-96, 1308, 0), (34, 43), 3.2, n=23, k=6)
    h.pipe(GOLD, [(-96, 1346, 0, 4), (-104, 1328, 0, 5), (-101, 1316, 0, 4)], n=7)
    h.loft(JET, [(1276, 0, 0, -94), (1281, 12, 10, -94), (1294, 19, 17, -94),
                    (1307, 14, 13, -95), (1319, 6, 6, -99), (1324, 0, 0, -102)], 13)


def _rose(h):
    """The striking end is centred 625 mm below the upper hand."""
    m = h.turn((0, -625, 0))
    m.loft(BRASS, [(-70, 0, 0), (-65, 16, 16), (-59, 25, 25), (-44, 40, 40),
                  (-17, 52, 52), (0, 56, 56), (23, 49, 49), (39, 38, 38),
                  (59, 28, 28), (69, 29, 29), (73, 24, 24)], 22,
           warp=lambda p, a, t:(p[0]*(1.+.069*cos(8*a)), p[1], p[2]*(1.+.069*cos(8*a))),
           free="v0 v1", caps="h")
    for k in range(8):
        f = m.turn(O, ry(k*pi/4))
        f.pipe(GOLD, [(0, -62, -14, 8, 7), (0, -51, -41, 9, 8), (0, -23, -58, 10, 9),
                     (0, -3, -63, 8, 7), (0, 17, -60, 8, 7), (0, 44, -41, 6, 6),
                     (0, 59, -27, 4, 4)], n=8, guide=X)
        v = m.turn(O, ry((k+.5)*pi/4))
        v.bead(JET, (0, -11, -51), (8, 15, 5.6), n=10, steps=5)
    for y, r in ((54, 34), (68, 32), (95, 29)):
        band(m, GOLD, y, r, r, 11, n=17)
    m.loft(SABLE, [(67, 27, 27), (90, 26, 26), (99, 32, 32), (109, 26, 26),
                   (121, 18, 18)], 17, free="v1", caps="lh")


def _grips(h):
    h.loft(SABLE, [(-539, 18, 18), (-485, 18, 18), (-369, 17, 17), (-281, 17, 17),
                  (-81, 17, 17), (14, 17, 17), (169, 17, 17), (355, 19, 19),
                  (617, 19, 19), (811, 21, 21), (943, 24, 24), (1120, 25, 25)],
           18, free="v0 v1", caps="lh")
    for offset in (-380, 0):
        c = h.loft(GLOVE, [(offset-96, 21, 21), (offset-73, 20, 20), (offset-11, 19, 19),
                         (offset+66, 20, 20), (offset+96, 21, 21)], 15,
                 free="v0 v1")
        for i in range(12):
            stroke(c, [(0., i*.073+.044), (1., (i+.83)*.073+.044)], 2.37, INK, depth=-.00091)
        for k in (-1, 1):
            band(h, GOLD, offset+k*95, 24, 24, 16, n=18)
            band(h, OLD, offset+k*118, 23, 23, 9, n=17)
        for sign in (-1, 1):
            path = []
            for t in lin(81):
                a = t*tau*7.
                path.append((20.6*cos(a), offset-83.+166*t, sign*20.6*sin(a)))
            h.pipe(HIDE if sign>0 else BRASS, path, r=1.51, n=5)
    # Slender thorns climb the lacquered middle of the haft in a helix.
    for sign in (-1, 1):
        path = []
        for t in lin(79):
            a = t*tau*1.71
            x, z = 22*cos(a)*sign, 22*sin(a)*sign
            path.append((x, 141.+t*611., z, 4.+2.4*sin(t*3*pi)**2))
        h.pipe(GOLD, path, n=6)
        for i in (11, 29, 54, 71):
            x, y, z, _ = path[i]
            bud(h, [(x, y, z, 6.), (1.71*x, y+21, 1.71*z, 6.),
                   (2.31*x, y+47, 2.31*z, 0.)], sides=6, steps=6, mat=BONE)
    for y, r in ((-191, 23), (136, 26), (379, 27), (519, 27), (757, 31)):
        c = band(h, OLD, y, r, r, 19, n=18)
        filets(c, width=1.28)
    h.loft(BRASS, [(744, 26, 26), (773, 32, 32), (809, 24, 25), (837, 35, 32),
                  (868, 38, 31), (893, 26, 24), (969, 34, 32), (1067, 33, 33), (1127, 28, 26)],
           19, power=.87, caps="lh")
    for s in (-1, 1):
        boss(h, (0, 853, 30*s), (0, 0, s), 31, n=16)
        h.pipe(GOLD, [(4, 874, 27*s, 7), (-5, 931, 24*s, 8), (-21, 1024, 23*s, 7),
                     (-9, 1107, 23*s, 5), (21, 1171, 27*s, 0)], n=8, steps=16)
        boss(h, (4, 1114, 26*s), (0, 0, s), 46, n=18)
    # Cast handle of one half of a great pair of orchard shears. One arc
    # returns to the hinge, bypassing a long open grip above the two fists.
    hoop(h, GOLD, (-51, 919, 0), (32, 64), 7.1, n=21, k=7)
    handle = [(-12, 309, 0, 21, 16), (-56, 315, 0, 18, 19), (-93, 355, 0, 16, 20),
              (-118, 424, 0, 14, 17), (-121, 519, 0, 15, 17), (-111, 599, 0, 14, 16),
              (-92, 672, 0, 13, 16), (-71, 714, 0, 17, 18), (-51, 785, 0, 14, 22),
              (-29, 828, 0, 14, 17), (-16, 849, 0, 18, 19)]
    rail = h.pipe(GOLD, handle, n=10, steps=39, guide=Z)
    for u in (.25, .75):
        stroke(rail, [(u, .019), (u, .969)], 4.29, TARNISH, depth=-.00063, rough=.42)
        for i in range(7):
            nail(rail, u, .17+.118*i, 3.7, WHEAT)
    bud(h, [(-52, 784, 0, 11), (-73, 803, 0, 9), (-81, 834, 0, 8),
            (-68, 859, 0, 0)], steps=11, mat=ENAMEL)
    # A short return at the heel occupies part of the grip. The inner
    # contour otherwise remains unbroken, even in a distant silhouette.
    bud(h, [(-18, 397, 0, 12), (-49, 376, 0, 13), (-64, 345, 0, 10),
            (-47, 308, 0, 8)], steps=11, mat=OLD)
    for y in (298, 331):
        band(h, GOLD, y, 26, 26, 14, n=16)


def sickle(b):
    h = b.form(16)
    _rose(h)
    _grips(h)
    _hook(h)
