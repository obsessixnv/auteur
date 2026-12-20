"""Lasts, overlapping sabatons and the armor below the rider's belt."""
from math import cos, sin, pi
from random import Random
from .cut import X, Y, Z, O, frame, band, hoop, pair, smooth
from .palette import (BLUE, SABLE, OLD, BRASS, FROST, RUSSET, HIDE, SLATE, WHEAT, SOLE, GLOVE, filets,
                      dash, stroke, nail, chase)
from .arms import returned, scars
from .temper import RUBBED


_BUFF = dict(RUSSET, colour=(119, 76, 48), raw=(177, 139, 90), wear=.64,
             crease=.81, rough=.54, grime=.75)
_IRON = dict(RUBBED, wear=.52, rough=.482, scratch=.362, grime=.81,
             coat=dict(colour=(91, 94, 99), metal=.55, rough=.426, hold=-.106))


_BRIGHT = dict(RUBBED, rough=.446, wear=.645,
               coat=dict(RUBBED["coat"], hold=-.123, rough=.39))


def _road(c, seed):
    """Mud in the joints and short rubs where the steps hit the plate."""
    rng = Random(seed)
    for i in range(round(673*c.w*c.h)+11):
        u = rng.uniform(.03, .97)
        v = .024+.56*rng.random()**3
        x, y = c.xy(u, v)
        c.mark("blot", x=x, y=y, r=rng.uniform(.0025, .0127), run=1.37, detail=186,
               colour=(100, 67, 43), metal=.12, rough=.691, h=.00013, opacity=.47)
        if i%3 == 1:
            c.mark("cut", x0=x, y0=y, x1=x+rng.uniform(-.009, .008),
                   y1=y+rng.uniform(.003, .014), width=.00158, depth=.00038,
                   colour=(187, 171, 146), metal=.77, rough=.399)


