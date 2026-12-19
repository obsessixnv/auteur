"""Equipment of the Sealer. Hand presses are carried head-down in their
leather cradle. The red shapes on her waist are samples from those dies.
"""
from math import cos, pi, sin

from .cut import Y, Z, band, compose, frame, hoop, pulse, rx, ry, rz, smooth
from .palette import BRASS, GLOVE, HIDE, OLD, SABLE, SOLE, chase, dash, nail, stroke
from .sealer import MOSS, PINE, TOBACCO, CUIR, CERISE, CORD, THREAD, PATINA, sap

HANDLE = dict(name="wood", colour=(102, 65, 41), rough=.44, board=.21, grime=.73)
ROUGE = dict(name="plain", colour=(123, 29, 18), second=(185, 65, 29), twist=.0042, lay=.43)
WAX = dict(name="plain", colour=(215, 154, 69), rough=.369, grime=.73, vary=.26)
SUEDE = dict(CUIR, colour=(80, 56, 39), rough=.63, raw=(139, 92, 55))
CLOVE = dict(TOBACCO, colour=(110, 66, 34), rough=.56)
SEAM = (181, 139, 83)


def stamp(f, pos, normal, r, i):
    q = f.turn(pos, frame(normal, Y))
    def wobble(p, a, t):
        x, y, z = p
        d = 1+.043*sin(6*a+.8*i)+.053*cos(4*a+i)
        return x*d, y, z*d
    q.loft(CERISE, [(-7, .81*r, .81*r), (-4, r, r), (1, r, r), (5, .94*r, .94*r),
                   (7, .79*r, .79*r), (6, .72*r, .72*r), (6, 0, 0)], 17, warp=wobble)
    hoop(q, OLD, (0, 6, 0), (.71*r, .71*r), 1.48, normal=Y, n=14, k=4)
    q.pipe(PATINA, [(-.54*r, 7, 0), (.59*r, 7, 0)], 1.74, 5, guide=Z)
    for s in (-1, 1):
        for j in range(1+i):
            x = (-.34+.31*j)*r
            q.pipe(BRASS, [(x, 7, 0, 1.3), (x+.19*r, 7, .21*r*s, 2.7),
                          (x+.31*r, 7, .34*r*s, 0)], n=5, guide=Z)


def case(f, side):
    a = 1.93*side
    q = f.turn((211*sin(a), -21, -168*cos(a)), ry(-a))
    for x in [-23, 23]:
        q.pipe(CUIR, [(.81*x, 118, 69), (.88*x, 93, 35), (.97*x, 59, 5), (x, 17, -7)],
               8.3, 6, steps=8)
        q.bead(BRASS, (.96*x, 70, 15), (6.1, 6.1, 6.1), 8, 4)
    if side<0:
        body = q.loft(CLOVE, [(-66, 29, 20), (-61, 48, 31), (-38, 53, 35),
                           (24, 52, 36), (47, 47, 32), (54, 31, 24)],
                    16, power=.58, caps="lh", density=1.29)
        dash(body, "v", 7, 5.1)
        flap = q.loft(CUIR, [(1, 19, 40), (11, 41, 43), (23, 52, 41), (48, 54, 38),
                          (58, 46, 24), (62, 34, 11)], 16, power=.61, span=(-1.63, 1.63),
                    free="v0 u0 u1", density=1.37)
        q.lining(flap, HIDE)
        dash(flap, "v", 5, 6.1)
        dash(flap, "u", 4, 5.6)
        for t in (.178, .824):
            nail(flap, t, .517, 3.98)
        q.loft(PATINA, [(-18, 10, 5, 0, -38), (-13, 15, 7, 0, -39),
                        (15, 14, 7, 0, -39), (21, 7, 3, 0, -39)], 8, caps="lh")
        q.bead(BRASS, (0, 6, -45), (6.1, 8.1, 4.2), 8, 4)
        return
    pot = q.loft(SABLE, [(-63, 29, 29), (-58, 42, 42), (-34, 48, 47), (5, 47, 47),
                      (21, 41, 43), (33, 29, 28), (51, 25, 24), (57, 29, 28)], 18, caps="lh")
    sap(pot, 3, 3.)
    for y, r in [(-52, 46), (12, 47), (42, 28)]:
        rail = band(q, PATINA, y, r, r, 9, 16)
        for k in range(8):
            nail(rail, k/8, .5, 2.76)
    q.loft(HANDLE, [(51, 23, 23), (59, 24, 24), (73, 24, 24), (76, 20, 20), (76, 0, 0)], 13)
    # Wax has run down the neck of her heating pot.
    for i in range(5):
        a = .37*(i-2)
        def drift(y, r, w):
            return r*sin(a), y, -r*cos(a), w
        path = [drift(56, 28, 5), drift(36, 28, 4), drift(23, 42, 4),
              drift(11, 47, 3), drift(-9-11*cos(4*i), 47, 4)]
        q.pipe(WAX, path, 3., 5)
    q.pipe(HIDE, [(-46, -22, 11), (-51, -6, -3), (-54, 32, -2),
                 (-31, 99, 4), (27, 96, 7), (54, 22, -1), (46, -22, 11)], 4.7, 7,
           steps=18, guide=Z)


