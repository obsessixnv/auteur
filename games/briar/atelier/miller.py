"""The mill watchman's pivoted sallet, hammered splints and waxed work coat."""
from math import cos, sin, tau
from random import Random
from .cut import X, Y, Z, frame, band, hoop, locus, pair, smooth, ry, rz
from .palette import (SABLE, FROST, OLD, BRASS, HIDE, INK, WHEAT, VOID, WIRE, filets, dash,
                      stroke, nail, score)
from .bearings import COPPER, RED
from . import belts, legs, arms, vigil, seams, bearings

OIL = dict(vigil.IRON, tint=(161, 151, 129), rough=.43, hammer=.000147,
           coat=dict(colour=(66, 65, 60), rough=.37, metal=.73, hold=.14))
BUFF = dict(name="leather", colour=(193, 128, 45), raw=(220, 177, 82), rough=.47,
            grain=.0021, crease=.83, wear=.37, grime=.82)
TALLOW = dict(BUFF, colour=(205, 148, 57), rough=.43, wear=.34)
PATCH = dict(BUFF, colour=(139, 94, 37), raw=(144, 113, 66), rough=.58, wear=.41)
CANVAS = dict(vigil.ASH, colour=(94, 72, 50), weft=(81, 64, 46), rough=.82)
SCALE = dict(WIRE, pitch=.0103, tint=(102, 98, 91), rough=.51)
LINEN = (201, 168, 111)


def _rivets(h, c, u0, u1, v, count, radius, mat=RED):
    for u in locus(u0, u1, count):
        h.pin(c, mat, u, v, radius, n=8, lift=.41)


def _fat(c, seed, amount=1.):
    """Oil settles at the hem. A paler wax cake breaks up in the creases."""
    rng = Random(seed)
    for k in range(round(47*amount)):
        x = rng.uniform(.02, .98)*c.w
        y = rng.random()**2*.39*c.h
        r = rng.uniform(.0021, .013)
        c.mark("blot", x=x, y=y, r=r, run=rng.uniform(.65, 1.94),
               opacity=rng.uniform(.39, .83), colour=(66, 47, 21), rough=.73, h=.00027)
        if not k%3:
            c.mark("blot", x=x+.36*r, y=y+.43*r, r=.58*r, run=1.42,
                   opacity=.73, colour=LINEN, rough=.42, h=.00039)
    for i in range(13):
        x, y = rng.uniform(.03, .97)*c.w, rng.uniform(.017, .175)*c.h
        c.mark("scrape", x0=x, y0=y, x1=x+rng.uniform(-.021, .021), y1=y+rng.uniform(.019, .096),
               width=rng.uniform(.0018, .0068), colour=(211, 170, 97),
               under=(106, 73, 45), opacity=.63)


