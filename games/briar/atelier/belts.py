"""Belts, fastenings and field tools."""
from math import cos, sin, pi
from .cut import (X, Y, Z, O, add, sub, mul, along, frame, band, hoop, pulse,
                  smooth, arc, lin, locus, mesh, compose, rx, ry, rz)
from .palette import (BLUE, SABLE, FROST, OLD, BRASS, RUSSET, HIDE, INK,
                      GILT, SLATE, EDGE, WHEAT, SOLE, GLOVE, filets, dash, stroke, nail, score, chase)
from .portrait import boss


def buckle(h, w, d, r=3., mat=BRASS):
    """Frame in XY, tongue pointing to +X, face toward +Z."""
    corners = []
    turn = max(2.6*r, .33*min(w,d))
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
        stroke(body, [(t,.042),(t,.94)], 2.2, INK, depth=-.00056)
    flap = bag.loft(HIDE, [(-tall*.039, w*.96, thick+5), (0., w, thick+6),
                           (tall*.19, w+2, thick+5), (tall*.38, w+3, thick+3),
                           (tall*.47, w+2, thick*.81), (tall*.53, w-3, thick*.37),
                           (tall*.54, w-8, thick*.18)], 22,
                    power=.53, warp=lambda p,a,t: (p[0],p[1]+13*cos(a)*(1-t),p[2]),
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
        keeper(h, (86, 47, 126), (167, -203, 151), size=.85, mat=RUSSET)
        keeper(h, (103, 42, 123), (77, -168, 186), size=.74)
        hoop(h, BRASS, (85, 28, 135), (19, 18), 4.5, normal=(.38, .05, 1), n=18)
        keeper(h, (85, 57, 134), (85, 34, 138), size=.62, tip=False)
        boss(h, (114, 39, -116), (.58, .08, -.89), 19.)
        boss(h, (126, 38, 110), (.62, 0., .82), 17.)


def grafter(b):
    h = b.form(0)
    belt(h)
    pouch(h, (-23, -66, 162), compose(ry(-.14), rz(.087)), 88, 132, 41)
    pouch(h, (163, -52, -64), compose(ry(2.012), rz(-.092)), 51, 104, 35, rich=False)
    knife(h)
