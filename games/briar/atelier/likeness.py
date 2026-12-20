"""Porcelain funerary portrait and branch crown of the Orchard Regent."""
from bisect import bisect_right
from math import asin, cos, sin, exp, pi, tau, sqrt
from random import Random
from .cut import (X, Y, Z, O, along, frame, band, hoop, smooth, arc, lin, locus, ry, rz,
                  unit, cross, lerp, sub, mix)
from .palette import OLD, BRASS, GILT, WHEAT, VOID, filets, dash, stroke, nail, chase
from .crescent import CREAM, BONE, GOLD, ANTIQUE, ENAMEL, JET, TARNISH
from .portrait import bud

VEIL = dict(name="cloth", colour=(28, 27, 27), weft=(23, 21, 21), weave="twill",
            pitch=.0016, relief=.41, wrinkle=.81, fade=.063, fuzz=.18, grime=.48, rough=.7)
DAMASK = dict(VEIL, colour=(46, 41, 36), weft=(39, 37, 34), weave="herringbone", fade=.154,
              mud=dict(level=.64, depth=.46, amount=.67, colour=(45, 27, 24)))
PALL = dict(VEIL, colour=(65, 60, 53), weft=(53, 49, 45), rough=.77, fade=.15)
SILK = dict(name="plain", colour=(76, 56, 43), rough=.51, metal=.39, vary=.47)
PORCELAIN = dict(CREAM, colour=(229, 215, 187), rough=.344, metal=.083, bump=.000024, vary=.186)
EARTH = dict(BONE, colour=(147, 84, 66), rough=.436, metal=.091, bump=.000067, vary=.251)
GRIEF = dict(BRASS, tint=(123, 79, 44), film=.87, rough=.48, wear=.31)
PUPIL = dict(JET, colour=(23, 16, 11), rough=.47, metal=.52)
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
    (-26, 67, 111, -10,  9., 8), (-24, 68, 110, -10,   16, 10),
    (-22, 69, 110, -9, 23., 11), (-19, 70, 110, -8,   26, 11),
    (-16, 71, 110, -7, 27., 11), (-13, 72, 110, -6,   26, 11),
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
    # The nostril wing rises separately from the bridge. A slight hollow
    # under the wing and the two columns at the philtrum shape its shadow.
    d += nose*exp(-(x/sigma)**2)+10.4*spot(13.1, -21.4, 5.7, 6.6)
    d -= 2.2*spot(8.7, -24.3, 3.8, 3.1)+1.4*spot(17.2, -26., 4.2, 6.9)
    d += 2.3*spot(4.7, -33.7, 2.7, 8.3)+2.7*spot(1., -44., 15., 12.)
    d += 6.4*spot(39., -3, 21., 15.)-2.7*spot(49., -36., 15., 12.)
    d += 3.8*spot(31., 32., 19., 8.)-10.6*spot(31., 13., 18., 11.)
    t = min(1., max(0., (ax-12.4)/39.9))
    edge = 9.6+6.6*t+.81*(1 if x>0 else -1)-3.4*sin(t*pi)
    d += 1.84*exp(-((y-edge)/4.1)**2)*sin(t*pi)
    d += 2.6*spot(19., -41., 16., 12.)-1.6*spot(22., -51., 6., 6.1)
    d += 2.7*spot(6., -54., 11., 6.)-1.9*spot(3., -65., 23., 6.)
    d += 1.8*spot(8., -80., 16., 6.)
    return (x, y, z-(z+d)*c**.83-lift)


def _at(x, y, lift=0.):
    return _cheek(x, _sample(y), lift)


