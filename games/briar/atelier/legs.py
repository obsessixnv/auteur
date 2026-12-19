"""Lasts, overlapping sabatons and the armor below the rider's belt."""
from math import cos, sin, pi
from .cut import (X, Y, Z, O, add, sub, mul, along, frame, band, hoop, pulse,
                  smooth, arc, lin, locus, mesh, compose, rx, ry, rz)
from .palette import (BLUE, SABLE, FROST, OLD, BRASS, RUSSET, HIDE, WINE, CINDER, INK,
                      GILT, SLATE, EDGE, WHEAT, SOLE, GLOVE, filets, dash, stroke, nail, score, chase)
from .arms import returned, scars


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
    vamp = sole.loft(HIDE, [(z,w,d,x*side,y) for z,w,d,x,y in base],
                     20, power=.78, caps="lh", density=1.04)
    for u in (.281, .719):
        stroke(vamp, [(u, .03), (u, .97)], 1.18, WHEAT, dash=.0051)
    # Dressed seams and folds above the heel bridge the rotating ankle.
    shaft = h.loft(HIDE, [(50, 46, 63, 0, 47), (71, 48, 67, 0, 47), (84, 49, 64, 0, 47),
                          (99, 51, 60, 0, 44), (111, 48, 55, 0, 43), (118, 49, 56, 0, 43),
                          (124, 52, 60, 0, 44), (134, 49, 57, 0, 44), (149, 48, 56, 0, 43),
                          (158, 47, 55, 0, 43)], 22, free="v1")
    dash(shaft, "u", pitch=6.)
    if not armored:
        for i in range(3):
            band(h, GLOVE, 86+i*27, 53, 65-i*3, 14, shift=(0, 43), n=17)
        return
    # Five independently curved, overlapping foot guards. They rise as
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
    rear = h.loft(SABLE, [(33, 44, 51, 0, 69), (37, 49, 53, 0, 67),
                          (47, 49, 52, 0, 67), (69, 50, 54, 0, 64),
                          (95, 52, 57, 0, 55), (115, 53, 59, 0, 48)],
                  18, span=(1.34, 2*pi-1.34), free="u0 u1 v1")
    filets(rear, border="v1", count=6)
    returned(h, rear, HIDE, amount=9, at=1.)
    h.trim(rear, OLD, v=1., n=5, r=1.45)
    # Buckled ankle stay with twin rivets.
    stay = band(h, RUSSET, 111, 56, 63, 19, shift=(0, 43), n=20,
                warp=lambda p, a, t: (p[0], p[1]+13*cos(a), p[2]))
    dash(stay, pitch=5., inset=3.)
    hoop(h, BRASS, (side*56, 111, 39), (12, 14), 2.5, normal=(side, 0, 0), guide=Z, n=12, k=5)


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
        h.trim(plate, OLD, v=t, n=5, r=2.)
    for sign in (-1, 1):
        stroke(plate, [(.5+sign*d, t) for d,t in ((.043,.06),(.075,.35),(.088,.61),(.149,.94))],
               1.54, WHEAT, depth=-.00023, taper=.011, smooth=9)
    scars(plate, .451)
    scars(plate, .62)
    for i, (y, r, d, z) in enumerate(((-302, 50, 53, 0.), (-101, 68, 73, 7.))):
        strap = band(h, HIDE, y, r, d, 24, shift=(0, z), n=26,
                     warp=lambda p,a,t: (p[0],p[1],p[2]-11.7*max(0.,cos(a+side*.07))**17))
        dash(strap, pitch=5.5)
        for t in (.26, .74):
            h.pin(strap, BRASS, t, .45, 3.1)
        if rich:
            hoop(h, OLD, (side*r, y, z), (16, 13), 2.7, normal=(side, 0, 0), guide=Y, n=12, k=6)
            h.pipe(BRASS, [(side*(r+3), y, z-14), (side*(r+6), y, z+11)], r=2.3, n=5)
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
        h.trim(cup, OLD, v=v, r=2.)
    filets(cup, count=7)
    for u in (.097, .903):
        h.pin(cup, BRASS, u, .51, 7.)
    scars(cup, .47, y=.271)
    if rich:
        for sign in (-1, 1):
            chase(cup, (.5+sign*.068, .244), (.5+sign*.154, .571), 15.)
            chase(cup, (.5+sign*.068, .531), (.5+sign*.041, .836), 11., WHEAT)


def tassets(h, side, rich=True):
    # Each skirt plate is secured to one thigh. The overlapping top row
    # covers the hinge tabs of the longer pieces.
    anchor = side*pi/2
    for band_n in range(2 if rich else 1):
        count = 5 if rich else 4
        for i in range(count):
            angle = anchor+(i-(count-1)/2)*.666
            low = -251+29*abs(i-2)-11*sin(3*i+side)
            top = 4.
            if band_n:
                low, top = -117+13*abs(i-2), 34.
            def lip(p, a, t):
                x, y, z = p
                raised = 1.+.041*cos((a-angle)*pi/.52)
                return x*raised, y+27*(a-angle)*side, z*raised
            r = 109+band_n*7
            d = 146+band_n*6
            plate = h.loft(SABLE if (i+side+band_n)%2 else BLUE,
                           [(low, r+10, d+7), (low+6, r+12, d+8),
                            (low+28, r+8, d+5), ((low+top)*.5, r+3, d),
                            (top-25, r-3, d-4), (top, r-11, d-12)],
                           8, span=(angle-.344, angle+.344), warp=lip, free="u0 u1 v0",
                           density=1.)
            filets(plate, count=2, width=1.21)
            for u in (.113, .887):
                stroke(plate, [(u,.071),(u,.963)], 1.23, WHEAT, depth=-.00019)
                nail(plate, u, .719, 3.35)
            h.lining(plate, HIDE)
            if rich:
                h.trim(plate, OLD, v=.015, r=1.4, n=5)
                for u in (.15, .85):
                    h.pin(plate, BRASS, u, .165, r=3.45)
                if i%2 == 0:
                    scars(plate, .64, lean=-1.)
    band(h, HIDE, -241, 89, 91, 23, n=16, lip=2.)
    band(h, GLOVE, -339, 74, 75, 29, n=16, lip=3.)


def grafter(b):
    for side, leg in ((-1, 10), (1, 13)):
        tassets(b.form(leg), side)
        greave(b.form(leg+1), side)
        last(b.form(leg+2), side)
