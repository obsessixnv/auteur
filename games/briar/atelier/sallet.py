"""Equipment of the blind oath-keeper at the foot of the court."""
from math import cos, sin, pi
from random import Random

from . import arms, vigil
from .cut import X, Y, Z, O, band, frame, hoop, lin, locus, smooth, pair
from .palette import (VOID, OLD, BRASS, SABLE, FROST, HONE, WIRE, HIDE, GLOVE, CORD,
                      INK, WHEAT, stroke, nail, dash, filets, score)

# Ash dust in wool contrasts with the black gum used to protect beaten iron.
SMOKE = dict(vigil.ASH, colour=(136, 122, 102), weft=(121, 112, 96), weave="twill",
             fade=.129, grime=.86, relief=.74, rough=.79)
COWL = dict(SMOKE, colour=(165, 149, 126), weft=(145, 132, 117),
            wrinkle=1.48, pitch=.0021, fade=.185, weave="herringbone")
ASHES = dict(vigil.DUN, colour=(73, 62, 53), weft=(65, 53, 46), relief=.82, fade=.12)
COLD = dict(SABLE, tint=(166, 168, 160), coat=dict(colour=(59, 57, 55), metal=.69,
            rough=.329, hold=.14), rough=.446, wear=.488, scratch=.462, hammer=.000227)
IRON = dict(COLD, tint=(188, 180, 161), rough=.374, wear=.613,
            coat=dict(colour=(79, 74, 65), metal=.668, rough=.361, hold=-.049))
RUSSET = dict(OLD, tint=(166, 113, 62), film=.82, rough=.444,
              patina=dict(amount=.43, bloom=(77, 91, 73), deep=(46, 39, 27)))
LATHE = dict(BRASS, tint=(206, 164, 104), film=.72, rough=.373)
CABLE = dict(CORD, colour=(87, 67, 45), second=(59, 45, 28), twist=.0066)
MESH = dict(WIRE, pitch=.0086, tint=(89, 84, 76), under=(24, 21, 21), rough=.589,
            patina=dict(WIRE["patina"], amount=.482))


def _aventail(b, h):
    # Mail follows the head under the linen rolls at the collar.
    def drape(p, a, t):
        x, y, z = p
        r = 1.+(.016+.031*(1.-t))*cos(11*a+.6*t)
        return x*r, y-18.*cos(a)**2*(1-t), z*r
    rings = b.seam(3, lambda p: pair(2, 3, smooth(p[1], -188., -97.)))
    rings.loft(MESH, [(-224, 122, 114, 0, 20), (-184, 122, 116, 0, 17),
                        (-169, 119, 111, 0, 15), (-161, 114, 109, 0, 13),
                        (-148, 112, 108, 0, 9), (-111, 111, 117, 0, 6),
                        (-87, 98, 109, 0, 4), (-61, 96, 116), (-24, 98, 112)],
                  32, warp=drape, density=1.66, free="v0")
    # A dirt-blackened band is still visible through the sight.
    for i, mat in enumerate((ASHES, vigil.BIND)):
        def winding(p, a, t):
            x, y, z = p
            r = 1.-.016*cos(2*pi*t)+.014*sin(a*8+t)
            return x*r, y+(11-17*i)*sin(a)+6*sin(3*a+t), z*r-7*cos(a)**6
        bandage = h.loft(mat, [(y, 89+i*3-2*cos(t*2*pi), 120+i*4-3*cos(t*2*pi))
                               for t, y in zip(lin(7), locus(-32+i*21, 36+i*11, 7))],
                         18, span=(-1.5, 1.5), warp=winding, density=1.64, free="v0 v1")
        dash(bandage, inset=4., pitch=5.1, colour=(144, 106, 71))
    stroke(bandage, [(.18, .34), (.42, .37), (.71, .31)], 1.6, (75, 58, 46), depth=.00059)
    for u in (.34, .497, .652):
        nail(bandage, u, .407, 2.67, WHEAT)


