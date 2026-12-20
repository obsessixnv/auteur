"""The Grafter's pauldrons, couters and jointed finger plates."""
from math import cos, sin, pi
from .cut import X, Y, Z, O, frame, band, hoop, lin, mesh, arc, smooth
from .temper import RUBBED
from .palette import (BLUE, SABLE, FROST, OLD, BRASS, RUSSET, HIDE, WHEAT, GLOVE, filets, dash,
                      stroke, nail, score, chase)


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
    lining = h.loft(GLOVE, [(-167, 65, 63), (-126, 72, 72), (-67, 87, 90),
                           (-22, 87, 96), (36, 76, 79), (68, 46, 49)],
                    18, caps="h", density=.81)
    u = .067 if free else .934
    for v in (.18, .314):
        nail(lining, u, v, 3.4, (104, 78, 53))
    for sign in (-1, 1):
        inset = .027*sign
        line = [(u+inset, .0), (u+inset-.024*side, .204),
                (u+inset-.018*side, .347), (u+inset-.05*side, .64)]
        stroke(lining, line, 4.1, (39, 22, 14), smooth=13, depth=-.00066)
        stroke(lining, line, 1.33, (153, 109, 78), smooth=13, dash=.0057)

    def return_edge(p, a, t):
        x, y, z = p
        y -= 8*cos(a)
        if not free:
            y += 8*smooth(z, 37., 72.)
            z -= 11.6*smooth(z, 32., 75.)
        return x, y, z

    strap = band(h, HIDE, -138 if free else -185, 74, 79, 24, n=20, warp=return_edge)
    dash(strap, pitch=6.)
    # Each lame laps under the one above and the arm can rise under the
    # cap. The sword arm has a shorter hem and one fewer plate.
    for index in reversed(range(count)):
        y = -98-38*index
        w = (91-6*index)*size
        d = (106-9*index)*size
        def flare(p, a, t):
            x, y, z = p
            y -= 18*cos(a-origin)+11*cos(a-origin)**7
            # The backs must clear the rosettes at full draw. Turn
            # each free corner under the leather stay on the sleeve.
            cut = max(0., -cos(a))**1.62
            recess = .72 if free else 1.15
            z -= cut*recess*(8. + 16.*smooth(y, -51., -112.))
            return x+9*side, y+cut*recess*(11.+6.*index), z
        extent = 1.73-index*.055
        rear = pi*.5-.067
        span = origin-(extent if free else rear), origin+(rear if free else extent)
        plate = h.loft(RUBBED if index%2 == 0 else SABLE,
                       [(y, w, d), (y+4, w+2, d+1), (y+11, w-2, d-3),
                        (y+37, w-4, d-8), (y+71, w-7, d-11)], 19,
                       span=span, warp=flare,
                       free="u0 u1 v0", density=1.34)
        filets(plate, count=9)
        h.trim(plate, OLD, v=.05, r=2.21, n=6)
        for u in (.082, .918):
            h.pin(plate, FROST, u, .37, r=7.6, n=9)
            h.pin(plate, OLD, u, .37, r=4.98, n=8, lift=3.78)
            h.trim(plate, FROST, u=u-.041 if u < .5 else u+.041, r=1.69, n=5)
            stroke(plate, [(u, .395), (u, .89)], 3.2, (56, 42, 32), depth=-.00043)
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
    cap = h.loft(RUBBED, [(-52, 103*size, 119*size), (-46, 105*size, 120*size),
                        (-36, 101*size, 117*size), (-16, 97*size, 114*size),
                        (12, 91*size, 108*size), (39, 81*size, 97*size),
                        (61, 70*size, 80*size), (78, 53*size, 61*size),
                        (91, 29*size, 38*size), (95, 10, 14), (96, 0, 0)],
                 32, warp=mould, density=1.49, free="v0")
    filets(cap, count=19)
    h.trim(cap, OLD, v=.029, r=2.81, n=6)
    h.trim(cap, FROST, v=.003, r=1.72, n=5)
    for u in (.046, .954):
        h.pin(cap, OLD, u, .163, 5.34)
        h.pin(cap, BLUE, u, .163, 3.1, lift=3.87)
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
    if rich:
        rows = []
        height = 28 if free else 39
        edge = 106 if free else 109
        for v in lin(6):
            row = []
            for t in lin(25):
                a = t*pi
                row.append((-side*(19+v*20)*sin(a),
                            -24+107*sin(a)+v*(15+height*sin(a)**2),
                            (edge+v*17)*cos(a)))
            rows.append(row)
        stop = h.sheet(rows, RUBBED, flip=not free, free="v1", density=1.33)
        h.sheet(rows, HIDE, flip=free, density=.51)
        filets(stop, border="v1", count=8)
        h.trim(stop, SABLE, v=.969, r=4.8, n=7, caps="lh")
        h.trim(stop, OLD, v=.995, r=2.48, lift=3.89, caps="lh")
        for u in (0., 1.):
            p, axis = h.place(stop, u, .782)
            foot = h.turn(p, frame(axis))
            foot.loft(SABLE, [(-7, 14, 14), (3, 15, 15), (5, 14, 14)],
                      14, caps="lh")
            # The shank peens over a smaller washer on the return.
            foot.loft(FROST, [(-10., 8., 8.), (-9.1, 10.1, 10.1), (-6.6, 12., 12.)],
                      12, caps="l", density=.89)
            foot.bead(OLD, (0, -9.8, 0), (6.1, 3.7, 6.1), n=9, steps=4)
            hoop(foot, OLD, (0, 5, 0), (12, 12), 1.47, normal=Y, n=15, k=5)
            foot.bead(BRASS, (0, 6, 0), (7.5, 5., 7.5), n=10, steps=4)
        for u in (.114, .287, .721, .882):
            h.pin(stop, BRASS, u, .518, 3.4)
        # A stay from the rear rivet to the last lame, bedded on the
        # dark band around the mail. A worn end shows under the cap.
        x = side*16
        d = 106*size

        def stay(p, a, t):
            x, y, z = p
            return x, y+13.*(1-t), z-(9. if free else 22.)*smooth(t, .84, .35)

        tongue = h.loft(HIDE, [(-146, 9, 4, x, d-22), (-132, 13, 5, x, d-12),
                               (-103, 13, 4, x, d-7), (-72, 12, 4, x, d-6),
                               (-43, 13, 5, x, d+4), (-25, 14, 4, x, d+5)],
                        10, power=.51, caps="lh", warp=stay)
        for u in (.133, .867):
            stroke(tongue, [(u, .112), (u, .717)], 1.49, WHEAT, dash=.0053)
        for v in (.162, .46):
            h.pin(tongue, OLD, .0, v, r=4.82)