def _sallet(h):
    # A thick wool liner is visible through the slot. The two sides close
    # at turned copper bosses, leaving a separate broad gutter at the nape.
    h.loft(vigil.BIND, [(-151, 66, 74), (-124, 79, 89), (-83, 87, 107), (-39, 93, 113),
                       (16, 97, 122), (81, 86, 101), (133, 63, 71), (151, 0, 0)], 24, caps="l")
    h.loft(VOID, [(-24, 94, 119), (9, 96, 124), (48, 96, 118)], 28)
    def brim(p, a, t):
        x, y, z = p
        rear = max(0., -cos(a))**2
        lip = max(0., cos(a))**4
        low = (1.-t)**1.43
        return x, y-low*(126.*rear+9.3*lip), z+low*(43*rear-12*lip)
    cap = h.loft(OIL, [(47, 116, 150), (54, 118, 151), (61, 114, 148),
                       (78, 109, 141), (99, 101, 127), (114, 91, 109),
                       (137, 71, 86), (151, 49, 61), (162, 28, 38), (166, 0, 0)],
                 38, warp=brim, free="v0", density=1.29)
    h.lining(cap, HIDE, density=.48)
    h.trim(cap, COPPER, v=.027, r=4.94, lift=1.4, n=7)
    h.trim(cap, SABLE, v=.161, r=2.63, lift=1.11, n=6)
    _rivets(h, cap, .031, .969, .111, 16, 4.62)
    filets(cap, count=18, tint=(104, 76, 48))
    # A narrow folded reinforcing comb, hammered flat at both ends.
    spine = [(0, 43, -157, 21, 6), (0, 71, -146, 16, 9), (0, 117, -105, 13, 11),
             (0, 158, -47, 12, 14), (0, 169, 0, 11, 14), (0, 151, 69, 12, 12),
             (0, 113, 106, 12, 9), (0, 64, 136, 14, 8), (0, -4, 163, 19, 7),
             (0, -72, 192, 21, 4)]
    ridge = h.pipe(vigil.IRON, spine, n=10, steps=32, guide=X, caps="lh")
    stroke(ridge, [(.018, .091), (.018, .879)], 3.2, WHEAT, depth=-.00043)
    for sign in (-1, 1):
        wire = [(sign*w*.86, y, z) for _, y, z, w, d in spine]
        h.pipe(COPPER, wire, n=6, r=2.41, guide=X, steps=27)
    # The peak above the brows and the articulated visor enclose a real
    # line of sight. A narrow, curved nasal bar joins them at the keel.
    def face(p, a, t):
        x, y, z = p
        mid = max(0., cos(a))**9
        return x, y-13.*mid*(1.-t)+9*sin(a)**2*t, z-18.*mid
    muzzle = h.loft(OIL, [(-116, 59, 97, 0, -12), (-109, 67, 109, 0, -8),
                     (-96, 72, 118, 0, -6), (-78, 81, 124, 0, -5),
                     (-54, 91, 127, 0, -5), (-37, 97, 133, 0, -5),
                     (-17, 103, 135, 0, -5), (-4, 106, 136, 0, -5), (2, 107, 136, 0, -5)],
                    28, warp=face, span=(-1.753, 1.753), free="u0 u1 v0 v1", density=1.49)
    h.lining(muzzle, SABLE)
    h.trim(muzzle, COPPER, v=.044, r=3.73)
    h.trim(muzzle, FROST, v=1., r=2.85)
    _rivets(h, muzzle, .058, .936, .136, 10, 3.9)
    h.trim(muzzle, SABLE, u=.5, r=4.24, lift=1.27)
    for side in (-1, 1):
        for i in range(6):
            u = .5+side*(.053+.051*i)
            v = .634-.04*i
            x, y = muzzle.xy(u, v)
            muzzle.mark("hole", x=x, y=y, r=.00434, sy=3.3, depth=.0043,
                        rim=(113, 87, 58))
            outline = [h.place(muzzle, u+side*.014, v+d, 1.21)[0] for d in (-.123, 0, .123)]
            h.pipe(vigil.IRON, outline, r=1.53, n=5, guide=X)
        h.trim(muzzle, COPPER, u=.5+side*.487, r=3.8, lift=1.7)
    peak = h.loft(vigil.IRON, [(24, 109, 144), (28, 111, 146),
                   (36, 112, 145), (48, 111, 144), (63, 106, 137)],
                  28, warp=lambda p, a, t: (p[0], p[1]+4*sin(a)**2, p[2]-16*max(0., cos(a))**7),
                  span=(-1.754, 1.754), free="u0 u1 v0")
    h.lining(peak, HIDE)
    h.trim(peak, COPPER, v=.038, r=3.11)
    _rivets(h, peak, .086, .914, .383, 9, 3.86)
    h.pipe(RED, [(0, -34, -151, 4, 4), (0, -9, -160, 7, 5), (0, 11, -162, 8, 6),
                (0, 36, -162, 12, 6), (0, 46, -157, 17, 4)], n=9, guide=X, caps="lh")
    for s in (-1, 1):
        side = h.turn((s*104., 20., -11.), frame((s, 0., 0.), Z))
        side.loft(COPPER, [(-6, 32, 32), (-1, 33, 33), (6, 30, 30), (11, 23, 23),
                           (14, 22, 22)], 17, caps="h")
        hoop(side, RED, (0, 11, 0), (23, 23), 3.72, normal=Y, n=17, k=6)
        side.loft(OIL, [(9, 13, 13), (17, 13, 13), (21, 9, 9)], 7, caps="h")
        for a in locus(0., tau, 7)[:-1]:
            side.bead(BRASS, (17*cos(a), 13, 17*sin(a)), (2.91, 2.6, 2.91), n=6, steps=3)
    for p, q in (((.34, .41), (.49, .788)), ((.368, .401), (.397, .483)),
                 ((.377, .397), (.409, .489)), ((.741, .718), (.663, .281))):
        score(muzzle, p, q, 1.71)