def _skull(h):
    def flute(p, a, t):
        x, y, z = p
        f = smooth(y, 53., 135.)
        r = 1.+(.012+.014*f)*cos(10*a+.08*sin(pi*t))+.006*sin(16*a)
        nape = max(0., -cos(a))**4
        return x*r, y-79*nape*(1.-f)**2-7*cos(a)*(1.-smooth(y, 146., 191.)), z+(z-21.)*(r-1.)+12*nape*(1.-t)**4
    top = h.loft(IRON, [(40, 115, 150, 0, 14), (47, 118, 151, 0, 13),
                 (55, 116, 144, 0, 8), (73, 113, 137, 0, 5), (97, 105, 129, 0, 2),
                 (124, 92, 116, 0, 3), (149, 73, 94, 0, 6), (164, 52, 74, 0, 11),
                 (178, 36, 51, 0, 16), (189, 14, 23, 0, 19), (192, 0, 0, 0, 21)],
                 40, warp=flute, density=1.48, free="v0")
    h.trim(top, RUSSET, v=.046, r=2.63, n=5)
    h.lining(top, GLOVE, density=.23)
    h.loft(VOID, [(-123, 87, 105), (-72, 93, 115), (-2, 101, 110),
                 (17, 106, 108), (53, 103, 114), (78, 98, 116)], 20)
    # Padded hinges close the temples without narrowing the front of the sight.
    for side in (-1., 1.):
        x = 1.28*side
        h.loft(GLOVE, [(-76, 95, 118), (-41, 105, 124), (0, 114, 126),
                       (28, 116, 132), (66, 105, 124)], 10, span=(x-.513, x+.513))
    for i in range(-4, 6):
        u = (i+4.5)*.1
        for sign in (-1, 1):
            stroke(top, [(u, .142), (u+sign*.026, .23), (u+sign*.021, .51),
                         (u, .788)], 1.99, (154, 126, 84), smooth=13,
                   depth=-.00043, rough=.386, metal=.795, shade=.12, taper=.028)
        nail(top, u, .181, 3.8, (164, 132, 88))
    # The helmet is raised in two pieces. A folded, filed keel covers
    # their seam from brow to tail, with a binding on the beaten ridge.
    track = [(-147, 53, 12, 8), (-137, 88, 10, 8), (-118, 117, 9.5, 8),
             (-95, 144, 8, 9), (-63, 168, 7, 11), (-31, 186, 6, 12),
             (-6, 193, 5, 14), (24, 198, 5, 16), (59, 187, 6, 13),
             (97, 165, 7, 12), (126, 131, 8, 12), (139, 94, 9, 11),
             (147, 43, 9, 11), (152, 15, 10, 11), (161, -9, 11, 10), (176, -28, 12, 9)]
    spine = h.pipe(COLD, [(0, y, z, w, d) for z, y, w, d in track], n=10, steps=31, caps="lh")
    h.trim(spine, LATHE, u=.5, r=2.61, n=6)
    for i in range(9):
        for sign in (-1, 1):
            nail(spine, .5+sign*.241, .103+.092*i, 1.97, WHEAT)
    # Lapped tail lames broaden towards the nape.
    for i in range(2):
        def step(p, a, t):
            x, y, z = p
            nape = max(0., -cos(a))
            return x, y-64.*nape**2-16*(1.-t)*nape**6, z+nape*(29.-11.*t+7*i)
        back = h.loft(COLD if i else IRON,
                      [(y-28*i, x-i*2, z+3*i, 0, 9.) for y, x, z in
                       ((-2, 117, 131), (4, 119, 132), (12, 115, 130), (38, 111, 125), (57, 108, 119))],
                      22, span=(1.12, 2*pi-1.12), warp=step, density=1.25, free="u0 u1 v0")
        h.lining(back, GLOVE)
        h.trim(back, RUSSET, v=0., r=2.4)
        filets(back, count=9)
        for u in (.145, .855):
            h.pin(back, LATHE, u, .275, r=4.33)


