"""Heads, masks and crests. All pieces originate at the pose's head pivot."""
from math import cos, sin, pi
from .cut import frame, Y, Z, smooth, hoop, band
from .temper import RUBBED, PLANISHED
from .palette import (BLUE, SABLE, FROST, OLD, BRASS, VOID, HIDE, SLATE, WHEAT, GILT, GARNET,
                      filets, chase, stroke, score)


def boss(form, pos, normal, radius, *, gem=False, n=20):
    """Raised rosette, turned rim and a domed or jewelled centre."""
    mount = form.turn(pos, frame(normal))
    mount.loft(OLD, [(-4, .94*radius, .94*radius), (0, radius, radius),
                     (2, .92*radius, .92*radius), (3, .8*radius, .8*radius)], n, caps="h")
    hoop(mount, BRASS, (0, 3, 0), (radius*.79, radius*.79), radius*.072, normal=Y, n=n, k=5)
    mount.bead(GARNET if gem else FROST, (0, 3, 0), (radius*.44, radius*.26, radius*.44),
               n=12, steps=4)
    for k in range(6):
        a = k*pi/3
        mount.bead(BRASS, (radius*.57*cos(a), 3, radius*.57*sin(a)),
                   (radius*.13, radius*.15, radius*.13), n=6, steps=3, density=.45)


def bud(form, knots, *, sides=7, steps=7, mat=OLD):
    """A sharpened thorn, keeled on two faces."""
    return form.pipe(mat, knots, n=sides, guide=Z, steps=steps, density=1.15,
                     free="v1", caps="l")


def _crest(form):
    # The comb backs the shell seam. One edge was repaired in steel.
    seam = [(0, 21, -126, 4), (0, 67, -110, 6), (0, 112, -77, 7),
            (0, 142, -31, 8), (0, 152, 15, 8), (0, 142, 60, 7),
            (0, 121, 88, 6), (0, 81, 110, 5), (0, 32, 118, 4), (0, 3, 117, 3)]
    def line(side):
        return [(side*r*.9, y + 3*sin(pi*i/9), z-4*cos(pi*i/9)) for i, (x, y, z, r) in enumerate(seam)]
    form.pipe(SABLE, seam, steps=42, n=9)
    for side in (-1, 1):
        form.pipe(OLD if side < 0 else FROST, line(side), 1.65, 5, steps=32)
    # The stripped scion is deliberately offset so the cut line is visible
    # from behind. Its socket and the four buds are forged pieces.
    socket = form.turn((-11, 144, 30))
    socket.loft(OLD, [(-8, 24, 31), (1, 23, 30), (5, 21, 28), (8, 17, 25),
                      (21, 11, 15), (30, 11, 13)], 16, caps="h")
    for y, r in ((7, 18), (23, 12)):
        band(socket, BRASS, y, r+1, 1.38*r, 5, n=14, lip=1.)
    bud(socket, [(0, 24, 0, 9.5, 10), (-5, 47, 2, 8, 9), (-1, 68, 11, 7, 8),
                 (-7, 96, 18, 5, 7), (-6, 116, 22, 3.2, 4),
                 (3, 143, 27, 0., 0.)], steps=18, sides=10, mat=BLUE)
    bud(socket, [(-3, 69, 13, 6.7), (-14, 83, 21, 5.2), (-32, 87, 30, 3.7),
                 (-41, 101, 32, 0.)], mat=SABLE, steps=9)
    bud(socket, [(-4, 94, 19, 5), (10, 106, 19, 4.3), (29, 109, 13, 0.)], mat=OLD)
    bud(socket, [(-4, 38, 2, 6), (-21, 45, 9, 4), (-29, 62, 18, 0.)], mat=OLD)
    bud(socket, [(0, 56, 8, 6.4), (13, 64, 4, 5), (26, 61, 1, 3.8),
                 (36, 74, 1, 0.)], mat=BLUE, steps=9)
    bud(socket, [(15, 64, 5, 3.9), (24, 73, 1, 2.71), (23, 82, 1, 0.)], mat=OLD)
    # Twisted collars around the cut tips catch isolated highlights.
    hoop(socket, OLD, (-2, 71, 12), (8.4, 9.), 2.34, normal=Y, n=13, k=5)
    hoop(socket, SABLE, (-5, 97, 19), (6.6, 8.), 1.89, normal=Y, n=13, k=5)
    socket.pipe(BRASS, [(6, 27, -5, 2), (1, 46, -3, 2.2), (5, 69, 6, 1.8),
                        (-3, 99, 14, 1.5), (-2, 117, 19, .2)], n=6, steps=18)


