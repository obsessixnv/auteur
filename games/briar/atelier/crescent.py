"""The Regent's pole sickle. The inner arc is shared with the authored motion."""
from math import cos, sin, pi, tau
from random import Random
from .cut import X, Z, O, band, hoop, lin, locus, ry, spline
from .palette import (HIDE, GLOVE, SABLE, FROST, HONE, BRASS, OLD, INK, WHEAT, GILT,
                      filets, stroke, nail, score, leaf)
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


def _temper(chart, side):
    """The pale edge is let into a darker blade. The ripple follows the
    weld, then the strips are ground together from edge toward shoulder."""
    hammer = Random(519+side)
    def wave(t):
        return .41+.067*sin(51.*t)+.058*sin(212.*t+.46)+.026*sin(387.*t)
    for i, tint in enumerate(((156, 127, 103), (145, 130, 113), (106, 98, 87),
                              (199, 183, 151), (106, 105, 117))):
        for start in range(8):
            run = []
            for t in locus(start/8, (start+1)/8, 24):
                u = wave(t)+.072*i+.035*sin(86.*t+i)
                run.append((u, t))
            stroke(chart, run, 1.29 if i!=2 else 1.38, tint,
                   rough=.29+i*.034, metal=.89, depth=-.00012 if i==2 else .000087,
                   opacity=.51 if i in (2, 3) else .27, shade=.071)
    for at in (.068, .121, .135, .141, .32, .44, .644, .661, .886, .902):
        # Oblique strokes deepen and thin at a few scars on the edge.
        for _ in range(6):
            v = at+hammer.uniform(-.0043, .0037)
            score(chart, (.0, v), (hammer.uniform(.3, .96), v+hammer.uniform(.0017, .0093)),
                  hammer.uniform(.53, 1.68), hammer.choice(((189, 181, 159), (95, 98, 106))),
                  depth=hammer.uniform(.17, .61))


def _enamel(h, chart, side):
    """A long ivory panel is broken at the shoulder and stapled across
    the break. Three short repairs echo the gold tears in her portrait."""
    wear = Random(271+side)
    stroke(chart, [(.43, .031), (.417, .916)], 3.34, TARNISH, rough=.62, depth=-.00083)
    for i, v in enumerate(locus(.173, .798, 13)):
        if i==4:
            continue
        for y, tip, breadth in ((v, .824, 12.), (v+.014, .083, 9.)):
            outline, vein = leaf(chart.xy(.43, y), chart.xy(tip, y+.024), breadth*.001)
            chart.mark("poly", pts=outline, colour=(173, 120, 47), metal=.72,
                       rough=.43, opacity=.84, h=-.00032)
            chart.mark("line", pts=outline+[outline[0]], width=.00158, depth=-.00036,
                       colour=TARNISH, rough=.53)
            chart.mark("line", pts=vein, width=.00123, depth=.00035, colour=(239, 192, 106),
                       rough=.34, metal=.77, taper=.006)
        if i%2==0:
            nail(chart, .43, v+.011, 3.82, (143, 77, 26))
    for u in (.044, .933):
        stroke(chart, [(u, .081), (u, .914)], 1.49, TARNISH, depth=-.00037)
        for _ in range(63):
            x, y = chart.xy(u+wear.uniform(-.063, .061), wear.uniform(.075, .892))
            chart.mark("blot", x=x, y=y, r=wear.uniform(.0013, .0045), run=wear.uniform(.5, 2.4),
                       colour=wear.choice((TARNISH, WHEAT, (82, 64, 46))),
                       opacity=.51, h=-.00023, rough=.63)
    join = [(0., .386), (.173, .384), (.38, .391), (.49, .387),
            (.72, .401), (.789, .397), (.89, .404), (1., .407)]
    stroke(chart, join, 6.4, (98, 67, 45), opacity=.63, rough=.63, depth=-.0013)
    stroke(chart, join, 2.27, (56, 32, 19), depth=-.00041)
    for u, v, twist in ((.194, .385, .024), (.474, .389, -.031), (.801, .398, .052)):
        points = []
        for t, lift, r in ((-1., -.9, 3.48), (-.88, 2., 3.14), (-.37, 3.47, 2.35),
                           (.33, 3.82, 2.43), (.87, 2., 3.02), (1., -.83, 3.61)):
            a, b = u+t*twist, v+.0147*t
            if abs(t)==1.:
                nail(chart, a, b, 4.93, TARNISH)
            p, _ = h.place(chart, a, b, lift)
            points.append((*p, r))
        h.pipe(GOLD, points, n=6, guide=Z)