def _visage(h):
    # The slit opens above a pointed bevor. Keep the lips
    # well clear of the winding behind them, even at the temples.
    def nose(p, a, t):
        x, y, z = p
        bridge = max(0., cos(a))**14
        return x, y-11.*bridge-6*cos(a)**2*(1.-t), z-18*bridge
    visor = h.loft(COLD, [(-109, 77, 91, 0, -13), (-101, 84, 94, 0, -14),
                   (-91, 91, 101, 0, -14), (-62, 98, 112, 0, -15),
                   (-29, 103, 119, 0, -16), (-14, 106, 122, 0, -17),
                   (-8, 108, 127, 0, -18), (0, 108, 129, 0, -18),
                   (7, 106, 123, 0, -16)], 32, span=(-1.69, 1.69),
                   warp=nose, density=1.49, free="u0 u1 v0 v1")
    h.lining(visor, GLOVE)
    h.trim(visor, RUSSET, v=.041, r=3.1)
    h.trim(visor, IRON, v=.867, r=2.63)
    h.trim(visor, LATHE, u=.5, r=2.71, lift=1.16)
    filets(visor, count=11)
    # Wide breaths descend between round-backed ribs. Two broken ribs
    # were patched with brazen splints.
    for side in (-1, 1):
        for i in range(5):
            u = .5+side*(.053+i*.041)
            lo, hi = .26+.018*i, .676-.008*i
            stroke(visor, [(u, lo), (u+side*.013, hi)], 7.4, (16, 12, 11), depth=-.0034,
                   shade=.72, rough=.846, metal=.054, taper=.007)
            for v in (lo, hi):
                x, y = visor.xy(u+(side*.013 if v==hi else 0.), v)
                visor.mark("hole", x=x, y=y, r=.0038, depth=.003, rim=(139, 109, 66))
            path = [(*h.place(visor, u+side*(.017+.013*t), lo-.031+(hi-lo+.042)*t, 1.2)[0],
                   1.56+1.93*sin(t*pi)) for t in lin(6)]
            h.pipe(RUSSET if side<0 and i in (0, 1) else IRON, path, n=6)
        for v in (.229, .761):
            h.pin(visor, LATHE, .5+side*.334, v, r=4.88, n=8)
        for t in (.317, .384, .442):
            score(visor, (.5+side*.277, t), (.5+side*.339, t+.187), 2.13)
    # Projecting visor brow. The eyes remain wrapped and in deep shade.
    def arch(p, a, t):
        x, y, z = p
        return x, y-19.*cos(a)**8-16*sin(a)**6, z-8*cos(a)**12
    brow = h.loft(IRON, [(32, 99, 122, 0, -13), (35, 122, 154, 0, -14),
                 (42, 129, 158, 0, -15), (53, 123, 148, 0, -9),
                 (71, 114, 139, 0, -7), (80, 112, 134, 0, -6)],
                 32, span=(-1.73, 1.73), warp=arch, density=1.49, free="u0 u1 v0")
    h.lining(brow, GLOVE)
    h.trim(brow, RUSSET, v=.463, r=3.2)
    h.trim(brow, COLD, v=.938, r=2.5)
    stroke(brow, [(0., .68), (1., .68)], 2.1, WHEAT, metal=.7, rough=.395, depth=-.00036)
    for sign in (-1, 1):
        for t in locus(.054, .426, 6):
            h.pin(brow, LATHE, .5+sign*t, .786, 3.8)
        center = pi*.5*sign
        hinge = h.loft(IRON, [(-85, 98, 111), (-63, 107, 117), (-45, 114, 122),
                       (-9, 120, 128), (34, 117, 136), (55, 109, 130), (73, 104, 121)],
                     11, span=(center-.513, center+.65), free="u0 u1 v0")
        h.trim(hinge, RUSSET, v=.071, r=2.)
        for u in (.054, .946):
            stroke(hinge, [(u, .02), (u, .93)], 2.24, WHEAT, depth=-.00036)
        axle = h.turn((sign*114, 13, -12), frame((sign, .083, -.18), Y))
        axle.loft(RUSSET, [(-7, 22, 22), (1, 25, 25), (5, 26, 26), (8, 21, 21),
                          (9, 18, 18), (11, 19, 19)], 15, caps="h", free="v0 v1")
        axle.loft(LATHE, [(8, 11, 11), (13, 14, 14), (17, 11, 11), (18, 9, 9)],
                  8, caps="h")
        axle.pipe(COLD, [(0, 18, -8), (0, 18, 8)], r=1.4, n=5)


