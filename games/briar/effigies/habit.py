"""Kneeling silhouettes pressed in beeswax, from a pooled hem to three coifs."""
from math import cos, exp, pi, sin

from atelier.cut import X, Y, Z, add, angles, arc, lin, locus, mix, mul, rx, rz, smooth, spline
from .tallow import (AGED, BRASS, CREAM, DARK, HONEY, OCHRE, SKIN, TALLOW, THICK, THREAD, WET,
                     aged, icicle, overflow, rivulet, run)


def press(form, mat, sections, count, shape, *, density=1., caps=False):
    """A closed cross section. The wax seam travels down the centre back."""
    rows = []
    for y, w, d, z in sections:
        rows.append([shape(a, y, w, d, z) for a in angles(count)])
    chart = form.sheet(rows, mat, wrap=True, density=density)
    if caps:
        for row, flip in [(rows[0], True), (rows[-1], False)]:
            form.part.fan([mul(form.at(p), .001) for p in row[:-1]], mat, flip=flip, density=.37)
    return chart


# The knees part under the lower bell. On the way down into the melted pool
# the channels grow broader and the high points sink into one another.
GOWN = [(816, 363, 422, -18), (827, 424, 460, -24), (841, 437, 469, -24),
        (862, 413, 448, -24), (899, 377, 421, -22), (936, 360, 419, -18),
        (981, 349, 407, -12), (1015, 335, 393, -16), (1044, 321, 367, -14),
        (1071, 313, 315, -13), (1102, 297, 284, -23), (1125, 286, 263, -24),
        (1160, 266, 228, -28), (1200, 242, 191, -43), (1247, 219, 175, -48),
        (1290, 203, 165, -49), (1341, 188, 151, -44), (1390, 176, 142, -38),
        (1428, 173, 135, -30), (1469, 181, 133, -25), (1510, 189, 142, -22),
        (1545, 193, 159, -13), (1580, 203, 160, -8), (1629, 206, 145, -13),
        (1667, 197, 117, -14), (1696, 141, 98, 1), (1716, 92, 82, 12),
        (1736, 78, 70, 19)]


def trunk(cast):
    i = cast.index
    return ((0, 1624, -4), (23, 1586, 8), (-34, 1536, 61))[i]


