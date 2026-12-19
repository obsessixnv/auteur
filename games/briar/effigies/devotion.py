"""The tied wrists, the missing ear and the open palm."""
from math import cos, pi, sin

from atelier.cut import X, Y, along, angles, cross, frame, mesh, rx, rz, smooth, sub, unit
from .habit import trunk
from .tallow import (AGED, BRASS, CREAM, SKIN, TALLOW, THICK, THREAD, WET, aged, icicle, overflow,
                     run)


# From the viewer's left to right. Elbow, wrist, line of middle finger,
# back of hand and bend of distal phalanges. Lien's hands are kept bound.
ARMS = (
    (((-224, 1341, 84), (-34, 1424, 277), (-.295, .769, .59), (-1, -.25, .17), .31),
     ((221, 1345, 65), (34, 1418, 278), (.295, .76, .62), (1, -.25, .17), .31)),
    (((-247, 1320, 81), (-157, 1417, 277), (.30, .17, .95), (-.05, -.96, .24), .78),
     ((309, 1388, 154), (208, 1646, 116), (-.47, .86, -.15), (1, .52, .21), .46)),
    (((-301, 1314, 59), (-238, 1196, 286), (.24, -.70, .83), (-.15, .78, .79), .28),
     ((167, 1306, 79), (68, 1281, 321), (-.35, .168, .911), (.026, -.98, .16), .69)),
)


def sleeve(cast, side, arm):
    i = cast.index
    form = cast.wax
    x, h, z = trunk(cast)
    start = (x+side*176, h-39, z+5)
    elbow, wrist, _, _, _ = arm
    mat = [AGED, TALLOW, THICK][i]
    for j, (a, b) in enumerate([(start, elbow), (elbow, wrist)]):
        axis = sub(b, a)
        f = form.turn(a, frame(axis))
        length = mesh.length(axis)
        def pleat(p, t, k):
            x, y, z = p
            r = (.52*cos(t*9+1.5*k)+.33*sin(t*16-.74*k)+.25*sin(t*4+5*k))
            r *= (6+7*sin(pi*k))*(1-.46*j)
            sag = sin(pi*k)*(22+11*cos(t*2))
            return x+r*sin(t), y+sag*.46*sin(2*t+.67), z-r*cos(t)-sag*.27
        if not j:
            shape = [(-30, 34, 48), (-9, 61, 64), (14, 71, 66), (43, 77, 74),
                   (.27*length, 81, 86), (.4*length, 78, 89), (.55*length, 80, 91),
                   (.77*length, 91, 98), (.91*length, 98, 108), (length+6, 100, 111),
                   (length+34, 103, 105), (length+53, 90, 91), (length+71, 65, 77),
                   (length+79, 48, 61), (length+89, 11, 17)]
        else:
            shape = [(-47, 39, 42), (-21, 62, 69), (5, 76, 71), (.19*length, 74, 73),
                   (.37*length, 68, 70), (.46*length, 65, 66), (.58*length, 64, 59),
                   (.66*length, 57, 51), (.77*length, 53, 48), (.82*length, 49, 42),
                   (.91*length, 39, 36), (length-9, 33, 33), (length, 29, 25)]
        chart = f.loft(mat, shape, 24, warp=pleat, density=1.03, caps="lh")
        aged(chart, 890+11*side+i*13+j, strength=.99)
        a, b = (5, 8) if j==0 else (7, 10)
        for k in (a, b):
            run(chart, [chart.xy(u, chart.vs[k]) for u in (0, 1)], .0048,
                (146, 87, 36), depth=-.00121, opacity=.54, rough=.52)
        if not j:
            for k in (1, 8):
                f.trim(chart, TALLOW, v=chart.vs[k], r=4.2, n=6)
            # Wax collecting on the outside of the upper arm.
            for u in (.19, .48, .77):
                overflow(f, chart, u, .71, .26, 68, 31+i*3+side+int(9*u), mat=TALLOW, count=3)
            # The open bell of the sleeve melts into separate stalactites.
            points = [form.place(chart, u, chart.vs[11], -2)[0] for u in chart.us[:-1]]
            under = sorted(points, key=lambda p:p[1])[:9]
            for k in (0, 3, 7):
                icicle(form, under[k], 84-k*5+12*i, 9.6-k*.6, mat=CREAM if k else TALLOW)
        else:
            # A rolled edge covers the join to the bell at the elbow.
            v = chart.vs[4]
            f.trim(chart, TALLOW, v=v, r=5.1, n=6)
            f.trim(chart, BRASS, v=v+.033, r=2.61, n=6)
            rim = f.loft(CREAM, [(length-57, 53, 49), (length-50, 55, 51), (length-23, 47, 45),
                                 (length-13, 41, 38), (length-9, 32, 31)], 18)
            aged(rim, 511+14*i+side)
            for k in [1, 3]:
                f.trim(rim, BRASS, v=rim.vs[k], r=2.76, n=5)
            for u in (.06, .23, .42, .62, .83):
                a, b = rim.xy(u, .49)
                rim.mark("rivet", x=a, y=b, r=.0048, colour=(224, 166, 63), rough=.33)