def helm(b):
    h = b.form(3)
    h.loft(VOID, [(-147, 69, 76), (-113, 77, 88), (-56, 86, 106), (-8, 91, 114),
                 (36, 91, 119), (88, 82, 97), (133, 52, 64), (159, 0, 0)], 26, caps="l")
    _aventail(b, h)
    _skull(h)
    _visage(h)


def _patina(c, rng):
    # Old steel tends to go red in the hollow below a returned edge.
    # A few darker scars interrupt the silver of the handled places.
    if min(c.w, c.h)<.032:
        return
    for i in range(round(47.*c.w*c.h+1.9*c.w)):
        x = rng.uniform(.048, .952)*c.w
        y = rng.uniform(.082, .898)*c.h if i%3 else rng.uniform(.004, .023)
        c.mark("blot", x=x, y=y, r=rng.uniform(.012, .036), detail=191.,
               hard=.074, opacity=.427, colour=(119, 66, 34), metal=.18, rough=.682)
        for _ in range(rng.randrange(7, 24)):
            u = rng.gauss(x, .0131)
            v = rng.gauss(y, .0081)
            c.mark("blot", x=u, y=v, r=rng.uniform(.00097, .0041),
                   run=rng.uniform(.62, 2.1), opacity=.78, h=-.00078,
                   colour=rng.choice(((36, 22, 17), (84, 43, 21), (146, 86, 39))),
                   metal=.28, rough=.699)


def finish(b):
    rng = Random(213431)
    for book in b.books:
        for chart in book.charts:
            for a, d in ((vigil.ASH, SMOKE), (vigil.SHROUD, COWL), (vigil.DUN, ASHES),
                         (vigil.IRON, COLD), (CORD, CABLE)):
                if chart.material == a:
                    chart.material = d.copy()
                for zone in chart.zones:
                    if zone["material"] == a:
                        zone["material"] = d.copy()
            if chart.material in (COLD, IRON):
                _patina(chart, rng)


def _fuller(h):
    # A deep groove leaves a heavy bevel at the spine and a bright,
    # uninterrupted cutting surface from the heel to the swept point.
    rows = [(124, -18, 24, 11.1), (149, -28, 25, 11.), (165, -31, 25, 10.6),
            (202, -34, 25, 9.3), (275, -30, 25, 8.4), (356, -27, 25, 7.6),
            (469, -28, 25, 6.6), (568, -31, 25, 6.2), (637, -36, 25, 5.7),
            (693, -38, 24, 5.2), (728, -37, 23, 4.7), (755, -32, 21, 4.4),
            (798, -23, 18, 3.8), (831, -15, 14, 2.7), (859, -6, 9, 1.8),
            (871, -2, 5, .9), (880, 0, 0, 0)]
    depth = [(0., .41), (.046, .82), (.154, 1.), (.219, .93), (.262, .718),
             (.327, .63), (.411, .66), (.471, .848), (.709, .639),
             (.921, .232), (1., 0.)]
    silver = dict(FROST, tint=(195, 191, 181), rough=.317, film=.281, hammer=.000068)
    groove = dict(COLD, coat=dict(colour=(68, 59, 45), metal=.61, rough=.39, hold=.114))
    for sign in (-1, 1):
        surfaces = [(0, 1, HONE), (1, 2, IRON), (2, 3, silver), (3, 7, groove),
                    (7, 8, silver), (8, 9, HONE), (9, 10, HONE)]
        for a, b, mat in surfaces:
            points = [[(lo+(hi-lo)*u, y, sign*d*s) for u, s in depth[a:b+1]] for y, lo, hi, d in rows]
            c = h.sheet(points, mat, flip=sign<0, density=1.33, free="v1")
            if a==3:
                for u in (.19, .81):
                    stroke(c, [(u, .043), (u, .121), (.5, .139)], 1.84, WHEAT,
                           metal=.82, depth=-.00039, rough=.42)
                for i in range(3):
                    nail(c, .5, .054+.029*i, 1.82)
                stroke(c, [(.5, .164), (.5, .71), (.5, .81)], 1.14, (147, 125, 83),
                       depth=-.00038, taper=.058)
            if a==7:
                for t in (.086, .219, .233, .602, .686):
                    score(c, (.77, t), (.16, t+.019), 1.87)
            if a==8:
                for t in (.12, .28, .291, .482, .68, .728, .733, .763, .851):
                    score(c, (1., t), (.43, t+.008), 1.36)
    h.sheet([[(lo, y, d*sign*.41) for sign in (-1, 1)] for y, lo, _, d in rows],
            IRON, density=.97, free="u0 u1")