def belt(b):
    waist = b.form(1)
    def fall(p, a, t):
        x, y, z = p
        return x, y+18*sin(a-.12), z
    shape = [(-23, 162, 136, 0, -5), (-12, 169, 143, 0, -5), (27, 163, 134, 0, -5),
           (52, 154, 124, 0, -5), (63, 148, 118, 0, -5), (68, 144, 114, 0, -5)]
    corset = waist.loft(CLOVE, shape, 29, warp=fall, free="v1", density=1.1)
    dash(corset, "v", 5, 5)
    for k in range(17):
        u = (k+.5)/17
        stroke(corset, [(u, .06), (u+.001, .61), (u+.009, .87)], 3.8, (71, 44, 31), depth=-.00064)
        nail(corset, u, .756, 2.63)
    waist.trim(corset, CORD, v=.77, n=5, r=2.96, lift=.8)
    for x in [-39, 36]:
        waist.pipe(TOBACCO, [(x-24, 67, -112), (x, 24, -134), (x+18, -3, -132)], 5.4, n=6)
    f = b.form(0)
    strap = f.loft(CUIR, [(53, 177, 142, 0, -9), (56, 194, 159, 0, -9), (66, 193, 157, 0, -9),
                      (103, 177, 149, 0, -9), (111, 174, 144, 0, -9), (114, 157, 120, 0, -9)], 32,
                 free="v0 v1", warp=fall, density=1.35)
    dash(strap, "v", 6, 6)
    dash(strap, "v", 9, 6, CORD["colour"])
    for k in range(22):
        nail(strap, (k+.5)/22, .52, r=3.12)
    # Buckle and tongue offset to one side of the press samples.
    buckle = f.turn((83, 85, -155), ry(-.493))
    corners = [(-25, -24, 0), (24, -24, 0), (33, -16, 1), (33, 15, 1), (24, 24, 0),
             (-24, 24, 0), (-34, 15, 0), (-34, -15, 0)]
    buckle.pipe(PATINA, corners, 5.31, n=7, loop=True, guide=Z)
    buckle.pipe(BRASS, [(-32, 0, -3), (-2, 0, -8), (23, -3, -9)], 4.3, n=6, guide=Z, caps="h")
    buckle.pipe(CLOVE, [(-73, 2, 2), (-27, 1, 1), (4, 1, -1), (57, 3, 4)], 11, n=7, guide=Y)
    for i, (x, y) in enumerate([(-123, 19), (-73, 2), (-24, 17)]):
        a = x*.005
        z = -166*cos(a)-19
        path = [(x*.77, 109, z+59, 6.2), (x*.83, 83, z+20, 6.2), (x*.91, 57, z+8, 4.6),
              (x, 33, z, 3.9), (x, y, z, 4.7)]
        f.pipe(ROUGE, path, steps=11, n=6)
        hoop(f, PATINA, (x*.84, 74, z+14), (10, 13), 3., n=10, k=6)
        stamp(f, (x, y, z), (sin(a), -.04, -cos(a)), 25.5, i)
        for s in (-1, 1):
            tail = [(x, y, z, 3.7), (x+s*3, y-26, z-4, 3.2), (x+6*s, y-45+i*2, z-9, 3.4)]
            f.pipe(ROUGE, tail, n=5)
            f.bead(PATINA, tail[-1][:3], (4.4, 6.2, 4.4), 7, 4)
    for side in (-1, 1):
        case(f, side)