def _bevor(form):
    # An opening across the face is physically recessed, leaving a continuous
    # dark eye slit even under raking glints from the exposed rolled rim.
    def face(p, a, t):
        x, y, z = p
        f = max(0., cos(a))
        point = 19*f**17+13*f**4
        return x, y-18*(1-f)*t+18*(1-f)*(1-t)-3*f**16, z-point*(.61+.39*t)
    mask = form.loft(BLUE, [(-114, 67, 87, 0, -4), (-111, 70, 91, 0, -5),
                            (-95, 78, 99, 0, -5), (-72, 83, 106, 0, -4),
                            (-52, 86, 110, 0, -4), (-38, 89, 113, 0, -4),
                            (-20, 92, 120, 0, -5), (-10, 94, 122, 0, -5),
                            (-5, 96, 123, 0, -6), (2, 96, 122, 0, -5)],
                     40, span=(-1.744, 1.744), warp=face, density=1.5, free="u0 u1 v0 v1")
    filets(mask, tint=WHEAT, count=10)
    form.trim(mask, FROST, v=1, r=2.3)
    form.trim(mask, OLD, v=0, r=2.6)
    form.trim(mask, OLD, u=.5, r=2.3)
    # Triads of long vents on the outer cheeks, short holes towards the nose.
    for sign in (-1, 1):
        for k in range(8):
            f = .075+k*.037
            u, v = .5+sign*f, .64+.063*cos(k*.73)
            x, y = mask.xy(u, v)
            mask.mark("hole", x=x, y=y, r=.0038, sy=1.65+.9*sin(k*pi/7),
                      depth=.0024, rim=SLATE)
            for dv in (-.126, .126):
                x, y = mask.xy(u+.009*sign, v+dv)
                mask.mark("hole", x=x, y=y, r=.0021, rim=SLATE)
        stroke(mask, [(.5+sign*.026, .18), (.5+sign*.137, .235),
                      (.5+sign*.35, .39)], 1.85, WHEAT, smooth=9, depth=-.0002)
        chase(mask, (.5+sign*.14, .23), (.5+sign*.083, .364), 9.5)
        chase(mask, (.5+sign*.172, .25), (.5+sign*.233, .19), 10.)
        for k in range(3):
            form.pin(mask, BRASS, .5+sign*.445, .29+k*.26, r=3.1)
    score(mask, (.77, .12), (.693, .38))
    score(mask, (.775, .105), (.733, .216), .77)
    # Beaten-metal inner return at chin and temple.
    for v in (0., 1.):
        edge = [form.place(mask, u, v)[0] for u in mask.us]
        inner = [(x*.90, y, z*.70) for x, y, z in edge]
        form.sheet([edge, inner], SABLE, flip=v == 1., density=.6)
    for sign in (-1, 1):
        form.trim(mask, BRASS, u=.5+.5*sign, r=1.7)
        form.turn((96*sign, -16, -12)).pipe(
            BLUE, [(0, -45, 4, 5, 19), (0, -18, 0, 6, 26), (0, 24, -2, 5, 24), (0, 35, -2, 4, 8)],
            n=16, caps="lh")
        boss(form, (101*sign, 16, -14), (sign, 0, 0), 19)
        form.pipe(OLD, [(96*sign, -11, 12, 4), (90*sign, -28, 12, 3.5), (84*sign, -57, 8, 1.5)], n=7)