def last(h, side, armored=True):
    """The pivot is between the toe and heel contacts on the floor.
    The instep rises under the ankle 43 mm behind this pivot."""
    sole = h.turn(O, frame(Z, X))
    # Contact patches under the ball and heel turn up at the toe and leave
    # a clear arch. Section coordinates are taken along the last.
    profile = [(-151, 14, 14, 28, -10), (-147, 25, 9, 26, -10), (-132, 39, 3, 24, -9),
               (-106, 52, 0, 23, -5), (-79, 57, 0, 22, -1), (-54, 58, 0, 22, 1),
               (-19, 54, 4, 25, 3), (9, 49, 13, 30, 3), (34, 48, 15, 32, 3),
               (43, 48, 3, 30, 3), (47, 49, 0, 30, 3), (92, 48, 0, 30, 2),
               (111, 40, 0, 30, 1), (123, 27, 1, 28, 1), (126, 17, 4, 26, 1)]
    def shape(w, raise_by, deepen):
        return [(z, r+w, .5*(top-bottom)+deepen, offset*side, -.5*(top+bottom)-raise_by)
                for z, r, bottom, top, offset in profile]
    leather = sole.loft(SOLE, shape(0., 0., 0.), 24, caps="lh", power=.39, density=.96)
    for u in (.03, .97):
        for v in (.18, .24, .31, .42, .76, .83, .91):
            nail(leather, u, v, 3.2, SLATE)
    welt = sole.loft(HIDE, [(z, r+.4, 4.5, offset*side, -top+1.)
                            for z, r, bottom, top, offset in profile], 16, caps="lh", power=.47)
    for u in (.255, .745):
        stroke(welt, [(u, 0.), (u, 1.)], 1.2, WHEAT, dash=.0058)
    base = [(-148, 14, 15, -11, -32), (-135, 32, 20, -8, -38),
            (-117, 41, 26, -6, -42), (-79, 52, 32, -1, -46),
            (-55, 53, 34, 2, -49), (-32, 52, 39, 3, -54), (-14, 48, 46, 3, -62),
            (8, 44, 49, 2, -69), (42, 44, 61, 0, -82), (79, 44, 58, 2, -80),
            (104, 37, 46, 2, -69), (118, 25, 33, 2, -57), (122, 18, 19, 2, -48)]
    def close(p, a, t):
        x, z, drop = p
        # The boot leather turns back into the heel cup above the last.
        # Leave the approach, welt and both contact rolls unaltered.
        seat = smooth(z, 52., 109.)*smooth(-drop, 43., 61.)
        inner = smooth(-x*side, 7., 36.)
        return x*(1.-(.112+.046*inner)*seat), z-13.7*seat, drop
    vamp = sole.loft(HIDE, [(z, w, d, x*side, y) for z, w, d, x, y in base],
                     20, power=.78, caps="lh", density=1.04, warp=close if armored else None)
    for u in (.281, .719):
        stroke(vamp, [(u, .03), (u, .97)], 1.18, WHEAT, dash=.0051)
    # Dressed seams and folds above the heel bridge the rotating ankle.
    def instep(p, a, t):
        x, y, z = p
        d = smooth(-side*x, 12., 39.)*smooth(z, 39., 68.)
        return x*(1.-.087*d), y, z-4.18*d
    shaft = h.loft(HIDE, [(50, 46, 63, 0, 47), (71, 48, 67, 0, 47), (84, 49, 64, 0, 47),
                          (99, 51, 60, 0, 44), (111, 48, 55, 0, 43), (118, 49, 56, 0, 43),
                          (124, 52, 60, 0, 44), (134, 49, 57, 0, 44), (149, 48, 56, 0, 43),
                          (158, 47, 55, 0, 43)], 22, free="v1", warp=instep if armored else None)
    dash(shaft, "u", pitch=6.)
    if not armored:
        for i in range(3):
            band(h, GLOVE, 86+i*27, 53, 65-i*3, 14, shift=(0, 43), n=17)
        return
    # Six independently curved, overlapping foot guards. They rise as
    # they approach the shin instead of meeting in a flat row.
    for i, (z, w, top, dx) in enumerate(((-156, 31, 51, -9), (-123, 47, 65, -7),
                                         (-92, 55, 76, -2), (-64, 57, 83, 2),
                                         (-35, 54, 98, 3), (-7, 51, 121, 3))):
        length = 50 if i == 0 else 45
        def arch(p, a, t):
            x, y, d = p
            return x+side*dx, y-9*max(0., cos(a))**4, d-5*max(0., cos(a))**14
        r = (top-20)*.77
        c = 20+.26*(top-20)
        metal = sole.loft(BLUE if i else SABLE,
                          [(z, w-7, r-4, 0, -c), (z+4, w-3, r, 0, -c),
                           (z+12, w+1, r+4, 0, -c), (z+length*.62, w+3, r+10, 0, -c),
                           (z+length, w+(15 if i == 0 else 4), r+14, 0, -c)],
                          16, span=(-1.79, 1.79), warp=arch, density=1.2,
                          free="v0 u0 u1", power=.79)
        filets(metal, width=1.32)
        returned(sole, metal, HIDE, amount=6.)
        if i in (0, 2, 5):
            sole.trim(metal, OLD, v=.073, n=5, r=1.85)
        for u in (.071, .929):
            sole.pin(metal, OLD, u, .447, 2.8)
        if i == 0:
            rim = [sole.place(metal, u, 0.)[0] for u in metal.us]
            floor = [(x, y+1, -18.) for x, y, z0 in rim]
            sole.sheet([floor, rim], SABLE, flip=True, density=.63)
        if i < 3:
            scars(metal, .344+i*.161)
    _heel(h, side)


def _tongue(h, side, x, y, z, width, length):
    """Worn, slightly flattened frame with the pin resting on the bar."""
    path = [(x*side, y+w*width, z+d*length)
            for w, d in ((-.86, -.72), (-1., -.26), (-1., .72), (-.68, 1.),
                         (.68, 1.), (1., .72), (1., -.26), (.86, -.72),
                         (.53, -.98), (-.53, -.98))]
    h.pipe(OLD, path, r=2.86, loop=True, n=5, guide=X)
    h.pipe(BRASS, [(side*x, y, z+length), (side*(x+3.1), y+.6, z+1.),
                   (side*(x+2.7), y+.6, z-length)], r=2.25, n=5, guide=Y)


