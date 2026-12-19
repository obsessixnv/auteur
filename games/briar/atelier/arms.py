"""The Grafter's pauldrons, couters and jointed finger plates."""
from math import cos, sin, pi
from .cut import (X, Y, Z, O, add, sub, mul, along, frame, band, hoop, pulse,
                  smooth, arc, lin, locus, mesh, compose, rx, ry, rz)
from .palette import (BLUE, SABLE, FROST, OLD, BRASS, RUSSET, HIDE, WINE, CINDER, INK,
                      GILT, SLATE, EDGE, WHEAT, GLOVE, filets, dash, stroke, nail, score, chase)


def returned(form, chart, mat, amount=9, at=0.):
    """Turn a hem in, away from the specular side of a plate."""
    form.lining(chart, GLOVE)
    a = [form.place(chart, u, at)[0] for u in chart.us]
    b = [form.place(chart, u, at, -amount)[0] for u in chart.us]
    form.sheet([a, b], mat, flip=at == 1., wrap=chart.wrap, density=.48)


def scars(c, u, lean=1., y=.03):
    """Short and deep skids crossing the rim after a parry."""
    for x, w, run, rise in ((0., 2.45, .046, .214), (.005, 1.5, .033, .117),
                            (.013, 1.25, .02, .06), (.02, .86, .06, .16)):
        score(c, (u+x, y), (u+x+lean*run, y+rise), w, depth=.45*w)
    x, y = c.xy(u+.02, y+.014)
    c.mark("dent", x=x, y=y, r=.007, sx=1.48, depth=.0012)


def pauldron(h, side, rich=True):
    free = side > 0
    size = 1. if free else 1.113
    origin = side*pi/2
    count = (2 if free else 3) if rich else 1
    h.loft(GLOVE, [(-180, 68, 71), (-126, 76, 80), (-67, 87, 90),
                   (-22, 87, 96), (36, 76, 79), (68, 46, 49)], 18, caps="h", density=.46)
    strap = band(h, HIDE, -174 if free else -202, 69, 70, 24, n=18)
    dash(strap, pitch=6.)
    # Each lame laps under the one above and the arm can rise under the
    # cap. The sword arm has a shorter hem and one fewer plate.
    for index in reversed(range(count)):
        y = -98-38*index
        w = (91-6*index)*size
        d = (106-9*index)*size
        def flare(p, a, t):
            x, y, z = p
            return x+9*side, y-18*cos(a-origin)-11*cos(a-origin)**7, z
        extent = 1.87-index*.055
        plate = h.loft(BLUE if index%2 == 0 else SABLE,
                       [(y, w, d), (y+4, w+2, d+1), (y+11, w-2, d-3),
                        (y+37, w-4, d-8), (y+71, w-7, d-11)], 19,
                       span=(origin-extent, origin+extent), warp=flare,
                       free="u0 u1 v0", density=1.2)
        filets(plate, count=9)
        h.trim(plate, OLD, v=.05, r=1.85, n=5)
        for u in (.09, .91):
            h.pin(plate, BRASS, u, .33, r=4.2)
        returned(h, plate, HIDE)
        if rich:
            scars(plate, .262+index*.034)
            stroke(plate, [(.5, .098), (.5, .59)], 1.25, WHEAT, depth=.00024)
    def mould(p, a, t):
        x, y, z = p
        outside = cos(a-origin)
        # Scoop the armhole and lift the inside against the collar.
        return (x+side*7, y+(33*max(0., -outside)-17*max(0., outside)**6)*(1-t),
                z*(1-.055*cos(4*a)*(1-t)))
    cap = h.loft(BLUE, [(-52, 103*size, 119*size), (-46, 105*size, 120*size),
                        (-36, 101*size, 117*size), (-16, 97*size, 114*size),
                        (12, 91*size, 108*size), (39, 81*size, 97*size),
                        (61, 70*size, 80*size), (78, 53*size, 61*size),
                        (91, 29*size, 38*size), (95, 10, 14), (96, 0, 0)],
                 32, warp=mould, density=1.28, free="v0")
    filets(cap, count=19)
    h.trim(cap, OLD, v=.029, r=2.3, n=6)
    returned(h, cap, HIDE, 15)
    crown = .5+.25*side
    for du in (-.22, -.118, 0., .118, .22):
        h.pin(cap, BRASS, crown+du, .12, r=3.7)
    scars(cap, crown-.141, lean=-1.)
    scars(cap, crown+.028)
    if rich:
        for alt in (-1, 1):
            stroke(cap, [(crown, .17), (crown+.04*alt, .25), (crown+.09*alt, .52),
                         (crown+.157*alt, .68)], 1.45, WHEAT, smooth=9, depth=-.0002)
            chase(cap, (crown+.026*alt, .224), (crown+.075*alt, .23), 11., WHEAT)
            chase(cap, (crown+.05*alt, .307), (crown+.052*alt, .419), 12., WHEAT)
            chase(cap, (crown+.07*alt, .414), (crown+.124*alt, .395), 16., WHEAT)
    # A standing stop along the neckward edge prevents a blade sliding
    # into the gap at the collar.
    if rich and not free:
        rows = []
        for v in lin(5):
            row = []
            for t in lin(21):
                a = t*pi
                row.append((-side*(25+v*22)*sin(a),
                            -16+99*sin(a)+v*(15+39*sin(a)**2),
                            (105+v*17)*cos(a)))
            rows.append(row)
        stop = h.sheet(rows, SABLE, free="v1")
        h.sheet(rows, HIDE, flip=True, density=.52)
        filets(stop, border="v1", count=9)
        h.trim(stop, BRASS, v=1., r=2.7)