def _eye(h, sign):
    """Dark enamel in the recess, fitted lid, gilt lash and repair pins."""
    aperture = .86 if sign > 0 else 1.19
    def eye(t, a=0., lift=0.):
        x = sign*(12.4+39.9*t)
        rise = sin(pi*t)
        y = 9.6+6.6*t+.3*rise+.81*sign+a*rise
        return _at(x, y, lift)
    face = []
    for a in (-4.2, -2.1, .1, 2.8, 5.1, 6.4):
        row = [eye(t, a*aperture, 2.2+(1.-(a/6.4)**2)*1.76*sin(pi*t)) for t in lin(22)]
        face.append(row)
    enamel = PUPIL if sign>0 else dict(PORCELAIN, colour=(153, 131, 98), rough=.415)
    shell = h.sheet(list(zip(*face)), enamel, flip=sign<0, density=3.64)
    if sign<0:
        # The visible sliver of old enamel sits below the original lid.
        x, v = shell.xy(.427, .474)
        for r, colour in ((.0072, (69, 43, 24)), (.0058, (131, 83, 44)), (.00394, (15, 13, 11))):
            shell.mark("blot", x=x, y=v, r=r, hard=.91, colour=colour, rough=.295,
                       opacity=1., metal=.04, detail=33.)
        stroke(shell, [(.894, 0.), (.912, .48), (.873, .965)], 3.1, (52, 33, 23),
               opacity=.68, rough=.47, depth=-.00019)
    # A thin ring of cloudy amber can just be seen in the socket.
    x = sign*(30.3-.47*sign)
    y = 12.6+.81*sign
    for direction in (-1, 1):
        segment = []
        for t in locus(-1., 1., 11):
            a = direction*sqrt(1.-(.756*t)**2)
            offset = 4.1*t*aperture
            segment.append((*_at(x+5.73*a, y+offset, 4.41-.031*offset*offset), .62-.14*t*t))
        h.pipe(GRIEF, segment, guide=Z, n=5)
    h.bead(BONE, _at(x+1.6, y+1.63, 4.54), (1.12, .91, 1.02), n=7, steps=4)
    # The lower lid is part of the portrait sculpt. A separate curved
    # shell forms the shadow beneath the sharply folded upper eyelid.
    folds = [(4.8, 4.5), (6.6, 5.31), (8.4, 4.9), (10.4, 3.1), (12., 1.44), (15.8, -1.62)]
    rows = [[eye(t, a*aperture, (depth+1.08)*sin(pi*t)+.26) for t in lin(19)]
            for a, depth in folds]
    lid = h.sheet(list(zip(*rows)), PORCELAIN, flip=sign<0, density=2.81)
    stroke(lid, [(.763, .041), (.807, .339), (.771, .61), (.712, .953)], 1.48,
           (118, 87, 62), depth=-.00043, opacity=.77, smooth=9)
    h.pipe(GRIEF, [(*eye(t, 4.3*aperture, 3.62*sin(pi*t)+2.), .46+1.06*sin(pi*t))
                   for t in lin(22)], n=6, guide=Y)
    h.pipe(OLD, [(*eye(t, -3.72*aperture, 1.84+2.34*sin(pi*t)), .35+.97*sin(pi*t))
                for t in lin(21)], n=6, guide=Y)
    for t in (.144, .5, .884):
        h.bead(GOLD, eye(t, -4.1*aperture, 3.12+1.13*sin(pi*t)), (1.48, 1.46, 1.5), n=7, steps=4)
    arch = [(9, 32, .19), (14, 33, 1.69), (28, 36., 2.54), (39, 38., 2.38),
            (51, 37, 1.49), (60, 33., .12)]
    h.pipe(dict(GRIEF, tint=(108, 70, 46)),
           [(*_at(sign*x, y+sign*.91, 1.08), d, d*.49) for x, y, d in arc(arch, 19)],
           guide=Y, n=7)
    for i in range(3):
        q = i*.77
        line = [(45, 16+q, .72), (54, 18+q*2.7, 1.14),
                (59, 21+q*3.1, .63), (63, 23+q*4.4, .11)]
        h.pipe(OLD, [(*_at(sign*x, y, 1.74), d) for x, y, d in arc(line, 10)],
               n=6, guide=Y)
    # Uneven gold stitches link two pieces of the right cheek. There is a
    # slot left empty at the bottom, where the porcelain has shed its pin.
    if sign>0:
        fractures = [[(31., 10.), (32., 4.), (31., -4.), (35., -11.), (34., -21.), (39., -28.)],
                     [(43., 12.7), (42., 5.), (44., 1.), (41., -5.), (40., -13.)],
                     [(21., 9.84), (23., 1.), (26., -3.), (25., -12.)]]
        for k, fracture in enumerate(fractures):
            path = []
            for t, (x, y) in zip(lin(17), arc(fracture, 17)):
                lift = .49+3.74*(1.-smooth(t, .0, .32))
                path.append((*_at(x, y, lift), 1.09+.24*cos(12.*t)))
            h.pipe(GOLD, path, guide=X, n=6)
            if k != 2:
                h.bead(GOLD, path[-1][:3], (1.63, 2.91, 1.81), n=8, steps=5)
        for x, y in ((33.7, -24.9), (40., -24.)):
            h.bead(GRIEF, _at(x, y, .17), (.87, .92, .53), n=7, steps=4)
        for x, y in ((33., -6.8), (34., -16.7)):
            h.pipe(OLD, [_at(x-3.7, y+.66, 1.), _at(x, y, 2.71), _at(x+3.6, y-.72, 1.11)],
                   r=.81, n=6, guide=Y, caps="lh")