def _bib(h):
    def fit(p, a, t):
        x, y, z = p
        f = 1.+.034*sin(11*a+.27*t)+.014*cos(21*a-.45*t)
        return x*f, y+7*sin(4*a+t), z*f
    coat = h.loft(BUFF, [(-258, 143, 111), (-215, 149, 115), (-184, 155, 122),
                 (-129, 165, 133), (-94, 171, 138), (-71, 177, 142), (-35, 182, 146),
                 (5, 194, 146), (52, 198, 142), (91, 202, 132), (127, 191, 107),
                 (151, 150, 94)], 34, warp=fit, caps="lh", density=1.09)
    _fat(coat, 127)
    for u in (.359, .681):
        coat.zone(HIDE, u0=u-.021, u1=u+.021, h=.00184)
        stroke(coat, [(u, .095), (u, .925)], 2.1, WHEAT, depth=.00054, dash=.0057)
    for i in range(2):
        t = i*.14
        stroke(coat, [(.68, .71-t), (.834, .539-t), (.973, .41-t)],
               12.21, (91, 54, 29), depth=.00062, smooth=16)
    # Raised edges on a breast piece made of three overlapping lames.
    for i in range(3):
        y = -158+75*i
        w = (173, 186, 197)[i]
        d = (143, 156, 163)[i]
        def tip(p, a, t):
            x, y, z = p
            f = max(0., cos(a))
            return x, y-26*f**7+7*sin(4*a), z-7*f**13
        plate = h.loft(OIL, [(y, w+2, d+3), (y+6, w+5, d+5), (y+15, w+2, d-1),
                        (y+37, w, d-4), (y+77, w, d-12), (y+104, w+1, d-27)],
                   24, span=(-1.291, 1.291), warp=tip, free="u0 u1 v0 v1", density=1.11)
        h.lining(plate, HIDE)
        h.trim(plate, COPPER if i!=1 else FROST, v=.059, r=2.67)
        filets(plate, count=7, tint=(155, 117, 81))
        for u in (.093, .284, .733, .921):
            h.pin(plate, RED, u, .379, 5.51)
        stroke(plate, [(.208, .251), (.5, .413), (.792, .251)], 1.76, INK, depth=-.00064)
    def fall(p, a, t):
        x, y, z = p
        f = (1.-t)**1.47
        frill = 1.+.043*cos(14*a+.9*t)*f
        return x*frill, y-(66*cos(a)**6+18*sin(a*3+1))*f, z*frill
    gorget = h.loft(SCALE, [(59, 210, 186), (82, 212, 189), (98, 208, 178),
                      (126, 197, 161), (137, 181, 148), (153, 147, 127),
                      (171, 125, 117), (196, 101, 97), (225, 96, 98)], 41,
                    warp=fall, free="v0", density=1.47)
    h.lining(gorget, CANVAS, density=.53)
    gorget.zone(HIDE, v0=.01, v1=.089, h=.0017)
    h.trim(gorget, COPPER, v=.031, r=3.34)
    for u in locus(.031, .951, 14):
        h.pin(gorget, OLD, u, .066, 3.81)
    for i, y in enumerate((158, 177)):
        v = band(h, PATCH if i else TALLOW, y, 142.-13.*i, 124.-7.*i, 34., n=31,
                 warp=lambda p, a, t:(p[0], p[1]+11*sin(a+.84*i)-16*cos(a)**6, p[2]))
        dash(v, pitch=6., inset=5.1)
    for y, r in ((192, 108), (216, 103)):
        c = band(h, HIDE, y, r, 102, 23., n=23, flare=-2.)
        dash(c, inset=4., pitch=6.9)
    # The miller's back harness carries a pair of angular brass buckles.
    for side in (-1, 1):
        path = [(side*135, 114, 73, 24, 6), (side*116, 64, 117, 22, 7),
                (side*84, 23, 138, 23, 6), (side*52, -38, 148, 22, 7),
                (side*43, -131, 135, 20, 7), (side*95, -205, 98, 18, 5)]
        belt = h.pipe(HIDE, path, n=9, guide=X, steps=18, caps="lh")
        for u in (.413, .587):
            stroke(belt, [(u, .1), (u, .931)], 1.42, LINEN, dash=.0061)
        belts.buckle(h.turn((side*64, -19, 149), rz(-side*.51)), 23., 14.5, 3.11, mat=RED)