def die(f, i):
    # Three matching handles, different stamp plates.
    tool = f.turn(((i-1)*65, -29+(1-i)*12, 199), rz((1-i)*.067))
    grip = tool.loft(HANDLE, [(-58, 13, 13), (-44, 11, 11), (-24, 10, 10),
                           (13, 14, 15), (44, 20, 20), (64, 22, 22),
                           (77, 18, 17), (81, 11, 11), (82, 0, 0)], 13)
    for t in (.247, .736, .82):
        stroke(grip, [(0, t), (1, t)], 2.31, (158, 116, 59), depth=-.00048)
    tool.loft(PATINA, [(-88, 26, 26), (-83, 30, 30), (-73, 29, 29), (-65, 16, 16),
                       (-56, 14, 14), (-51, 16, 16), (-44, 14, 14)], 13, caps="l")
    band(tool, CERISE, -82, 30.43, 30.43, 5.2, n=13, lip=.4)
    band(tool, BRASS, 29, 19, 19, 8.2, n=11)
    hoop(tool, BRASS, (0, 0, 0), (15, 14), 3, normal=Y, n=10, k=6)
    # Close-fitting leather loop gripping each handle just under its flare.
    latch = tool.loft(CLOVE, [(-14, 17, 29, 0, -8), (-11, 20, 32, 0, -8),
                           (8, 21, 32, 0, -8), (12, 18, 29, 0, -8)], 12, power=.57, free="v0 v1")
    dash(latch, "v", 5, 6)
    nail(latch, .957, .47, 3.1)
    for side in (-1, 1):
        tool.pipe(CORD, [(side*16, -9, -18), (side*22, -14, 8), (side*12, -20, 15)], 2.5, n=5)


def rack(f):
    panel = f.loft(CUIR, [(-163, 69, 14, 0, 142), (-151, 94, 18, 0, 144),
                       (-111, 107, 25, 0, 145), (32, 118, 22, 0, 142),
                       (59, 99, 18, 0, 131), (73, 61, 13, 0, 123)],
                 23, power=.49, free="v0 v1", caps="lh", density=1.31)
    dash(panel, "v", 5, 5.7)
    panel.zone(TOBACCO, v0=.837, h=.00174)
    for i in range(3):
        die(f, i)
    for side in (-1, 1):
        edge = [(73*side, -155, 157), (104*side, -127, 159), (111*side, -44, 155),
              (116*side, 16, 158), (99*side, 57, 148), (58*side, 68, 143)]
        f.pipe(TOBACCO, edge, 5.4, n=7)
        for y in (-116, -46, 27):
            f.bead(BRASS, (side*103, y, 157), (6, 6, 8), 8, 5)
    # Sling for a spare thorn. A wax plug keeps its point covered.
    thorn = f.turn((-123, -52, 154), rz(.079))
    thorn.loft(HIDE, [(-91, 0, 0), (-83, 13, 15), (-4, 19, 18), (73, 17, 17)], 10, caps="h")
    thorn.loft(SABLE, [(46, 9, 9), (89, 9, 9), (95, 7, 7), (116, 0, 0)], 8)
    thorn.loft(CERISE, [(86, 11, 11), (92, 14, 14), (94, 11, 11), (119, 3, 3), (120, 0, 0)], 9)
    for y in (-71, 44, 62):
        band(thorn, PATINA, y, 19, 19, 7, n=10)


