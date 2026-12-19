"""Veiled cap with a wicker core. The mesh on the brow is wire with open
interstices. Heat-darkened canvas covers the face below the eyes.
"""
from math import cos, pi, sin

from .cut import Y, add, compose, frame, lin, locus, mix, ry, rz, smooth
from .palette import BRASS, GILT, GLOVE, SABLE, VOID, WHEAT, dash, nail, stroke
from .sealer import MOSS, PINE, JUTE, TOBACCO, CUIR, CERISE, CORD, THREAD, PATINA, sap

SIEVE = dict(name="cloth", colour=(31, 29, 25), weft=(35, 27, 19), relief=.41, weave="twill", grime=.54)
WIRE = dict(SABLE, tint=(107, 105, 95), coat=dict(colour=(63, 59, 46), metal=.43, rough=.52, hold=.15))
BARK = dict(CUIR, colour=(69, 58, 33), raw=(95, 81, 39))
SPRING = dict(JUTE, colour=(48, 106, 82), weft=(68, 115, 91), weave="twill", fade=.21, wrinkle=.51)
FLESH = dict(name="plain", colour=(134, 75, 47), rough=.56, vary=.15)
EYE = dict(name="plain", colour=(179, 119, 63), rough=.345, vary=.11)
POLLEN = dict(name="plain", colour=(213, 144, 63), rough=.29, metal=.114)


def brim(f):
    def slope(p, a, t):
        x, y, z = p
        dropped = smooth(t, .54, 0.)
        x-=15*dropped
        y+=smooth(t, 1, .61)*(9*sin(a+.37)+5*cos(3*a+.16))+dropped*(17*sin(a)-6*cos(5*a))
        y+=max(cos(a), 0.)*(19*dropped+4*smooth(t, .54, .11))
        z+=7*sin(a)*dropped
        return x, y, z
    # Lower reed dome covered with stitched green oilcloth.
    pattern = [(-12, 236, 215, 0, -12), (-8, 231, 211, 0, -12), (6, 212, 190, 0, -12),
             (24, 161, 157, 0, -10), (46, 131, 137, 0, -7), (58, 121, 125, -1, -5),
             (78, 114, 119, -4, -1), (106, 99, 102, -9, 4), (124, 87, 84, -13, 6),
             (141, 63, 61, -16, 11), (151, 40, 44, -18, 14), (157, 15, 12, -19, 16),
             (159, 0, 0, -19, 16)]
    cap = f.loft(SPRING, pattern, 42, warp=slope, density=1.41, free="v0")
    inside = f.lining(cap, BARK, density=.82)
    cap.zone(PINE, v1=cap.vs[2], h=.0012)
    cap.zone(CUIR, v0=cap.vs[4], v1=cap.vs[6], h=.0012)
    sap(cap, 67, .47)
    for k in range(14):
        a = (k+.5)/14
        stroke(cap, [(a, .021), (a, .34), (a+.004, .56), (a, .89)], 2.21,
               (43, 73, 53), depth=-.00078, smooth=11)
        stroke(cap, [(a-.004, .071), (a-.004, .95)], 1.26,
               (191, 164, 92), proud=.00029, dash=.0062)
        stroke(inside, [(a, .01), (a, .54)], 5.7, (95, 72, 37), proud=.00087)
    for t in (cap.vs[1], cap.vs[4], cap.vs[6]):
        stroke(cap, [(0, t), (1, t)], 2.4, THREAD, depth=.00034, dash=.0061)
    f.trim(cap, TOBACCO, v=0, r=5.1, n=7)
    f.trim(cap, PATINA, v=cap.vs[4], r=3.4, n=6, lift=1.6)
    f.trim(cap, CORD, v=cap.vs[6], r=3.1, n=6, lift=1.3)
    # Oiled brim ferrules over the joins between adjacent lengths of reed.
    for i in range(7):
        a = (i+.5)/7
        pt, normal = f.place(cap, a, .036, 2.1)
        p = f.turn(pt, frame(normal))
        p.loft(PATINA, [(-5, 9, 13), (3, 9, 13), (6, 5, 9), (8, 0, 0)], 7, density=.77)
        nail(cap, a, .181, 3.8, colour=WHEAT)
        nail(cap, a, .359, 3.28, colour=GILT)
    # Narrow wax seal pierced by a forked bodkin at the left temple.
    a = .343
    pt, normal = f.place(cap, a, (cap.vs[4]+cap.vs[6])*.5, 6.1)
    p = f.turn(pt, frame(normal, Y))
    settings = p.loft(PATINA, [(-11, 21, 21), (-3, 28, 28), (2, 29, 29), (6, 24, 24)], 16)
    p.loft(CERISE, [(0, 25, 25), (8, 22, 22), (10, 18, 18), (11, 0, 0)], 16)
    p.pipe(BRASS, [(-13, 10, 0), (3, 13, 1), (14, 10, 0)], 2.47, 5)
    for side in (-1, 1):
        p.pipe(BRASS, [(-4, 10, 0, 1.3), (2, 12, side*6, 3.6), (10, 10, side*12, 0)], n=5)
        p.pipe(PATINA, [(0, -5, 0, 3.1), (38, 1, 7*side, 2.35),
                        (67, -6, 9*side, 1.7), (84, -10, 11*side, 0)], n=6)
    return cap


