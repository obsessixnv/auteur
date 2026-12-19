"""The Lower Root watchman's shield doubles as a winding frame."""
from math import sin, cos, pi
from random import Random
from . import vigil, bearings
from .cut import Y, X, Z, frame, lin, locus, hoop, unit
from .palette import VOID, stroke
from .seep import SILT, LIP, RIM, DEW, TRESSES, stain, pendant

GROUND = dict(vigil.BLACK, colour=(37, 61, 58), chip=.29, soil=.49, rough=.42)
PALE = dict(TRESSES[4], colour=(227, 208, 164), second=(171, 146, 111), rough=.41)
OLD_BRONZE = dict(SILT, coat=dict(colour=(91, 83, 61), metal=.61, rough=.39, hold=.11),
                  tint=(202, 138, 72), wear=.67)


def _beam(t, upper):
    if upper:
        return 279.*t, 461.-113.*t*t+58.*t+23.*sin(pi*t)
    return 183.*t-9., -219.+112.*t*t-33.*t


def _at(x, y, lift):
    return x, y, vigil._depth(x)-lift


def _rail(h, upper):
    """Hollow eyes in the two bowed rails. Each seat is normal to the shield."""
    rings = 13 if upper else 9
    path = [_beam(t, upper) for t in locus(-1., 1., 29)]
    points = [(*_at(x, y, 2.), 7.7, 29.) for x, y in path]
    h.pipe(OLD_BRONZE, points, n=10, guide=Z, caps="lh", density=1.43)
    for side in (-1, 1):
        wire = [_at(x, y+side*22., 6.) for x, y in path[1:-1]]
        h.pipe(LIP, wire, r=3.1, n=5, guide=Z, caps="lh")
    eyes = []
    for t in locus(-.93, .93, rings):
        x, y = _beam(t, upper)
        axis = unit((120.*x/122500., 0., -1.))
        h.turn(_at(x, y, 6.7), frame(axis, X)).loft(
            VOID, [(0., 13., 13.), (4.1, 12.6, 12.6)], 12, caps="h", density=.44)
        hoop(h, LIP, _at(x, y, 10.1), (12., 13.7), 3.35, normal=axis, n=11, k=5)
        eyes.append((x, y))
    return eyes


def _grounds(h, hull):
    """The punched plate is painted to the boards. Rain stains below the
    fastening holes run down each stave parallel to its grain."""
    uv = bearings._mapping(h, hull)
    stain(hull, 84, 3498)
    rng = Random(782)
    for j in range(19):
        y = 437.-39.*j
        half = 6-min(3, max(0, j-13))
        for k in range(-half, half+1):
            x = k*39.+18.*(j%2)
            if y > _beam(x/279., True)[1]-42. or y < _beam((x+9.)/183., False)[1]+32.:
                continue
            u, v = uv(x, y)
            a, b = hull.xy(u, v)
            hull.mark("hole", x=a, y=b, r=rng.uniform(.0051, .0078),
                      depth=.00373, rim=rng.choice((RIM, DEW, (60, 68, 61))))
            if rng.random() < .39:
                stroke(hull, [(u, v), (u, v-rng.uniform(.026, .089))],
                       rng.uniform(2.44, 4.12), (142, 84, 41), rough=.67,
                       opacity=.58, depth=-.0002, taper=.0064)
    for side in (-1., 1.):
        # The rain has discoloured the old bands of pale paint.
        for shift, width, colour in ((0., 11.7, (166, 157, 125)), (18., 3.1, RIM)):
            coords = [uv(side*(x-shift), y) for x, y in
                      ((12, -461), (88, -306), (167, -98), (264, 342), (277, 475), (15, 529))]
            stroke(hull, coords, width, colour, rough=.67, opacity=.74, smooth=29, depth=.00035)
    for i in range(41):
        x = rng.uniform(-196., 197.)
        y = rng.uniform(56., 475.)
        stroke(hull, [uv(x, y), uv(x+8., y-82.)], rng.uniform(.73, 2.3),
               (179, 134, 72), opacity=.68, taper=.013, depth=-.0003)


def _wind(h, hull):
    _grounds(h, hull)
    high, low = _rail(h, True), _rail(h, False)
    rng = Random(42193)
    # Two opposed fans run into a single eye on the shield hand. A few have
    # already been clipped away, leaving wax-beaded tails twisting loose.
    for i, (x0, y0) in enumerate(high):
        j = (i+3)%9
        if i >= 9:
            j = 1
        x1, y1 = low[j]
        for k in range(3 if i < 9 else 4):
            w = rng.uniform(2.84, 5.37)
            offset = rng.uniform(-6., 6.)
            bow = rng.uniform(-15., 3.) if i >= 6 else rng.uniform(-32., -6.)
            phase = rng.uniform(0., 2.*pi)
            mat = rng.choice((PALE, PALE, TRESSES[4], TRESSES[2]) if i >= 6 else
                             (TRESSES[2], TRESSES[0], TRESSES[3], TRESSES[4]))
            points = []
            for t in [0., *locus(.026, .974, 12), 1.]:
                curve = sin(pi*t)
                x = x0+(x1-x0)*t+offset+(bow+3.1*sin(17.*t+phase))*curve
                y = y0+(y1-y0)*t
                lift = 13.8+(-6.3 if i < 6 else 1.6)*curve+.47*cos(9.*t+phase)
                if t == 0. or t == 1.:
                    lift = 8.6
                points.append((*_at(x, y, lift), w*(1.+.17*sin(26.*t+phase)), w*.72))
            h.pipe(mat, points, n=5, guide=Z, density=.57)
    for i in (0, 1, 1, 1, 2, 4, 4, 4, 5, 6, 8):
        x, y = low[i]
        length = rng.uniform(41., 86.) if i in (0, 8) else rng.uniform(94., 189.)
        drift, phase = rng.uniform(-4., 17.)-.24*x, rng.uniform(-pi, pi)
        points = [_at(x+drift*t+5.9*sin(10.*t+phase), y-length*t, 13.7+1.6*cos(9.*t))
                  for t in lin(8)]
        points[0] = _at(x, y, 8.6)
        pendant(h, points, rng, rng.uniform(2.54, 4.71), rng.choice((2, 3, 4)), guide=Z)
    for i in (0, 3, 5, 6, 8, 10, 11, 12):
        x, y = high[i]
        # Three fine turns of waxed thread bind the roots at the rail.
        for j in range(3):
            thread = [_at(x+t*8., y-12.4-j*3.4+1.6*t, 15.+4.*(1.-t*t))
                      for t in locus(-1., 1., 7)]
            h.pipe(LIP, thread, r=1.87, n=5, guide=Y)
    bearings._stud(h, LIP)


def shield(b):
    vigil.shield(b, facing=GROUND, emblem=_wind)