def harness(b):
    belt(b)
    f = b.form(2)
    for side in (-1, 1):
        path = [(75*side, 17, -151, 14, 6), (83*side, 58, -132, 15, 6), (91*side, 95, -103, 15, 6),
              (112*side, 139, -66, 18, 6), (127*side, 154, -9, 20, 7),
              (114*side, 146, 58, 18, 7), (87*side, 102, 108, 16, 6),
              (68*side, 64, 143, 17, 6), (52*side, 11, 147, 18, 5)]
        shoulder = f.pipe(CLOVE, path, n=8, steps=18, caps="l")
        for a in (.017, .457, .527, .983):
            stroke(shoulder, [(a, .021), (a, .961)], 1.76, THREAD, dash=.0047)
        ring = f.turn((side*83, 62, -141), compose(ry(-side*.287), rx(-.37)))
        hoop(ring, PATINA, (0, 0, 0), (20, 21), 4.4, n=14, k=6)
        ring.pipe(PATINA, [(-22, 0, -2), (22, 0, -2)], 2.86, 6, guide=Y)
        ring.bead(BRASS, (1, -23, 1), (6.2, 6.2, 5.2), 8, 4)
    neck = f.loft(PINE, [(76, 126, 104), (113, 113, 106), (123, 104, 97), (159, 109, 91)],
                25, caps="", density=.87)
    f.trim(neck, TOBACCO, v=.166, r=4.2, lift=1.31, n=6)
    for side in (-1, 1):
        cord = [(side*83, 139, -59), (side*59, 98, -104), (side*42, 79, -124),
              (side*15, 49, -142), (0, 47, -147)]
        f.pipe(CORD, cord, 3.7, n=6)
    hoop(f, PATINA, (0, 37, -153), (13, 15), 4.7, normal=Z, n=14, k=7)
    f.bead(CERISE, (0, 37, -152), (9, 12, 6), 10, 5)
    rack(f)


def sleeves(b, side):
    limb = 4 if side<0 else 7
    f = b.form(limb)
    def gather(p, a, t):
        x, y, z = p
        d = 1+(.031*sin(11*a+.8*t)+.014*sin(7*a-3*t))*smooth(t, 1, .6)
        hem = 1-smooth(t, 0, .7)
        y+=hem*(16*cos(4*a+1.1)-23*side*sin(a))+smooth(t, 1, .6)*5*sin(3*a)
        return x*d, y, z*d
    cap = f.loft(PINE, [(-97, 92, 98), (-88, 91, 97), (-67, 93, 97), (-32, 92, 92),
                     (6, 85, 87), (39, 75, 73, -7*side), (58, 57, 51, -19*side),
                     (68, 34, 32, -27*side), (71, 0, 0, -28*side)],
               25, warp=gather, free="v0", density=1.3)
    f.lining(cap, MOSS, density=.42)
    cap.zone(CUIR, v1=.14, h=.0011)
    f.trim(cap, TOBACCO, v=.021, r=3.7, n=6, lift=.8)
    dash(cap, "v", 7, 5.6)
    for i in range(13):
        u = (i+.5)/13
        nail(cap, u, .105, r=3.4)
        stroke(cap, [(u, .16), (u+.009, .44), (u, .78), (u+.004, .911)],
               2.71, (62, 99, 69), smooth=15, depth=.00063)
    # A contrasting leather strip across the working shoulder.
    if side>0:
        q = f.loft(CLOVE, [(-89, 97, 103), (-61, 98, 101), (-14, 94, 96),
                        (27, 85, 88, -6), (55, 68, 61, -12), (69, 49, 47, -21), (74, 28, 21, -24)],
                 9, span=(.928, 2.117), free="u0 u1 v0", density=1.37)
        f.lining(q, CUIR)
        dash(q, "u", 4.7, 5.7)
        for t in [.14, .85]:
            for v in [.09, .63]:
                f.pin(q, BRASS, t, v, 4.7)
        for j in range(3):
            chase(q, (.5, .26+.1*j), (.79, .33+.1*j), 14)
    restraint = band(f, CUIR, -233, 75, 76, 19, n=18, flare=3)
    dash(restraint, "v", 4, 4.3)
    for k in range(9):
        nail(restraint, (k+.5)/9, .514, r=3.28)
    f = b.form(limb+1)
    # The cuffs stop clear of the pole even at full extension of the wrist.
    profile = [(-265, 35, 34), (-258, 42, 38), (-221, 45, 43), (-178, 50, 48),
             (-139, 56, 54), (-102, 60, 58), (-61, 63, 59), (-44, 66, 59), (-38, 64, 56)]
    cuff = f.loft(CLOVE if side<0 else CUIR, profile, 19, free="v0 v1", density=1.3)
    f.lining(cuff, GLOVE, density=.4)
    dash(cuff, "v", 6, 4.9)
    sap(cuff, 5+side, 1.51)
    for u in [.13, .36, .51, .77]:
        stroke(cuff, [(u, .04), (u+.01, .47), (u, .91)], 2.97, (61, 44, 31), proud=.00052)
        stroke(cuff, [(u+.021, .04), (u+.03, .47), (u+.021, .91)], 1.26,
               SEAM, proud=.00028, dash=.0047)
    for y, r in [(-239, 44), (-79, 66)]:
        strap = band(f, HIDE, y, r, r-2, 21, n=16, flare=2)
        dash(strap, "v", 5.2, 5.4)
        for i in range(9):
            nail(strap, (i+.5)/9, .47, 3.1)
    angle = -1.98 if side<0 else 1.674
    guard = f.loft(SABLE if side<0 else CLOVE,
                 [(-224, 48, 46), (-216, 52, 48), (-165, 57, 56), (-136, 61, 58),
                  (-88, 68, 64), (-62, 69, 67), (-44, 68, 63)], 10,
                 span=(angle-.77, angle+.77), free="u0 u1 v0 v1", density=1.41)
    f.lining(guard, HIDE)
    for u in (.017, .98):
        f.trim(guard, PATINA, u=u, n=6, r=2.3, lift=.47)
    for v in (.11, .82):
        for u in (.173, .827):
            f.pin(guard, BRASS, u, v, 3.89)
    if side<0:
        for i in range(4):
            t = .165+i*.149
            chase(guard, (.5, t), (.76, t+.128), 13)
            chase(guard, (.5, t), (.24, t+.128), 13)
        f.trim(guard, OLD, u=.5, r=2.91, lift=.52, n=6)
    else:
        sap(guard, 8, 2.23)
    f.trim(cuff, TOBACCO, v=.957, r=4, n=6, lift=.43)


