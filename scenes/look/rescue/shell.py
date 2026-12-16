"""Continuous drysuit cut around the Porter pivots. Dimensions in millimetres."""
from math import copysign, cos, dist, exp, sin, tau

from scenes.body.porter.loom import Cloth, origin
from .model import export

# Rectangles with gutters, bottom and top profile coordinates. The painter
# receives the same table. Place the seam down the back of each limb.
PANELS = {
    "chest": (0, 1510, 1682, 2048, 920, 1490),
    "hood": (858, 1062, 1682, 1510, 1490, 1790),
    "leg": (0, 0, 858, 1510, 0, 920),
    "sleeve": (858, 0, 1682, 1062, 922, 1450),
    "glove": (1682, 0, 2048, 324, 819, 922),
    "finger": (1682, 324, 1940, 550, 0, 100),
    "sole": (1682, 776, 2048, 1510, 0, 100),
    "tip": (1682, 550, 1940, 776, 0, 100),
}
SIZE = 2048
PAD = 9


def uv(panel, u, h):
    x, y, w, t, lo, hi = PANELS[panel]
    assert 0 <= u <= 1 and lo <= h <= hi, (panel, u, h)
    return ((x+PAD+u*(w-x-2*PAD))/SIZE,
            (y+PAD+(hi-h)/(hi-lo)*(t-y-2*PAD))/SIZE)


def ease_in(t):
    x = min(1., max(0., t))
    return x*x*(3-2*x)


def curve(v, power):
    return copysign(abs(v)**power, v)


def shape(i, n, power=1):
    a = tau*i/n
    return curve(sin(a), power), curve(cos(a), power)


def blend(a, b, t):
    return a if t <= 0 else b if t >= 1 else (a, b, t)


def window(rows, left, right, bottom, top, start):
    """Remaining shared boundary of a rectangular cutout in a tube."""
    order = [(i, bottom) for i in range(right, left, -1)]
    order += [(left, j) for j in range(bottom, top)]
    order += [(i, top) for i in range(left, right)]
    order += [(right, j) for j in range(top, bottom, -1)]
    k = order.index(start)
    return [rows[j][i] for i, j in order[k:] + order[:k]]