def _heel(h, side):
    # Work the shoe over the straight welt and dress the heel smooth.
    def counter(p, a, t):
        x, y, z = p
        rear = max(0., -cos(a))
        press = smooth(y, 38., 52.)*(1.-smooth(y, 75., 109.))
        # Hollow the medial quarter through the crossing of the feet.
        inner = smooth(-side*x, 12., 39.)*smooth(y, 41., 62.)*smooth(z, 39., 68.)
        x *= 1.+.047*press*rear-.121*inner
        z -= 4.18*inner
        z += 8.3*press*rear*(1.-rear**4)
        y += smooth(t, .21, .92)*(6.*sin(a)*side+3.*cos(a))
        return x, y, z
    cap = h.loft(_BRIGHT, [(33, 44, 51, 0, 69), (37, 49, 53, 0, 67),
                          (43.32, 51, 57.74, 0, 68), (48, 52, 57, 0, 68),
                          (55, 51, 56, 0, 68), (70, 52, 59, 0, 63),
                          (85, 54, 60, 0, 58), (101, 54, 61, 0, 51),
                          (119, 53, 59, 0, 48)],
                 18, span=(1.34, 2*pi-1.34), free="u0 u1 v1",
                 warp=counter, density=1.27)
    cap.zone(GLOVE, v0=0., v1=.123, h=.00062)
    returned(h, cap, HIDE, amount=6., at=1.)
    filets(cap, border="v1", count=5, width=1.32)
    h.trim(cap, OLD, v=.983, n=4, r=1.68)
    stroke(cap, [(0., .234), (1., .234)], 2.5, (81, 60, 42), depth=-.00034)
    for sign in (-1, 1):
        u = .5+sign*.262
        stroke(cap, [(u, .19), (u-sign*.04, .42), (u-sign*.096, .82)],
               1.62, WHEAT, depth=-.00034, smooth=9)
        h.pin(cap, OLD, u, .325, r=3.36, n=6)
    scars(cap, .377+.082*side, lean=.86*side, y=.22)
    _road(cap, 74+side)
    # The stay sits lower across the back of the heel. Its edges turn
    # in against the cap and the buckle lies outside the ankle bone.
    def slope(p, a, t):
        x, y, z = p
        back = max(0., -cos(a))
        inside = smooth(-side*x, 9., 39.)*smooth(z, 52., 90.)
        x *= 1.022+.078*back-.023*max(0., cos(a))-.073*inside
        x *= 1.-.047*smooth(-side*x, 33., 52.)*smooth(z, 26., 66.)*(1.-inside)
        z -= 2.37*inside
        z += back*(6.35-.437*(y-110.))
        slant = 6.-4.*smooth(x*side, 48., 57.)*smooth(z, 14., 38.)
        return x, y+11.*cos(a)+slant*side*sin(a), z
    stay = band(h, _BUFF, 110, 56, 68, 19, shift=(0, 43), n=28, warp=slope)
    dash(stay, pitch=5.1, inset=3.)
    _tongue(h, side, 58.6, 110., 42., 10.4, 14.)
    for sign in (-1, 1):
        h.pin(stay, OLD, .5+sign*.346, .5, r=3.7, n=6)