def _lips(h, face, uv):
    rows = []
    for k, (delta, lift) in enumerate(((-7.3, .11), (-5.8, 2.7), (-2.8, 4.3), (-1.1, 2.7),
                                      (.1, 2.3), (1.2, 4.2), (3.3, 4.1), (5.8, .33))):
        row = []
        for u in locus(-1., 1., 31):
            span = (1.-u*u)**.83
            arch = exp(-((abs(u)-.273)/.219)**2)
            y = -48.1-1.91*u*u+.48*u+.64*arch+delta*span
            if k > 5:
                y += (1.57*arch-.71)*span
            row.append(_at(24.4*u, y, .49+lift*span))
        rows.append(row)
    c = h.sheet(list(zip(*rows)), EARTH, flip=False, density=3.12)
    stroke(c, [(.231, .103), (.263, .424), (.234, .792)], .71,
           (222, 152, 108), opacity=.63, rough=.23)
    h.pipe(dict(VOID, colour=(52, 23, 24)), [(*along(p, Z, -1.68), .21+.57*sin(pi*t))
           for p, t in zip(rows[4], lin(len(rows[4])))], n=7, guide=Y)
    for sign in (-1, 1):
        # The nostril opens under a raised wing and narrows toward the tip.
        rows = []
        for v in lin(6):
            row = []
            for t in lin(12):
                x = 5.3+8.41*t
                y = -24.8+1.77*t+sin(pi*t)*(.47+2.35*v)
                row.append(h.place(face, *uv(sign*x, y), 1.16)[0])
            rows.append(row)
        h.sheet(list(zip(*rows)), dict(VOID, colour=(61, 43, 36)), flip=sign<0, density=2.4)
        h.pipe(LID, [(*along(p, Z, -.31), .23+.49*sin(pi*t))
                     for p, t in zip(rows[-1], lin(12))], n=6, guide=Y)


# A piece broken from the lower left of the death mask. The setting is a
# narrow step in the clay, closed in two places with bent brass staples.
_CRACK = [(-69, -35), (-61, -32), (-57, -36), (-51, -38), (-42, -35),
          (-36, -36), (-31, -31), (-25, -31), (-17, -38), (-10, -38),
          (-3, -41), (4, -39), (10, -43), (15, -47)]