def palm(cast, side, arm):
    _, wrist, axis, outside, curl = arm
    f = cast.wax.turn(wrist, frame(axis, cross(axis, outside)))
    def carve(p, a, t):
        x, y, z = p
        d = (1.9*sin(.34*x)+1.62*cos(.115*x))*smooth(z, 1, 18)*sin(pi*t)
        d += 1.65*sin(y*.072)*sin(a*3)
        return x+y*side*.029, y, z+d
    base = f.loft(SKIN, [(-28, 27, 25), (-12, 30, 22), (3, 31, 20), (22, 34, 19), (38, 37, 18),
                       (54, 41, 18), (72, 41, 16.9), (84, 38, 16), (91, 29, 13), (95, 13, 8)],
                18, warp=carve, caps="h", density=1.48)
    aged(base, 736+41*cast.index+side, density=2.3)
    # Flexion grooves, and four raised extensor tendons over the back.
    for i in range(4):
        x = side*(28.7-18.5*i)
        z = 17.9-abs(x)*.114
        f.pipe(SKIN, [(x*.43, 6, z-.36, 1.1), (x*.71, 39, z+1.77, 2.4),
                     (x*.92, 65, z+1.14, 2.21), (x, 78, z-.15, .42)], n=5)
    f.bead(SKIN, (side*23.5, 35, -7), (18, 28, 17), 11, 6, rz(-side*.28))
    for j in range(5):
        if j==4:
            knots = [(side*28, 31, 0, 13), (side*38, 41, -7, 14),
                   (side*46, 56, -17, 12), (side*49, 69, -25, 11),
                   (side*48, 79, -34, 11), (side*46, 86, -42, 8.5), (side*43, 92, -49, .9)]
            if cast.index==1 and side==1:
                knots = [(x*1.14, y-6, z*.71, r) for x, y, z, r in knots]
        else:
            x = side*(28.2-j*18.72)
            length = (76, 84, 78, 62)[j]
            y = (78, 81, 79, 73)[j]
            spread = side*((5, 2, -3, -9)[j])
            curlj = curl*(.91+j*.08)
            top = (1., 1., .96, .81)[j]
            knots = []
            for t, r in [(0, 10.8), (.23, 10), (.45, 10.8), (.61, 9.3), (.77, 8.8),
                         (.88, 8.76), (.968, 6.5), (1, .76)]:
                d = curlj*t**2.21
                tip = length*t*(1-.28*d*d)
                knots.append((x+spread*t, y+tip, -length*.73*d-1.6*j, r*top))
        finger = f.pipe(SKIN, knots, n=9, guide=X, density=1.58, caps="h")
        for t in (.33, .49, .704):
            run(finger, [finger.xy(u, t) for u in (0, 1)], .0013, (132, 75, 31),
                depth=-.00043, opacity=.39)
        tip = knots[-1]
        ahead = unit(sub(tip, knots[-3]))
        basis = frame(ahead)
        dotpoint = along(knots[-2], basis[2], knots[-2][3]*.87)
        f.bead(CREAM, along(dotpoint, ahead, -3), (5.07, 6.91, 1.66), 8, 4, basis, density=1.21)
        if j==3:
            band = f.turn(knots[1][:3], frame(sub(knots[2], knots[0])))
            band.loft(BRASS, [(-4, 9.1, 9.1), (-2, 10.1, 10.1), (2, 10.1, 10.1), (4, 9.1, 9.1)], 9)
        if (j==1 and side<0 and cast.index==2) or (j==3 and side==1 and cast.index==1):
            icicle(cast.wax, f.at(knots[-2][:3]), 26, 3.8, mat=WET)


def bind(cast):
    """The thread runs uninterrupted around both hands, then breaks at a knot."""
    f = cast.wax.turn((0, 1423, 278), rx(.641))
    for k in range(6):
        path = []
        for a in angles(31):
            x = (76+3.1*cos(4*a))*sin(a)
            y = (k-2.5)*5.1+(1 if k%2 else -1)*(x*.24+3.1*cos(a))
            z = (45+2.7*sin(3*a+.76*k))*cos(a)
            path.append((x, y, z, 2.42 if k%2 else 1.86))
        path[-1] = path[0]
        f.pipe(THREAD, path, loop=True, n=6, guide=Y)
    f.bead(THREAD, (6, -1, 45), (12, 8, 7.2), 11, 6)
    for side in (-1, 1):
        path = [(6, 0, 45, 2.23), (11+side*13, -27, 34, 2.19), (9+side*22, -67, 21, 2.07),
                (side*27, -94, 4, 1.81), (side*22, -122, -1, 1.94)]
        f.pipe(THREAD, path, steps=12, n=5)
        f.bead(BRASS, path[-1][:3], (4.21, 6.36, 4.21), 7, 4)


def hands(cast):
    for side, arm in zip((-1, 1), ARMS[cast.index]):
        sleeve(cast, side, arm)
        palm(cast, side, arm)
    if cast.index==0:
        bind(cast)