def falchion(b):
    h = b.form(16)
    _fuller(h)
    # A single forward quillon curls back over the knuckles. The hilt
    # rolls in the palm during a shield ram. Keep the inside edge well
    # ahead of the wrist as the fighting hand turns under the blade.
    grip = h.loft(HIDE, [(-58, 12, 12), (-53, 16, 16), (-41, 16.3, 16.3),
                         (-2, 16.4, 16.4), (39, 16.3, 16.3), (59, 15, 15), (69, 13, 13)],
                  18, caps="lh", free="v0 v1")
    for t in lin(9):
        stroke(grip, [(0., .062+t*.765), (1., .165+t*.765)], 2.71, INK,
               depth=-.00086, rough=.574)
    h.loft(RUSSET, [(-62, 5, 5), (-60, 13, 13), (-56, 19, 19), (-53, 18, 18), (-51, 15, 15)],
           16, caps="l", free="v0 v1")
    band(h, IRON, -56, 18.7, 18.7, 5.1, n=16, lip=.94)
    band(h, RUSSET, 56, 16.3, 16.3, 7., n=14)
    throat = h.loft(COLD, [(63, 16, 14, 2), (68, 16, 15, 4), (76, 15, 16, 6.5),
                    (93, 18, 18, 7), (108, 19, 17, 5), (124, 24, 16, 2),
                    (148, 29, 14, -1), (165, 31, 11, -4)],
                    18, power=.76, caps="lh", free="v0 v1")
    for u in (.186, .27, .68, .791):
        stroke(throat, [(u, .124), (u+.038, .724), (u, .941)], 2., WHEAT,
               depth=-.00051, rough=.447, taper=.013, metal=.75)
    for sign in (-1, 1):
        bridge = h.turn((11, 98, sign*15), frame((0, 0, sign)))
        bridge.loft(RUSSET, [(-2, 13, 13), (2, 16, 16), (5, 16, 16), (7, 12, 12)], 12, caps="h")
        bridge.loft(LATHE, [(6, 8, 8), (10, 9, 9), (12, 6, 6)], 8, caps="h")
        bridge.pipe(COLD, [(0, 12, -5), (0, 12, 5)], 1.2, n=5)
    yoke = [(9, 83, 19, 16), (39, 84, 17, 15), (69, 78, 13, 11), (94, 62, 12, 12),
            (107, 43, 12, 10), (111, 21, 10, 9), (109, -6, 10, 8),
            (105, -25, 11, 8), (110, -43, 12, 9), (121, -53, 7, 7), (133, -51, 2, 2)]
    bow = h.pipe(IRON, [(x, y, 0, w, d) for x, y, w, d in yoke], steps=28, guide=Z,
                 n=12, caps="h", density=1.43)
    for u in (.25, .75):
        h.trim(bow, RUSSET, u=u, r=1.87, n=6, samples=22, interval=(.081, .906))
        for t in (.161, .219, .547, .77):
            h.pin(bow, LATHE, u, t, 3.44, n=6)
    # Two leaves form a forked stop. Their open back catches a blade
    # sliding down the fuller, away from the thumb.
    h.pipe(RUSSET, [(64, 75, 0, 13, 14), (82, 84, 0, 15, 12), (104, 91, 0, 13, 9),
                  (118, 105, 0, 9, 8), (124, 127, 0, 2, 3)],
           n=10, steps=12, guide=Z, caps="h")
    h.pipe(COLD, [(110, 28, 0, 11, 9), (125, 41, 0, 9, 8), (127, 67, 0, 12, 10),
                 (145, 76, 0, 14, 11), (157, 81, 0, 6, 8)],
           n=10, steps=13, guide=Z, caps="h")
    for sign in (-1., 1.):
        h.bead(LATHE, (140, 74, 11*sign), (8, 8, 5), n=9, steps=5)
    # The leather cuff flares away from the fist. When the grip turns under a
    # parry the small pommel can settle between the glove and the cuff.
    wrist = b.form(8)

    def flare(p, a, t):
        x, y, z = p
        f = smooth(cos(a-2.139), .072, .338)
        radius = (1.-.219*f*(1.-t))
        return x*radius, y+(-268.+22.*t-y)*f, z*radius
    bell = wrist.loft(HIDE, [(-308, 49.5, 49.5), (-306, 52, 52), (-303, 51, 51),
                       (-299, 46, 46), (-289, 39, 39), (-279, 39, 39), (-267, 43, 43)], 24,
                       warp=flare, density=1.27, free="v0")
    wrist.lining(bell, GLOVE)
    dash(bell, inset=6.7, pitch=5., colour=(167, 118, 76))


