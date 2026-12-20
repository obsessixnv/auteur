"""Belts, fastenings and field tools."""
from math import cos, sin, pi
from .cut import Y, Z, sub, frame, band, hoop, locus, mesh, compose, ry, rz
from .palette import (SABLE, OLD, BRASS, RUSSET, HIDE, GLOVE, INK, WHEAT,
                      dash, stroke, nail)
from .portrait import boss


def buckle(h, w, d, r=3., mat=BRASS):
    """Frame in XY, tongue pointing to +X, face toward +Z."""
    corners = []
    turn = max(2.6*r, .33*min(w, d))
    for i, (x, y) in enumerate(((w, d), (-w, d), (-w, -d), (w, -d))):
        for a in locus(.5*pi*i, .5*pi*(i+1), 5):
            corners.append((x*(1-turn/w)+turn*cos(a), y*(1-turn/d)+turn*sin(a), r*.62))
    h.pipe(mat, corners, r, 7, loop=True, guide=Z)
    h.pipe(OLD, [(-w, -d*.1, r*.5, r*.95), (w*.66, -d*.05, r*1.6, r*.81),
                 (w+r*.87, 0., r*1.86, r*.24)], n=6, guide=Y)
    h.pipe(OLD, [(-w, -d*.57, r*.6), (-w, d*.54, r*.6)], r*1.38, 8, caps="lh")


def keeper(h, start, end, size=1., mat=HIDE, tip=True):
    """Cut and rolled end of belt. Both ends are close to vertical."""
    top = mesh.length(sub(start, end))
    f = h.turn(end, frame(sub(start, end)))
    sections = [(0., 4, 3), (6, 12, 4), (13, 16, 5), (top*.45, 16, 5),
                (top-9, 17, 5), (top, 16, 4)]
    if not tip:
        sections = [(0., 17, 4), (5, 17, 5), (top*.6, 17, 5), (top, 17, 4)]
    s = f.loft(mat, [(y, x*size, d) for y, x, d in sections], 12, power=.51,
               caps="lh", free="v0", density=1.25)
    for u in (.159, .341, .659, .841):
        stroke(s, [(u, .118), (u, .883)], 1.15, WHEAT, dash=.0057)
    for v in (.11, .911):
        f.pin(s, BRASS, .0, v, r=3.63)
    if tip:
        f.loft(OLD, [(-2, 4*size, 4), (3, 10*size, 5), (14, 17*size, 6), (19, 17*size, 6)],
               12, power=.62, caps="l")
        for t in (.26, .36, .46, .56, .66):
            s.mark("hole", x=.0003, y=t*s.h, r=.00245)


def pouch(h, position, tilt, w, tall, thick, rich=True):
    bag = h.turn(position, tilt)
    # Bellows sides taper towards the flap. The small compressed bottom
    # edge is a separate seam with a second turn of leather.
    def fold(p, a, t):
        x, y, z = p
        d = (1.-.048*sin(2*t*pi+.44)*cos(3*a))
        return x*d, y+3*sin(a*3+1.1*t), z*d
    body = bag.loft(RUSSET, [(-tall/2, w*.85, thick*.69), (-tall*.47, w*.965, thick*.9),
                             (-tall*.4, w, thick), (-tall*.16, w*.96, thick*.98),
                             (tall*.23, w*.985, thick*.93), (tall*.42, w*.96, thick*.84),
                             (tall*.47, w*.89, thick*.73)], 24,
                    power=.44, warp=fold, caps="lh", free="v0 v1", density=1.22)
    dash(body, pitch=5.)
    bag.trim(body, HIDE, v=.052, r=2.3)
    for t in (.758, .242):
        stroke(body, [(t, .042), (t, .94)], 2.2, INK, depth=-.00056)
    flap = bag.loft(HIDE, [(-tall*.039, w*.96, thick+5), (0., w, thick+6),
                           (tall*.19, w+2, thick+5), (tall*.38, w+3, thick+3),
                           (tall*.47, w+2, thick*.81), (tall*.53, w-3, thick*.37),
                           (tall*.54, w-8, thick*.18)], 22,
                    power=.53, warp=lambda p, a, t: (p[0], p[1]+13*cos(a)*(1-t), p[2]),
                    free="v0", caps="h", density=1.31)
    dash(flap, pitch=4.8)
    bag.trim(flap, RUSSET, v=.011, r=2.)
    for sign in (-1, 1):
        bag.pin(flap, OLD, .5+.386*sign, .158, 3.2)
        if rich:
            keeper(bag, (sign*w*.53, tall*.86, -thick*.6),
                   (sign*w*.59, tall*.21, -thick*.5), size=.7, tip=False)
    keeper(bag, (0, tall*.466, thick+8), (0, -tall*.433, thick+9), size=.61, mat=RUSSET)
    buckle(bag.turn((0, -tall*.119, thick+15), rz(-pi/2)), 11., 13., r=2.35)
    if rich:
        for i in range(3):
            flap.mark("scrape", x0=.077*flap.w+i*.006, y0=.005,
                      x1=.135*flap.w+i*.005, y1=.023, width=.0061-i*.0014,
                      colour=(150, 103, 70), under=(76, 44, 21))