def vambrace(h, side, rich=True):
    # The outer elbow is opposite the direction of flexion in the forearm
    # frame. These cups therefore protect +Z and the lateral edge.
    origin = side*2.39
    band(h, GLOVE, -294, 43, 41, 54, 18, flare=-2., lip=4.)
    cuff = band(h, HIDE, -252, 45, 45, 45, 18)
    dash(cuff, pitch=6.)
    band(h, GLOVE, -49, 59, 57, 48, 20, flare=4.)
    def flute(p, a, t):
        x, y, z = p
        f = max(0., cos(a-origin))
        rib = f**26
        return x*(1+.104*rib), y+(17*f**7+17*f)*t**3, z*(1+.13*rib)
    plate = h.loft(BLUE, [(-262, 43, 42), (-257, 46, 44), (-247, 43, 42),
                           (-230, 41, 40), (-184, 44, 44), (-143, 50, 49),
                           (-107, 57, 56), (-82, 61, 59), (-72, 64, 62), (-68, 61, 60)],
                   24, warp=flute, density=1.27, free="v0 v1")
    filets(plate, count=10)
    filets(plate, border="v1", count=13)
    h.trim(plate, OLD, v=.982, r=2.4, n=6)
    h.trim(plate, OLD, v=.035, r=1.65, n=5)
    scars(plate, .56)
    center = .5+side*.263
    for du in (-.072, .072):
        stroke(plate, [(center+du*1.35, .08), (center+du, .66), (center+du*.4, .94)],
               2., WHEAT, smooth=11, depth=-.00042)
        for y in (.16, .71):
            nail(plate, center+du, y, 3.2)
    if rich:
        band(h, RUSSET, -202, 46.5, 46, 17, 18, flare=1.6,
             warp=lambda p, a, t: (p[0], p[1]+13*sin(a)*side, p[2]))
        h.pin(plate, BRASS, center, .248, 4.)
        score(plate, (center-.151, .118), (center+.019, .434), 2.)
        score(plate, (center-.121, .128), (center-.09, .212), 1.2)
        chase(plate, (center-.012, .68), (center-.012, .826), 12.)
    # Bell-shaped rolled wrist. Below this point a leather gaiter allows
    # wrist rotation independent of the grip's direction.
    bell = h.loft(SABLE, [(-303, 48, 46), (-295, 49, 47), (-282, 46, 45),
                          (-261, 43, 43), (-256, 46, 45)], 20, free="v0")
    h.lining(bell, GLOVE)
    filets(bell, count=8, width=1.2)
    h.trim(bell, BRASS, v=.042, r=1.8, n=5)
    # Forearm y=0 is the elbow hinge. The raised fan is set outboard.
    guard = h.loft(BLUE, [(-83, 58, 61), (-79, 63, 64), (-51, 65, 65),
                           (-22, 68, 74), (0, 76, 80), (16, 73, 72),
                           (35, 60, 59), (56, 46, 42)],
                   23, span=(origin-1.6, origin+1.6), free="u0 u1 v0 v1",
                   warp=lambda p, a, t: (p[0], p[1]+18*sin(a-origin)*(1.-t), p[2]))
    h.lining(guard, GLOVE)
    filets(guard, count=7)
    h.trim(guard, OLD, v=0., r=1.9)
    h.trim(guard, OLD, v=1., r=1.9)
    for u in (.123, .877):
        h.pin(guard, BRASS, u, .602, 5.)
    scars(guard, .376, y=.352)
    if rich:
        h.trim(guard, FROST, u=.57, r=2.4, lift=.26, samples=13)
        p, normal = h.place(guard, .476, .623)
        hoop(h, BRASS, p, (12, 12), 1.7, normal=normal, n=12, k=5)
        h.pin(guard, OLD, .476, .623, 9.5)


