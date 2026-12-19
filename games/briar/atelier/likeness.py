"""Porcelain funerary portrait and branch crown of the Orchard Regent."""
from math import asin, cos, sin, exp, pi, tau, sqrt
from .cut import X, Y, Z, O, along, frame, band, hoop, smooth, arc, lin, locus, compose, ry, rz
from .palette import OLD, BRASS, GILT, WHEAT, VOID, filets, dash, stroke, nail, chase
from .crescent import CREAM, BONE, GOLD, ANTIQUE, ENAMEL, JET, TARNISH
from .portrait import bud

VEIL = dict(name="cloth", colour=(28, 27, 27), weft=(23, 21, 21), weave="twill",
            pitch=.0016, relief=.41, wrinkle=.81, fade=.063, fuzz=.18, grime=.48, rough=.7)
DAMASK = dict(VEIL, colour=(46, 41, 36), weft=(39, 37, 34), weave="herringbone", fade=.154,
              mud=dict(level=.64, depth=.46, amount=.67, colour=(45, 27, 24)))
PALL = dict(VEIL, colour=(65, 60, 53), weft=(53, 49, 45), rough=.77, fade=.15)
SILK = dict(name="plain", colour=(76, 56, 43), rough=.51, metal=.39, vary=.47)
PORCELAIN = dict(CREAM, colour=(237, 223, 196), rough=.38, metal=.072, bump=.000011, vary=.067)
EARTH = dict(BONE, colour=(171, 118, 92), rough=.49, metal=.095, bump=.000016, vary=.137)
GRIEF = dict(BRASS, tint=(123, 79, 44), film=.87, rough=.48, wear=.31)
PUPIL = dict(VOID, colour=(11, 6, 8), rough=.52)
LID = dict(BONE, colour=(191, 162, 126), rough=.46, metal=.11, vary=.057)


# Bust sections from the point of the chin to the crown of the forehead.
# Each row sets half width, depth of the profile at the nose root, temple
# setback, height and half width of the bridge at that level.
_PROFILE = [
    (-98,  1, 84, -83,   0, 10), (-96, 11, 94, -77,    0, 10),
    (-93, 18, 101, -68,   0, 10), (-89, 26, 106, -57,    0, 10),
    (-84, 34, 110, -43,   0, 10), (-79, 40, 111, -32,    0, 10),
    (-74, 44, 110, -26,   0, 10), (-69, 48, 108, -21,    0, 10),
    (-65, 51, 108, -16,   0, 10), (-61, 54, 109, -14,    0, 10),
    (-57, 55, 110, -12,   0, 10), (-53, 56, 111, -11,    0, 10),
    (-49, 58, 112, -10,   0, 10), (-45, 59, 112, -10,    0, 10),
    (-41, 61, 112, -10,   0, 10), (-36, 63, 112, -10,    0, 10),
    (-32, 65, 112, -10,  1., 10), (-29, 66, 111, -10,    3, 8),
    (-26, 67, 111, -10,  9., 7), (-24, 68, 110, -10,   17, 8),
    (-22, 69, 110, -9, 24., 9), (-19, 70, 110, -8,   28, 10),
    (-16, 71, 110, -7, 29., 10), (-13, 72, 110, -6,   28, 10),
    ( -9, 73, 111, -4, 25., 10), ( -5, 75, 112, -3,   22, 10),
    (  0, 76, 113, -2, 19., 10), (  5, 77, 113, -1,   17, 10),
    (  9, 78, 114, -1, 15., 10), ( 13, 78, 114, -1,   13, 10),
    ( 17, 79, 114, -1, 11., 10), ( 22, 80, 114,  0,    9, 10),
    ( 27, 80, 115,  0,  7., 11), ( 32, 81, 116,  0,    5, 11),
    ( 37, 81, 117,  0,  3., 12), ( 43, 82, 117,  0,    2, 12),
    ( 49, 82, 117,  0,  1., 12), ( 57, 82, 116,  0,    0, 12),
    ( 66, 81, 114, -1,  0., 12), ( 78, 79, 110, -2,    0, 12),
    ( 89, 76, 103, -4,  0., 12), (100, 72, 94, -4,    0, 12),
    (111, 63, 81, -7,  0., 12), (122, 54, 68, -9,    0, 12),
    (131, 43, 54, -11,  0., 12), (138, 29, 41, -13,    0, 12),
    (142, 17, 31, -15,  0., 12), (144,  2, 22, -20,    0, 12)]