def knife(h):
    # A short grafting knife, tucked under a keeper on the left hip.
    case = h.turn((-196, -58, 31), compose(ry(-pi/2), rz(.36)))
    body = case.loft(HIDE, [(-190, 5, 4, 22), (-178, 14, 9, 16),
                            (-146, 21, 12, 8), (-78, 24, 14, 3), (-26, 26, 14, 0),
                            (1, 28, 15, 0), (12, 26, 14, 0)], 16, power=.69,
                     caps="lh", free="v0 v1")
    for u in (.105, .895):
        stroke(body, [(u, .081), (u, .949)], 1.6, WHEAT, dash=.0051)
    band(case, OLD, 3, 29, 17, 18)
    case.loft(OLD, [(-194, 5, 4, 22), (-179, 15, 11, 16), (-164, 20, 13, 12)], 12, caps="l")
    case.loft(RUSSET, [(3, 17, 13), (31, 16, 12), (88, 13, 11, 3), (119, 18, 12, 7)],
              14, power=.77, caps="h")
    for y in (22, 107):
        band(case, BRASS, y, 18, 14, 8., shift=(5 if y>80 else 0, 0), n=14)
    case.bead(OLD, (8, 118, 0), (19, 12, 14), n=13)
    for y in (-40., -7.):
        band(case, RUSSET, y, 29, 16, 16, n=14)


def belt(h, rich=True):
    def tilt(p, a, t):
        x, y, z = p
        return x, y+15*sin(a)+7*cos(2*a+.48), z
    base = h.loft(HIDE, [(-23, 181, 145), (-16, 184, 146), (-7, 182, 146),
                         (31, 176, 135), (59, 173, 131), (70, 165, 126)],
                 38, warp=tilt, free="v0 v1")
    dash(base, pitch=6.)
    # An upper rolled binding and a drooping tool strap sit at different
    # angles. The second row of stitching shows under the buckle.
    upper = band(h, RUSSET, 64, 170, 130, 23, n=38,
                 warp=lambda p, a, t: (p[0], p[1]-11*sin(a), p[2]))
    dash(upper, pitch=5., inset=3.)
    strap = band(h, HIDE, 24, 187, 147, 46, n=40, flare=-5., warp=tilt)
    dash(strap, pitch=6.)
    for t in (.051, .279, .373, .609, .71, .794, .902, .976):
        h.pin(strap, OLD, t, .514, r=6.)
    for u in (.541, .56, .579, .598):
        strap.mark("hole", x=u*strap.w, y=strap.h*.5, r=.0038, rim=WHEAT)
    buckle(h.turn((6, 29, -152), ry(pi)), 40, 27, r=5.1)
    for x, y in ((-61, 26), (69, 37)):
        keeper(h, (x, y+23, -141), (x, y-28, -146), size=.56, tip=False)
    keeper(h, (-84, 27, -133), (-146, -162, -172), size=.85)
    if rich:
        # On the right a broken hanger folds back over a captive ring.
        # The free tongue is carried on the tasset below this ring.
        hoop(h, OLD, (86, 33, 143), (18, 19), 4.5, normal=(.38, .05, 1), n=20)
        loop = h.pipe(RUSSET, [(88, 34, 125), (88, 55, 128), (87, 60, 135),
                               (84, 58, 145), (81, 51, 151), (77, 36, 148)],
                      r=4., n=9, caps="lh", steps=11)
        h.pin(loop, OLD, .02, .154, 3.25)
        keeper(h, (79, 45, 136), (77, 25, 143), size=.62, tip=False)
        # Brightens on the outer edge only. The cavity stays dark.
        for u in (.098, .938):
            stroke(strap, [(u, .028), (u, .957)], 2.8, INK, depth=-.00043)
            for v in (.23, .79):
                h.pin(strap, BRASS, u, v, r=3.38)
        upper = h.turn((-32, 48, 151), ry(-.17))
        buckle(upper, 23., 20., r=3.72, mat=SABLE)
        keeper(upper, (-31, 23, -2), (-32, -23, 3), size=.37, tip=False)
        keeper(upper, (31, 25, -2), (32, -19, 2), size=.41, tip=False)
        boss(h, (114, 39, -116), (.58, .08, -.89), 19.)
        boss(h, (126, 38, 110), (.62, 0., .82), 17.)