def greave(h, side, rich=True):
    # The frontal ridge is narrow and offset very slightly inwards. It
    # blends into a rounded swelling for the calf on the other side.
    def ridge(p, a, t):
        x, y, z = p
        f = max(0., cos(a+side*.07))
        return x, y+12*f**7*(1.-t)-6*(1.-f)*t, z-11*f**17
    plate = h.loft(SABLE if not rich else BLUE,
                   [(-384, 49, 51), (-379, 52, 53), (-363, 50, 51),
                    (-331, 46, 49), (-297, 46, 48), (-257, 49, 52, 0, 3),
                    (-205, 55, 61, 0, 8), (-162, 62, 69, 0, 11),
                    (-132, 64, 72, 0, 11), (-95, 64, 69, 0, 6), (-69, 65, 65, 0, 4),
                    (-62, 63, 64, 0, 4)], 26, warp=ridge, density=1.12, free="v0 v1")
    filets(plate, count=11)
    filets(plate, border="v1", count=13)
    for t in (.017, .975):
        h.trim(plate, OLD, v=t, n=4, r=2.)
    for sign in (-1, 1):
        stroke(plate, [(.5+sign*d, t) for d, t in ((.043, .06), (.075, .35), (.088, .61), (.149, .94))],
               1.54, WHEAT, depth=-.00023, taper=.011, smooth=9)
    scars(plate, .451)
    scars(plate, .62)
    for i, (y, r, d, z) in enumerate(((-302, 50, 53, 0.), (-101, 68, 73, 7.))):
        strap = band(h, HIDE, y, r, d, 24, shift=(0, z), n=26,
                     warp=lambda p, a, t: (p[0], p[1], p[2]-11.7*max(0., cos(a+side*.07))**17))
        dash(strap, pitch=5.5)
        for t in (.26, .74):
            h.pin(strap, BRASS, t, .45, 3.1)
        if rich:
            hoop(h, OLD, (side*r, y, z), (16, 13), 2.7, normal=(side, 0, 0), guide=Y, n=12, k=6)
            h.pipe(BRASS, [(side*(r+3), y, z-14), (side*(r+6), y, z+11)], r=2.3, n=5)
    if rich:
        _calf(h, side)
    # Turned fan over the patella with articulated rings above and below.
    for i in range(2 if rich else 1):
        y = -93+i*28
        w = 67+i*4
        ring = h.loft(SABLE, [(y, w, w), (y+5, w+2, w+1), (y+29, w-2, w-1), (y+45, w-4, w-2)],
                      17, span=(-1.97, 1.97), free="v0", warp=ridge)
        filets(ring, count=8, width=1.24)
        returned(h, ring, HIDE)
    def knee(p, a, t):
        x, y, z = p
        f = max(0., cos(a))
        return x+side*13*max(0., side*sin(a))**6*sin(t*pi), y+(t-.5)*53*f**9, z-13*f**21
    cup = h.loft(BLUE, [(-48, 66, 65), (-42, 69, 68), (-21, 72, 72),
                        (1, 73, 77), (26, 69, 73), (45, 66, 63), (57, 65, 61)],
                 23, warp=knee, span=(-1.89, 1.89), free="u0 u1 v0 v1", density=1.28)
    h.lining(cup, HIDE)
    for v in (0., 1.):
        h.trim(cup, OLD, v=v, r=2., n=5)
    filets(cup, count=7)
    for u in (.097, .903):
        h.pin(cup, BRASS, u, .51, 7.)
    scars(cup, .47, y=.271)
    if rich:
        for sign in (-1, 1):
            chase(cup, (.5+sign*.068, .244), (.5+sign*.154, .571), 15.)
            chase(cup, (.5+sign*.068, .531), (.5+sign*.041, .836), 11., WHEAT)


_SCALE = dict(BLUE, tint=(182, 183, 184), rough=.436, wear=.593, scratch=.365,
              coat=dict(colour=(109, 109, 114), metal=.56, rough=.411, hold=-.071),
              patina=dict(BLUE["patina"], amount=.361), grime=.83)
_SHADE = dict(_SCALE, tint=(169, 169, 166), wear=.51,
              coat=dict(colour=(85, 87, 89), metal=.6, rough=.383, hold=.043))


