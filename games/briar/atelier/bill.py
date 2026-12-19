"""The Sealer's split bill.

All dimensions here are actual millimetres, independent of her stature.
Her back palm is at zero and the foregrip is centred at +410. The narrow
central channel between the two leaves discharges a thorn along +Y.
"""
from math import cos, sin, pi
from random import Random

from .cut import Y, Z, angles, band, hoop, lin, locus, mix, smooth
from .palette import (BRASS, EDGE, FROST, GILT, HIDE, HONE, INK, SABLE, VOID, dash, filets, leaf,
                      nail, score, stroke)


YEW = dict(name="wood", colour=(110, 67, 39), rough=.44, board=.17, grime=.73)
BLACK = dict(SABLE, coat=dict(colour=(44, 54, 51), metal=.72, rough=.42, hold=.14),
             hammer=.000061)
BRONZE = dict(BRASS, tint=(221, 175, 85), film=.48, rough=.34)
RESIN = dict(name="plain", colour=(184, 67, 26), rough=.24, vary=.41, grime=.42)
LACE = dict(name="plain", colour=(165, 111, 58), second=(122, 76, 35),
            rough=.61, twist=.0032, lay=.37)

# Profile points are also the collision landmarks at wind-up and contact.
LEFT = [(-98, 1326), (-119, 1379), (-131, 1438), (-136, 1505), (-117, 1543),
        (-87, 1587), (-53, 1631), (-24, 1686), (-9, 1717)]
RIGHT = [(60, 1313), (123, 1369.5), (186, 1426), (179, 1485), (157, 1527),
         (129, 1559), (86, 1602), (43, 1654), (19, 1697), (9, 1717)]


def grip(f, y, length):
    half = length*.5
    stock = f.turn((0, y, 0))
    strap = stock.loft(HIDE, [(-half, 16, 16), (-half+4, 18, 18), (-half+13, 17.4, 17.4),
                           (-26, 17.2, 17.2), (21, 17.5, 17.5), (half-14, 17, 17),
                           (half-3, 18, 18), (half, 16, 16)], 14, density=1.56)
    dash(strap, "v", 3.3, 4.7, width=.93)
    for k in range(10):
        p = k/10
        stroke(strap, [(0, p), (1, p+.1)], 2.3, (70, 42, 26), depth=-.00043, opacity=.71)
        stroke(strap, [(0, p+.018), (1, p+.118)], .73, (162, 111, 58), depth=.00024, opacity=.69)
    for a in [-half, half]:
        band(stock, BRONZE, a, 18.9, 18.9, 7, n=12, lip=1.1)
    for y0 in [-half+13, half-13]:
        hoop(stock, LACE, (0, y0, 0), (17.4, 17.4), 1.46, normal=Y, n=15, k=5)


def ring(f):
    # Outer silhouette 172 by 202, centred 165 below the guiding hand.
    # A thin inner braid turns the open ring into a narrow aperture.
    centre = (0, -165, 0)
    edge = hoop(f, BLACK, centre, (69, 84), 17, normal=Z, n=40, k=12, density=1.26)
    for v in [.22, .69]:
        stroke(edge, [(v, 0), (v, 1)], 2.67, GILT, depth=.00046, rough=.37, metal=.91)
    hoop(f, BRONZE, centre, (51.5, 66), 4.6, normal=Z, n=32, k=7)
    for side in (-1, 1):
        rail = [(68.9*cos(t), -165+83.4*sin(t), side*15.8) for t in angles(31)]
        rail[-1] = rail[0]
        f.pipe(BRASS, rail, 3.2, 6, loop=True, guide=Z)
        for i in [3, 7, 9, 13, 16, 20, 24, 28]:
            point = rail[i]
            f.bead(BRONZE, point, (5.1, 5.1, 4.4), 7, 4)
        f.pipe(BRONZE, [(0, -85, side*12, 8), (-32, -91, side*13, 5.2),
                       (-57, -117, side*13, 1.1)], steps=9, n=6)
    f.loft(BLACK, [(-93, 13, 13), (-86, 22, 17), (-69, 24, 19), (-59, 18, 17),
                  (-54, 17, 16)], 14)
    f.loft(BRONZE, [(-258, 22, 12), (-252, 25, 18), (-241, 16, 14),
                   (-234, 11, 12), (-216, 0, 0)], 12)
    for side in (-1, 1):
        f.bead(RESIN, (0, -251, 17*side), (8.2, 8.2, 3.1), 10, 5)