def silhouette(cast):
    form = cast.wax
    i = cast.index
    shoulder, height, forward = trunk(cast)
    phase = (1.81, .97, .35)[i]

    def channel(a, y, w, d, z):
        power = smooth(y, 1150, 1624)
        hand = 1 if a > 0 else -1
        g = y*.0073+phase
        lower = smooth(y, 1330, 849)
        knee = exp(-((y-1002)/137)**2)
        line = a+.051*sin(2*g)*lower+.033*sin(.012*y+phase+2*a)
        u = line*(12 if i!=1 else 11)
        fall = (.63*cos(u)+.28*sin(2*u+.73)+.16*cos(3*u+g*.6))
        fall += .35*cos(5*line+g)+.23*sin(7*line-1.6*g)
        amplitude = (12+25*lower+4.1*sin(g))*fall*(1-.89*smooth(y, 1604, 1722))
        ridge = (exp(-((abs(a)-.45)/.33)**2)-1.31*exp(-(a/.227)**2))*knee
        belly = exp(-((y-1272)/157)**2)*exp(-(a/.64)**2)
        flare = 19*lower*sin(3*a+.26*g)
        tucked = smooth(y, 1431, 1547)
        x = (w+amplitude+flare-15*tucked)*sin(a)+shoulder*power
        z += (d+amplitude+flare-29*tucked)*cos(a)+forward*power+ridge*(67+hand*8)+16*belly
        y += (height-1624)*power+24*ridge+6.6*lower*sin(5*a+phase)
        y -= 13*exp(-((y-1538)/141)**2)*cos(3*a)
        return x, y, z

    mat = (TALLOW, THICK, AGED)[i]
    gown = press(form, mat, arc(GOWN, 39), 96, channel, density=.94, caps=True)
    aged(gown, 81+i, strength=1.04)
    # The long front orphrey is impressed at casting. Its gilt is gone at
    # ankle height except in tiny sheltered bosses.
    for side in (-1, 1):
        for k in range(3):
            s = .5+side*(.056+.006*k)
            run(gown, [gown.xy(s, t) for t in (0, 1)], .0048 if k!=1 else .0021,
                (147, 92, 35), depth=.0014 if k!=1 else -.0014, opacity=.62, rough=.47)
        for k in range(7):
            a = .5+side*.031
            v = .17+.088*k
            run(gown, [gown.xy(.5, v), gown.xy(a, v+.027), gown.xy(a+side*.009, v+.056)],
                .0039, (161, 98, 41), depth=-.0013, opacity=.56, taper=.011)
            u, v = gown.xy(a, v+.027)
            gown.mark("rivet", x=u, y=v, r=.0061, colour=(218, 159, 72), metal=.72,
                      rough=.37, seat=1.46, h=.0029)
    for k, j in enumerate([1, 4]):
        pts = [form.place(gown, u, gown.vs[j], 1.2)[0] for u in gown.us]
        pts[-1] = pts[0]
        form.pipe(THICK if k else CREAM, pts, 4.5-k, 5, guide=Y, loop=True)
    for u, v, h, r in [(.32, .54, .24, 7), (.41, .8, .29, 5), (.69, .7, .26, 6), (.56, .47, .29, 5.5),
                    (.23, .55, .18, 9), (.17, .61, .27, 12), (.75, .49, .21, 5), (.91, .39, .2, 9)]:
        rivulet(form, gown, u, v, h, r, mat=CREAM if u<.66 else TALLOW)
    # Several pours have carried the gilding down over the mould marks.
    for j, (u, v, length, width) in enumerate([(.61, .67, .24, 89), (.41, .44, .19, 80),
                                            (.76, .53, .27, 112), (.17, .47, .21, 105)]):
        overflow(form, gown, u+.013*i, v, length, width, i*5+j, mat=SKIN)
    # A neck cast in the same pour as the shoulders. The turn of each
    # throat follows the individual weight of its hood.
    q = cast.guest.eyes
    neck = [(height+8, 92, 89, shoulder, forward),
            (height+58, 84, 89, shoulder, forward+9),
            (q[1]-125, 68, 78, mix(q[0], shoulder, .4), q[2]-27),
            (q[1]-77, 64, 77, q[0], q[2]-15),
            (q[1]-46, 60, 69, q[0], q[2]-11)]
    chart = form.loft(SKIN, neck, 24)
    aged(chart, 216+i)
    for side in [-1, 1]:
        tendon = [(q[0]+side*56, q[1]-62, q[2]+2, 3.8),
                (q[0]+side*42, q[1]-117, q[2]+35, 6.1),
                (shoulder+side*25, height+54, forward+82, 7.8),
                (shoulder+side*12, height+19, forward+93, 2.1)]
        form.pipe(SKIN, tendon, n=7, steps=9)


def folds(cast):
    """Three separate layers gather at the breast. The outer plane is a
    continuous pour over the shoulders, the low point melting in a long V.
    """
    form = cast.wax
    i = cast.index
    x, h, z = trunk(cast)
    def mantle(a, y, w, d, centre):
        b = smooth(y, -74, 103)
        relief = 9*cos(15*a+.013*y)+6*sin(7*a-.018*y)+4*sin(19*a+.021*y)
        fall = (1-b)*(.43+.61*exp(-(a/.47)**2))
        weight = sin(6*a-.74)+.59*cos(9*a+.64)
        front = cos(a)
        tuck = smooth(y, -66, 12)*(1-k)
        w -= 19*tuck
        d -= 22*tuck
        return (x+sin(a)*(w+relief), h+y-fall*(64+27*weight)-14*front,
                z+centre+front*(d+relief+9*fall)+b*17)
    for k in (0, 1):
        if k==0:
            sections = [(-83, 233, 163, -2), (-74, 254, 175, -2), (-59, 255, 177, 1),
                        (-26, 245, 171, 2), (5, 236, 158, 4), (32, 225, 137, 6),
                        (62, 183, 123, 12), (91, 128, 112, 16), (113, 91, 92, 22)]
        else:
            sections = [(-26, 238, 168, 3), (-21, 251, 178, 4), (-7, 253, 176, 4),
                        (18, 233, 153, 4), (43, 207, 139, 8), (71, 174, 128, 14),
                        (94, 134, 115, 22), (111, 106, 108, 27), (140, 76, 88, 31)]
        mat = [(AGED, SKIN), (TALLOW, CREAM), (THICK, TALLOW)][i][k]
        chart = press(form, mat, sections, 64, mantle, density=1.12)
        aged(chart, 318+2*i+k, scorched=True, strength=.9)
        v = chart.vs[1]
        run(chart, [chart.xy(0, v+.032), chart.xy(1, v+.032)], .009, (141, 89, 39),
            rough=.54, opacity=.42, depth=-.00137)
        points = [form.place(chart, u, v, 1.3)[0] for u in chart.us]
        points[-1] = points[0]
        form.pipe(BRASS if k else THICK, points, 3.2 if k else 5.1, 6, loop=True, guide=Y)
        for j in [7, 21, 30, 38, 47, 54]:
            p = points[j+k]
            icicle(form, p, 21+((j*7)%41), 3+(j%3), lean=(0, 2.2), mat=SKIN)
        if k:
            for j, u in enumerate((.309, .459, .595, .749)):
                overflow(form, chart, u, .72, .44, 71, 563+j+3*i, mat=CREAM, count=3)
    # A heavy seal covers the place where the two moulds meet.
    q = (x, h-107, z+199)
    boss = form.turn(q, rx(pi*.5))
    boss.loft(BRASS, [(-16, 28, 33), (-7, 32, 37), (1, 29, 34), (3, 24, 29)], 21, caps="lh")
    boss.bead(THICK, (0, 3, 0), (23, 11, 28), 16, 7)
    for side in [-1, 1]:
        boss.pipe(THREAD, [(0, 13, 13, 1.1), (side*8, 13, 9, 2.2), (side*12, 12, 1, 1.9),
                           (side*4, 11, -11, .7)], n=5, steps=8)
    boss.pipe(THREAD, [(0, 13, 17, 1.7), (0, 14, -11, 1.7), (5, 13, -16, .6)], n=5)
    return chart