def _joint(h):
    # The long dark socket fills the gap under the cast spine. Wide seams
    # are black at their roots and bright where the hammer has closed them.
    stock = dict(SABLE, tint=(133, 129, 121), film=.67, hammer=.00026, scratch=.79)
    ferrule = h.loft(stock, [(896, 21, 17, -11), (945, 29, 21, -19),
                         (1009, 42, 24, -23), (1093, 54, 27, -32),
                         (1164, 53, 26, -33), (1235, 41, 22, -24),
                         (1294, 31, 16, -2), (1348, 18, 12, 19)],
                     15, power=.86, density=1.41, caps="lh")
    for start in (.092, .408):
        for d in (-1, 1):
            stroke(ferrule, [(start+.021*d, .031), (start+.012*d, .327),
                              (start+.031*d, .446), (start+.014*d, .974)], 2.74,
                   TARNISH, metal=.77, depth=.00061, smooth=11)
        for u, v, r in ((start, .438, 5.), (start-.007, .561, 5.8), (start+.012, .696, 5.3)):
            h.pin(ferrule, GOLD, u, v, r, n=8, lift=.41)
            x, y = ferrule.xy(u, v)
            ferrule.mark("blot", x=x, y=y, r=.0061, colour=(104, 59, 33),
                         run=1.27, h=-.00067, rough=.53)
    for y, x, z, width in ((909, 33, 29, 13), (932, 35, 33, 7)):
        c = band(h, OLD, y, x, z, width, n=16, lip=2.)
        stroke(c, [(0., .57), (1., .57)], 2.4, GILT, metal=.84, rough=.32, depth=.00036)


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
    # Smooth the spine and bevels between surveyed sections without
    # departing from the exact authored polyline at the cutting edge.
    sections = []
    for i, (a, b) in enumerate(zip(shape, shape[1:])):
        sections.append(a)
        p = spline(shape, (i+.5)/(len(shape)-1))
        sections.append(((a[0]+b[0])*.5, (a[1]+b[1])*.5, *p[2:]))
    sections.append(shape[-1])
    section = [(0., 0.), (.043, .21), (.153, .67), (.192, .76), (.231, .83),
             (.292, .72), (.373, .89), (.447, 1.), (.635, .91), (.776, .73), (.802, .78),
             (.836, .669), (.95, .44), (1., .05)]
    def edge(i, j, s):
        x, y, a, b, d = sections[i]
        u, r = section[j]
        if 3<=j<=5:
            u += .0087*sin(i*1.77)+.0023*cos(i*.346)
            r += .031*cos(i*1.283+j)
        return x+(a-x)*u, y+(b-y)*u, s*r*d
    for side in (-1, 1):
        for start, end, mat in ((0, 1, HONE), (1, 3, FROST), (3, 4, HONE), (4, 6, SABLE),
                              (6, 7, GOLD), (7, 9, ENAMEL), (9, 10, GOLD), (10, 12, SABLE), (12, 13, BRASS)):
            c = h.sheet([[edge(i, j, side) for j in range(start, end+1)] for i in range(len(sections))],
                      mat, flip=side>0, density=1.88 if start in (1, 7) else 1.3,
                      free="u0 v0 v1" if start==0 else "v0 v1")
            if start==1:
                _temper(c, side)
            elif start==4:
                stroke(c, [(.5, .054), (.5, .91)], 1.86, WHEAT, rough=.32, depth=-.00043)
                for t in locus(.103, .86, 13):
                    nail(c, .5, t, 2.4, GILT)
            elif start==7:
                _enamel(h, c, side)
            elif start==10:
                for u in (.27, .651):
                    stroke(c, [(u, .051), (u, .931)], 1.4, WHEAT, depth=-.00047)
        # One gold rail crosses the widest part of the forged ridge.
        h.pipe(GOLD, [(*edge(i, 7, side), 3.61+.62*sin(i*2.7)) for i in range(5, 45)],
               n=6, guide=Z, caps="lh")
    h.sheet([[edge(i, 13, s) for s in (-1, 1)] for i in range(len(sections))],
            OLD, flip=True)
    # A branch root, grown around the socket, breaks into thorns over
    # the outside of the blade. Protect the silhouette of the cutting edge.
    spine = bud(h, [(-12, 851, 0, 20), (-45, 985, 0, 29), (-87, 1111, 0, 32),
           (-67, 1235, 0, 27), (3, 1355, 0, 21), (141, 1453, 0, 13),
           (285, 1512, 0, 8), (395, 1522, 0, 0)], sides=11, steps=34, mat=GOLD)
    # Black scale remains at the pull of each weld into the beaten
    # brass. Rubbed areas catch the light beside those scars.
    weld = Random(829)
    for u in (.251, .749):
        for v in (.162, .347, .55, .741, .798, .872):
            for _ in range(13):
                x, y = spine.xy(u+weld.uniform(-.17, .18), v+weld.uniform(-.018, .013))
                spine.mark("blot", x=x, y=y, r=weld.uniform(.0016, .006), run=.92,
                           colour=weld.choice((GILT, TARNISH, (75, 43, 26))), opacity=.53,
                           rough=.51, h=-.00034)
            stroke(spine, [(u-.137, v), (u, v+.004), (u+.104, v-.002)],
                   1.27, TARNISH, metal=.68, taper=.006, rough=.48, depth=-.00057)
    bud(h, [(-53, 1187, 0, 24), (-119, 1221, 0, 19), (-168, 1281, 0, 11),
           (-171, 1343, 0, 5), (-149, 1381, 0, 0)], sides=10, steps=18, mat=BRASS)
    bud(h, [(-121, 1229, 0, 12), (-174, 1249, 7, 8), (-202, 1289, 18, 0)],
        steps=10, mat=CREAM)
    bud(h, [(-29, 1292, 0, 20), (-51, 1353, 0, 13), (-48, 1412, 0, 7),
           (-8, 1471, 0, 0)], steps=11, mat=BONE)
    bud(h, [(-48, 1381, 0, 9), (-76, 1407, -4, 7), (-89, 1451, -14, 0)], steps=9, mat=GOLD)
    for x, y, lean, size in ((53, 1402, -.33, 91.), (108, 1443, -.08, 153.),
                           (201, 1487, .17, 79.), (281, 1513, .32, 58.)):
        bud(h, [(x, y-14., 0, 19), (x+lean*size-.09*size, y+size*.54, 0, 10),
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
            for t in lin(57):
                a = t*tau*7.
                path.append((20.6*cos(a), offset-83.+166*t, sign*20.6*sin(a)))
            h.pipe(HIDE if sign>0 else BRASS, path, r=1.51, n=4)
    # Slender thorns climb the lacquered middle of the haft in a helix.
    for sign in (-1, 1):
        path = []
        for t in lin(53):
            a = t*tau*1.71
            x, z = 22*cos(a)*sign, 22*sin(a)*sign
            path.append((x, 141.+t*611., z, 4.+2.4*sin(t*3*pi)**2))
        h.pipe(GOLD, path, n=6)
        for i in (11, 29, 54, 71):
            a = (i/78)*tau*1.71
            x, y, z = 22*cos(a)*sign, 141.+(i/78)*611., 22*sin(a)*sign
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
    _joint(h)
    _hook(h)