def brow(f):
    """The rim casts through the gauze on a very narrow strip of the face."""
    veil = f.loft(PINE, [(-133, 54, 67, 0, -1), (-102, 71, 83, 0, -6), (-58, 83, 93, 0, -8),
                      (-5, 82, 94, 0, -8), (53, 89, 91, 0, -4), (78, 78, 79)], 18, caps="lh")
    face = f.loft(FLESH, [(-96, 54, 33, 0, -57), (-58, 68, 31, 0, -72), (-35, 71, 34, 0, -76),
                       (-25, 71, 32, 0, -75), (-12, 72, 29, 0, -75), (-3, 74, 35, 0, -76),
                       (12, 75, 35, 0, -73), (39, 68, 37, 0, -69), (60, 54, 32, 0, -57)],
                21, power=.73, span=(-1.73, 1.73), density=1.71)
    face.zone(SIEVE, v1=.364)
    for s in (-1, 1):
        # The lids leave a narrow wedge of amber in the shadow of the hood.
        p = f.turn((s*31, -15, -103.7), compose(ry(-s*.212), rz(.166*s)))
        p.bead(FLESH, (2*s, -9, -.6), (21, 10, 5), 10, 5)
        p.bead(VOID, (0, 0, -1.7), (16.4, 6.1, 4.9), 12, 5)
        p.bead(EYE, (0, 0, -4.2), (12.3, 3.69, 4.2), 12, 5, density=1.12)
        p.bead(POLLEN, (-2*s, -.2, -7.3), (4.1, 4.1, 3.1), 9, 5)
        p.bead(VOID, (-2*s, -.2, -9.6), (2.18, 3.31, 1.2), 8, 4)
        p.pipe(FLESH, [(-16*s, 0, -2.3, 3), (-7*s, 3, -6, 2.8), (6*s, 4, -6, 3.7),
                      (18*s, 0, -3, 1.3)], n=6)
        p.pipe(GLOVE, [(-18*s, 7, -5, 2.4), (-4*s, 12, -6, 4.8), (16*s, 9, -4, 4),
                      (28*s, 2, -1, 0)], steps=8, n=6)
    f.loft(FLESH, [(-41, 13, 13, 0, -114), (-30, 9, 13, 0, -111), (-12, 7, 9, 0, -106),
                  (11, 11, 8, 0, -104)], 11)
    f.loft(SIEVE, [(-127, 58, 75, 0, -17), (-100, 73, 88, 0, -25), (-73, 84, 86, 0, -43),
                  (-44, 87, 87, 0, -42), (-34, 88, 82, 0, -37), (-30, 82, 70, 0, -33)], 17,
           span=(-1.47, 1.47), power=.83, caps="")
    f.pipe(PINE, [(-77, -8, -68, 12), (-44, -25, -110, 7), (0, -31, -126, 6),
                 (44, -25, -110, 7), (77, -8, -68, 12)], n=7, steps=17, guide=Y)