def _apron(h, side):
    # Seven narrow lames hang from the wide plates above. The upper ends
    # are tucked under that row. Each back-facing lip overlaps the darker
    # recess in its neighbour and ends in its own rolled and peened corner.
    # Work round the thigh from the riding vent towards the cloak.
    blades = []
    cuts = [(-1.333, .352, -157, -26), (-.704, .356, -207, -43),
            (-.157, .258, -242, -66), (.219, .184, -299, -88),
            (.436, .173, -328, -114), (.676, .151, -319, -123),
            (.921, .146, -292, -131)]
    for i, (offset, half, hem, top) in enumerate(cuts):
        angle = (pi/2+offset)*side
        # Shorter points under the sword hand leave room for the hilt
        # as the rider changes direction on a raised foot.
        if side > 0 and 3 <= i <= 5:
            hem = (-278, -301, -298)[i-3]
        def lamellar(p, a, t):
            x, y, z = p
            r = side*(a-angle)/half
            tip = 1.-smooth(t, .14, .7)
            proud = 1.-.031*r*r+.043*r+.014*cos(3.2*r)
            x, z = x*proud, z*proud
            # The rear lames fan out around the rising calf.
            # The curved end leaves a riding vent above the knee bend.
            flex = smooth(-y, 113., 277.)
            rise = smooth(-y, 118., 213.)
            end = smooth(offset+.08*r, .054, .96)
            spread = 1. if side < 0 else .46+.54*smooth(offset+.059*r, .59, .916)
            x += side*spread*(flex*(24.*end+13.*smooth(offset, -.124, .336))+rise*end*18.)
            z += 16.*smooth(-y, 147., 314.)*end
            y += 14.*end*r*tip
            # The chamfer catches a second reflection at a bent corner.
            y += tip*(13*r**8-12*r+2.6*sin(i+r*2))
            return x, y, z
        # The shifting shade of bluing distinguishes a replacement blade.
        steel = _SHADE if i%2==0 else _SCALE
        plate = h.loft(steel, [(hem, 118, 153), (hem+5, 120, 155),
                              (hem+21, 118, 153), ((hem+top)*.5, 113, 149),
                              (top-21, 109, 142), (top, 103, 134)],
                       8, span=(angle-half, angle+half), warp=lamellar,
                       free="u0 u1 v0", density=1.16)
        blades.append(plate)
        h.lining(plate, HIDE)
        lead = .981 if side>0 else .019
        rear = 1.-lead
        # Dark leather at the rebate, bright metal on the turned lip.
        h.trim(plate, HIDE, u=rear, r=2.26, lift=-2., n=5)
        h.trim(plate, FROST, u=lead, r=2.2, n=5)
        h.trim(plate, OLD, v=.015, r=2.5, n=5)
        filets(plate, count=0, width=1.41)
        line = lead-.098*side
        stroke(plate, [(line, .037), (line, .893)], 1.46, WHEAT, depth=-.0002)
        stroke(plate, [(rear, .047), (rear, .938)], 6.7, SLATE, depth=-.00043)
        for u, v, r in ((lead-.174*side, .093, 4.1),
                        (rear+.205*side, .144, 3.64), (lead-.18*side, .573, 3.4)):
            nail(plate, u, v, r+1.11, SLATE)
            h.pin(plate, OLD if v>.2 else BRASS, u, v, r, n=6)
        if i>2:
            _road(plate, 7109+i*13+side)
        if i%2:
            scars(plate, .59, lean=-.9*side)
    return blades