def _field_bag(h):
    """Field satchel made around a wood block. The flap creases over
    the gussets, and the mouth is suspended on two stitched belt loops."""
    bag = h.turn((-29, -72, 162), compose(ry(-.148), rz(.127)))
    tan = dict(RUSSET, colour=(141, 91, 61), raw=(179, 132, 93),
               wear=.63, crease=.7, rough=.53)
    def slack(p, a, t):
        x, y, z = p
        d = 2.4*sin(3*a+5.1*t)+1.2*sin(9*a-2.7*t)
        hem = 2.8*cos(4*a+2.6*t)+3.6*sin(a)
        return x+d*sin(a), y+hem, z-d*cos(a)
    bagging = bag.loft(tan, [(-73, 78, 28), (-69, 87, 35), (-59, 92, 40),
                             (-41, 91, 44), (-26, 88, 43), (-8, 92, 41),
                             (14, 89, 39), (38, 84, 36), (49, 80, 31),
                             (56, 76, 25)], 32, power=.46, warp=slack,
                       free="v0 v1", caps="lh", density=1.38)
    dash(bagging, pitch=6.1, inset=9.)
    bag.trim(bagging, HIDE, v=.052, r=3.2)
    bag.trim(bagging, RUSSET, v=.127, r=1.9)
    for side in (-1, 1):
        for spread in (.172, .337):
            u = .5+side*spread
            bag.trim(bagging, HIDE, u=u, r=2.78)
            stroke(bagging, [(u-.015, .118), (u-.015, .91)], 1.53, WHEAT, dash=.0057)
        stroke(bagging, [(.5+side*.372, .016), (.5+side*.423, .199),
                         (.5+side*.427, .244)], 2.8, INK, depth=-.00071,
               smooth=9, taper=.011)
    def pleat(p, a, t):
        x, y, z = slack(p, a, t)
        return x, y-13*(abs(x)/95-1.)**2*(1-t), z*(1-t)+p[2]*t
    faced = dict(RUSSET, colour=(117, 75, 50), raw=(164, 119, 76), wear=.61)
    flap = bag.loft(faced, [(-8, 85, 49), (-5, 90, 50), (3, 92, 51),
                            (22, 94, 49), (39, 93, 46), (54, 90, 39),
                            (62, 86, 29), (65, 81, 19), (67, 77, 9)], 32,
                    warp=pleat, power=.49, caps="lh", free="v0", density=1.55)
    bag.trim(flap, HIDE, v=.049, r=3.1)
    stroke(flap, [(0., .121), (1., .121)], 1.76, (186, 142, 106), dash=.0063, proud=.00032)
    for sign in (-1, 1):
        u = .5+sign*.391
        bag.pin(flap, OLD, u, .207, 4.)
        nail(flap, u, .207, 6.7, (83, 53, 38))
        run = [(u-sign*.026, .174), (u-sign*.049, .243), (u-sign*.083, .397)]
        stroke(flap, run, 2.32, (77, 46, 26), smooth=7,
               opacity=.68, taper=.017, depth=-.00062)
        # A pair of clipped belt loops cross the weighted flap.
        x = sign*58
        hanger = bag.loft(HIDE, [(44, 13, 5, x, 38), (54, 13, 6, x, 33),
                                (68, 13, 5, x, 19), (83, 13, 5, x, 3),
                                (107, 12, 4, x, -4), (121, 13, 4, x, -12),
                                (124, 13, 5, x, -19)], 12, caps="lh", power=.54)
        for v in (.18, .686, .905):
            bag.pin(hanger, OLD, .0, v, r=3.6)
        for v in (.101, .899):
            stroke(hanger, [(v, .14), (v, .893)], 1.41, WHEAT, dash=.0052)
    clasp = bag.loft(HIDE, [(-63, 5, 3, 4, 41), (-55, 9, 5, 3, 46),
                            (-26, 11, 5, 1, 53), (2, 12, 5, 0, 57),
                            (28, 13, 5, -2, 54), (47, 12, 5, -3, 48),
                            (59, 13, 5, -3, 39), (63, 12, 4, -4, 31)], 14,
                     power=.45, free="v0", caps="lh", density=1.34)
    for u in (.111, .889):
        stroke(clasp, [(u, .063), (u, .917)], 1.38, WHEAT, dash=.0061)
    for v in (.112, .391, .803):
        bag.pin(clasp, OLD, 0., v, 3.91)
    buckle(bag.turn((1, -11, 62), rz(-pi/2+.033)), 14., 15., r=2.62, mat=OLD)
    bag.loft(GLOVE, [(-46, 12, 7, 3, 48), (-40, 14, 8, 3, 48),
                     (-35, 14, 8, 3, 48)], 10, power=.51)
    for i in range(4):
        flap.mark("scrape", x0=.065*flap.w+i*.006, y0=.008,
                  x1=.135*flap.w+i*.005, y1=.033, width=.0061-i*.0014,
                  colour=(162, 116, 77), under=(76, 44, 21))


def grafter(b):
    h = b.form(0)
    belt(h)
    _field_bag(h)
    pouch(h, (163, -52, -64), compose(ry(2.012), rz(-.092)), 51, 104, 35, rich=False)
    knife(h)