def gauntlet(h):
    # Leather turns around the shaft. There is no rigid skirt under
    # the index finger where a rotating hilt would bear on it.
    arms._grip(h)
    for k in range(4):
        y = 33.-22.*k
        reach = (1., 1.021, .97, .88)[k]
        curl = [(x*reach, y+s, z) for x, z, s in
                ((5, 28, 0), (22, 28, 0), (35, 18, 0), (40, 4, 0), (37, -12, 0),
                 (24, -23, 0), (11, -27, 1), (-5, -26, 2))]
        h.pipe(GLOVE, curl, 10.64, n=9, steps=14, guide=Y, caps="h")
        arms._finger(h, curl, 1, k)
    thumb = [(-44, 14, -15, 17), (-31, 31, -24, 18), (-14, 39, -32, 16),
             (3, 37, -40, 14), (17, 26, -41, 12), (23, 16, -35, 9)]
    h.pipe(GLOVE, thumb, n=11, guide=Z, caps="lh", steps=11)
    for k in (0, 2):
        pts = [(x, y+1, z-2, r*1.11) for x, y, z, r in thumb[k:k+3]]
        cap = h.pipe(COLD, pts, n=9, steps=5, guide=Z, free="v0 v1")
        nail(cap, .45, .61, 2.52)
    # A shallow fluted dome over the metacarpals protects the glove
    # without wrapping around either end of the grip.
    sections = [(-68, 40, 30, 3), (-63, 46, 33, 3), (-53, 45, 36, 6), (-39, 46, 38, 7),
                (-24, 47, 37, 11), (-11, 47, 35, 13), (3, 48, 31, 16), (15, 50, 31, 17),
                (22, 51, 28, 18)]
    palm = h.turn(O, frame(X, Y))
    def form(p, a, t):
        x, y, z = p
        rib = 2.71*cos((x+1.)*pi/11.)*smooth(t, .2, .86)
        return x, y+rib*smooth(t, .69, .97), z-rib
    shell = palm.loft(IRON, [(y, x, w, 0, -z) for y, x, w, z in sections], 24,
                     span=(-1.281, 1.281), power=.83, warp=form, density=1.22, free="u0 u1 v0 v1")
    palm.lining(shell, HIDE)
    for v in (.054, .954):
        palm.trim(shell, RUSSET, v=v, r=1.99, n=5)
    for i in range(4):
        u=.131+i*.245
        stroke(shell, [(.5+(u-.5)*.64, .148), (u, .612), (u, .91)],
               2.76, WHEAT, metal=.72, depth=.00074, smooth=11, taper=.008)
        palm.pin(shell, LATHE, u, .825, 3.8, n=7)