def _waist(h):
    h.loft(TALLOW, [(-49, 163, 124), (-12, 164, 126), (18, 157, 124),
                   (62, 151, 119), (89, 153, 121), (131, 157, 121),
                   (158, 158, 123)], 24, caps="lh")
    for i in range(4):
        r = 171.-i*4.3
        y = -43+38*i
        c = band(h, HIDE if i%2 else CANVAS, y, r, 131., 49., n=26,
                 warp=lambda p, a, t:(p[0], p[1]+sin(a+.3)*(13-i*7), p[2]))
        dash(c, inset=5., pitch=6.1)
    for s in (-1, 1):
        belts.keeper(h, (s*107, 105, -102), (s*117, 16, -99), size=.79, mat=HIDE, tip=False)


def _sleeve(h, side):
    def fit(p, a, t):
        x, y, z = p
        f = 1.+.046*sin(8*a+1.6*t)+.024*cos(13*a+2.3*t)
        return x*f, y+5.1*sin(6*a-.31*t)*smooth(t, .98, .81), z*f
    skirt = h.loft(CANVAS, [(-292, 52, 52), (-271, 64, 59), (-249, 62, 64),
                   (-236, 69, 64), (-209, 67, 68), (-182, 71, 72),
                   (-139, 74, 77), (-73, 81, 85), (-26, 82, 87),
                   (14, 86, 89), (58, 76, 69), (72, 52, 44), (86, 0, 0)], 24,
                   warp=fit, caps="l")
    cap = h.loft(TALLOW, [(-215, 83, 89), (-201, 88, 91), (-179, 84, 88),
                  (-144, 91, 94), (-89, 92, 99), (-32, 99, 102),
                  (11, 99, 103), (48, 84, 89), (78, 64, 58), (93, 26, 23), (96, 0, 0)],
                 29, warp=fit, free="v0", density=1.09)
    h.lining(cap, HIDE)
    cap.zone(HIDE, v0=.033, v1=.092, h=.0011)
    dash(cap, inset=7.)
    _fat(cap, side+67, .621)
    for i, mat in enumerate((vigil.IRON, OIL)):
        y = -131+72*i
        w = 108.+5*i
        def round_tip(p, a, t):
            tip = max(0., sin(a)*side)
            return p[0], p[1]-17.*tip**3*(1.-t)+6*cos(5*a), p[2]
        plate = h.loft(mat, [(y, w+2, w+7), (y+6, w+4, w+9), (y+26, w, w+6),
                           (y+59, w-1, w+3), (y+94, w-6, w+1), (y+121, w-21, w-16)],
                        21, span=(side*1.63-1.47, side*1.63+1.47),
                        warp=round_tip, free="u0 u1 v0", density=1.13)
        h.lining(plate, HIDE)
        filets(plate, count=7, tint=WHEAT)
        h.trim(plate, COPPER, v=.053, r=2.9)
        _rivets(h, plate, .081, .911, .32, 5, 5.11, mat=RED)
    for u in (.132, .363, .661, .857):
        h.trim(plate, OIL, u=u, r=4.2, lift=1.5)
    y = -168
    belt = band(h, HIDE, y, 92., 97., 23., n=23, flare=-3.)
    dash(belt, inset=4., pitch=5.)
    hoop(h, RED, (side*93., y, 0.), (13.2, 14.8), 3.2, normal=X, guide=Y, n=11, k=6)
    if side>0:
        # A patch wrapped over the cap. The large copper repair screws
        # on this shoulder and shield are all from the same workshop.
        q = h.loft(COPPER, [(-43, 118, 127), (-31, 120, 127), (16, 118, 125),
                  (54, 103, 106), (83, 65, 66), (94, 37, 39)],
                  7, span=(.993, 1.497), free="u0 u1 v0")
        for a in (.195, .811):
            for v in (.11, .511, .839):
                h.pin(q, vigil.IRON, a, v, 4.1)