def gloves(b, side):
    # The pole lies along local Y and X points toward the knuckles.
    # A heavier double layer protects the outside of each glove.
    f = b.form(6 if side<0 else 9)
    s = side
    palm = f.loft(GLOVE, [(-46, 16, 16, -24, 8*s), (-37, 22, 22, -26, 9*s),
                       (-28, 25, 25, -25, 11*s), (-8, 28, 26, -25, 11*s),
                       (14, 28, 26, -24, 10*s), (29, 25, 24, -22, 8*s),
                       (39, 22, 21, -23, 8*s), (46, 15, 12, -24, 7*s)],
                18, power=.74, caps="lh", density=1.27)
    palm.zone(SUEDE, u0=.153, u1=.343, h=.00121)
    for t in (.11, .27, .68, .89):
        stroke(palm, [(t, .09), (t, .91)], 1.78, (92, 66, 52), depth=.00046)
    for i, (y, w) in enumerate([(30, 11.3), (9, 11.3), (-12, 10.8), (-31, 9.71)]):
        p = [(-34, y+1, s*24, w*1.14), (-21, y, s*29, w*1.17),
           (4, y-1, s*30, w*1.02), (20, y-1, s*25, w), (29, y, s*15, w*1.06),
           (30, y+1, s*2, w*.93), (27, y+1, -s*13, w),
           (19, y+1, -s*21, w*.901), (11, y+2, -s*27, w*.911),
           (3+i*1.36, y+3, -s*29, w*.65), (-1+i*1.36, y+3, -s*30, .0)]
        finger = f.pipe(SUEDE, p, n=8, steps=17, guide=Y, density=1.57)
        for t in (.28, .52, .71):
            stroke(finger, [(0, t), (1, t)], 2.27, (46, 34, 26), depth=-.00043)
            stroke(finger, [(0, t-.021), (1, t-.021)], 1.21, (117, 82, 57), depth=.00032)
        finger.zone(GLOVE, v0=.779, h=.00021)
        knuckle = f.bead(CLOVE, (9, y-1, 36*s), (12, 9.6, 6), 10, 5, basis=ry(s*.18))
        dash(knuckle, "v", 3.17, 4.36)
        if side<0:
            f.bead(BRASS, (9, y-1, 41*s), (4.7, 4.47, 2.47), 7, 4)
        binding = f.pipe(SUEDE, [(-43, y*.75, 22*s, 6.1), (-23, y*.9, 34*s, 5.6),
                             (3, y, 36*s, 4.6)], n=6)
        stroke(binding, [(.5, 0), (.5, 1)], 1.67, (157, 98, 58), dash=.004)
    thumb = f.pipe(CLOVE, [(-39, 8, -s*6, 15), (-32, 25, -s*11, 16), (-20, 37, -s*17, 15),
                   (-5, 41, -s*24, 13.4), (9, 37, -s*31, 12), (18, 28, -s*34, 11.4),
                   (21, 18, -s*33, 8.2), (21, 13, -s*32, 0)], n=9, steps=15, guide=Z, density=1.51)
    for v in (.27, .41, .69):
        stroke(thumb, [(0, v), (1, v)], 2.1, (67, 45, 29), depth=-.00053)
    # Reinforcement seam across the first metacarpal.
    rail = [(-39, -38, s*14), (-42, -17, s*22), (-42, 14, s*25), (-36, 38, s*19)]
    f.pipe(TOBACCO, rail, 3.1, n=6, steps=9)
    f.bead(PATINA, (-39, 26, s*26), (5.7, 5.7, 3.5), 8, 5)