def _plackart(h):
    # Two lames below the pointed ash mantle. The horizontal joints
    # step inwards towards the waist and let the leather belt pass.
    for sign in (-1, 1):
        center = 0. if sign<0 else pi
        for i in range(2):
            def cover(p, a, t):
                x, y, z = p
                rib = cos(7*(a-center))
                r = 1+.013*rib
                return x*r, y-31*cos(a)**4+6*cos(3*a), z*r+sign*(6.-3*t)*cos(a)**8
            rows = ([(-85, 179, 137), (-78, 182, 144), (-62, 187, 148), (-29, 196, 154),
                     (11, 201, 155), (34, 200, 153), (73, 192, 132)] if i==0 else
                    [(-153, 160, 119), (-149, 165, 129), (-144, 169, 135), (-118, 177, 139),
                     (-88, 181, 137), (-63, 178, 132)])
            panel = h.loft(COLD if i==0 else IRON, rows, 22, span=(center-1.29, center+1.29),
                           warp=cover, free="u0 u1 v0", density=1.25)
            h.trim(panel, RUSSET, v=.076, r=2.44, n=5)
            stroke(panel, [(0., .157), (1., .157)], 1.9, (163, 125, 83),
                   depth=-.00052, metal=.81, rough=.44)
            for u in (.123, .291, .709, .877):
                h.pin(panel, LATHE, u, .265, 4.59, n=7)
            if i==0:
                for side in (-1, 1):
                    for step in (0., .068, .136):
                        u=.5+side*(.139+step)
                        stroke(panel, [(u, .211), (u+side*.046, .449),
                                      (u+side*.053, .624), (u+side*.133, .943)],
                               2.48, (135, 109, 71), depth=-.00071,
                               smooth=11, taper=.018, rough=.491, metal=.667)
                    # Slightly raised ribs take the wear of the chain.
                    path = [(*h.place(panel, .5+side*(.082+.151*t), .148+t*.789, 1.3)[0],
                            2.41+1.74*sin(pi*t)) for t in lin(9)]
                    h.pipe(IRON, path, n=6)
    # A straight stitched tie keeps the halves of the shell together
    # under the arm. It passes under the front and back plates.
    for sign in (-1, 1):
        h.loft(HIDE, [(-143, 163, 127), (-112, 171, 135), (-78, 177, 142),
                        (-41, 187, 148), (-3, 197, 149), (54, 194, 142)],
               10, span=(sign*pi*.5-.395, sign*pi*.5+.395), density=.73)


def _pauldron(h):
    # A bowl-shaped crown above the broad splints. A rolled margin and
    # the staggered peened heads carry the lamination around to the back.
    def flare(p, a, t):
        x, y, z = p
        r = 1.+.037*cos(9*a-.63)*sin(pi*t)**2
        return x*r+13.*t, y-18.*(1.-t)*sin(a)**4, z*r
    cap = h.loft(IRON, [(-24, 109, 115), (-18, 116, 122), (-6, 116, 124), (11, 114, 119),
                 (36, 112, 113), (58, 101, 104), (80, 88, 92), (96, 66, 74),
                 (105, 41, 53), (111, 19, 24), (114, 0, 0)], 29,
                 span=(-.714, pi+.714), warp=flare, free="v0 u0 u1", density=1.33)
    h.lining(cap, HIDE, density=.33)
    h.trim(cap, RUSSET, v=.063, r=3.31, n=6)
    stroke(cap, [(.013, .126), (.983, .126)], 2., (154, 123, 86), metal=.72, depth=.00042)
    for i in range(9):
        u=(i+.5)/9
        h.pin(cap, LATHE, u, .196, r=4.21, n=7)
        for side in (-1, 1):
            stroke(cap, [(u, .231), (u+side*.033, .358), (u+side*.019, .566), (u, .741)],
                   1.79, (158, 122, 78), depth=-.00056, smooth=11,
                   metal=.76, taper=.014, shade=.24)
    for u in (.278, .5, .722):
        path = [(*h.place(cap, u, .205+.659*t, 1.43)[0], 2.42+1.97*sin(t*pi)) for t in lin(9)]
        h.pipe(COLD, path, n=6)
    # Buckle and tongue on the arm strap.
    hoop(h, RUSSET, (97, -84, -51), (15, 13), 2.88, normal=(1, 0, -.57), guide=Y, n=12, k=5)
    h.pipe(LATHE, [(92, -85, -65), (99, -83, -52), (105, -84, -38)], 2.14, n=6, guide=X)