def _skirt(b, leg, side):
    # The dress leather is slit all the way up the centre, where the
    # hauberk underneath takes the rubbing of the shield in a high guard.
    def weight(p):
        x, y, z = p
        if y>-280:
            return pair(0, leg, smooth(y, 17., -202.))
        return pair(leg, leg+1, .9*smooth(y, -351., -558.))
    cloth = b.seam(leg, weight)
    def drape(p, a, t):
        x, y, z = p
        slack = 1.-t
        wave = (.058+.036*slack)*sin(9*a+1.4*t)+.037*cos(4*a-3.*t)+.019*sin(15*a-.43)
        fall = -57*max(0., -cos(a))**2+23*cos(a)+13*sin(3*a+.9)+11*cos(5*a)
        y += slack*fall
        if side < 0:
            # Take up the leading edge and its lining in one seam.
            tuck = smooth(cos(a), -.24, .69)*smooth(y, -31., -603.)
            x -= 21.*tuck
            y += 111.*tuck
            z += 34.*tuck
        return x*(1.+wave), y, z*(1.+wave)+11*slack
    inner = cloth.loft(SCALE, [(-511, 127, 149), (-497, 129, 154), (-471, 124, 149),
                     (-415, 126, 145), (-367, 119, 142), (-298, 114, 139),
                     (-216, 112, 137), (-144, 109, 133), (-84, 106, 128),
                     (-41, 96, 126), (-11, 83, 125), (18, 68, 96)], 26,
                  span=(side*1.511-2.27, side*1.511+2.27), warp=drape, free="u0 u1 v0", density=1.21)
    cloth.lining(inner, CANVAS, density=.48)
    inner.zone(HIDE, v0=.021, v1=.067, h=.0011)
    dash(inner, inset=5., pitch=5.1)
    def split(p, a, t):
        x, y, z = drape(p, a, t)
        ease = smooth(t, .85, .24)
        front = max(0., cos(a))**4
        trim = 21*sin(5*a-.5)+26*sin(a*side)-24*cos(7*a+.61)
        return x+side*(14*ease-68*front), y+ease*(trim+11.*side*front), z-22*front
    coat = cloth.loft(TALLOW if side<0 else BUFF, [(-606, 145, 182), (-594, 144, 188),
                 (-553, 142, 183), (-513, 139, 179), (-460, 137, 174), (-402, 134, 168),
                 (-351, 132, 166), (-314, 128, 164), (-269, 124, 163),
                 (-211, 121, 160), (-155, 119, 156), (-117, 118, 151),
                 (-41, 104, 147), (-9, 94, 143), (12, 72, 114)],
                 31, span=(side*1.735-1.957, side*1.735+1.957), warp=split,
                 free="u0 u1 v0", density=1.14)
    cloth.lining(coat, PATCH, density=.52)
    inner_u = .5-.5*side
    coat.zone(HIDE, v0=.013, v1=.051, h=.0013)
    coat.zone(PATCH, u0=.37, u1=.398, h=.0011)
    for u in (.029, .387, .974):
        stroke(coat, [(u, .019), (u, .977)], 3.11, (73, 45, 28), depth=-.0012)
        stroke(coat, [(u+.009, .019), (u+.009, .977)], 1.7, LINEN, dash=.0071)
    for v in (.082, .103):
        stroke(coat, [(.024, v), (.972, v)], 3.5, (81, 46, 26), depth=-.00026)
    for v in (.179, .286, .412, .531, .666):
        nail(coat, inner_u+.057*side, v, 5.2, (104, 62, 34))
    _fat(coat, 812+side, 2.71)
    cloth.trim(coat, PATCH, u=inner_u, r=4.11, n=6)
    # A hand-sewn replacement at the right knee.
    if side>0:
        pts = [(.132, .044), (.274, .062), (.29, .146), (.271, .224), (.142, .223), (.13, .127)]
        coat.mark("poly", pts=[coat.xy(*p) for p in pts],
                  colour=(122, 76, 33), rough=.69, h=.00243, opacity=.82)
        stroke(coat, pts+pts[:1], 3.91, INK, depth=.00071)
        stroke(coat, pts+pts[:1], 2.7, LINEN, dash=.0093)
    f = b.form(leg)
    for y, r in ((-116, 101), (-264, 82)):
        band(f, HIDE, y, r, r+4., 41., n=19, flare=4.)
    guard = f.loft(OIL, [(-174, 137, 173), (-169, 139, 173), (-94, 129, 165),
                  (-31, 114, 149), (11, 92, 132)], 9,
                  span=(side*1.593-.429, side*1.593+.429), free="u0 u1 v0")
    f.lining(guard, HIDE)
    f.trim(guard, COPPER, v=.038, r=3.1)
    for u in (.203, .787):
        for v in (.199, .717):
            f.pin(guard, RED, u, v, 5.2)