def _shard(profile):
    y, width = profile[:2]
    angles = locus(-pi/2, pi/2, 67)
    broken = smooth(y, -69., -58.)*smooth(y, 15., 4.)
    if not broken:
        return [_cheek(sin(a)*width, profile) for a in angles]
    # Keep one column at the fracture and one on each lip, even
    # where the fracture changes direction across a cheekbone.
    for (a, x), (b, z) in zip(_CRACK, _CRACK[1:]):
        if a <= y <= b:
            mid = x+(z-x)*(y-a)/(b-a)
            break
    lips = [asin((mid+d)/width) for d in (-5.1, -3.2, -1.53, 0., 1.16, 2.7, 5.)]
    # Do not move the temple, veil line or nose.
    lane = locus(angles[9], lips[0], 9)[1:-1]+lips+locus(lips[-1], angles[30], 8)[1:-1]
    angles[10:30] = [p+(q-p)*broken for p, q in zip(angles[10:30], lane)]
    offsets = {17: 1.78, 18: 2.12, 19: 1.08, 20: -2.04, 21: -.64, 22: .16}
    def lip(i):
        if i in offsets:
            return offsets[i]
        return 1.68*smooth(i, 9, 17) if i<17 else 0.
    return [_cheek(sin(a)*width, profile, broken*lip(i)) for i, a in enumerate(angles)]


def _staples(h, face, uv):
    def edge(column):
        return [(face.us[column], v) for p, v in zip(_PROFILE, face.vs) if -65<=p[0]<=9]
    # A thin shadow of the black backing shows where the gold leaf
    # has flaked off. Most of the adhesive is still on the higher lip.
    stroke(face, edge(20), 4.54, (102, 71, 54), rough=.68, opacity=.43,
           taper=.009, depth=-.0002)
    stroke(face, edge(20), 1.93, (54, 29, 21), rough=.71, opacity=.94,
           taper=.006, depth=-.00062)
    stroke(face, edge(19), 1.75, GILT, opacity=.86, metal=.61,
           taper=.008, rough=.32, depth=.00016)
    rng = Random(26081)
    for _ in range(43):
        _, v = uv(0., rng.uniform(-61., 5.))
        x, y = face.xy(rng.choice((face.us[19], face.us[21])), v)
        face.mark("blot", x=x+rng.uniform(-.0029, .0028), y=y,
                  r=rng.uniform(.00046, .00168), run=rng.uniform(.42, 1.8),
                  colour=rng.choice((WHEAT, (109, 68, 43), (198, 155, 94))),
                  opacity=.646, rough=.48, h=-.00016)
    # Each turned foot enters a drilled seat. The bottom staple has
    # pulled out of one side and taken a little glaze with it.
    for y, pitch, length in ((-14.5, .09, 8.04), (-34.8, -2.91, 8.19), (-55.6, -.73, 6.31)):
        _, v = uv(0., y)
        mid = h.place(face, face.us[20], v)[0][0]
        caps = []
        for sign in (-1, 1):
            u, v = uv(mid+length*sign, y+pitch*sign)
            x, z = face.xy(u, v)
            face.mark("blot", x=x, y=z, r=.0051, colour=(123, 80, 46), opacity=.41, rough=.55)
            face.mark("hole", x=x, y=z, r=.00273, sx=.85, sy=1.12, rim=TARNISH)
            caps.append(h.place(face, u, v, -.81)[0])
            if y > -50. or sign > 0:
                h.pin(face, GRIEF, u, v, 2.93, n=10)
        a, b = caps
        # The wire crosses the cheek on a tangent to the mask. Bend
        # both feet into the seats perpendicular to the bridge.
        out = unit(cross(Y, sub(b, a)))
        if y < -50.:
            h.pipe(OLD, [(*along(lerp(b, a, t), out, lift), r)
                         for t, lift, r in ((0., .45, 1.41), (.01, 2.71, 1.36),
                                             (.11, 4.12, 1.17), (.29, 4.86, .86))],
                   guide=Y, n=7, caps="h", density=2.3)
            continue
        staple = []
        for t, rise in ((0., 0.), (.012, 2.89), (.062, 4.54), (.173, 5.37),
                        (.45, 5.64), (.77, 5.48), (.93, 4.69), (.982, 3.22),
                        (1., 0.)):
            staple.append((*along(lerp(a, b, t), out, rise), 1.56, 1.32))
        collar = h.pipe(dict(OLD, tint=(191, 131, 76), rough=.34, film=.64),
                        staple, guide=Y, n=8, density=2.8)
        for t in (.251, .309, .711):
            stroke(collar, [(0., t-.024), (1., t+.011)], .62, (113, 73, 42),
                   depth=-.00012, opacity=.61)
        stroke(collar, [(.27, .15), (.41, .661), (.37, .82)], .8, GILT,
               metal=.82, depth=.00008, taper=.002)