def grafter(b):
    h = b.form(3)
    h.loft(VOID, [(-112, 62, 76), (-96, 74, 91), (-43, 85, 104),
                  (11, 88, 111), (68, 79, 91), (123, 33, 47)], 24, caps="lh", density=.62)
    def brow(p, a, t):
        x, y, z = p
        f = max(0., cos(a))
        arch = (1-smooth(t, .11, .6))*(24*(f-1)-3*f**22)
        back = max(0., -cos(a))
        return x, y+arch-4*back**21*(1-t), z-14*f**16*(1-t)+2.4*back**15
    skull = h.loft(BLUE, [(14, 94, 115, 0, 3), (18, 99, 119, 0, 3),
                           (29, 99, 117, 0, 3), (52, 96, 114, 0, 4),
                           (75, 91, 108, 0, 6), (98, 82, 98, 0, 9),
                           (117, 68, 82, 0, 12), (133, 52, 64, 0, 14),
                           (145, 33, 41, 0, 15), (151, 15, 19, 0, 15),
                           (153, 0, 0, 0, 15)], 40, warp=brow, free="v0", density=1.54)
    h.trim(skull, FROST, v=.023, r=2.3, lift=.35)
    stroke(skull, [(0., .057), (1., .057)], 1.75, GILT, depth=-.00023, shade=.2)
    for sign in (-1, 1):
        for d, colour in ((.013, (49, 36, 24)), (.021, WHEAT)):
            u = .5+(.5-d)*sign
            stroke(skull, [(u, .081), (u, .587), (u, .876)], 1.94,
                   colour, taper=.025, depth=-.0003)
        for u, t in ((.033, .129), (.027, .464)):
            h.pin(skull, OLD, .5+(.5-u)*sign, t, 3.64)
    for u in (.045, .117, .185, .36, .423, .577, .64, .815, .883, .955):
        h.pin(skull, BRASS, u, .091, r=2.5)
    score(skull, (.25, .48), (.315, .12), 1.8)
    score(skull, (.27, .42), (.312, .17), .8)
    # Two blows on the nape, the less recent one still edged in oxide.
    for i, u in enumerate((.922, .877)):
        x, y = skull.xy(u, .207+.164*i)
        skull.mark("dent", x=x, y=y, r=.0125-.003*i, sx=1.38, depth=.00174)
        skull.mark("blot", x=x, y=y, r=.013, run=.74, colour=(104, 79, 56),
                   detail=106, opacity=.49, rough=.61, metal=.35)
        score(skull, (u+.024, .274+.16*i), (u-.031, .118+.175*i), 1.94-i*.53)
    # The three overlapping lames spread over the back of the gorget.
    for i in range(3):
        y, extent = -108+37*i, 1.87-.09*i
        w, d = 86+i*6, 112+i*2
        def tail(p, a, t):
            back = max(0., -cos(a))
            return p[0], p[1]+13*(1-cos(a))-6*back**21*(1-t), p[2]+3.2*back**22
        plate = h.loft((SABLE, RUBBED, BLUE)[i],
                       [(y, w, d), (y+4, w+2, d+2), (y+14, w, d),
                        (y+36, w-3, d-3), (y+49, w-6, d-5)],
                       28, warp=tail, span=(pi-extent, pi+extent), density=1.22, free="v0")
        h.lining(plate, HIDE)
        plate.zone(PLANISHED, v1=.114, h=.00039)
        h.trim(plate, SABLE if i == 2 else FROST, v=0., r=1.97)
        filets(plate, count=0, width=1.36, tint=SLATE)
        h.trim(plate, OLD, u=.5, samples=6, r=2.69, lift=.41, n=5)
        for u in (.329, .671):
            h.pin(plate, OLD, u, .42, r=5.1, n=7)
            h.pin(plate, SABLE, u, .42, r=2.64, n=6, lift=2.95)
        for u in (.076, .248, .435, .565, .752, .924):
            h.pin(plate, FROST, u, .36, r=3.2)
    _bevor(h)
    _crest(h)