def ensemble(b):
    _sallet(b.form(3))
    _bib(b.form(2))
    _waist(b.form(1))
    seams.hanging_mail(b)
    waist = b.form(0)
    belts.belt(waist, rich=False)
    belts.pouch(waist, (12, -46, 156), rz(-.081), 85, 111, 34, rich=False)
    belts.pouch(waist, (-148, -35, 83), ry(-.998), 52, 112, 36, rich=False)
    for side, arm, leg in ((-1, 4, 10), (1, 7, 13)):
        _sleeve(b.form(arm), side)
        vigil.elbow(b.form(arm+1), side, color=CANVAS)
        arms.gauntlet(b.form(arm+2), side, rich=False, bare=True)
        _skirt(b, leg, side)
        shin = b.form(leg+1)
        vigil.gaiter(shin, side)
        c = band(shin, PATCH, -315, 68., 68., 84., n=21, flare=-4.)
        dash(c, inset=7.1, pitch=6.9)
        _fat(c, side+812, .6)
        for i in (-1, 1):
            band(shin, HIDE, -313+21*i, 69., 69., 18., n=21,
                 warp=lambda p, a, t:(p[0], p[1]+21*i*sin(a+.4*side), p[2]))
        hoop(shin, COPPER, (side*69., -311., -1.), (12., 19.), 3.6,
             n=12, k=5, guide=Y, normal=X)
        legs.last(b.form(leg+2), side, armored=False)
    vigil.sword(b)
    bearings.miller(b)