def _mask(h):
    rows = [_shard(q) for q in _PROFILE]
    face = h.sheet(rows, PORCELAIN, flip=True, density=3.71)
    # A row's column spacing changes over the fractured surface. Project
    # onto the same bilinear cells as the pin seats and the painted glaze.
    levels = [p[0] for p in _PROFILE]
    def uv(x, y):
        j = min(len(levels)-2, bisect_right(levels, y)-1)
        v = (y-levels[j])/(levels[j+1]-levels[j])
        cols = [mix(a[0], b[0], v) for a, b in zip(rows[j], rows[j+1])]
        i = min(len(cols)-2, bisect_right(cols, x)-1)
        u = (x-cols[i])/(cols[i+1]-cols[i])
        return mix(face.us[i], face.us[i+1], u), mix(face.vs[j], face.vs[j+1], v)
    wear = Random(37819)
    for path in (
        [(-49, 17), (-54, 8), (-53, 2), (-46, -12)],
        [(-45, -35), (-41, -38), (-37, -37), (-31, -31)],
        [(-36, -57), (-33, -62), (-36, -71), (-30, -74)],
        [(40, -41), (36, -45), (34, -56), (24, -64), (28, -73)],
        [(31, -1), (27, -8), (32, -19), (30, -27)],
        [(5, 71), (11, 67), (9, 53), (14, 43)]):
        # Gold leached into the hairline cracks, still bright in the
        # undamaged portions, and separated into specks at the ends.
        thread = []
        for (x, y), (a, b) in zip(path, path[1:]):
            thread.append(uv(x, y))
            thread.append(uv(.43*x+.57*a+wear.uniform(-1.3, 1.3),
                             .43*y+.57*b+wear.uniform(-1.2, 1.2)))
        thread.append(uv(*path[-1]))
        stroke(face, thread, .96, TARNISH, rough=.51, depth=-.00023, taper=.006, opacity=.69)
        for k, pt in enumerate(thread[1:-1], 1):
            if k%3 == 2:
                stroke(face, [pt, thread[k+1]], .72, WHEAT, metal=.71, depth=.00008)
            a, b = face.xy(*pt)
            for _ in range(7):
                face.mark("blot", x=a+wear.uniform(-.009, .008), y=b+wear.uniform(-.013, .013),
                          r=wear.uniform(.00042, .00121), run=wear.uniform(.53, 1.58),
                          colour=wear.choice((WHEAT, TARNISH, (87, 52, 33))), opacity=.39,
                          rough=.59, h=-.000091)
    for x, y in ((-49, -10), (-45, -38), (31, 5), (31, -13), (36, -21), (42, -7),
                 (-16, -24), (15, -24), (12, -46), (-16, -46)):
        a, b = face.xy(*uv(x, y))
        face.mark("blot", x=a, y=b, r=.0077, run=1.36, hard=.13, colour=(135, 85, 49),
                  opacity=.17, rough=.49, detail=73.)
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
        if sign>0:
            p, _ = h.place(face, *uv(48, -23))
            h.bead(GOLD, p, (2.86, 3.92, 2.86), n=9, steps=5)
    _staples(h, face, uv)
    _lips(h, face, uv)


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
            for t, (x, y, z) in zip(lin(47), arc(path, 47)):
                a = t*6.15*tau+k*tau/3.
                knots.append((sign*(x+3.4*cos(a)), y, z+3.4*sin(a), 3.7))
            h.pipe(SILK if k<2 else OLD, knots, n=5, guide=X)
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
    grain = Random(5757*side+805)
    # Each branch shows its own run of ivory grain. In a split the old
    # shellac collects along the lighter, raised edge of exposed bone.
    def cast(points, material=BONE, k=12, n=8):
        stem = bud(h, [(side*x, _height(y), z, r*(1.+.21*smooth(y, 128., 198.)))
                    for x, y, z, r in points], sides=n, steps=k, mat=material)
        ivory = material is BONE or material is ENAMEL
        major = k>20
        if major:
            stem.density = 1.67
        # The remnant of a gold ferrule darkens toward the branch socket.
        for t, w, stain in ((.058, 5.2, (123, 74, 38)), (.104, 2.82, WHEAT)):
            stroke(stem, [(u, t+.043*sin(u*tau)) for u in lin(9)], w, stain,
                   rough=.48, metal=.57, opacity=.56, depth=-.00027)
        for _ in range(13 if major else 6):
            u = grain.uniform(.087, .931)
            v = grain.uniform(.023, .199)
            a, b = stem.xy(u, v)
            stem.mark("blot", x=a, y=b, r=grain.uniform(.0028, .0067), run=1.84,
                      colour=grain.choice((TARNISH, (87, 67, 45), (156, 98, 57))),
                      opacity=.48, rough=.54, h=-.00016)
        if ivory:
            count = 14 if major else 6
            for j in range(count):
                u = (j+grain.uniform(.18, .799))/count
                vein = [(u+grain.uniform(-.027, .022), t) for t in
                        locus(grain.uniform(.02, .44), grain.uniform(.53, .98), 6)]
                if j%3 == 1:
                    stroke(stem, [(s+.013, t) for s, t in vein], 3.9,
                           (245, 220, 169), depth=.00035, rough=.32, taper=.025, opacity=.62)
                stroke(stem, vein, grain.uniform(.82, 2.27), TARNISH, depth=-.00037,
                       opacity=grain.uniform(.23, .62), rough=.52, taper=.019, smooth=12)
        return stem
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
        # A turned edge beds the ferrule against the tapered wood.
        # The two forward collars take the weight of the ivory drops.
        if z < 0:
            seat = sleeve.loft(GRIEF, [(-9, r-8, r-8), (-7, r-1, r-1), (-5, r, r),
                                      (1, r+.4, r+.4), (5, r, r), (7, r-1, r-1),
                                      (9, r-7, r-7)], 13, density=1.45)
            for u in locus(.036, .964, 13):
                nail(seat, u, .487, 1.95, WHEAT)
        else:
            band(sleeve, GRIEF, 0, r, r, 14, n=13)
        for t in (-5, 5):
            band(sleeve, GOLD, t, r+1.6, r+1.6, 4.2, n=13, lip=.9)
    # The trunk is bound in three places. A tapered wire catches the
    # raised grain of the bone and winds into the first branching point.
    for t, r in ((.196, 2.71), (.217, 1.87), (.527, 3.28)):
        stroke(trunk, [(0., t), (1., t)], r*4.12, (112, 62, 35),
               depth=-.00028, opacity=.56, rough=.57)
        h.trim(trunk, GOLD if t!=.196 else OLD, v=t, n=6, r=r, lift=.62)
    for k in (0, 1):
        knots = []
        for t in lin(28):
            u = (.317+.5*k+side*1.14*t)%1.
            p, _ = h.place(trunk, u, .204+.323*t, .4+1.24*sin(pi*t)**.31)
            knots.append((*p, 1.94+.72*sin(t*pi)))
        wrap = h.pipe(GOLD, knots, n=6, guide=Z, density=1.38)
        for v in (.04, .081, .91, .934):
            stroke(wrap, [(0., v), (1., v+.014)], 2.6, TARNISH, rough=.51, opacity=.612)
    for u in (.433, .57):
        stroke(trunk, [(u, .04), (u+.037, .389), (u-.029, .61), (u+.016, .872)],
               1.37, TARNISH, depth=-.00022, smooth=11, opacity=.72, taper=.026)
    cast([(104, 114, -33, 7), (127, 139, -38, 7), (145, 160, -47, 5.62),
          (139, 182, -56, 3.8), (149, 205, -59, 0)], GOLD, k=14)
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
    # A folded lining presses into the forehead and carries the weight
    # onto the temples. The cut edge tucks under the gilt outer wire.
    cushion = h.loft(GRIEF, [(78, 74, 106), (75, 82, 116), (74, 89, 124),
                          (75, 99, 132), (79, 104, 135)], 48,
                     warp=lambda p, a, t: peaks(p, a, 0.), density=1.37)
    stroke(cushion, [(0., .558), (1., .558)], 1.46, WHEAT, metal=.63, depth=-.00027)
    stroke(cushion, [(0., .681), (1., .681)], 2.11, GILT, metal=.83, depth=.00044, dash=.0057)
    banding = h.loft(ENAMEL, [(76, 103, 135), (80, 105, 137), (86, 101, 134), (118, 99, 124),
                        (133, 105, 130), (143, 108, 134)], 48, warp=peaks, density=1.85, free="v0 v1")
    h.lining(banding, GRIEF)
    h.trim(banding, OLD, v=.011, r=3.6)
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
    # Fretting under the folded gold edge has eaten through the cream
    # coating in places. The jet collets leave a darker circular seat.
    wear = Random(52327)
    for edge, sign in ((.061, 1), (.957, -1)):
        line = [(u, edge+sign*(.01+.034*sin(16*pi*u))) for u in lin(86)]
        stroke(banding, line, 5.19, (95, 62, 33), depth=-.00036, opacity=.71, rough=.5)
        for _ in range(123):
            x, y = banding.xy(wear.random(), edge+sign*wear.uniform(.014, .147))
            banding.mark("blot", x=x, y=y, r=wear.uniform(.00062, .00316), run=.66,
                         colour=wear.choice((TARNISH, GILT, (78, 42, 18))),
                         opacity=wear.uniform(.31, .76), rough=.53, h=-.00014)
    for u in (.125, .25, .375, .625, .75, .875):
        x, y = banding.xy(u, .541)
        banding.mark("blot", x=x, y=y, r=.0131, run=1.03, colour=(103, 63, 31),
                     hard=.75, rough=.46, opacity=.57, detail=28.)
        h.pin(banding, GOLD, u, .541, 12.41, n=12)
        h.pin(banding, JET, u, .54, 8.4, n=12, lift=6.)
    # An old fork in the enamel traverses one of the chasings.
    for sign, path in ((-1, [(.12, .57), (.111, .36), (.099, .31), (.102, .16), (.089, .08)]),
                       (1, [(.109, .438), (.096, .52), (.08, .434), (.067, .459)])):
        stroke(banding, [(.5+sign*u, v) for u, v in path], 1.8, TARNISH, rough=.52,
               opacity=.81, depth=-.00048)
    # A pear cut from jet sits just above the brow.
    h.loft(OLD, [(33, 0, 0, 0, -115), (46, 12, 8, 0, -129), (61, 20, 13, 0, -133),
                (78, 19, 14, 0, -132), (99, 12, 10, 0, -129), (126, 0, 0, 0, -127)],
           12)
    jewel = h.loft(dict(JET, colour=(44, 32, 29)),
                   [(46, 0, 0, 0, -141), (57, 11, 7, 0, -143), (66, 14, 9, 0, -145),
                    (76, 13, 8, 0, -144), (91, 7, 6, 0, -141), (109, 0, 0, 0, -137)],
                   10, density=2.15)
    for u in (.369, .622):
        stroke(jewel, [(u, .12), (u-.061, .31), (u-.038, .581)], 1.36,
               (137, 88, 52), taper=.006, rough=.24, opacity=.68, smooth=8)
    for sign in (-1, 1):
        pts = [(0, 40, -129, 2.), (13, 54, -140, 3.), (16, 71, -143, 2.6), (10, 95, -139, 1.9), (0, 117, -131, 1.7)]
        h.pipe(GOLD, [(sign*x, y, z, d) for x, y, z, d in pts], n=7, steps=17, guide=Z)
        for x, y, z in ((13, 63, -146), (11, 83, -143)):
            h.pipe(GOLD, [(sign*x, y, z+5, 2.82), (sign*(x-1), y-1, z, 2.44),
                          (sign*(x-4), y-2, z-4, 1.92), (sign*(x-8), y, z-3, 0)],
                   n=6, guide=Y, steps=6)
        bud(h, [(sign*13, 69, -131, 6), (sign*21, 97, -132, 7),
               (sign*42, 123, -129, 6), (sign*59, 151, -108, 4),
               (sign*61, 193, -99, 0)], steps=15, mat=BONE)
        bud(h, [(sign*36, 117, -127, 6), (sign*47, 114, -136, 4),
               (sign*76, 132, -116, 0)], steps=9, mat=GOLD)
        # The earring is riveted to a narrow hinge hanging from the
        # coronet. The post behind the face of the jewel enters the veil.
        ear = h.turn((sign*93, 36, -66), ry(-sign*.75))
        cuff = ear.loft(GRIEF, [(-15, 4, 7, 0, 6), (0, 15, 12, 0, 8),
                               (15, 12, 11, 0, 7), (29, 8, 8, 0, 5),
                               (39, 12, 9, 0, 5), (53, 10, 4, 1, 15)], 12, caps="lh")
        for d in (-1, 1):
            ear.pipe(GOLD, [(d*11, 12, -2, 2.56), (d*7, 23, -2, 1.87),
                            (d*5, 29, -3, 1.68), (d*10, 37, -.4, 2.29),
                            (d*11, 47, 6, 1.84)], n=6, steps=9)
        ear.pin(cuff, GOLD, .5, .744, 4.82, n=10)
        ear.pin(cuff, JET, .5, .487, 4.61, n=10)
        hoop(ear, GOLD, (0, 0, 0), (15, 19), 3.7, n=15, k=6)
        ear.bead(OLD, O, (12, 16, 6), n=10, steps=5)
        # Three small prongs hold the dark pear in its setting.
        for d in (-1, 1):
            ear.pipe(GOLD, [(d*11, 8, -1, 2.11), (d*7, 7, -4, 1.71),
                         (d*4, 5, -8, 1.42), (d*2, 4, -7, .0)], n=6, guide=Y)
        ear.bead(JET, (0, 0, -4), (7.4, 11, 5.), n=11, steps=6)
        ear.bead(GOLD, (0, -9, -6.2), (3.4, 4., 3.28), n=8, steps=4)
        for i in range(3):
            hoop(ear, BRASS, (0, -22-13*i, -2), (5, 9), 1.68,
                 normal=(.91 if i%2 else .03, 0., 1.), n=9, k=5)
        pendant = ear.loft(ENAMEL, [(-113, 0, 0), (-107, 3, 3), (-89, 8, 8),
                               (-69, 10, 10), (-56, 7, 7), (-52, 3, 3)], 10, caps="h", density=1.64)
        for d in (-1, 1):
            stroke(pendant, [(.5+d*.065, .91), (.5+d*.132, .76), (.5+d*.114, .53),
                             (.5+d*.03, .152)], 1.56, GILT, metal=.83, smooth=9)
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