def vambrace(h, side, rich=True):
    # The outer elbow is opposite the direction of flexion in the forearm
    # frame. These cups therefore protect +Z and the lateral edge.
    origin = side*2.39
    # The soft wrist fills the gap on a rolled fist. The rolled steel
    # edge above it stays beyond the sweep of the pommel.
    gaiter = h.loft(GLOVE, [(-307, 30, 30), (-299, 36, 36), (-293, 38, 37),
                            (-285, 36, 36), (-279, 41, 39), (-266, 42, 40),
                            (-242, 38, 37)], 18, free="v0")
    dash(gaiter, pitch=5., inset=6.)
    cuff = band(h, HIDE, -285, 40, 39, 14, 18)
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
        def turn(p, a, t):
            x, y, z = p
            front = 1.+.077*max(0., cos(a-origin))**17
            return x*front, y+14*sin(a)*side, z*front
        strap = band(h, HIDE, -202, 46.5, 46, 18, 22, flare=1.6, warp=turn)
        dash(strap, pitch=5., inset=3.)
        h.pin(strap, OLD, center, .45, 4.26)
        h.pin(strap, BRASS, center+side*.135, .47, 3.81)
        h.pin(plate, BRASS, center, .248, 4.)
        score(plate, (center-.151, .118), (center+.019, .434), 2.)
        score(plate, (center-.121, .128), (center-.09, .212), 1.2)
        chase(plate, (center-.012, .68), (center-.012, .826), 12.)
    # Bell-shaped rolled wrist. Below this point a leather gaiter allows
    # wrist rotation independent of the grip's direction.
    bell = h.loft(SABLE, [(-274, 48, 46), (-270, 49, 47), (-265, 46, 45),
                          (-260, 45, 44), (-254, 43, 42)], 20, free="v0")
    h.lining(bell, GLOVE)
    filets(bell, count=8, width=1.2)
    h.trim(bell, OLD, v=.042, r=1.98, n=5)
    stay = band(h, HIDE, -238, 45, 45, 16, n=22, flare=.4)
    dash(stay, pitch=5.1, inset=2.71)
    h.pin(stay, OLD, center, .46, 4.08)
    h.pin(stay, BRASS, center+side*.113, .43, 3.5)
    # Forearm y=0 is the elbow hinge. The raised fan is set outboard.
    guard = h.loft(BLUE, [(-87, 69, 73), (-81, 72, 76), (-55, 69, 73),
                           (-24, 72, 76), (0, 76, 80), (16, 73, 72),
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
        for flank in (-1, 1):
            path = [(.5+flank*d, v) for d, v in
                    ((.45, .094), (.341, .173), (.218, .339), (.149, .421), (.023, .493))]
            stroke(guard, path, 4.56, (62, 49, 39), depth=-.00064, smooth=13)
            for inset, metal, r in ((.018, FROST, 2.76), (.064, OLD, 1.41)):
                edge = [h.place(guard, u, v+inset, 1.3)[0] for u, v in arc(path, 13)]
                h.pipe(metal, edge, r=r, n=6, guide=Y)
        p, normal = h.place(guard, .5, .56)
        hoop(h, OLD, p, (14, 14), 2.29, normal=normal, n=16, k=6)
        h.pin(guard, SABLE, .5, .56, 12.35, n=11)
        h.pin(guard, BRASS, .5, .56, 7.19, n=8, lift=6.)
        h.pin(guard, BLUE, .5, .56, 3.7, n=7, lift=10.4)


def _grip(h):
    """The blade turns in the clenched right hand. The leather in contact
    with the shaft is concave, running into the hollow under the thumb."""
    sections = [(-68, -13, 12), (-58, -22, 23), (-42, -27, 31),
                (-31, -27, 34), (-23, -21, 36), (-18, -13, 37),
                (-16.8, -4, 38), (-15.5, 5, 38), (-12, 11.6, 39),
                (-7, 15, 39), (0, 16.3, 38), (8, 17.3, 37),
                (15, 17.6, 35), (22, 18.5, 32), (27, 21, 27)]
    def hand(i, y):
        edge = (abs(y)/47.)**6
        row = []
        for x, inner, outer in sections:
            x += edge*(21*smooth(x, -26, -68)-7*smooth(x, 6, 27))
            z = outer-edge*9 if i else inner+edge*6*smooth(x, -17, -63)
            row.append((x, y, z))
        return row
    ends = (-45, -41, -31, -14, 8, 27, 39, 45, 47)
    back = [hand(1, y) for y in ends]
    palm = [hand(0, y) for y in ends]
    h.sheet(back, GLOVE)
    lining = h.sheet(palm, GLOVE, flip=True, density=1.28)
    for u in (.137, .193):
        stroke(lining, [(u, .043), (u, .95)], 1.18, (153, 113, 79), dash=.0047)
    for i in (0, -1):
        h.sheet([[a[i], b[i]] for a, b in zip(palm, back)], GLOVE, flip=i < 0)
        h.sheet([palm[i], back[i]], HIDE, flip=i < 0, density=.75)


def _handplate(palm, side):
    # A returned outer plate and an overlapping set of four finger stalls.
    # The crests are beaten up from the inside in line with the knuckles.
    def flute(p, a, t):
        x, y, z = p
        d = max(0., cos(a)*side)
        roll = 2.4*sin((x+4)*pi/11.)
        return x, y+d*(1.9+roll)*t**3, z-side*(2.9+roll)*d*t
    a = 0. if side == 1 else pi
    plate = palm.loft(BLUE, [(-65, 43, 33), (-61, 47, 36),
                             (-54, 46, 37, 0, -side*2), (-46, 45, 36, 0, -side*4),
                             (-27, 48, 37, 0, -side*7), (-14, 51, 36, 0, -side*9),
                             (1, 52, 33, 0, -side*11), (11, 52, 32, 0, -side*12),
                             (19, 51, 32, 0, -side*13), (24, 49, 31, 0, -side*14)],
                      25, span=(a-1.54, a+1.54), free="u0 u1 v0 v1", power=.85,
                      warp=flute, density=1.44)
    returned(palm, plate, HIDE, amount=5.1)
    filets(plate, count=5)
    palm.trim(plate, OLD, v=.052, r=1.77, n=5)
    palm.trim(plate, FROST, v=.995, r=1.44, n=5)
    for u in (.21, .415, .585, .79):
        crest = [(.5+(u-.5)*d, v) for d, v in
                 ((.51, .244), (.69, .459), (.94, .674), (1., .86))]
        stroke(plate, crest, 2.42, WHEAT, depth=.00071, round=True,
               smooth=9, taper=.011, rough=.42)
        palm.pin(plate, BRASS, u, .874, 2.48, n=6)
    for u in (.016, .984):
        palm.trim(plate, SABLE, u=u, r=1.71, n=5)
    scars(plate, .266, lean=-.49, y=.566)


def _finger(h, path, side, index):
    # Dorsal shell on the outside of a leather finger. Nothing passes
    # beneath the pad where the shaft contacts the curled fingertips.
    joints = arc(path, 19)
    shell = [len(h.part.verts)]
    for j, (first, last) in enumerate(((1, 6), (6, 11), (11, 16))):
        rows = []
        for i in range(first, last+1):
            x, y, z = joints[i]
            dx = joints[i+1][0]-joints[i-1][0]
            dz = joints[i+1][2]-joints[i-1][2]
            length = (dx*dx+dz*dz)**.5
            v = (i-first)/(last-first)
            width = 10.77+.53*sin(pi*v)-.41*j
            crown = 13.32+2.35*sin(.24+pi*v)-.42*j
            rows.append([(x-side*(crown*dz/length)*cos(a), y+width*sin(a),
                          z+side*(crown*dx/length)*cos(a))
                         for a in ((u-.5)*3.11 for u in lin(9))])
        plate = h.sheet(rows, BLUE if j < 2 else SABLE, flip=side > 0,
                        free="u0 u1 v1", density=1.43)
        for u in (.127, .873):
            nail(plate, u, .456, 1.87)
        stroke(plate, [(.05, .881), (.95, .881)], 1.72, WHEAT if j == 0 else (134, 124, 109),
               rough=.36, metal=.64, depth=.00054)
        if j == 0:
            h.pin(plate, OLD, .5, .47, r=3.32, n=7)
        if j < 2:
            h.trim(plate, SABLE, v=.997, r=1.26, n=5)
        shell.append(len(h.part.verts))
    if index == 0:
        h.pipe(HIDE, [(x, y+9., z) for x, y, z in joints[6:16]], r=1.93, n=5)
    return shell


# Waxed goatskin on the palm. The end of each closed stall is rounded
# inside the existing contact profile without moving the centre of its pad.
_BUFF = dict(GLOVE, colour=(112, 78, 54), raw=(169, 124, 81), rough=.46, crease=.72, wear=.61)


def _stall(h, path, thumb=False):
    knots = arc(path, 9 if thumb else 16)
    at, end = knots[-2:]
    radius = end[3] if thumb else 10.66
    tail = [(*mesh.lerp(at, end, sin(a)), radius*cos(a)) for a in (.421, .839, 1.203, 1.491)]
    tail.append((*end[:3], .44))
    c = h.pipe(_BUFF, knots[:-1]+tail, radius, n=10, guide=Z if thumb else Y, caps="lh" if thumb else "h")
    for v in (.342, .607, .795):
        stroke(c, [(0., v), (.46, v-.015), (1., v)], 1.84, (72, 43, 26), depth=.00059, rough=.61)
    for u in (.241, .751):
        stroke(c, [(u, .091), (u, .901)], 1.13, (183, 142, 91), dash=.0041, proud=.00038)
    return c


def _answering_glove(part, fingers, thumb):
    """Use the wrist as bind-space origin for the entire articulated glove."""
    part.bones = list(range(7))
    part.centres = {bone: O for bone in part.bones}

    def assign(start, end, pair):
        for i in range(start, end):
            v = part.verts[i]
            w = pair(v)
            part.verts[i] = v[:5] + ([(j, a) for j, a in w if a > 0],)

    assign(0, fingers[0][0], lambda _: [(0, 1.)])
    for k, (start, shell, tip, hide) in enumerate(fingers):
        def lining(v):
            # The cap is a separate chart at the free end.
            t = v[4] if v[2] is hide else 1.
            a, b = smooth(t, .14, .43), smooth(t, .48, .79)
            return [(0, 1-a), (1, a-b), (2+k, b)]

        assign(start, shell[0], lining)
        # Each overlapping shell, including its nail and rolled rim, stays rigid.
        for begin, end, pivot in zip(shell, shell[1:], (0, 1, 2+k)):
            assign(begin, end, lambda _: [(pivot, 1.)])
        if tip > shell[-1]:
            def cord(v):
                t = smooth(v[4], .18, .77)
                return [(1, 1-t), (2+k, t)]
            assign(shell[-1], tip, cord)

    def oppose(v):
        t = smooth((v[0][0]-part.origin[0])*1000, -49, -10)
        return [(0, 1-t), (6, t)]
    pad, guard, nail = thumb
    assign(pad, guard, oppose)
    assign(guard, nail, lambda _: [(0, 1.)])
    assign(nail, len(part.verts), lambda _: [(6, 1.)])


def gauntlet(h, side, rich=True, bare=False, relax=False):
    """The hand's +X runs from elbow to grip. +Y follows the shaft.
    The dorsal plates are on +Z for a right hand and -Z for a left hand."""
    s = side
    answering = relax and not bare and side < 0
    # The wrist is broad enough for the hand to make a fist at a different
    # angle from its forearm. This shape overlaps the end of the sleeve.
    palm = h.turn(O, frame(X, Y))
    if not bare and side > 0:
        _grip(h)
    else:
        cup = palm.loft(_BUFF if answering else GLOVE,
                        [(-71, 30, 26), (-55, 39, 31), (-36, 45, 32, 0, -s*4),
                         (-13, 49, 34, 0, -s*8), (11, 51, 29, 0, -s*11),
                         (27, 44, 24, 0, -s*10), (32, 29, 15, 0, -s*8)],
                        16, caps="lh", power=.79)
    if answering:
        # Pale repair over the heel of the palm. The old fold crosses the
        # patch and is lighter on the raised lip rubbed by the handle.
        cup.zone(dict(_BUFF, colour=(173, 120, 73), raw=(208, 161, 107), rough=.52,
                      grime=.31, wear=.73), u0=.292, u1=.663, v0=.099, v1=.887, h=.00057)
        for u in (.307, .648):
            stroke(cup, [(u, .124), (u, .861)], 1.55, (211, 166, 99), dash=.0057, proud=.00047)
        for u, v, r in ((.346, .372, .018), (.504, .714, .014), (.442, .581, .012)):
            x, y = cup.xy(u, v)
            cup.mark("blot", x=x, y=y, r=r, run=.77, hard=.077, detail=93, opacity=.43,
                     colour=(226, 182, 121), h=-.00014, rough=.61)
        for fold in (((.309, .747), (.391, .668), (.504, .612), (.623, .698)),
                     ((.335, .598), (.424, .518), (.469, .406), (.496, .219))):
            stroke(cup, [(u, v+.026) for u, v in fold], 1.78, (208, 153, 94), smooth=12,
                   depth=.00023, opacity=.63, taper=.006)
            stroke(cup, fold, 2.71, (87, 53, 32), smooth=12, depth=-.00089, taper=.008)
    if not bare:
        _handplate(palm, side)
    fingers = []
    for k in range(4):
        y = 33-k*22
        reach = (1., 1.02, .972, .87)[k]
        path = [(2, y, s*26), (23*reach, y, s*24), (35*reach, y, s*19),
                (40*reach, y, s*5), (37*reach, y, -s*11), (25*reach, y, -s*23),
                (9*reach, y+1, -s*25), (-1, y+2, -s*21)]
        if relax:
            opened = .96-.17*k
            extend = [(2, 26), (23, 24), (41, 19), (55, 7), (61, -11), (56, -29), (43, -43), (27, -48)]
            path = [(mesh.mix(x, dx*reach, opened), py+(1.5-k)*max(0, i-2)*.61,
                     mesh.mix(z, s*dz, opened))
                    for i, ((x, py, z), (dx, dz)) in enumerate(zip(path, extend))]
        if not bare and side > 0:
            roll = (1., 1.024, .97, .878)[k]
            path = [(x*roll, y+f, z) for x, z, f in
                    ((6, 27, 0), (22, 28, 0), (35, 18, 0), (40, 4, 0),
                     (36, -12, 0), (24, -23, 0), (10, -27, 1), (-5, -26, 2))]
        if bare:
            h.pipe(GLOVE, path, 11., n=8, guide=Y, caps="h")
        else:
            start = len(h.part.verts)
            hide = (_stall(h, path) if answering else
                    h.pipe(GLOVE, path, 10.66, n=10, steps=16, guide=Y, caps="h"))
            shell = _finger(h, path, side, k)
            fingers.append((start, shell, len(h.part.verts), hide))
    thumb = [len(h.part.verts)]
    # Thumb crosses the first two fingers and reaches around from the thenar
    # eminence, on the opposite side to the metacarpal plate.
    path = [(-44, 14, -s*14, 17), (-31, 31, -s*22, 18), (-14, 39, -s*27, 16),
            (3, 37, -s*34, 14), (17, 26, -s*34, 12), (23, 16, -s*30, 9)]
    if not bare and side > 0:
        path = [(-44, 14, -15, 17), (-31, 31, -24, 18), (-14, 39, -32, 16),
                (3, 37, -40, 14), (17, 26, -41, 12), (23, 16, -35, 9)]
    if answering:
        _stall(h, path, True)
    else:
        h.pipe(GLOVE, path, n=10, guide=Z, caps="lh", steps=9)
    if not bare:
        for first, last in ((0, 3), (2, 5)):
            thumb.append(len(h.part.verts))
            pts = [(x, y+2, z-s*2, r*1.11) for x, y, z, r in path[first:last]]
            c = h.pipe(SABLE, pts, n=11, steps=5, guide=Z)
            nail(c, .47, .44, 2.35)
    if answering:
        _answering_glove(h.part, fingers, thumb)


def grafter(b):
    for side, arm in ((-1, 4), (1, 7)):
        pauldron(b.form(arm), side)
        vambrace(b.form(arm+1), side)
        gauntlet(b.form(arm+2), side, relax=side < 0)