# Across the mouth of each hood, from the highest central fold to the shoulder.
OPENING = (
    [(0, 212, 87), (48, 166, 81), (92, 101, 88), (104, 43, 92), (96, -18, 99),
     (106, -85, 123), (145, -151, 97), (159, -207, 92), (204, -252, 54)],
    [(0, 116, 14), (51, 113, 7), (84, 91, 3), (105, 36, -9), (106, -10, -22),
     (124, -70, -27), (134, -119, 12), (163, -187, 27), (195, -247, 43)],
    [(0, 162, 136), (63, 139, 145), (114, 87, 134), (141, 19, 116), (145, -65, 113),
     (149, -112, 128), (169, -146, 115), (202, -192, 72), (219, -256, 14)],
)


def coif(cast):
    i = cast.index
    form = cast.wax.turn(cast.guest.eyes, cast.guest.basis)
    profile = OPENING[i]
    def cloth(u, v, inner):
        side = -1 if u<0 else 1
        k = abs(u)
        x, y, z = spline(profile, k)
        angle = v*pi/2
        upper = smooth(k, .54, .05)
        lower = smooth(k, .54, 1)
        # Side folds narrow toward the central seam in the back.
        ridge = (9.5*cos(24*u+v*1.3)+4.8*sin(41*u-v*3.1))*sin(pi*v)
        taper = .026+.974*cos(angle)
        depth = sin(angle)
        f = 1 if inner else 0
        x = side*(x*(1+.12*sin(pi*v))+(ridge*.76-9*f)*min(1, k*5))*taper
        y += upper*mix(0, 141-profile[0][1], v)+ridge-8*f*upper
        y += (side*6.9*sin(6*k+v)+4*cos(11*u))*taper
        y -= lower*(22+23*sin(14*v+3*k*side))*taper
        z = z*(1-v)-(152+34*k)*depth+(1-upper)*sin(v*6)*4+f*(12*v-3)
        return x, y, z
    us, vs = locus(-1, 1, 49), lin(15)
    for inner in [False, True]:
        rows = [[cloth(u, v, inner) for u in us] for v in vs]
        mat = (DARK, OCHRE, DARK)[i] if inner else (CREAM, AGED, TALLOW)[i]
        chart = form.sheet(rows, mat, flip=inner, density=.72 if inner else 1.24)
        if inner:
            continue
        aged(chart, 68+i, strength=1.06, scorched=True)
        for t in (.038, .086):
            run(chart, [chart.xy(0, t), chart.xy(1, t)], .004, (146, 95, 34), opacity=.63, depth=-.0012)
        # A compressed bead closes the two halves of the back seam.
        seam = [cloth(u, 1, False) for u in us[:19:2]+[0]]
        form.pipe(AGED, [(0, y, z, 8.2 if y<100 else 5.3) for _, y, z in seam], n=6, guide=X)
        p0 = [cloth(u, 0, False) for u in us]
        form.pipe((TALLOW, THICK, AGED)[i], p0, 9.3, 9, guide=Z, caps="lh")
        cord = [add(p, (0, 0, 8.2)) for p in p0]
        form.pipe(BRASS, cord, 2.34, 6, guide=Z, caps="lh")
        for j in [3, 9, 13, 16, 30, 36, 39, 42]:
            p = p0[j]
            length = (18+((j*13)%43))*(.6 if i==1 else 1)
            icicle(form, add(p, (0, -2, 3.5)), length, 3.4+(j%3),
                   lean=(0, 4.2), mat=SKIN if j%2 else WET)
        for j in range(4, len(us)-4, 4):
            q = add(cord[j], (0, 0, 2))
            form.bead(THREAD, q, (3.7, 4.8, 2.8), 7, 4)
        for j in (0, len(us)-1):
            form.pipe(TALLOW, [row[j] for row in rows], 8.4, 6, guide=X)