def _sample(y):
    for a, b in zip(_PROFILE, _PROFILE[1:]):
        if a[0]<=y<=b[0]:
            t = (y-a[0])/(b[0]-a[0])
            return tuple(x+t*(z-x) for x, z in zip(a, b))
    raise ValueError(f"{y} outside portrait")


def _cheek(x, profile, lift=0.):
    y, w, d, z, nose, sigma = profile
    ax = abs(x)
    c = sqrt(max(0., 1.-(x/w)**2))
    def spot(cx, cy, breadth, height):
        return exp(-((ax-cx)/breadth)**2-((y-cy)/height)**2)
    d+=nose*exp(-(x/sigma)**2)+10.6*spot(11.6, -21, 6.6, 6.4)
    d+=2.9*spot(4.6, -32., 2.8, 7.4)
    d+=7.7*spot(39., -3, 21., 15.)-3.1*spot(49., -36., 15., 12.)
    d+=3.8*spot(31., 32., 19., 8.)-9.4*spot(31., 13., 18., 11.)
    d+=2.3*spot(19., -41., 16., 12.)
    return (x, y, z-(z+d)*c**.83-lift)


def _at(x, y, lift=0.):
    return _cheek(x, _sample(y), lift)


def _eye(h, sign):
    """The opening is empty, with the upper lid cast over its rim. The
    enamel and foil on each lid are real edges against the recess."""
    def sample(t, a=0., lift=0.):
        x = sign*(12.+40.*t)
        amount = sin(pi*t)
        y = 9.7+6.6*t+.6*amount
        return _at(x, y+a*amount, lift)
    rows = []
    for a in (-4.2, -2.1, 1.3, 4.7, 7.4):
        rows.append([sample(t, a, 1.8) for t in lin(21)])
    h.sheet(list(zip(*rows)), PUPIL, flip=sign<0, density=2.24)
    rows = []
    for a, depth in ((4.5, 3.8), (6.1, 5.6), (8.3, 5.9), (11.3, 3.9), (14.6, .57)):
        rows.append([sample(t, a, depth*sin(pi*t)+1.2) for t in lin(21)])
    h.sheet(list(zip(*rows)), PORCELAIN, flip=sign<0, density=1.88)
    h.pipe(GRIEF, [(*sample(t, 4.3, 3.3*sin(pi*t)+2.), .38+1.05*sin(pi*t))
                  for t in lin(22)], n=6, guide=Y)
    h.pipe(OLD, [(*sample(t, -3.6, 2.1), .29+.97*sin(pi*t))
                for t in lin(21)], n=6, guide=Y)
    # Three tiny tacks fasten the eyelid.
    for t in (.144, .5, .884):
        h.bead(GOLD, sample(t, -4.1, 2.7), (1.6, 1.44, 1.5), n=7, steps=4)
    arch = [(10, 31, .6), (21, 34, 2.), (32, 38, 2.9), (42, 39, 2.3), (51, 38, 1.54), (60, 35, .23)]
    h.pipe(GRIEF, [(*_at(sign*x, y, 1.76), d, d*.53) for x, y, d in arc(arch, 16)],
           guide=Y, n=7)
    for i in range(2):
        line = [(49, 16, 1.14), (55, 18+i*3, 1.33), (59, 24+i*3, .74), (63, 29+i*3, .07)]
        h.pipe(OLD, [(*_at(sign*x, y, 1.57), d) for x, y, d in arc(line, 10)],
               n=6, guide=Y)
    # A single branching gold repair descends from the more damaged eye.
    if sign>0:
        for x, y, length in ((35, 10, 42), (43, 12, 22), (23, 7, 17)):
            path = []
            for t in lin(9):
                p = _at(x+2*sin(7*t), y-length*t, 1.7)
                path.append((*p, .56+.62*t))
            h.pipe(GOLD, path, guide=X, n=6)
            h.bead(GOLD, path[-1][:3], (1.46, 2.7, 1.8), n=8, steps=5)