def screen(f):
    # Woven wire darted out over the nose and set into hide at both ends.
    # Only the support below the eyes is solid. Diagonals are true filaments.
    def point(u, v):
        a = mix(-1.211, 1.211, u)
        w = mix(102, 114, v)
        d = 143-5*v+15*sin(pi*v)
        y = mix(-117, 31, v)+9*abs(sin(a))*cos(v*pi/2)
        return w*sin(a), y, -d*cos(a)-4
    net = f.sheet([[point(t, v) for t in lin(22)] for v in lin(7) if v<=.501],
                SIEVE, flip=True, density=1.16)
    dash(net, "v", 4, 6)
    for v in [0, .45]:
        path = [point(t, v) for t in lin(25)]
        f.pipe(BARK, path, 5.6, 7, guide=Y)
    for side in (-1, 1):
        u = 0. if side<0 else 1.
        path = [point(u, t) for t in lin(9)]
        f.pipe(CUIR, path, 7.3, n=7)
        f.pipe(BRASS, [add(p, (side*4, 0, -4)) for p in path], 2.96, n=5)
    for direction in (-1, 1):
        for k in range(-9, 23):
            offset = (k+.5)/22
            x0 = max(0., offset)
            x1 = min(1., offset+.397)
            if x1<=x0:
                continue
            path = []
            for x in locus(x0, x1, 8):
                t = (x-offset)/.397
                p = point(x if direction>0 else 1-x, t)
                path.append(add(p, (0, 0, -2.21 if direction>0 else -1.42)))
            f.pipe(WIRE, path, 1.14, n=4)
    for v in (0., .45):
        for u in (.08, .31, .5, .69, .92):
            f.bead(PATINA, point(u, v), (4.1, 4.1, 7.7), 7, 4)
    for u in (.082, .919):
        f.pipe(BRASS, [add(point(u, t), (0, 0, -1)) for t in lin(9)], 2.1, n=6)
    return net


def coif(f):
    # A row of pressed gathers follows the neck. Two front ends cross over
    # the larynx to meet the upper corners of the apron.
    def fold(p, a, t):
        x, y, z = p
        ridges = .042*sin(14*a+1.6*t)+.019*sin(21*a-.8*t)
        hem = 1-smooth(t, 0, .62)
        return x*(1+ridges), y+hem*(18*sin(a*3+1.1)-23*cos(a))+4*cos(2*a), z*(1+ridges)
    wrap = f.loft(MOSS, [(-226, 151, 135, 0, 4), (-197, 146, 128, 0, 1), (-169, 136, 121, 0, -1),
                     (-138, 121, 114, 0, -6), (-119, 113, 119, 0, -14), (-95, 109, 118, 0, -14),
                     (-72, 119, 119, 0, -17), (-36, 122, 127, 0, -14), (-3, 137, 133, 0, -15),
                     (25, 126, 126, 0, -9), (57, 105, 107, 0, -6)], 37, warp=fold,
                span=(1.03, 2*pi-1.03), free="u0 u1 v0", density=1.23)
    f.lining(wrap, PINE, density=.53)
    wrap.zone(PINE, v1=.095, h=.0011)
    dash(wrap, "v", 6, 6.7, THREAD, 1.61)
    dash(wrap, "u", 4.9, 5, THREAD, 1.4)
    for i in range(9):
        u = (i+.5)/9
        stroke(wrap, [(u, .028), (u+.004, .34), (u-.011, .73), (u, .93)], 2.36,
               (55, 112, 89), smooth=15)
        nail(wrap, u, .049, 4.2)
    f.trim(wrap, CUIR, v=.019, n=5, r=4, lift=1.2)
    for u in [0, 1]:
        f.trim(wrap, BARK, u=u, n=6, r=4.7, lift=1.2)
    collar = f.loft(PINE, [(-238, 111, 118), (-211, 124, 122), (-184, 120, 117), (-158, 109, 108),
                        (-126, 105, 118, 0, -14), (-108, 101, 135, 0, -9), (-81, 103, 136, 0, -8)],
                  25, span=(-1.413, 1.413), density=1.05, free="v0")
    f.lining(collar, PINE, density=.37)
    dash(collar, "v", 5, 6)
    f.trim(collar, TOBACCO, v=.029, n=6, r=5, lift=1)
    for side in (-1, 1):
        knot = [(side*96, -77, -75, 15), (side*70, -121, -113, 23),
              (side*39, -159, -111, 17), (side*1, -194, -119, 12),
              (side*-37, -229, -114, 7)]
        f.pipe(MOSS, knot, guide=Y, n=7, steps=14)
    # Rolled lengths of saffron silk under the asymmetrical ear fastening.
    for j in range(3):
        path = [(-102, -54, -71, 3.1), (-131, -81, -68+j*11, 3.1),
              (-133, -137+13*j, -75+j*18, 3.4), (-137, -173+14*j, -84+j*18, 2.47)]
        f.pipe(CORD, path, n=6, steps=8)
        tip = path[-1][:3]
        f.bead(PATINA, tip, (5.1, 6.2, 5.1), 8, 5)
        f.turn(tip).loft(CERISE if j==1 else TOBACCO,
                         [(-42, 0, 0), (-38, 11, 9), (-26, 8, 7), (-8, 4.4, 4.4), (0, 3.4, 3.4)], 8)
    f.bead(PATINA, (-104, -55, -72), (9, 14, 13), 10, 5)


def crown(b):
    f = b.form(3)
    brow(f)
    coif(f)
    screen(f)
    brim(f)