def protect(f, side):
    garter = band(f, CUIR, -358, 74, 78, 32, n=19, flare=3)
    dash(garter, "v", 5, 6)
    for k in range(13):
        nail(garter, (k+.5)/13, .43, 3.8)
    f.trim(garter, TOBACCO, v=.842, r=2.61, lift=.77, n=5)
    # A ribbed pad for kneeling in the gardens.
    pad = f.loft(CLOVE, [(-481, 37, 48, 0, -18), (-465, 62, 54, 0, -22),
                       (-442, 72, 61, 0, -21), (-413, 71, 64, 0, -14),
                       (-391, 70, 63, 0, -13), (-365, 61, 66, 0, -9), (-352, 44, 61, 0, -6)],
               17, span=(-1.327, 1.327), free="u0 u1 v0", density=1.14)
    f.lining(pad, HIDE)
    for v in (.23, .43, .63, .83):
        stroke(pad, [(0, v), (1, v)], 4.81, (91, 58, 33), depth=-.00168)
        f.trim(pad, HIDE, v=v, r=3.47, n=5, lift=1.26)
    for u in (.045, .955):
        f.trim(pad, HIDE, u=u, r=3.81, n=5, lift=1.82)
        for v in (.11, .66, .92):
            f.pin(pad, PATINA, u, v, 3.98, n=7, lift=2.27)
    for a in (-1.36, 1.36):
        f.pipe(CUIR, [(66*sin(a), -442, -28), (72*sin(a), -412, -5),
                     (70*sin(a), -377, 0), (67*sin(a), -348, 16)], 5.44, n=6)
    if side>0:
        sap(pad, 91, 1.92)