def _lips(h):
    rows = []
    for delta, lift in ((-6., .6), (-4., 2.5), (-1., 4.7), (0., 2.1), (.8, 5.1), (3., 3.7), (5., .53)):
        row = []
        for u in locus(-1., 1., 29):
            span = 1.-u*u
            peak = exp(-((abs(u)-.283)/.18)**2)
            y = -48.-1.13*u*u+1.66*peak+delta*span
            p = _at(24*u, y, .79+lift*span)
            row.append(p)
        rows.append(row)
    h.sheet(list(zip(*rows)), EARTH, flip=False, density=2.4)
    h.pipe(dict(VOID, colour=(61, 29, 25)), [(*along(p, Z, -1.77), .28+.58*sin(pi*t))
            for p, t in zip(rows[3], lin(len(rows[3])))], n=7, guide=Y)
    for sign in (-1, 1):
        m = h.turn(_at(9.4*sign, -24.3, 1.8), compose(ry(-.15*sign), rz(.18*sign)))
        m.bead(GRIEF, O, (3.59, 1.15, 1.38), n=11, steps=6)


def _mask(h):
    angles = locus(-pi/2, pi/2, 67)
    rows = [[_cheek(sin(a)*q[1], q) for a in angles] for q in _PROFILE]
    face = h.sheet(rows, PORCELAIN, flip=True, density=2.51)
    # Mark the porcelain along the actual surface. The face chart uses the
    # accumulated lengths of all rows rather than a planar projection.
    def uv(x, y):
        a = asin(x/_sample(y)[1])
        def at(index, table):
            i = max(0, min(len(table)-2, int(index)))
            return table[i]+(table[i+1]-table[i])*(index-i)
        for k, r in enumerate(_PROFILE[1:]):
            if y<=r[0]:
                previous = _PROFILE[k][0]
                v = (y-previous)/(r[0]-previous)
                return at((a/pi+.5)*66, face.us), at(k+v, face.vs)
    for path in (
        [(-49, 17), (-54, 8), (-53, 2), (-59, -11), (-56, -19), (-58, -26)],
        [(-53, 2), (-49, -7), (-50, -18), (-43, -31), (-45, -39), (-37, -58)],
        [(-55, -15), (-60, -14), (-64, -19)],
        [(40, -41), (36, -45), (34, -56), (24, -64), (28, -73)],
        [(31, -1), (27, -8), (32, -19), (30, -27)],
        [(5, 71), (11, 67), (9, 53), (14, 43)]):
        stroke(face, [uv(x, y) for x, y in path], 1.13, TARNISH, rough=.51, depth=-.00043)
    for sign in (-1, 1):
        # A trace of soot fired into the crease of the eye socket.
        for x, y, width, opacity in ((19, 13, .0089, .27), (32, 19, .0131, .34),
                                      (46, 16, .0105, .41), (49, 13, .0071, .28),
                                      (35, 7, .0093, .22), (19, 8, .0053, .18)):
            a, b = face.xy(*uv(x*sign, y))
            face.mark("blot", x=a, y=b, r=width, run=.92, colour=(72, 53, 49),
                      opacity=opacity, rough=.56, detail=59.)
        _eye(h, sign)
        path = [(56, 44), (59, 27), (65, 10), (63, -8), (55, -29), (52, -45), (39, -62), (33, -72)]
        stroke(face, [uv(sign*x, y) for x, y in path], 1.48, WHEAT, metal=.74, rough=.36, depth=.00022)
        p, n = h.place(face, *uv(sign*48, -23))
        h.bead(GOLD, p, (2.86, 3.92, 2.86), n=9, steps=5)
    _lips(h)