def wimple(cast):
    i = cast.index
    form = cast.wax.turn(cast.guest.eyes, cast.guest.basis)
    # Snug cap behind the forehead. Maud's is rolled high, exposing the
    # scar where one would expect an ear.
    bottom = 39 if i==1 else 36
    rings = [(bottom, 84, 96, 0, -2), (bottom+9, 88, 98, 0, -2), (63, 83, 94, 0, -7),
             (83, 73, 81, 0, -8), (102, 51, 59, 0, -13), (114, 17, 21, 0, -15), (116, 0, 0, 0, -15)]
    def rib(p, a, t):
        x, y, z = p
        d = 2.2*sin(24*a+2.67*t)*sin(pi*t)
        low = 1-t
        return x+d*sin(a), y-low*(17+17*cos(a))+4.6*sin(a*4)*low, z-d*cos(a)
    chart = form.loft((AGED, TALLOW, THICK)[i], rings, 48, warp=rib)
    aged(chart, 28+i, density=1.41)
    for y in [0, .10]:
        form.trim(chart, BRASS if y else TALLOW, v=y, r=4 if y else 5, n=6, samples=37)
    for side in (-1, 1):
        if i==1:
            start = [(side*5, 61, 81, 3), (side*34, 57, 76, 12), (side*59, 53, 56, 16),
                     (side*76, 34, 21, 12), (side*71, 12, -7, 4)]
        else:
            start = [(side*5, 63, 79, 6), (side*34, 59, 73, 13), (side*58, 50, 53, 21), (side*73, 10, 37, 21),
                     (side*76, -27, 33, 18), (side*78, -73, 40, 25),
                     (side*90, -109, 53, 24), (side*82, -148, 46, 19), (side*97, -189, 41, 7)]
        path = arc(start, 12 if i==1 else 23)
        form.pipe((DARK, AGED, OCHRE)[i], path, n=9)
        for j in range(3):
            p = []
            for k, (x, y, z, r) in enumerate(path):
                a = j*.93-.8+.42*sin(.87*k+.31*j)
                p.append((x+side*.86*r*sin(a), y, z+.84*r*cos(a), r*(.18+.032*j)))
            form.pipe((THICK, AGED, DARK)[j], p, n=5)
        if i!=1:
            for j in (12, 16, 19):
                x, y, z, r = path[j]
                q = form.turn((x, y, z), rz(.22*side))
                q.loft(BRASS, [(-5, r*1.12, r*1.12), (0, r*1.22, r*1.22), (5, r*1.12, r*1.12)], 11)


def torque(cast, collar):
    """The neck ring takes up the seam as the head tips over its breast."""
    form = cast.wax
    for v in (.743, .803):
        form.trim(collar, BRASS if v<.8 else CREAM, v=v, r=3.4, lift=1.2, n=6)
    for side in (-1, 1):
        wire = []
        for t in lin(18):
            u, v = .5+side*.12*t, .264+.426*t
            p, n = form.place(collar, u, v, 6.6)
            wire.append(p)
        form.pipe(BRASS, wire, 3.8, n=6)
        for k in (3, 6, 9, 12, 15):
            form.bead(THREAD, wire[k], (6.6, 6.5, 5.6), 7, 4)
    form.bead(BRASS, wire[0], (14, 18, 8), 12, 7)
    form.bead(HONEY, add(wire[0], (0, 0, 6)), (9.7, 13, 6), 10, 6)


def dress(cast):
    silhouette(cast)
    collar = folds(cast)
    wimple(cast)
    coif(cast)
    torque(cast, collar)