def shaft(f):
    ring(f)
    stem = f.loft(YEW, [(-72, 14.6, 14.6), (77, 15.2, 15.2), (146, 15.3, 15.3),
                     (287, 14.8, 14.8), (425, 14.8, 14.8), (544, 16.3, 16.3),
                     (810, 16.8, 16.8), (1050, 14.5, 14.5), (1320, 13, 13)],
                13, free="v1", density=1.26)
    for k in range(13):
        t = (k+.5)/13
        stroke(stem, [(t, .08), (t, .28)], 1.46, (76, 44, 24), depth=-.00032, opacity=.76)
        stroke(stem, [(t, .44), (t, .80)], 1.21, (78, 46, 22), depth=-.00027, opacity=.71)
    grip(f, 8, 122)
    grip(f, 410, 178)
    for base, radius in [(109, 18.7), (263, 17), (528, 18.8), (767, 19.1)]:
        clamp = f.turn((0, base, 0))
        q = clamp.loft(BLACK, [(-18, radius-3, radius-3), (-13, radius, radius),
                            (12, radius, radius), (17, radius-3, radius-3)], 12, free="v0 v1")
        filets(q, count=6, width=1.82)
        band(clamp, BRASS, 10, radius+1.6, radius+1.6, 8, n=12)
    # Binding in a long helix over the part most often braced against a wall.
    cord = [(16.6*cos(a), 554+189*t, 16.6*sin(a)) for t, a in zip(lin(65), locus(0, 8*pi, 65))]
    f.pipe(LACE, cord, 2.4, 6, guide=Y)
    for side in (-1, 1):
        f.pipe(BRASS, [(side*15.7, y, 0) for y in (134, 247)], 2.1, 6)


def press(f):
    # Sliding seal and release bar. The exposed rod on the back of the blade
    # leads up to the same point as the bright cutting edge.
    pump = f.turn((0, 990, 0))
    body = pump.loft(BLACK, [(-129, 17, 17), (-114, 21, 21), (-96, 24, 24), (-79, 25, 25),
                          (52, 25, 25), (76, 24, 24), (96, 18, 18), (106, 16, 16)],
                   16, free="v0 v1", density=1.21)
    for u in [.12, .4, .7]:
        stroke(body, [(u, .16), (u, .85)], 3.16, INK, depth=-.00113)
        stroke(body, [(u-.02, .16), (u-.02, .84)], 1.47, GILT, depth=.00032, metal=.87)
    for y in (-83, 57):
        band(pump, BRONZE, y, 28, 28, 17, 16)
        band(pump, FROST, y+11, 26, 26, 7, 16, lip=1)
    for s in (-1, 1):
        pump.pipe(BRONZE, [(s*19, -112, 0, 6), (s*37, -79, 0, 7),
                          (s*36, 58, 0, 6), (s*17, 83, 0, 5)], n=8)
        pump.bead(BRONZE, (0, -7, s*24), (11, 19, 4.8), 11, 6)
        pump.bead(RESIN, (0, -7, s*28), (6.1, 13, 3.4), 10, 5)
    stalk = f.loft(BLACK, [(1087, 17, 17), (1095, 19, 19), (1128, 20, 18),
                        (1258, 24, 19), (1311, 31, 20), (1348, 33, 23)],
                 15, free="v0 v1")
    filets(stalk, count=7)
    for k in (0, 1, 2):
        band(f, BRASS, 1109+13*k, 22, 20, 6, n=13, lip=1)
    track = f.loft(BLACK, [(1316, 27, 19), (1360, 25, 20), (1484, 21, 19),
                        (1582, 20, 17), (1647, 18, 16), (1663, 15, 14)], 14)
    for k in range(6):
        u = (k+.5)/6
        stroke(track, [(u, .07), (u, .92)], 2.4, GILT, depth=.00021, metal=.87)
    for y, r in [(1327, 32), (1358, 28), (1550, 22), (1642, 20)]:
        band(f, BRONZE, y, r, r*.79, 13, 14)
    lip = f.loft(BRONZE, [(1648, 14, 13), (1659, 18, 15), (1664, 18, 15),
                       (1676, 15, 14), (1680, 12, 12), (1678, 8, 8), (1659, 8, 8)],
               14, free="v1")
    lip.zone(VOID, v0=lip.vs[-2])
    f.loft(HONE, [(1661, 7, 7), (1683, 7, 7), (1693, 5.3, 5.3), (1720, 0, 0)], 9)