class Suit(Cloth):
    def __init__(self):
        super().__init__()
        self.armholes = []

    def point(self, x, y, z, bone):
        return self.stitch((x*.001, y*.001, z*.001), bone)

    def strip(self, panel, lo, hi, h0, h1, side=1, skip=()):
        n = len(lo)
        assert len(hi) == n
        for i in range(-n//2, n//2):
            if i % n in skip:
                continue
            u, v = .5+side*i/n, .5+side*(i+1)/n
            self.patch((lo[i], lo[i+1], hi[i+1], hi[i]),
                       (uv(panel, u, h0), uv(panel, v, h0), uv(panel, v, h1), uv(panel, u, h1)))

    def cap(self, ring, bone, top=False, panel="tip", dy=0):
        points = [self.points[i] for i in ring]
        n = len(points)
        x, y, z = (sum(a)/n for a in zip(*points))
        centre = self.stitch((x, y+dy*.001, z), bone)
        def tex(i):
            u, v = shape(i, n, .7)
            return uv(panel, .5+.48*u, 50+48*v)
        for k in range(n):
            i, j = k, (k+1)%n
            if not top:
                i, j = j, i
            self.patch((ring[i], ring[j], centre), (tex(i), tex(j), uv(panel, .5, 50)))


def torso(s):
    # Height, transverse and sagittal radii, forward bias. The lower zip
    # cover and rolled neck seal are part of the continuous outer shell.
    cuts = [
        (920, 192, 119, -9), (936, 196, 123, -9), (955, 195, 126, -9),
        (965, 197, 125, -8), (970, 192, 120, -8), (981, 186, 121, -5),
        (988, 187, 124, -5), (996, 178, 116, -5), (1012, 176, 115, -3),
        (1037, 177, 115, -3), (1043, 184, 120, -3), (1054, 187, 121, -3),
        (1065, 181, 118, 0), (1075, 182, 121, 0), (1086, 175, 118, 0),
        (1108, 174, 116, 0), (1136, 178, 117, 0), (1160, 180, 118, -1),
        (1195, 183, 118, -2), (1260, 189, 119, -2),
        (1302, 195, 120, -3), (1345, 199, 123, -3),
        (1387, 194, 118, -3), (1436, 179, 105, -2), (1452, 157, 97, 0),
        (1460, 126, 89, 0), (1466, 119, 89, 0), (1473, 117, 93, -3),
        (1479, 111, 94, -4), (1490, 113, 97, -5),
    ]
    n = 32
    bottom, top = [next(j for j, p in enumerate(cuts) if p[0] == h) for h in (1260, 1436)]
    openings = [(5, 11), (21, 27)]
    rows = []
    for j, (y, rx, rz, z) in enumerate(cuts):
        bone = blend(2, 0, (y-1002)/113)
        row = []
        for i in range(n):
            if bottom < j < top and any(a < i < b for a, b in openings):
                row.append(None)
                continue
            a = tau*i/n
            u, v = shape(i, n, .84)
            strength = 1 if y < 1110 and not 992 <= y <= 1041 else .27
            fold = strength*(2.5*sin(7*a+.047*y)+2.1*cos(5*a-.083*y))
            dy = strength*(5*sin(4*a+.011*y)+3*cos(6*a-.019*y))
            if y > 1450:
                dy += (y-1450)*(.33-.42*v)
            row.append(s.point(u*(rx+fold), y+dy, z+v*(rz+fold), bone))
        if j:
            skip = {i for a, b in openings for i in range(a, b)} if bottom < j <= top else ()
            s.strip("chest", rows[-1], row, cuts[j-1][0], y, skip=skip)
        rows.append(row)
    for side, (a, b) in zip((1, -1), openings):
        hole = window(rows, a, b, bottom, top, (a if side > 0 else b, (bottom+top)//2))
        sleeve(s, side, hole)
    # Share a saddle between the two leg openings. Each stitch is a
    # single weighted vertex even at a cut through the texture.
    h = rows[0]
    saddle = [s.point(0, 862+round(.0035*z*z), z-4, 2) for z in (86, 62, 33, 0, -33, -62, -86)]
    left = [h[0], *saddle, *h[16:]]
    right = [*h[:17], *reversed(saddle)]
    leg(s, -1, left[-2:]+left[:-2])
    leg(s, 1, right[2:]+right[:2])
    hood(s, rows[-1])
    relax(s)


def relax(s):
    """Round the shoulder cap and the three-way saddle transition."""
    neighbours = {}
    for i, (x, y, z) in enumerate(s.points):
        if .57 < y < .902 and abs(x) < .209 and z < 0:
            # Taper the underside of each thigh from the seat into the
            # hollow behind the knee. Fit the loaded face of the rig.
            taper = ease_in((y-.57)/.135)*ease_in((.902-y)/.104)
            z += .0345*min(1., -z/.100)**1.35*taper
            s.points[i] = x, y, round(z, 7)
        if abs(x) > .196 and y > .7:
            # Taper the outer shoulder towards the harness and soften
            # the square slope at rest. The loaded arm remains free.
            fullness = max(0., min(1., (y-.88)/.48))
            ease = abs(x)-.196
            x -= copysign(ease*(.061+.088*fullness), x)
            y -= .112*ease*fullness**3
            s.points[i] = round(x, 7), round(y, 7), z
        if abs(x) > .134 and 1.155 < y < 1.46 or .820 < y < .956 and abs(x) < .202:
            neighbours[i] = set()
    for ids, _ in s.faces:
        for i in ids:
            if i in neighbours:
                neighbours[i].update(ids)
    for _ in range(3):
        before = s.points[:]
        for i, near in neighbours.items():
            p = before[i]
            means = [sum(a)/len(near) for a in zip(*(before[j] for j in sorted(near)))]
            s.points[i] = tuple(round(.65*x+.35*y, 7) for x, y in zip(p, means))

    # A compressed underarm seam can have sub-millimetre edges. Let
    # their influence follow their actual length after rounding. Cap the
    # share of any one long stitch across the rectangular sleeve opening.
    for side, arm, rings in s.armholes:
        for i, meridian in enumerate(zip(*rings)):
            q = side*shape(i, 20, .935)[0]
            if q >= 0:
                continue
            lengths = [min(.00425, dist(s.points[a], s.points[b])) for a, b in zip(meridian, meridian[1:])]
            span = sum(lengths)
            travelled = 0
            for j, edge in zip(meridian[1:-1], lengths):
                travelled += edge
                _, weights = s.blends[j]
                alpha = weights[1]+(travelled/span-weights[1])*min(1, -q*1.35)
                s.blends[j] = ((0, arm, 0, 0), (1-alpha, alpha, 0., 0.))


def hood(s, prev):
    # A high storm flap over the lower face, a balaclava, then the
    # padded skull under the independently modelled composite shell.
    h = 1490
    for y, rx, rz, z, rake, weight in [
            (1495, 111, 99, -4, 17, .08), (1504, 113, 101, -5, 22, .14),
            (1510, 110, 97, -6, 21, .22), (1516, 111, 95, -6, 20, .31),
            (1520, 106, 92, -6, 19, .40), (1524, 85, 82, 2, 14, .50),
            (1529, 80, 84, 6, 10, .69), (1537, 82, 91, 13, 6, .86),
            (1545, 84, 99, 14, 4, .94), (1555, 86, 103, 14, 2, 1),
            (1561, 84, 104, 13, 2, 1), (1568, 87, 107, 12, 0, 1),
            (1576, 88, 106, 12, 0, 1), (1587, 90, 106, 11, 0, 1),
            (1598, 92, 109, 11, 0, 1), (1609, 96, 111, 10, 0, 1),
            (1633, 97, 110, 8, 0, 1), (1660, 95, 110, 6, 0, 1),
            (1690, 94, 109, 6, 0, 1), (1720, 86, 101, 4, 0, 1),
            (1750, 76, 80, 4, 0, 1), (1776, 55, 60, 2, 0, 1),
            (1790, 19, 20, 2, 0, 1)]:
        row = []
        for i in range(32):
            a = tau*i/32
            u, v = shape(i, 32, .95)
            fold = (1.7*sin(a*5+y*.087)+1.4*cos(a*3-y*.139)) if y < 1590 else .2
            lift = (1-v)*rake + max(0, v)**7 * max(0, 1-abs(y-1590)/33)*15
            nose = max(0, v)**10 * max(0, 1-abs(y-1598)/43)*17
            row.append(s.point((rx+fold)*u, y+lift+fold, z+(rz+fold)*v+nose, blend(0, 1, weight)))
        s.strip("hood", prev, row, h, y)
        prev, h = row, y
    s.cap(prev, 1, True)


def leg(s, side, prev):
    base = 3 if side < 0 else 8
    hip = abs(origin(base)[0])*1000
    h = 920
    # One row at a time down the trousers. Bias the cloth forward over
    # the kneecap and back over the calf. Leave room inside the stride.
    for y, x, z, rx, rz in [
            (907, 94, -6, 90, 115), (895, 95, -6, 90, 115),
            (884, 95, -5, 91, 116), (874, 96, -4, 91, 116), (863, 96, -3, 92, 115), (852, 96, -2, 92, 114),
            (842, 97, -2, 93, 112), (833, 97, -1, 94, 111), (825, 96, -1, 93, 110), (817, 96, -2, 92, 109),
            (805, 97, 0, 94, 108), (797, 97, 0, 91, 106),
            (789, 98, 1, 90, 104), (782, 98, 1, 89, 103), (772, 99, 1, 90, 104), (762, 99, 2, 91, 104),
            (753, 100, 3, 88, 104), (735, 101, 5, 90, 103),
            (727, 102, 5, 90, 100), (717, 101, 6, 87, 100),
            (697, 102, 6, 89, 100), (681, 102, 6, 87, 98),
            (652, 103, 7, 86, 97), (623, 104, 10, 80, 96),
            (606, 104, 8, 80, 96), (594, 105, 9, 76, 91),
            (581, 105, 9, 78, 93), (568, 105, 10, 78, 92),
            (553, 105, 12, 75, 88), (540, 106, 14, 77, 89),
            (523, 107, 14, 75, 88), (506, 108, 16, 75, 90),
            (487, 108, 15, 75, 89), (469, 108, 14, 75, 89),
            (451, 108, 12, 73, 86), (439, 108, 9, 75, 84),
            (429, 108, 8, 72, 81), (419, 107, 7, 75, 80),
            (403, 107, 5, 75, 81), (389, 107, 2, 73, 79),
            (369, 107, -4, 73, 80), (355, 107, -8, 73, 81),
            (341, 108, -10, 74, 81), (329, 108, -11, 76, 83),
            (311, 108, -11, 74, 81), (304, 108, -10, 72, 79),
            (295, 108, -10, 73, 80), (280, 108, -9, 70, 76),
            (267, 108, -8, 72, 77), (255, 108, -7, 71, 76),
            (246, 108, -6, 70, 75), (240, 108, -6, 72, 76),
            (232, 108, -6, 67, 74), (226, 108, -5, 64, 69),
            (218, 108, -5, 64, 69), (214, 108, -5, 66, 72),
            (204, 108, -5, 65, 72), (200, 108, -5, 61, 69),
            (186, 108, -5, 59, 68), (166, 108, -4, 59, 67),
            (150, 108, -3, 58, 68), (139, 108, -3, 57, 68),
            (129, 108, -2, 58, 70), (121, 108, -1, 58, 71),
            (111, 108, 0, 59, 77), (101, 108, 0, 61, 81),
            (91, 108, 2, 62, 89), (83, 108, 6, 63, 96),
            (78, 108, 8, 65, 108), (71, 108, 9, 67, 123),
            (64, 108, 8, 68, 128), (56, 108, 5, 69, 135),
            (46, 108, 3, 70, 138), (37, 108, 0, 70, 141),
            (32, 108, 0, 72, 143), (28, 108, 0, 72, 143),
            (25, 108, 0, 70, 141), (21, 108, 0, 72, 143),
            (12, 108, 0, 72, 143), (6, 108, 0, 71, 141),
            (0, 108, 0, 71, 141)]:
        if y >= 625:
            bone = blend(2, base, (920-y)/167)
        elif y >= 221:
            bone = blend(base, base+1, (587-y)/195)
        else:
            bone = blend(base+1, base+2, (157-y)/102)
        row = []
        for i in range(24):
            u, v = shape(i, 24, .69 if y < 80 else .90)
            a = side*tau*i/24
            if y > 227:
                compress = min(1., (y-227)/23, (920-y)/32)
                knee = exp(-((y-490)/80)**2)
                amp = compress*(1.08-.75*max(v, 0)*knee)
                fold = amp*(2.7*sin(6*a+y*.039)+2.5*cos(3*a-y*.076+side)
                            +1.4*cos(8*a+y*.065)+2.3*sin(2*a+.118*y+2*sin(3*a)))
                dy = amp*(9*sin(2*a+.021*y)+5*cos(3*a+.011*y+side)+2*sin(4*a))
                # Raise the saddle smoothly into a human crotch.
                inside = max(0, -u*side)**2
                dy *= 1-.95*inside*max(0, (y-765)/110)
                dy -= max(0, (y-807)*.52)*inside
                fold *= 1-.9*inside
                zz = z+v*(rz+fold)
                xx = side*max(4, x+side*u*(rx+fold))
            else:
                # A cut heel, narrow instep and wider toe. Only the
                # shallow rocker curves away from the contact plane.
                toe = max(v, 0)
                dy = 0
                if y <= 46:
                    dy = (3.4*toe**7 + 2.4*max(0, -v)**9)*min(1, (46-y)/20)
                    if y <= 6:
                        dy += (6 if i in (3, 5, 8, 10, 14, 17, 20) else 0)
                if 68 < y < 125:
                    dy -= 13*toe**3*min(1, (125-y)/16, (y-68)/12)
                xx = side*hip+u*rx*(1-.12*max(-v, 0)-.05*exp(-((v+.2)/.4)**2))
                zz = z+v*rz
            row.append(s.point(xx, y+dy, zz, bone))
        s.strip("leg", row, prev, y, h, side)
        prev, h = row, y
    s.cap(prev, base+2, panel="sole", dy=1)


def sleeve(s, side, prev):
    opening = prev
    upper = 6 if side < 0 else 11
    h = 1450
    # The first loops follow the armhole, then flatten as they descend.
    profile = [
            (1438, 193, 7, 85, 100, .04), (1424, 202, 15, 93, 117, .11), (1407, 218, 29, 98, 123, .24),
            (1393, 235, 47, 99, 124, .41), (1380, 250, 61, 100, 121, .59),
            (1368, 258, 69, 102, 116, .73), (1354, 263, 73, 102, 111, .84),
            (1340, 267, 76, 99, 103, .93), (1325, 269, 77, 96, 94, 1),
            (1310, 270, 77, 94, 83, 1), (1290, 272, 78, 93, 69, 1),
            (1269, 273, 78, 91, 55, 1), (1257, 273, 79, 91, 49, 1),
            (1242, 274, 77, 89, 41, 1), (1232, 274, 77, 90, 36, 1),
            (1220, 274, 78, 89, 30, 1), (1205, 274, 76, 86, 25, 1),
            (1192, 275, 76, 86, 20, 1), (1180, 276, 74, 84, 14, 1),
            (1170, 276, 75, 83, 10, 1), (1158, 277, 74, 83, 6, 1),
            (1146, 278, 73, 84, 2, 1), (1135, 280, 72, 82, 0, 1),
            (1123, 281, 71, 81, 0, 1), (1111, 282, 70, 80, 0, 1),
            (1099, 283, 71, 81, 0, 1), (1087, 285, 71, 82, 0, 1),
            (1074, 286, 73, 84, 0, 1), (1060, 287, 72, 82, 0, 1),
            (1049, 287, 73, 82, 0, 1), (1039, 287, 70, 80, 0, 1),
            (1026, 287, 70, 79, 0, 1), (1006, 288, 68, 74, 0, 1),
            (994, 289, 65, 72, 0, 1), (980, 290, 66, 72, 0, 1),
            (966, 290, 62, 69, 0, 1), (956, 290, 62, 68, 0, 1),
            (948, 290, 58, 65, 0, 1), (944, 290, 54, 60, 0, 1),
            (934, 290, 55, 60, 0, 1), (925, 290, 52, 59, 0, 1),
            (922, 290, 48, 55, 0, 1)]
    # Keep progressively more of the armpit on the chest until the
    # ring drops below the shoulder. A narrow blend wrinkles on a wave.
    levels = []
    for lower in profile:
        if levels and lower[0] >= 1170 and levels[-1][0]-lower[0] >= 12:
            levels.append(tuple(.5*(a+b) for a, b in zip(levels[-1], lower)))
        levels.append(lower)
    armhole = [opening]
    for y, x, width, depth, rake, w in levels:
        row = []
        for i in range(20):
            u, v = shape(i, 20, .935)
            q = side*u
            a = side*tau*i/20
            amp = min(1., (1450-y)/130, max(0, (y-946)/20))
            fold = amp*(3.3*sin(4*a+.052*y+side)+2.1*cos(6*a-.081*y)
                        +1.9*sin(2*a+.151*y+2.2*sin(2*a)))
            crease = amp*(4.4*cos(3*a+y*.044)+5*sin(2*a-.018*y+side))
            # Let the cloth angle across each profile ring while the
            # texture follows that ring at a constant panel height.
            outer = y-max(0, y-1150)**1.11*.195+rake+8*min(1, max(0, (y-1170)/157))
            inner = y-rake if y < 1170 else 1260-(1450-y)*.36
            yy = (outer+inner)*.5+q*(outer-inner)*.5+crease*min(1., .17+max(0, 1190-y)/54+.85*(q+1))
            xx = side*x+u*(width+fold)
            share = min(1., (1450-y)/262)
            alpha = share+(w-share)*max(0, q)**2*.81
            zz = v*(depth+fold)+max(0, 1100-y)*.036
            if y >= 1368:
                # Match the rectangular top and bottom corners of the
                # opening before transitioning to a round section.
                damp = ((y-1368)/80)**2
                a0, b0, c0 = s.points[opening[i]]
                yy += damp*(b0*1000-yy)
                zz += damp*(c0*1000-zz)
            bone = blend(0, upper, alpha) if y > 1188 else blend(upper, upper+1, (1180-y)/152)
            row.append(s.point(xx, yy, zz, bone))
        if y >= 1186:
            armhole.append(row)
        s.strip("sleeve", row, prev, y, h, side)
        prev, h = row, y
    s.armholes.append((side, upper, armhole))
    glove(s, side, upper+1, prev)


def glove(s, side, bone, prev):
    # Two cutouts per hand. The first is a thumb gusset. Three shared
    # webs divide the second opening into four individual fingers.
    h = 922
    start, stop = (17, 19) if side > 0 else (1, 3)
    rows = []
    for y, x, z, rx, rz in [
            (917, 290, 7, 47, 56), (910, 290, 8, 43, 53), (905, 291, 9, 43, 50),
            (898, 293, 10, 38, 48), (889, 295, 11, 39, 51), (880, 295, 12, 38, 53),
            (866, 295, 13, 36, 55), (851, 293, 13, 33, 56), (842, 293, 13, 32, 55),
            (834, 292, 12, 31, 54), (826, 291, 11, 28, 53), (819, 289, 10, 24, 49)]:
        row = []
        for i in range(20):
            if y == 866 and i == start+1:
                row.append(None)
                continue
            u, v = shape(i, 20, .86)
            if 1 <= i <= 9:
                a, b = 1, 1-(i-1)/4
            elif 11 <= i <= 19:
                a, b = -1, (i-15)/4
            else:
                a, b = 0, 1 if i == 0 else -1
            r = max(0, (851-y)/32)
            dx = rx*(u*(1-r)+r*a*(.93-.29*b*b))
            dz = rz*(v*(1-r)+r*b)
            row.append(s.point(side*x+dx, y+6*r*b*b+1.6*v, z+dz, bone))
        s.strip("glove", row, prev, y, h, side, range(start, stop) if y in (851, 866) else ())
        rows.append(row)
        prev, h = row, y
    thumb = window(rows[::-1], start, stop, 4, 6, (19 if side > 0 else 1, 5))
    for k, (x, y, z, r) in enumerate([
            (267, 863, 60, 19), (262, 855, 62, 18), (258, 848, 63, 16),
            (254, 839, 62, 15), (251, 833, 59, 14), (250, 828, 55, 13),
            (250, 824, 50, 11), (251, 822, 46, 7)]):
        row = []
        for i in range(8):
            u, v = shape(i, 8)
            row.append(s.point(side*x+u*r, y-side*u*r*.54-v*r*.33, z+v*r, bone))
        s.strip("finger", row, thumb, 87-12*k, 99-12*k, side)
        thumb = row
    s.cap(thumb, bone)
    webs = [prev[0]]
    for i, z in enumerate((24.5, 0, -24.5)):
        webs.append(s.point(289*side, 819+2*(i != 1), 10+z, bone))
    webs.append(prev[10])
    for k, length in enumerate((66, 72, 67, 56)):
        h = 100
        f = [webs[k], *prev[1+2*k:4+2*k], webs[k+1], *prev[17-2*k:20-2*k]]
        z = 10+(1.5-k)*24.5
        for a, b, r in [(0, .13, 12), (.04, .27, 12.1), (.12, .43, 11.6),
                        (.24, .54, 11.3), (.39, .66, 11.8), (.58, .77, 11.1),
                        (.80, .85, 10.1), (.93, .884, 8.6), (1., .90, 5.5)]:
            row = []
            for i in range(8):
                u, v = shape(i, 8, .83)
                dx = side*(290-a*(33+3*k))+u*r*(1.33-.56*b)
                dy = 819+3*(k in (0, 3))-b*length-side*u*r*.86*a
                row.append(s.point(dx, dy, z+r*v, bone))
            s.strip("finger", row, f, round(100-b*100), h, side)
            h, f = round(100-b*100), row
        s.cap(f, bone)


def cut(out):
    suit = Suit()
    torso(suit)
    data, indices = suit.vertex_data()
    export(out, "watch", "Waterproof immersion suit, high collar, separate glove fingers and lugged boots",
           "cloth", data, indices)
    return suit