def _veil(h):
    # The crown holds the fabric at the hairline. The lower edge falls in
    # narrow folds behind the pauldrons and rests inside the standing collar.
    profile = [(-174, 135, 118, 23, .91), (-153, 126, 126, 21, .93), (-129, 116, 127, 19, .91),
             (-101, 108, 124, 13, .863), (-78, 103, 120, 7, .834), (-57, 98, 118, 3, .798),
             (-25, 97, 124, 2, .809), (9, 96, 125, 1, .802), (37, 96, 127, 1, .768),
             (63, 92, 124, 0, .66), (84, 91, 117, 0, .478), (100, 87, 108, 0, .29),
             (116, 83, 98, 0, 0.), (131, 72, 81, 1, 0.), (147, 51, 63, 2, 0.),
             (156, 28, 38, 3, 0.), (162, 0, 0, 4, 0.)]
    surface = []
    for j, (y, w, d, z, gap) in enumerate(profile):
        row = []
        for a in locus(gap, tau-gap, 34):
            fall = smooth(y, 118., -163.)
            f = 1.+(.016+.079*fall)*sin(a*14+.011*y)+.027*fall*cos(9*a-.017*y)
            row.append((w*sin(a)*f, y-7*fall*cos(5*a), z-d*cos(a)*f))
        surface.append(row)
    c = h.sheet(surface, VEIL, flip=True, density=1.08, free="v0 u0 u1")
    h.lining(c, DAMASK)
    dash(c, side="u", inset=6., colour=(119, 67, 43))
    for sign in (-1, 1):
        side = 0 if sign<0 else -1
        h.pipe(GRIEF, [r[side] for r in surface[:13]], r=2.6, guide=X, n=6)
        for i in range(3):
            u = .5+sign*(.483-i*.026)
            stroke(c, [(u, .032), (u, .262), (u+.037*sign, .648)],
                   1.12, (116, 80, 48), smooth=11)
        # A fine braid follows the outer edge of the mask.
        path = [(67, 82, -84), (71, 43, -88), (75, 6, -82), (69, -29, -76),
              (65, -53, -65), (62, -81, -62), (66, -116, -64), (88, -156, -73)]
        for k in range(3):
            knots = []
            for t, (x, y, z) in zip(lin(53), arc(path, 53)):
                a = t*6.15*tau+k*tau/3.
                knots.append((sign*(x+3.4*cos(a)), y, z+3.4*sin(a), 3.7))
            h.pipe(SILK if k<2 else OLD, knots, n=6, guide=X)
        for k in range(4):
            q = path[1+k*2]
            h.bead(GOLD, (q[0]*sign, q[1], q[2]), (8.7, 4.1, 9.7), n=11, steps=5)


def face(b):
    h = b.form(3)
    h.loft(VEIL, [(-161, 67, 72, 0, 12), (-117, 72, 82, 0, 11), (-81, 75, 84, 0, 9),
                 (-54, 76, 88, 0, 4), (-23, 81, 97), (23, 84, 98),
                 (82, 72, 90), (127, 46, 54), (144, 0, 0)], 26, caps="l")
    _mask(h)
    _veil(h)