def tassets(h, side):
    upper = []
    lower = _apron(h, side)
    # The two shallow leaves between the chain posts fan outward on
    # compass cuts. The longer end piece carries the strap on the back.
    rear = .51 if side>0 else .552
    cuts = [(-1.332, .344, -71), (-.666, .344, -103), (0., .344, -133),
            (.435, .181, -149), (rear+.177, .171, -158), (2.*rear, .344, -174)]
    for i, (offset, half, hem) in enumerate(cuts):
        angle = (pi/2+offset)*side
        def lip(p, a, t):
            x, y, z = p
            da = side*(a-angle)
            raised = 1.+.046*cos(da*pi/.49)+.050*da
            if i in (3, 4):
                raised -= .033*(1.-da/half)
                y += (8*(da/half)**8-5*da/half)*(1.-smooth(t, .21, .71))
            # At the seat the lames gather into one oval below the belt.
            x, z = x*raised+102*side, z*raised
            oval = ((x/195)**2+(z/151)**2)**.5
            d = 1.-(1.-1./max(1., oval))*smooth(y, -52, 22)
            bias = (1.-.94*smooth(t, .47, 1.))*(57*da+9*da*da)
            x, z = x*d-102*side, z*d
            if i==5:
                # The inward corner rolls up under the rear straps.
                y += 32.*smooth(da, -.09, .31)*smooth(y, -53., -156.)
            if side<0 and i==5:
                # The last leaf tucks beneath the broad seat of the case.
                x -= 16.
                z -= 12.*smooth(x, -94., -42.)
            return x, y-bias, z
        plate = h.loft(_SHADE if i%2 else _SCALE,
                       [(hem, 126, 159), (hem+6, 128, 160), (hem+28, 124, 157),
                        ((hem+22)*.5, 119, 152), (-3, 113, 148), (22, 105, 140)],
                       8, span=(angle-half, angle+half), warp=lip, free="u0 u1 v0")
        upper.append(plate)
        filets(plate, count=2, width=1.21)
        for u in (.113, .887):
            stroke(plate, [(u, .071), (u, .963)], 1.23, WHEAT, depth=-.00019)
            nail(plate, u, .719, 3.35)
        h.lining(plate, HIDE)
        h.trim(plate, OLD, v=.012, r=1.94, n=5)
        h.trim(plate, HIDE, v=.98, r=3.1, n=4)
        u = .5+.481*side
        h.trim(plate, FROST, u=u, r=2.23, n=5)
        stroke(plate, [(u, .042), (u, .895)], 3.2, SLATE, depth=-.00043)
        for u in (.154, .846):
            h.pin(plate, BRASS, u, .149, r=4.15, n=6)
            if i>1:
                h.pin(plate, OLD, u, .539, r=3.24, n=6)
        if i%2==0:
            scars(plate, .64, lean=-1.)
    # The two under-straps return into the mail before the hollow of
    # the knee. Leave a space between the ends for the calf.
    def tuck(p, a, t):
        x, y, z = p
        d = 1.-.313*smooth(abs(a), 1.121, 1.572)
        return x*d, y, z*d
    for mat, y, w, d, width, lip in ((HIDE, -241, 89, 91, 23, 2.),
                                     (GLOVE, -339, 74, 75, 29, 3.)):
        band(h, mat, y, w, d, width, n=13, lip=lip, span=(-1.572, 1.572), warp=tuck)
    return lower, upper