def spat(f, side):
    # Tall split spat, closed with small toggles on the outside of the calf.
    profile = [(-425, 49, 56), (-411, 55, 61), (-397, 54, 58), (-377, 48, 52),
             (-362, 49, 49), (-349, 49, 48), (-331, 51, 51), (-302, 53, 53),
             (-268, 55, 56, 0, 4), (-229, 58, 61, 0, 7), (-184, 63, 67, 0, 11),
             (-144, 67, 74, 0, 11), (-106, 67, 70, 0, 8), (-84, 65, 68, 0, 3),
             (-73, 68, 68, 0, 3), (-65, 67, 62, 0, 2)]
    def fold(p, a, t):
        x, y, z = p
        d = 1+.022*sin(5*a+11*t)+.014*cos(9*a-2*t)
        return x*d, y+4*cos(2*a+t*8), z*d
    leather = f.loft(CUIR, profile, 22, warp=fold, free="v0 v1", density=1.18)
    dash(leather, "v", 7, 5)
    leather.zone(HIDE, v1=.254, h=.00112)
    sap(leather, 78+side, .92)
    for t in (.141, .371, .619, .874):
        stroke(leather, [(t, .008), (t, .33), (t+.011, .72), (t, .992)],
               3.48, (59, 41, 26), depth=.0011, smooth=12)
        stroke(leather, [(t+.018, .008), (t+.018, .33), (t+.029, .72), (t+.018, .992)],
               1.73, (178, 118, 62), dash=.0048, smooth=12)
    f.trim(leather, GLOVE, v=.964, n=6, r=4.46, lift=1.46)
    for y, r, z, offset in [(-372, 56, 55, 0), (-317, 56, 56, 0), (-106, 71, 74, 7)]:
        strap = band(f, TOBACCO, y, r, z, 22, n=18, shift=(0, offset), flare=2)
        dash(strap, "v", 4, 5.6)
        for i in range(9):
            nail(strap, (i+.5)/9, .47, 3.22)
        p = f.turn((r*side, y, offset), ry(-side*pi/2))
        buckle = [(-12, -14, 0), (12, -14, 0), (17, -9, 0), (17, 9, 0), (12, 14, 0),
                (-12, 14, 0), (-17, 9, 0), (-17, -9, 0)]
        p.pipe(PATINA, buckle, 2.4, n=6, loop=True, guide=Z)
        p.pipe(OLD, [(-17, 0, -2), (0, 0, -5), (15, 0, -3)], 2.14, n=6, guide=Y)
    centre = .5+.221*side
    for u in (centre-.045, centre+.045):
        f.trim(leather, HIDE, u=u, n=6, r=4.4, lift=2.3, samples=12, interval=(.337, .841))
    for k in range(6):
        v = .367+k*.087
        left, right = [centre+side*.045*j for j in (-1, 1)]
        for t in (left, right):
            f.pin(leather, PATINA, t, v, 4.27, n=7, lift=2.8)
        f.trim(leather, CORD, n=5, v=v, r=2.66, lift=8.13, samples=7, interval=(left, right))
    f.trim(leather, HIDE, u=.5, n=6, r=3.9, lift=1.2)
    for v in (.367, .496, .62, .739):
        for u in (.434, .568):
            nail(leather, u, v, 2.72)
    for v in (.398, .621):
        chase(leather, (.5, v), (.423, v+.053), 11, SEAM)
        chase(leather, (.5, v), (.577, v+.053), 11, SEAM)