def _pear(h, x, y, z, size):
    """Ivory drops, each projecting downward from a gilt twig."""
    def fruit(p):
        a, b, c = p
        return x+a*size, y+b*size, z+c*size
    stem = [(0, 0, 0, 2.4), (-2, -9, 1, 1.91), (1, -18, 1, 1.81)]
    h.pipe(GOLD, [(*fruit(q[:3]), q[3]*size) for q in stem], n=7, steps=6)
    pear = h.loft(CREAM, [(-56, 0, 0), (-54, 8, 7), (-50, 13, 12), (-44, 15, 14),
                     (-37, 14, 13), (-29, 10, 9), (-21, 7, 6), (-16, 4, 4), (-15, 0, 0)],
                11, warp=lambda p, a, t:fruit(p))
    for sign in (-1, 1):
        stroke(pear, [(.5+sign*d, t) for d, t in ((.04, .073), (.132, .31), (.109, .72), (.025, .924))],
               .98, GILT, depth=.00034, metal=.81, smooth=11)
    for k in range(2):
        pos = fruit(((-1)**k*4, -16-k*2, 0))
        h.bead(GOLD, pos, (8*size, 4*size, 6*size), n=8, steps=4,
               basis=rz(-.49 if k else .49))


def _height(y):
    """Lengthen only the new growth, preserving the shoulder sockets."""
    return y+.242*max(0., y-136.)


def _limb(h, side):
    """The main scions are a pair. The smaller growth has a separate
    habit on each side so the silhouette is asymmetric even from behind."""
    def cast(points, material=BONE, k=12, n=8):
        return bud(h, [(side*x, _height(y), z, r*(1.+.21*smooth(y, 128., 198.)))
                       for x, y, z, r in points], sides=n, steps=k, mat=material)
    tall = side>0
    lift = 34 if tall else -9
    root = [(87, 93, -35, 17), (107, 113, -32, 23), (126, 154, -29, 18),
          (141, 203, -25, 16), (164, 224, -27, 14), (193, 247, -39, 12),
          (214, 281, -30, 10), (218, 310+lift*.31, -11, 7),
          (203, 337+lift*.81, -3, 4), (207, 373+lift, 11, 0)]
    trunk = cast(root, ENAMEL, k=26, n=10)
    for x, y, z, r, axis in ((105, 112, -32, 25, (side*.54, .76, .12)),
                           (119, 138, -30, 21, (side*.48, .86, .021)),
                           (103, 129, 79, 16, (side*.26, .78, .57))):
        sleeve = h.turn((side*x, y, z), frame(axis))
        band(sleeve, GRIEF, 0, r, r, 14, n=13)
        for t in (-5, 5):
            band(sleeve, GOLD, t, r+1.6, r+1.6, 4.2, n=13, lip=.9)
    # The trunk is bound in three places. A tapered wire catches the
    # raised grain of the bone and winds into the first branching point.
    for t, r in ((.196, 2.71), (.217, 1.87), (.527, 3.28)):
        h.trim(trunk, GOLD if t!=.196 else OLD, v=t, n=6, r=r, lift=.62)
    for k in (0, 1):
        knots = []
        for t in lin(28):
            u = (.317+.5*k+side*1.14*t)%1.
            p, _ = h.place(trunk, u, .207+.348*t, 1.1)
            knots.append((*p, 1.61+.84*sin(t*pi)))
        h.pipe(GOLD, knots, n=6, guide=Z)
    for u in (.433, .57):
        stroke(trunk, [(u, .04), (u+.037, .389), (u-.029, .61), (u+.016, .872)],
               2., TARNISH, depth=-.00043, smooth=11)
    cast([(100, 96, -45, 10), (131, 117, -39, 8), (148, 156, -38, 5),
          (137, 181, -42, 2), (149, 205, -44, 0)], GOLD, k=14)
    cast([(123, 148, -28, 12), (156, 164, -17, 9), (189, 170, -7, 7),
          (215, 191, -14, 5), (228, 216, -29, 0)], BONE)
    cast([(179, 168, -9, 7), (202, 157, -26, 5), (231, 159, -32, 0)], OLD, k=8)
    cast([(148, 208, -26, 13), (137, 244, -9, 10), (141, 274, 1, 9),
          (161, 299, 7, 7), (160, 331, 21, 0)], BONE, k=15)
    cast([(140, 257, -4, 8), (113, 277, -4, 6), (104, 302, -13, 0)], GOLD, k=9)
    cast([(152, 287, 8, 6), (172, 294, 25, 5), (184, 318, 33, 0)], BRASS, k=8)
    cast([(139, 193, -20, 7), (122, 202, -36, 5), (109, 227, -55, 0)], OLD, k=9)
    if tall:
        cast([(188, 243, -37, 11), (219, 238, -42, 9), (254, 246, -44, 7),
              (273, 267, -39, 5), (302, 277, -43, 0)], BONE)
        cast([(261, 253, -38, 6), (260, 280, -18, 4), (242, 309, 6, 0)], GOLD, k=8)
        cast([(214, 281, -32, 8), (241, 317, -31, 6), (269, 326, -52, 0)], BRASS, k=8)
        cast([(202, 361, -3, 6), (179, 373, -23, 3), (167, 396, -34, 0)], GOLD, k=7)
        _pear(h, side*251, _height(246), -44, 1.21)
    else:
        cast([(184, 240, -35, 11), (212, 222, -47, 9), (237, 226, -44, 7),
              (259, 244, -24, 5), (271, 271, -9, 0)], BONE)
        cast([(236, 224, -44, 5), (259, 218, -32, 3), (283, 233, -29, 0)], GOLD, k=7)
        cast([(214, 292, -17, 9), (228, 314, -33, 6), (255, 334, -38, 4),
              (277, 368, -48, 0)], GOLD, k=10)
        _pear(h, side*236, _height(225), -44, .82)
        _pear(h, side*254, _height(332), -38, 1.19)
    # Back branch. It rises away from the crown and opens toward the collar.
    cast([(93, 99, 36, 14), (101, 124, 75, 14), (117, 161, 96, 10),
          (141, 193, 111, 8), (143, 228, 124, 4), (162, 254, 131, 0)], ANTIQUE, k=14)
    cast([(116, 157, 94, 8), (106, 181, 125, 6), (114, 208, 156, 0)], GOLD, k=8)
    cast([(133, 181, 113, 7), (168, 184, 121, 5), (183, 199, 119, 0)], GOLD, k=8)
    # Crown arch in a second plane, continuous into the terminal spire.
    cast([(72, 95, 21, 13), (91, 145, 35, 13), (77, 197, 47, 10),
          (42, 231, 51, 9), (14, 251, 43, 8), (0, 275, 37, 5)], GOLD, k=16)
    cast([(77, 193, 46, 9), (93, 231, 33, 6), (86, 253, 9, 0)], ENAMEL, k=8)
    cast([(39, 230, 51, 7), (56, 262, 47, 5), (49, 293, 39, 0)], BONE, k=8)