def leaf_blade(f, side, profile):
    # The fuller is shallow at the spine and hollows just before the hone.
    half = [(0, 13.7), (.097, 16.35), (.19, 15.9), (.33, 11.3),
          (.49, 9.8), (.73, 9.7), (.78, 9.8), (.81, 9.6), (.98, 1.1), (1, 0)]
    points = []
    for x, y in profile:
        thickness = mix(1, .17, smooth(y, 1592, 1719))
        x0 = side*(11.2-5.8*smooth(y, 1602, 1700))
        points.append([(mix(x0, x, t), y, w*thickness) for t, w in half])
    for face in (-1, 1):
        sheet = [[(x, y, z*face) for x, y, z in row] for row in points]
        blade = f.sheet(sheet, BLACK, density=1.51, flip=side!=face, free="u1")
        blade.zone(HONE, u0=blade.us[7], inset=True)
        blade.zone(BRONZE, u0=blade.us[1], u1=blade.us[2], h=.00049)
        stroke(blade, [(.75, 0), (.75, .93)], 2.72, EDGE, depth=-.00079, metal=.66, rough=.58)
        stroke(blade, [(.77, 0), (.77, .94)], 1.88, GILT, depth=.00037, metal=.86, rough=.44)
        r = Random(72+side*7+face)
        for k in range(5):
            pos = r.uniform(.09, .79)
            for _ in range(6):
                a = (r.uniform(.74, .97), pos+r.uniform(-.04, .04))
                score(blade, a, (.999, a[1]+r.uniform(-.041, .028)), w=r.uniform(.67, 1.8))
        for t in (.09, .24, .63):
            nail(blade, .24, t, 4.26)
        # A gilded branch is cut into the blued web on both faces.
        stroke(blade, [(.33, .047), (.52, .213), (.43, .39), (.49, .54), (.43, .721)],
               4.12, GILT, smooth=23, depth=.00021, metal=.81, rough=.34)
        for u, v, tx, ty, wide in [(.41, .14, .67, .26, 19), (.497, .26, .29, .39, 18),
                                (.43, .38, .69, .52, 18), (.49, .52, .33, .61, 12),
                                (.45, .595, .63, .694, 11)]:
            p, mid = leaf(blade.xy(u, v), blade.xy(tx, ty), wide*.001)
            blade.mark("poly", pts=p, colour=(223, 183, 97), rough=.39, metal=.75, chip=.12)
            blade.mark("line", pts=mid, width=.00196, colour=INK, depth=-.00054)
    a = [row[0] for row in points]
    f.sheet([a, [(x, y, -z) for x, y, z in a]], FROST, flip=side>0)
    for j in (0, -1):
        a = points[j]
        f.sheet([[(x, y, z), (x, y, -z)] for x, y, z in a], SABLE, flip=(j==0)!=(side>0))


def hook(f):
    root = [(195, 1227, 195, 1227, 0), (176, 1260, 194, 1255, 3),
          (153, 1290, 193, 1292, 6), (134, 1304, 193, 1330, 8),
          (111, 1315, 192, 1374, 9), (84, 1319, 189, 1404, 10),
          (60, 1313, 186, 1426, 11)]
    for face in (-1, 1):
        sheets = []
        for x, y, u, v, d in root:
            sheets.append([(mix(x, u, t), mix(y, v, t), face*d*h)
                           for t, h in [(0, 0), (.18, .73), (.32, 1), (.86, .95), (1, 0)]])
        horn = f.sheet(sheets, BLACK, flip=face<0, density=1.56, free="u0 u1")
        horn.zone(HONE, u1=.194, inset=True)
        horn.zone(FROST, u0=.89, inset=True)
        stroke(horn, [(.49, .18), (.39, .48), (.54, .91)], 2.25, GILT,
               smooth=15, depth=.00031, metal=.84)
    a = sheets[-1]
    f.sheet([[(x, y, z), (x, y, -z)] for x, y, z in a], SABLE)


def cutter(b):
    f = b.form(16)
    shaft(f)
    press(f)
    leaf_blade(f, -1, LEFT)
    leaf_blade(f, 1, RIGHT)
    hook(f)