def armour(b):
    _plackart(b.form(2))
    _pauldron(b.form(7))
    _shin(b.form(14))
    _shield_hand(b.form(6))
    # The shield arm carries a light leather cap. Keep clear of the
    # moving hinge of the pavise at full extension.
    arm = b.form(4)
    cap = arm.loft(HIDE, [(-117, 95, 101), (-111, 99, 106), (-53, 113, 119),
                   (-8, 112, 119), (43, 103, 103), (71, 78, 82), (89, 42, 47), (97, 0, 0)],
                   20, span=(-3.72, .412), free="u0 u1 v0", density=.87)
    arm.lining(cap, ASHES, density=.32)
    arm.trim(cap, RUSSET, v=.071, r=2.43, n=5)
    for u in (.131, .278, .426, .574, .722, .869):
        arm.pin(cap, RUSSET, u, .168, r=4.83, n=6)
        stroke(cap, [(u, .239), (u, .814)], 2.1, (85, 66, 46), depth=-.00063, rough=.64)


def _shin(h):
    # Only the sword-side shin is plated. A slightly raised central
    # fold sheds thin branches and keeps the laces clear of the stone.
    def fold(p, a, t):
        x, y, z = p
        f = max(0., cos(a+.04))**8
        return x, y+(28.*t-6.)*f, z-8.6*f
    guard = h.loft(COLD, [(-344, 56, 62), (-337, 59, 64), (-318, 61, 66),
                         (-289, 64, 69), (-233, 66, 72), (-187, 71, 77),
                         (-162, 72, 76), (-148, 70, 72)],
                   16, span=(-1.21, 1.21), warp=fold, free="v0 v1 u0 u1")
    h.lining(guard, HIDE, density=.462)
    h.trim(guard, RUSSET, v=.983, r=2.69, n=5)
    h.trim(guard, IRON, u=.5, r=2.91, n=6)
    for sign in (-1., 1.):
        for v in (.146, .541, .829):
            h.pin(guard, RUSSET, .5+sign*.416, v, 4.91, n=7)
        stroke(guard, [(.5+sign*.31, .095), (.5+sign*.24, .492), (.5+sign*.149, .85),
                      (.5, .932)], 1.9, (159, 127, 81), smooth=15,
               depth=-.00057, metal=.72, taper=.019)
    for y, r in ((-302., 66.), (-198., 73.)):
        tie = band(h, HIDE, y, r, r+6, 21., n=18,
                   warp=lambda p, a, t:(p[0], p[1]+5.*sin(a), p[2]-8.5*max(0., cos(a))**8))
        dash(tie, pitch=5., inset=5.5, colour=(113, 76, 45))


def _shield_hand(h):
    # A light shell over the back of the left hand stops short of
    # the finger joints so the grip can be released.
    palm = h.turn(O, frame(X, Y))
    rows = [(-75, 36, 32, 0, 0), (-69, 42, 34, 0, 1), (-51, 45, 37, 0, 2),
            (-29, 48, 39, 0, 6), (-6, 49, 34, 0, 11),
            (13, 47, 31, 0, 13), (22, 46, 28, 0, 15)]
    cap = palm.loft(COLD, rows, 17, span=(pi-1.24, pi+1.24),
                    free="v0 u0 u1 v1", power=.82, density=1.09)
    palm.lining(cap, HIDE)
    palm.trim(cap, RUSSET, v=.089, r=2.27, n=5)
    for u in (.14, .385, .615, .86):
        stroke(cap, [(.5+(u-.5)*.81, .21), (u, .764)],
               2.36, WHEAT, depth=.00071, taper=.011, rough=.53)
        palm.pin(cap, RUSSET, u, .838, 3.65, n=6)