def _diadem(h):
    def peaks(p, a, t):
        x, y, z = p
        centre = max(cos(a), 0.)**12
        rise = max(0., cos(8*a))**4
        return x, y-(34.*centre+6*cos(2*a))*(1.-t)+41.*rise*t**2, z
    banding = h.loft(ENAMEL, [(76, 103, 135), (80, 105, 137), (86, 101, 134), (118, 99, 124),
                        (133, 105, 130), (143, 108, 134)], 48, warp=peaks, free="v0 v1")
    h.lining(banding, GRIEF)
    h.trim(banding, OLD, v=.04, r=3.1)
    h.trim(banding, GOLD, v=1., r=4.2)
    filets(banding, count=22, tint=TARNISH)
    for k in range(8):
        u = (k+.5)/8
        chase(banding, (u, .29), (u, .931), 27., TARNISH)
        for t in (u-.042, u+.042):
            nail(banding, t, .401, 3.8, GILT)
        for side in (-1, 1):
            stroke(banding, [(u, .277), (u+side*.046, .514), (u+side*.055, .88)],
                   1.59, (166, 131, 80), metal=.71, depth=-.00074, smooth=8)
    for u in (.125, .25, .375, .625, .75, .875):
        h.pin(banding, GOLD, u, .541, 12.41, n=12)
        h.pin(banding, JET, u, .54, 8.4, n=12, lift=6.)
    # A pear cut from jet sits just above the brow.
    h.loft(OLD, [(31, 0, 0, 0, -124), (46, 12, 8, 0, -129), (61, 20, 13, 0, -133),
                (78, 19, 14, 0, -132), (99, 12, 10, 0, -129), (126, 0, 0, 0, -127)],
           12)
    h.loft(JET, [(43, 0, 0, 0, -141), (57, 11, 7, 0, -143), (66, 14, 9, 0, -145),
                     (76, 13, 8, 0, -144), (91, 7, 6, 0, -141), (109, 0, 0, 0, -137)], 10)
    for sign in (-1, 1):
        pts = [(0, 40, -129, 2.), (13, 54, -140, 3.), (16, 71, -143, 2.6), (10, 95, -139, 1.9), (0, 117, -131, 1.7)]
        h.pipe(GOLD, [(sign*x, y, z, d) for x, y, z, d in pts], n=7, steps=17, guide=Z)
        bud(h, [(sign*13, 69, -131, 6), (sign*21, 97, -132, 7),
               (sign*42, 123, -129, 6), (sign*59, 151, -108, 4),
               (sign*61, 193, -99, 0)], steps=15, mat=BONE)
        bud(h, [(sign*36, 117, -127, 6), (sign*47, 114, -136, 4),
               (sign*76, 132, -116, 0)], steps=9, mat=GOLD)
        # A long earring swings just above the leading edge of the veil.
        ear = h.turn((sign*93, 36, -66), ry(-sign*.75))
        hoop(ear, GOLD, (0, 0, 0), (15, 19), 3.7, n=15, k=6)
        ear.bead(OLD, O, (11, 16, 6), n=10, steps=5)
        for i in range(3):
            hoop(ear, BRASS, (0, -22-13*i, -2), (5, 9), 1.68,
                 normal=(.91 if i%2 else .03, 0., 1.), n=9, k=5)
        ear.loft(ENAMEL, [(-113, 0, 0), (-89, 8, 8), (-69, 10, 10),
                          (-56, 7, 7), (-52, 3, 3)], 9, caps="h")
    bud(h, [(0, 94, -119, 12), (0, 156, -127, 13), (8, 189, -112, 11),
           (0, 227, -106, 6), (11, 273, -84, 0)], steps=16, mat=GOLD)
    for sign in (-1, 1):
        bud(h, [(0, 197, -112, 7), (sign*22, 215, -111, 5), (sign*30, 239, -111, 0)], steps=9, mat=BONE)
    # The narrow line is high, preserving the depth between it and the
    # closed top of the veil underneath.
    for sign in (-1, 1):
        bud(h, [(0, 135, 110, 9), (32*sign, 157, 99, 9), (69*sign, 171, 66, 8),
               (94*sign, 141, 33, 7)], steps=17, mat=BRASS)


def crown(b):
    h = b.form(18)
    _diadem(h)
    for sign in (-1, 1):
        _limb(h, sign)
    # The terminal graft is higher than the arch. As it twists, old gold
    # splits and exposes a fresh core of white wood near the break.
    spine = [(0, 286, 42, 13), (0, 326, 40, 16), (14, 374, 42, 12),
             (9, 414, 32, 9), (-8, 448, 31, 6), (-1, 479, 39, 0)]
    bud(h, spine, sides=10, steps=23, mat=GOLD)
    bud(h, [(9, 371, 42, 10), (40, 394, 48, 7), (54, 441, 52, 0)], steps=11, mat=CREAM)
    bud(h, [(0, 337, 40, 11), (-24, 371, 19, 9), (-29, 423, 26, 0)], steps=14, mat=BONE)
    _pear(h, 1, 295, 40, 1.34)