def sole(f, side):
    # The hollow arch lifts above the floor, leaving the full heel block
    # and ball in contact. Each toe box has a separate strip of outsole.
    def arch(p, a, t):
        x, y, z = p
        bridge = 8*pulse(z, -85, -27, 11, 45)
        taper = smooth(z, 42, -78)
        return x*(.849+.156*taper)-side*taper*2, y+bridge*(.31+.69*(1-t)), z
    welt = f.loft(SOLE, [(11, 52, 111, 0, 8), (14, 57, 114, 0, 8), (19, 58, 115, 0, 8),
                     (24, 57, 115, 0, 8), (28, 58, 114, 0, 8), (32, 53, 109, 0, 8)],
                27, power=.59, warp=arch, caps="lh", density=1.25)
    stroke(welt, [(0, .36), (1, .36)], 2.33, (76, 54, 33), depth=-.00043)
    stroke(welt, [(0, .807), (1, .807)], 1.66, SEAM, dash=.0048)
    heel = f.loft(SOLE, [(0, 42, 37, 0, 76), (3, 45, 41, 0, 76), (8, 46, 43, 0, 76),
                      (17, 46, 43, 0, 76), (22, 44, 40, 0, 76)], 18, power=.56, caps="lh")
    dash(heel, "v", 3.9, 5.6, (66, 50, 39))
    ball = f.loft(SOLE, [(0, 50, 32, 0, -68), (4, 54, 37, 0, -68),
                      (13, 55, 38, 0, -68), (18, 51, 36, 0, -68)], 18, power=.63, caps="lh")
    for x, z in [(-29, 55), (29, 55), (-29, 94), (29, 94), (-38, -54), (0, -54), (38, -54)]:
        f.bead(SABLE, (x, 2.4, z), (5.15, 2.4, 5.15), 7, 4)
    for big in (False, True):
        w, d = (20, 51) if big else (35, 46)
        dx = (-35 if big else 22)*side
        dz = -117 if big else -112
        q = f.turn((dx, 0, dz), ry((-.034 if big else .04)*side))
        def toe(p, a, t):
            x, y, z = p
            rise = smooth(-z, 4, d)
            return x*(1-.09*rise), y+7*rise, z
        toe_welt = q.loft(SOLE, [(0, w-3, d-4), (4, w, d), (15, w+1, d+1),
                               (23, w+1, d+1), (28, w, d), (31, w-2, d-1)],
                        16, power=.71, caps="lh", warp=toe)
        stroke(toe_welt, [(0, .53), (1, .53)], 2.13, (89, 66, 44), depth=-.00042)
        dash(toe_welt, "v", 5, 5, (126, 97, 62))
        vamp = q.loft(HIDE, [(21, w-2, d-3), (29, w, d-1), (41, w-1, d-1),
                           (53, w-3, d-3), (63, w-5, d-11, 0, 7), (69, w-9, d-21, 0, 13),
                           (72, w-15, d-29, 0, 17)], 16, power=.74, caps="h", warp=toe,
                    density=1.34)
        for u in (.353, .65):
            q.trim(vamp, CUIR, u=u, r=2.1, n=5, lift=.89)
        tip = q.loft(GLOVE, [(25, w+1, d), (29, w+1, d+1), (38, w+1, d+1),
                           (44, w+1, d), (52, w-1, d-1), (56, w-3, d-4)],
                    12, span=(-.92, .92), power=.72, warp=toe, density=1.23)
        dash(tip, "v", 4, 4.7)
        for u in (.167, .833):
            q.pin(tip, OLD, u, .487, 2.83, n=7)
        q.trim(tip, TOBACCO, v=.034, n=5, r=2.1, lift=1.1)
    shoe = f.loft(HIDE, [(22, 48, 99, 0, 8), (28, 52, 106, 0, 4), (40, 53, 109, 0, 2),
                       (55, 53, 107, 0, 1), (67, 52, 101, 0, 5), (79, 50, 84, 0, 17),
                       (96, 49, 73, 0, 25), (112, 49, 63, 0, 32), (126, 47, 56, 0, 34),
                       (141, 45, 52, 0, 41), (150, 43, 47, 0, 43)],
                23, power=.68, free="v1", density=1.28)
    for u in (.081, .281, .719, .917):
        stroke(shoe, [(u, .03), (u, .34), (u+.009, .716), (u, .99)], 2.71,
               (69, 48, 29), depth=.00076, smooth=9)
        stroke(shoe, [(u+.014, .03), (u+.014, .34), (u+.019, .716), (u+.014, .99)],
               1.27, (173, 103, 54), dash=.0046, smooth=9)
    f.trim(shoe, CUIR, v=.043, n=6, r=3.3, lift=.7)
    for i, (y, z) in enumerate([(77, -57), (88, -39), (102, -21), (112, -7)]):
        path = [(-47, y-27, z), (0, y+7, z), (47, y-27, z)]
        binding = f.pipe(TOBACCO if i==0 else CUIR, path, 5.6, n=6, guide=Z, steps=9)
        stroke(binding, [(.5, 0), (.5, 1)], 1.14, SEAM, dash=.0047)
        for p in (path[0], path[-1]):
            f.bead(PATINA, p, (4.2, 5.1, 5.1), 7, 4)
    pull = f.pipe(HIDE, [(-15, 69, 101), (-14, 108, 95), (-9, 117, 99), (0, 121, 99), (10, 116, 99), (13, 101, 96), (15, 69, 101)],
                2.7, n=6, steps=15, guide=Z)


def gaiters(b, side):
    leg = 10 if side<0 else 13
    protect(b.form(leg), side)
    spat(b.form(leg+1), side)
    sole(b.form(leg+2), side)