def _calf(h, side):
    # The rear opening is one hand wide above the heel. Two overlapping
    # shells swell over the muscle, with a lightly dished return on each
    # side. The lower shell slips inside the upper one on the bias.
    def back(p, a, t):
        x, y, z = p
        centre = max(0., -cos(a))
        d = side*sin(a)
        # Relieve the outside lip under the sweep of the sword guard.
        throat = smooth(y, -132., -96.)*smooth(d, .13, .57)
        x *= 1.-.031*throat
        z *= 1.-.031*throat
        y -= 8.*throat
        y -= 2.8*smooth(y, -132., -117.)*smooth(d, .26, .9)
        y += 14.*d-17.*centre**4+4.*sin(4.*a+.15)
        x *= 1.+.034*centre**4+.021*abs(d)**7
        z += 3.8*centre**18-2.6*max(0., sin(4.*a)**4)*centre
        return x, y, z

    lower = [(-278, 51, 54.6, 0, 2), (-272, 54, 56.6, 0, 2),
             (-261, 54, 56.13, 0, 3), (-227, 56, 63, 0, 6),
             (-196, 61, 67, 0, 8), (-166, 65, 73, 0, 10)]
    upper = [(-193, 64, 71, 0, 9), (-187, 66, 73, 0, 10),
             (-174, 66, 72, 0, 10), (-149, 68, 75, 0, 11),
             (-127, 69, 75, 0, 11), (-117, 69, 73.8, 0, 10)]
    # The inner edge stops short where the ankles cross.
    edge = (pi-1.29, pi+.873) if side > 0 else (pi-.873, pi+1.29)
    for i, sections in enumerate((lower, upper)):
        shell = h.loft(_IRON if not i else _BRIGHT, sections, 18, warp=back,
                       span=edge, free="u0 u1 v0", density=1.24)
        filets(shell, width=1.27)
        h.trim(shell, OLD if i else _IRON, v=.036, n=4, r=1.95)
        hem = [h.place(shell, u, 0.)[0] for u in shell.us]
        bed = [(x*.812, y+2.1, z*.752) for x, y, z in hem]
        h.sheet([hem, bed], GLOVE, density=.57)
        for u in (.154, .846):
            h.pin(shell, OLD, u, .18, r=4.2, n=6)
            stroke(shell, [(u, .29), (u, .92)], 2.4, (64, 49, 39),
                   depth=-.00072, taper=.011)
            h.pin(shell, OLD, u, .697, r=3.4, n=6)
        for sign in (-1, 1):
            stroke(shell, [(.5+sign*a, t) for a, t in
                           ((.053, .131), (.078, .36), (.087, .59), (.065, .91))],
                   1.58, (184, 155, 110), depth=-.00036, smooth=14, taper=.0063)
        _road(shell, 411+side*7+i)
        scars(shell, .53-.071*side+i*.29, lean=-.83, y=.14)

    # Work the leather thinner low on the shin. The soft ends turn
    # under the metal without pushing into the ankle flexion.
    for y, w, d in ((-351, 53, 55), (-329, 52, 54)):
        def wrinkle(p, a, t):
            x, y, z = p
            return x, y+9*side*sin(a)+7*cos(a), z
        c = h.loft(HIDE, [(y-8, w-5, d-5), (y-3, w, d), (y+5, w+1, d),
                          (y+16, w-3, d-3)], 14, span=(pi-1.48, pi+1.48),
                   warp=wrinkle, free="v0 v1")
        stroke(c, [(0., .343), (1., .343)], 1.18, (173, 120, 74), dash=.0055)
    def crossbelt(p, a, t):
        x, y, z = p
        f = max(0., cos(a+side*.07))
        d = max(0., -cos(a))
        x *= 1.-.084*f+.068*d-.044*smooth(-side*x, 53., 66.)
        z += f*(.7-12.*f**16)
        z += d*(2.83+2.9*d**13+3.1*(1.-d))
        return x, y-11.*sin(a)*side-4.*d, z
    cinch = band(h, _BUFF, -153, 71, 77, 21, shift=(0, 10), n=30, warp=crossbelt)
    dash(cinch, inset=3.6, pitch=5.2)
    h.pin(cinch, OLD, .5+side*.334, .5, r=4.1, n=6)
    h.pin(cinch, OLD, .5+side*.405, .5, r=3.72, n=6)


def _bend(b, leg):
    # Soft folded leather behind the poleyn, stitched to the hose.
    def bias(p):
        return pair(leg+1, leg, smooth(p[1], -42, 44))
    knee = b.seam(leg+1, bias)
    for i, y in enumerate((-61, -32, -4)):
        w = 67-i
        def sag(p, a, t):
            x, y, z = p
            return x, y+(i+1)*2.8*cos(3*a+.77), z
        strip = knee.loft(HIDE if i != 1 else RUSSET,
                          [(y, w-5, w-2), (y+8, w, w+5), (y+18, w+1, w+4), (y+34, w-6, w-4)],
                          13, span=(pi-1.45, pi+1.45), free="v0", warp=sag)
        stroke(strip, [(0., .3), (1., .3)], 1.38, WHEAT, dash=.0056)
        for u in (.295, .705):
            nail(strip, u, .54, 3.65)


def grafter(b):
    from . import tack
    for side, leg in ((-1, 10), (1, 13)):
        _, upper = tassets(b.form(leg), side)
        if side > 0:
            tack.strap(b.form(leg))
            tack.tether(b.form(leg), upper)
        else:
            tack.wax_case(b.form(leg))
        _bend(b, leg)
        greave(b.form(leg+1), side)
        last(b.form(leg+2), side)