def gauntlet(h, side, rich=True, bare=False, relax=False):
    """The hand's +X runs from elbow to grip. +Y follows the shaft.
    The dorsal plates are on +Z for a right hand and -Z for a left hand."""
    s = side
    # The wrist is broad enough for the hand to make a fist at a different
    # angle from its forearm. This shape overlaps the end of the sleeve.
    palm = h.turn(O, frame(X, Y))
    palm.loft(GLOVE, [(-71, 30, 26), (-55, 39, 31), (-36, 45, 32, 0, -s*4),
                      (-13, 49, 34, 0, -s*8), (11, 51, 29, 0, -s*11),
                      (27, 44, 24, 0, -s*10), (32, 29, 15, 0, -s*8)],
              16, caps="lh", power=.79)
    if not bare:
        a = 0. if s == 1 else pi
        plate = palm.loft(BLUE, [(-63, 45, 34), (-58, 48, 37), (-46, 45, 37, 0, -s*4),
                                 (-25, 49, 38, 0, -s*7), (-5, 52, 35, 0, -s*11),
                                 (13, 54, 35, 0, -s*12), (24, 52, 32, 0, -s*13)],
                          17, span=(a-1.52, a+1.52), free="u0 u1 v0 v1", power=.83,
                          density=1.35)
        filets(plate, count=5)
        palm.trim(plate, OLD, v=.04, r=1.9)
        palm.trim(plate, FROST, v=1., r=1.85)
        for u in (.235, .412, .588, .765):
            stroke(plate, [(u, .241), (u, .922)], 1.55, WHEAT, depth=.0007, round=True)
            palm.pin(plate, BRASS, u, .823, 2.15)
    for k in range(4):
        y = 33-k*22
        reach = (1., 1.02, .972, .87)[k]
        path = [(2, y, s*26), (23*reach, y, s*24), (35*reach, y, s*19),
                (40*reach, y, s*5), (37*reach, y, -s*11), (25*reach, y, -s*23),
                (9*reach, y+1, -s*25), (-1, y+2, -s*21)]
        if relax:
            opened = .96-.17*k
            extend = [(2,26),(23,24),(41,19),(55,7),(61,-11),(56,-29),(43,-43),(27,-48)]
            path = [(mesh.mix(x, dx*reach, opened), py+(1.5-k)*max(0,i-2)*.61,
                     mesh.mix(z, s*dz, opened))
                    for i,((x,py,z),(dx,dz)) in enumerate(zip(path, extend))]
        h.pipe(GLOVE, path, 11., n=8, guide=Y, caps="h")
        if not bare:
            # Three independent pieces draw across the knuckle, middle and
            # terminal joints. The folds remain dark between them.
            for j, (i, end) in enumerate(((0, 2), (2, 4), (4, 6))):
                section = path[i:end+1]
                ribs = [(x, y, z, w, d) for (x, y, z), w, d in
                        zip(section, (10.4, 11.9, 10.1), (13.7, 16., 14.))]
                plate = h.pipe(BLUE if j < 2 else SABLE, ribs, n=8, guide=Y, density=1.12)
                if rich and j == 0:
                    h.bead(OLD, (28*reach, y, s*35.5), (5, 5, 3), n=6, steps=3)
                for u in (.28, .72):
                    nail(plate, u, .48, 1.9)
    # Thumb crosses the first two fingers and reaches around from the thenar
    # eminence, on the opposite side to the metacarpal plate.
    path = [(-44, 14, -s*14, 17), (-31, 31, -s*22, 18), (-14, 39, -s*27, 16),
            (3, 37, -s*34, 14), (17, 26, -s*34, 12), (23, 16, -s*30, 9)]
    h.pipe(GLOVE, path, n=10, guide=Z, caps="lh", steps=9)
    if not bare:
        for first, last in ((0, 3), (2, 5)):
            pts = [(x, y+2, z-s*2, r*1.11) for x, y, z, r in path[first:last]]
            c = h.pipe(SABLE, pts, n=9, guide=Z)
            nail(c, .47, .44, 2.35)


def grafter(b):
    for side, arm in ((-1, 4), (1, 7)):
        pauldron(b.form(arm), side)
        vambrace(b.form(arm+1), side)
        gauntlet(b.form(arm+2), side, relax=side < 0)
