"""The Reeve. Lacquer runs on his sieve, and cut hair hangs from his helm."""
from math import cos, sin, exp, pi
from random import Random
from .cut import X, Y, Z, band, hoop, lin, locus, pair, smooth, ry, frame
from .palette import VOID, INK, WHEAT, CORD, stroke, nail, filets, dash
from .seep import SILT, LIP, RIM, SUEDE, WET, DIP, TRESSES, stain, pendant
from . import arms, belts, legs, vigil, reel

BISQUE = dict(name="plain", colour=(220, 216, 184), metal=.12, rough=.29,
              bump=.000039, vary=.29)
SOOT = dict(BISQUE, colour=(86, 100, 91), rough=.59)


def _visor(h):
    """Two ivory shells buckled in close ripples across the face. The black
    liner beneath can be seen through the single continuous sight."""
    def face(t, v, upper):
        height = 6.+9.*abs(t)**1.11-7.*sin(pi*(t-.21))
        channel = 5.6+5.9*exp(-((abs(t)-.36)/.16)**2)-3.4*abs(t)**4
        if upper:
            y = height+channel+v*(93.-height-channel)
            w, d = 94.-13.*v*v, 144.-64.*v*v
            grooves = 3.5*sin(6.6*pi*v)
        else:
            y = height-channel+v*(-133.-height+channel)
            w, d = 94.-54.*v**2.23, 141.-24.*v*v
            grooves = 4.93*sin(13.*pi*v)*sin(.28+.86*pi*v)
            y += 24.*t*t*v*v
        x = w*t
        arc = sin(6.24*t+v*5.)*sin(pi*v)
        nose = exp(-((x-2.)/11.)**2-((y+29.)/39.)**2)*18.
        cheek = 8.6*exp(-((abs(x)-41.)/21.)**2-((y+18.)/23.)**2)
        depth = d+grooves+nose+cheek+2.7*arc
        return x, y+7.*arc, -depth+(depth-41.)*abs(t)**2.43
    for upper, count in ((False, 33), (True, 16)):
        rows = [[face(t, v, upper) for t in locus(-1., 1., 39)] for v in lin(count)]
        shell = h.sheet(rows, BISQUE, flip=upper, free="v0 v1 u0 u1", density=2.19)
        line = rows[0]
        inset = [(x*.937, y+(1.6 if upper else -1.6), z+6.6) for x, y, z in line]
        h.sheet([line, inset], SOOT, flip=not upper, density=1.13)
        h.pipe(LIP, line, r=1.62, n=6, guide=Z)
        for edge in (0, -1):
            points = [row[edge] for row in rows[::2]]
            h.pipe(LIP, points, r=2.18, n=5, guide=Z)
        if not upper:
            h.pipe(LIP, rows[-1], r=1.93, n=5, guide=Y)
            h.sheet([rows[-1], [(x*.67, y+12., z+17.) for x, y, z in rows[-1]]], SILT)
        for k in range(1, 4 if upper else 7):
            j = (k*5 if upper else k*5-1)
            path = [(u, shell.vs[j]) for u in shell.us[1:-1]]
            stroke(shell, path, 1.53, (118, 117, 92), rough=.52, opacity=.73, depth=-.00027)
            if k in (3, 5):
                stroke(shell, path, .62, RIM, metal=.51, rough=.35, depth=.0002)
        rng = Random(727+count)
        for _ in range(33 if upper else 68):
            u = rng.uniform(.032, .972)
            v = .13*rng.random() if not upper else rng.random()
            x, y = shell.xy(u, v)
            shade = rng.choice([(66, 75, 58), (139, 77, 44), (155, 140, 113)])
            shell.mark("blot", x=x, y=y, r=rng.uniform(.00086, .0043), run=rng.uniform(1., 3.1),
                       colour=shade, h=.00012, opacity=.71, rough=.64)
            if not upper and rng.random() < .39:
                grip = rng.uniform(.19, .81)
                stroke(shell, [(u, v), (u+.006, v+.07), (u-.007, v+.13), (u+.005, grip)],
                       rng.uniform(.61, 1.98), shade, rough=.44, opacity=.53, taper=.018, smooth=9)
        for side in (-1, 1):
            for r in (.19, .72):
                u = .5+.376*side
                nail(shell, u, r, 3.3, RIM)
        if not upper:
            for i in range(-5, 6):
                x, y = shell.xy(.5+.037*i, .539+.032*cos(.61*i))
                shell.mark("hole", x=x, y=y, r=.00162, sy=2.8, depth=.0036, rim=(91, 77, 53))
    for sign in (-1, 1):
        bars = [(-37., 92., -49.), (-24., 96., -33.), (3., 101., -26.), (17., 97., -19.)]
        h.pipe(LIP, [(sign*x, y, z) for y, x, z in bars], r=3.31, n=6, guide=X)
        h.bead(SILT, (sign*88., -11., -17.), (11., 33., 27.), n=10, steps=6)
        hoop(h, LIP, (sign*96., -9., -18.), (16., 21.), 2.4, normal=X, guide=Y, n=12, k=5)
    h.loft(VOID, [(-68, 71, 96), (-19, 84, 119), (29, 82, 119), (64, 70, 93)], 28)


def _shade(h):
    """A shield-side brim with a binding wire below the fluted comb."""
    def sweep(p, a, t):
        x, y, z = p
        r = 1.+.037*cos(13.*a)*sin(pi*t)
        return x*r, y+(12.*sin(a)-4.*cos(2.*a))*(1.-t*t), z*r
    dome = h.loft(SILT, [(34, 97, 116), (51, 111, 123), (72, 107, 126),
                         (110, 93, 109), (131, 79, 84), (148, 57, 57),
                         (154, 28, 31), (158, 0, 0)], 39, warp=sweep, free="v0")
    stain(dome, 21, 40915)
    for u in locus(.012, .988, 13):
        stroke(dome, [(u, .12), (u, .86)], 2.17, RIM, depth=.00026, metal=.64, rough=.34)
    def brim(p, a, t):
        x, y, z = p
        s = 1.-.119*sin(a)+.11*max(0., cos(a))**4
        return x*s, y+19.*sin(a)+8.*cos(a)-3.*sin(4.*a), z*s
    c = h.loft(SILT, [(43, 138, 152), (47, 143, 156), (54, 143, 156),
                      (58, 135, 149), (69, 108, 128), (74, 107, 126)],
               36, warp=brim, free="v0 v1", density=1.33)
    h.trim(c, LIP, r=3.3, v=c.vs[1], n=7)
    h.trim(c, LIP, r=1.71, v=c.vs[-1], n=5)
    for k in range(7):
        u = (k+.5)/7.
        h.trim(dome, LIP, u=u, r=1.51, lift=.41, n=5, samples=12, interval=(.24, .971))
    h.bead(LIP, (0., 157., 0.), (18., 8., 18.), n=11, steps=4)
    under = h.loft(SUEDE, [(39, 101, 105), (43, 138, 152)], 36, warp=brim)
    for u in locus(.026, .974, 29):
        nail(c, u, .484, 3.45, WHEAT)
        nail(under, u, .81, 3.15, INK)
    for k in range(16):
        u = (k+.42)/16.
        h.pin(c, LIP, u, .51, r=3.8, n=6)
    return c


def _veils(h, brim):
    """The long fall crosses one side of the sight. At the sword side the
    comb has been broken, leaving a short, uneven fringe and one brass ring."""
    rng = Random(7616)
    for side, lo, hi, count in ((-1, .014, .484, 52), (1, .635, .982, 29)):
        for i in range(count):
            u = lo+(hi-lo)*(i+rng.uniform(.01, .93))/count
            x, y, z = h.place(brim, u, .03, -1.7)[0]
            width = rng.uniform(2.46, 5.42)
            length = rng.uniform(119., 181.) if side < 0 else rng.uniform(71., 125.)
            length += (y-48.)*.61
            if side < 0:
                # The locks above the raised pauldron were cut twice.
                length *= 1.-.42*smooth(abs(x), 73., 115.)
            if i%7 == 0:
                length *= .68
            if u > .432 and side < 0:
                length *= 1.-.74*smooth(u, .429, .48)
            angle = rng.uniform(0., 2.*pi)
            arc_x = rng.uniform(-9., 7.)+side*7.7
            arc_z = rng.uniform(-7., 13.)
            def fall(t):
                sw = sin(pi*t)
                swept = .148*t+.029*sw*cos(angle+6.*t)
                return (x*(1.-swept)+arc_x*t+5.*sw*sin(angle+4.3*t),
                        y+4.2-length*t,
                        z*(1.-swept)+arc_z*t+4.3*sw*sin(angle+5.7*t))
            path = [fall(t) for t in lin(9)]
            pendant(h, path, rng, width, rng.choice((0, 0, 1, 1, 2, 3, 3, 4)),
                    dipped=(i%5 != 3), n=5)
    for u in (.607, .622):
        p = h.place(brim, u, .02)[0]
        anchor = (p[0], p[1]-11., p[2])
        hoop(h, LIP, anchor, (6., 12.), 1.72, normal=(.91, 0., -.41), n=11, k=5)


def head(b):
    h = b.form(3)
    h.loft(WET, [(-141, 72, 74, 0, 3), (-125, 71, 74, 0, 3), (-97, 81, 83, 0, 7),
                 (-57, 84, 89, 0, 9), (3, 89, 101, 0, 8), (49, 91, 104, 0, 9), (88, 85, 93)], 22, caps="l")
    _visor(h)
    brim = _shade(h)
    _veils(h, brim)


def _brooch(h, cape):
    """The right side carries a miniature broken comb. Its ivory stone sits
    just above the chest strap, in a pierced cup with three short teeth."""
    pos, normal = h.place(cape, .586, .337, 3.2)
    bezel = h.turn(pos, frame(normal, X))
    bezel.loft(LIP, [(-8., 21., 27.), (0., 26., 31.), (5., 26., 32.),
                      (8., 23., 28.), (11., 18., 23.)], 19)
    bezel.bead(BISQUE, (0., 11., 0.), (15., 8., 21.), n=11, steps=7)
    hoop(bezel, SILT, (0., 11., 0.), (17., 21.), 2.71, normal=Y, n=17, k=5)
    for k in range(8):
        a = k*pi*.25
        bezel.bead(LIP, (21.*cos(a), 10.1, 25.3*sin(a)), (2.51, 2.81, 2.39), n=6, steps=4)
    for k in range(-1, 2):
        x = k*9.
        bezel.pipe(LIP, [(x, 6., -19., 2.6), (x+.7, 7.1, -28., 2.6),
                        (x+2.7, 8.6, -41.+3.*k, 2.7), (x+3.1, 8.6, -54.+4.*k, 0.)],
                    guide=Y, n=6)
    # A missing tooth dangles from the back seam on a single short lock.
    u = .94
    p, normal = h.place(cape, u, .13, 2.7)
    ring = h.turn(p, frame(normal, X))
    hoop(ring, LIP, (0., 1., 0.), (16., 21.), 3.3, normal=Y, n=13, k=6)
    for i in (-1, 0, 1):
        wire = [(7.*i+7.*sin(t*4.4+i), 3.+31.*t, 15.+(61.+i*17.)*t)
                for t in lin(9)]
        pendant(ring, wire, Random(822+i), 3.11, 4)
    # Radiating stems worked into the wet felt.
    for sign in (-1., 1.):
        for j in range(5):
            points = [(.5+sign*(.014+.014*j), .104),
                      (.5+sign*(.019+.019*j), .211),
                      (.5+sign*(.062+.016*j), .474)]
            stroke(cape, points, 2.48, (167, 133, 86), depth=.00071,
                   rough=.47, metal=.31, dash=.0084, smooth=9)


def _bobbin(h):
    """A spent bobbin, a wax plug and the next short skein behind the belt."""
    axis = (.11, .962, -.24)
    reel = h.turn((56., -44., 171.), frame(axis, X))
    reel.loft(SUEDE, [(-63., 21., 21.), (-54., 26., 26.), (-29., 23., 23.),
                      (31., 23., 23.), (58., 26., 26.), (71., 17., 17.)],
              14, caps="lh")
    for x in (-19., 19.):
        belts.keeper(h, (56.+x, 51., 116.), (56.+x, -81., 157.),
                     size=.72, mat=SUEDE, tip=False)
    for i in range(-1, 2, 2):
        c = band(reel, LIP, i*49., 36., 36., 13., n=17, lip=3.1)
        filets(c, count=0, width=1.3, tint=RIM)
        hoop(reel, SILT, (0., 45.*i, 0.), (35., 35.), 2.14, normal=Y, n=15, k=5)
    reel.bead(DIP, (2., 69., .43), (16., 8., 17.), n=8, steps=5)
    for i in range(9):
        r = 28.+3.*cos(i*.9)
        band(reel, TRESSES[(2, 1, 4, 4)[i%4]], -37.+9.*i, r, r, 13., n=13, lip=3.,
             warp=lambda p, a, t:(p[0], p[1]+6.*sin(a+.3*i), p[2]))
    rng = Random(53881)
    for i in range(7):
        x, z = -17.+5.*i, 26.+rng.uniform(-1., 4.)
        length = rng.uniform(86., 172.)
        wire = [(x+6.*sin(7.*t+.77*i), -14.-length*t,
                 z+16.*t+6.*sin(5.*t+.33*i)) for t in lin(11)]
        pendant(reel, wire, rng, 3.47, (0, 4, 2, 1)[i%4])


def _body(b):
    h = b.form(2)
    def fold(p, a, t):
        x, y, z = p
        r = 1.+.037*sin(11.*a+1.6*t)+.023*sin(17.*a-.61*t)
        return x*r, y+7.*cos(5.*a+.4*t), z*r
    fabric = h.loft(WET, [(-241, 134, 101), (-192, 154, 119), (-148, 166, 127),
                    (-104, 173, 131), (-79, 181, 133), (-26, 188, 135),
                    (28, 194, 139), (56, 197, 138), (97, 197, 125),
                    (124, 191, 113), (145, 153, 94), (149, 91, 83)],
                    31, warp=fold, caps="lh")
    dash(fabric)
    # Large scales on the front and back overlap like an overturned basin.
    for i, (y, w, d) in enumerate(((-177, 174, 143), (-105, 193, 157), (-39, 203, 163))):
        def dip(p, a, t):
            x, y, z = p
            v = max(0., cos(a))
            edge = -27.*v*v+13.*sin(2.*a)+7.1*sin(4.*a+2.7*i)
            flare = 1.+.024*sin(7.*a-.77*i)
            return x*flare, y+edge-14.*v**14, z*flare-7.6*v**8
        skirt = h.loft(SILT, [(y, w, d), (y+8., w+1., d+1.), (y+24., w-2., d-1.),
                         (y+58., w-7., d-7.), (y+89., w-12., d-15.)], 31,
                        warp=dip, free="v0", density=1.07)
        h.trim(skirt, LIP, v=.046, r=2.3, n=5)
        filets(skirt, count=17, tint=RIM, width=1.89)
        stain(skirt, 21, 571+i)
        for u in (.074, .334, .467, .538, .899):
            nail(skirt, u, .231, 4.86, RIM)
    # Wide strapping is held by twin loops, set to the sword side so that
    # the shield can draw tight against the chest in guard.
    def strap(p, a, t):
        x, y, z = p
        f = 1.-.034*max(0., sin(a))**4
        return x*.948*f, y-68.*sin(a)-14.*sin(2.*a-.6), z*(.981+.012*cos(a))*f
    leather = h.loft(SUEDE, [(-77, 208, 171), (-74, 211, 173), (-39, 210, 171),
                           (-35, 205, 168)], 38, warp=strap, free="v0 v1")
    dash(leather, pitch=6.9)
    for u in (.126, .214, .479, .534, .641, .692, .857):
        h.pin(leather, LIP, u, .49, r=5.1, n=7)
    for u in (.581, .599):
        p, normal = h.place(leather, u, .51, 2.71)
        hoop(h, LIP, p, (12., 27.), 3.9, normal=normal, guide=(1., -.48, .47), n=14, k=6)
    # A roll of boiled leather at the back seals the gap below the nape.
    def cowl(p, a, t):
        x, y, z = fold(p, a, t)
        drop = (1.-t)*.67
        edge = 77.*sin(a)+37.*sin(3.*a-.66)-27.*cos(7.*a)
        spread = smooth(t, .84, .19)
        return x*(1.+.037*spread), y+edge*drop, z+26.*spread*smooth(z, 8., 116.)
    cape = h.loft(WET, [(13, 209, 157), (27, 207, 159), (52, 206, 154),
                       (96, 202, 141), (121, 179, 126), (151, 129, 106),
                       (167, 107, 95), (178, 92, 82)], 39,
                  warp=cowl, free="v0")
    h.lining(cape, WET)
    h.trim(cape, SUEDE, r=5.3, n=5)
    _brooch(h, cape)
    cape.zone(SUEDE, v0=.013, v1=.097, h=.0015)
    dash(cape)
    for u in locus(.016, .987, 39):
        nail(cape, u, .057, 3.81, WHEAT)
    neck = h.loft(SUEDE, [(157, 121, 104), (168, 117, 101),
                        (183, 109, 96), (203, 95, 92), (206, 91, 88)], 26,
                  warp=lambda p, a, t:(p[0], p[1]-36.*max(0., cos(a))**3, p[2]), free="v1")
    dash(neck)
    h.trim(neck, LIP, v=.871, r=3.14, n=5)
    waist = b.form(1)
    waist.loft(WET, [(-64, 164, 129), (-17, 161, 125), (31, 159, 122),
                     (94, 157, 118), (159, 151, 116)], 24, caps="lh")
    for j in range(3):
        tie = band(waist, SUEDE, -19+36*j, 167.-j*2., 134.-j, 42., n=24,
                  warp=lambda p, a, t:(p[0], p[1]+13.*sin(a-.81*j), p[2]))
        dash(tie, pitch=6.5)
        for u in locus(.054, .964, 12):
            nail(tie, u, .41, 3.39, RIM)
        for u in (.434, .567):
            waist.pin(tie, LIP, u, .41, r=4.21, n=6)
    girdle = b.form(0)
    belts.belt(girdle, rich=False)
    _bobbin(girdle)
    belts.pouch(girdle, (-102, -55, 133), ry(-.471), 73, 127, 34, rich=False)


def _upper(h, side):
    # The sword arm is cut above the mail. A much broader, riveted shell
    # protects the other shoulder when it is offered to the player edge on.
    left = side < 0
    def folds(p, a, t):
        x, y, z = p
        ripple = 1.+.057*sin(10.*a+t*2.)*smooth(t, 1., .91)
        return x*ripple, y+8.*cos(6.*a+t*1.6)*t*(1.-t), z*ripple
    shirt = h.loft(WET, [(-253, 71, 72), (-244, 78, 76), (-216, 79, 77),
                        (-181, 82, 82), (-123, 81, 81), (-82, 87, 85),
                        (-9, 88, 88), (49, 74, 76), (67, 43, 61, -side*16),
                        (79, 0, 0, -side*16)], 22, warp=folds)
    dash(shirt)
    band(h, SUEDE, -225., 85., 85., 26., n=19)
    flare = 19. if left else -3.
    reach = -128. if left else -61.
    def sweep(p, a, t):
        x, y, z = p
        drop = -38.*sin(a)*side+22.*sin(2.*a-.7)+13.*sin(4.*a)
        return x, y+drop*(1.-t)*(.61 if left else .27), z
    cap = h.loft(SILT, [(reach, 101.+flare, 103.+flare),
                       (reach+8, 103.+flare, 107.+flare), (-31, 100+flare, 103+flare),
                       (11, 104+flare*.61, 110+flare*.62), (51, 89+flare*.44, 91+flare*.4),
                       (73, 66, 74), (89, 46, 53), (97, 0, 0)], 28,
                 warp=sweep, free="v0", density=1.18)
    h.lining(cap, SUEDE, density=.48)
    stain(cap, 16, 4730+side)
    h.trim(cap, LIP, r=3.8, n=6)
    filets(cap, count=15, tint=RIM)
    if left:
        for i in range(-2, 3):
            u = .251+i*.059
            h.trim(cap, LIP, u=u, r=2.81, n=5, interval=(.11, .877), samples=9)
            h.pin(cap, LIP, u, .099, r=6.41, n=6)
        for i in range(8):
            u = .113+i*.041
            for v in (.23, .354, .478):
                x, y = cap.xy(u, v)
                cap.mark("hole", x=x, y=y, r=.00451, depth=.00271, rim=RIM)
    else:
        c = band(h, SUEDE, -139., 90., 90., 33., n=21)
        dash(c)
        hoop(h, LIP, (side*92., -139., -4.), (18., 14.), 3.53, normal=X, guide=Y, n=14, k=5)


def _cuff(h, side):
    def pleat(p, a, t):
        x, y, z = p
        r = 1.+.044*sin(7.*a+t*1.83)
        return x*r, y+5.*sin(3.*a+2.9*t)*(1.-t), z*r
    h.loft(WET, [(-288, 34, 34), (-275, 38, 38), (-249, 46, 45), (-198, 51, 49),
                 (-121, 58, 56), (-63, 66, 61), (-21, 66, 64), (19, 61, 59),
                 (46, 45, 43), (56, 0, 0)], 21, warp=pleat, caps="l")
    forearm = h.loft(SILT, [(-238, 46, 46), (-234, 48, 48),
                         (-223, 53, 54), (-153, 63, 61), (-105, 69, 64),
                         (-69, 76, 68), (-56, 71, 65)], 22, free="v0 v1",
                     warp=lambda p, a, t:(p[0], p[1]+27.*t**3*sin(a)*side, p[2]))
    filets(forearm, count=9, tint=RIM)
    h.trim(forearm, LIP, r=2.62, v=.949, n=5)
    stain(forearm, 13, 411+side)
    for i in range(3):
        u = .5+(.21+i*.067)*side
        stroke(forearm, [(u, .091), (u, .881)], 3.1, RIM, metal=.79, depth=.00059)
    for y, r in ((-257, 48), (-216, 57), (-119, 72)):
        loop = band(h, SUEDE, y, r, r, 28., n=18)
        dash(loop)
        if y != -257:
            hoop(h, LIP, (r*side, y, -8.), (14., 12.), 2.9, n=11, k=5, normal=X, guide=Y)
    band(h, CORD, -273., 43., 43., 11., n=15)
    elbow = h.loft(SILT, [(-55, 81, 76), (-44, 81, 79), (2, 78, 82), (27, 74, 81),
                        (44, 58, 64), (64, 36, 44)], 14, span=(2.51*side-1.57, 2.51*side+1.57),
                   free="u0 u1 v0 v1")
    h.lining(elbow, SUEDE)
    filets(elbow, count=8)
    h.trim(elbow, LIP, r=3.14, n=5)
    h.trim(elbow, LIP, v=.941, r=2.24, n=5)
    for u in (.113, .837):
        h.pin(elbow, LIP, u, .51, r=5.8, n=7)


def _skirt(b, leg, side):
    """The two sides have independent weights below the hips. The pointed
    aprons meet just below the belt and open as the leg swings through."""
    def weight(p):
        x, y, z = p
        if y > -271.:
            return pair(0, leg, smooth(y, 4., -218.))
        return pair(leg, leg+1, .81*smooth(y, -351., -608.))
    cloth = b.seam(leg, weight)
    def tuck(x, y, z, a):
        # The shield point has worn the left skirt up above the knee.
        ease = smooth(cos(a), -.72, .24)
        raised = smooth(y, 62., -591.)
        if side < 0:
            y += 252.*ease*raised
        z += 45.*max(0., cos(a))**2*raised
        return x, y, z
    def drape(p, a, t):
        x, y, z = p
        slack = 1.-t
        wave = 1.+(.069+.036*slack)*sin(11*a+1.3*t)+.039*cos(6*a-2.7*t)
        rise = 29.*cos(a)-19.*sin(4.*a-.41)+36.*sin(a*side)
        return x*wave, y+slack*rise, z*wave+17.*slack
    inner = cloth.loft(WET, [(-459, 129, 154), (-421, 124, 151),
                       (-371, 119, 147), (-297, 117, 145),
                       (-211, 116, 138), (-114, 111, 134),
                       (-56, 106, 128), (-18, 83, 117), (14, 69, 107)],
                     29, span=(side*1.521-2.29, side*1.521+2.29), warp=lambda p, a, t: tuck(*drape(p, a, t), a),
                     free="u0 u1 v0", density=1.13)
    cloth.lining(inner, SUEDE, density=.48)
    dash(inner, pitch=6.7)
    inner.zone(SUEDE, v0=.021, v1=.063, h=.0013)
    def torn(p, a, t):
        x, y, z = drape(p, a, t)
        slack = 1.-t
        long = 62.*cos(3.*a-.47)+44.*sin(7.*a-.91)+29.*cos(13.*a+side)
        front, back = max(0., cos(a))**4, max(0., -cos(a))**4
        return tuck(x+side*(11.*slack-76.*front-74.*back),
                y+slack**1.91*(long+47.*side*front-102.*back),
                z-27.*front+16.*back, a)
    wool = dict(WET, colour=(69, 87, 77) if side < 0 else (58, 64, 59),
                weft=(56, 67, 63), rough=.69, fade=.24, grime=.86)
    outer = cloth.loft(wool, [(-591, 151, 185), (-558, 151, 185),
                      (-534, 151, 185), (-493, 144, 178), (-433, 139, 176),
                      (-384, 134, 172), (-341, 136, 173), (-265, 133, 171),
                      (-208, 126, 166), (-134, 119, 156),
                      (-71, 107, 151), (-26, 99, 139), (-3, 87, 132), (11, 72, 112)],
                      37, span=(side*1.504-1.727, side*1.504+1.727),
                      warp=torn, free="u0 u1 v0", density=1.19)
    cloth.lining(outer, WET, density=.53)
    stain(outer, 19, 1832+side)
    outer.zone(SUEDE, v0=.017, v1=.062, h=.0011)
    for u in (.032, .961):
        stroke(outer, [(u, .026), (u, .971)], 5.3, (87, 59, 41), depth=.00071)
        stroke(outer, [(u, .026), (u, .971)], 2.76, (201, 168, 117), dash=.0071)
    for i in range(13):
        u = .054+.071*i
        path = [(u, .063), (u+.031, .128), (u+.048, .154), (u+.067, .071)]
        stroke(outer, path, 4.38, (152, 126, 85), depth=.00064, rough=.53)
        nail(outer, u+.05, .079, 4.14, RIM)
    cloth.trim(outer, SUEDE, u=.5-.5*side, r=4.16, n=5)
    cloth.trim(outer, SUEDE, r=3.71, n=5)
    # Beneath the overcoat two hammer-fitted tassets buckle to the leg.
    thigh = b.form(leg)
    for y, r in ((-197, 98), (-344, 78)):
        dash(band(thigh, SUEDE, y, r, r*1.07, 32., n=17))
    shell = thigh.loft(SILT, [(-298, 161, 197), (-289, 162, 199), (-241, 161, 191),
                       (-176, 146, 181), (-131, 143, 176), (-81, 127, 163), (-42, 116, 152)],
                    13, span=(side*1.433-.556, side*1.433+.556),
                    warp=lambda p, a, t:(p[0], p[1]+47.*t-23.*cos(a*5.)*(1.-t), p[2]),
                    free="u0 u1 v0")
    thigh.lining(shell, SUEDE)
    for v in (.084, .798):
        # Rivet the tasset to the wide bands running down each side.
        strapping = [thigh.place(shell, u, v, 4.1)[0] for u in locus(.05, .95, 14)]
        thigh.pipe(SUEDE, [(*p, 8.1, 4.7) for p in strapping], n=6, guide=Y, caps="lh")
        for u in (.16, .834):
            thigh.pin(shell, LIP, u, v, r=7.6, lift=6.8, n=7)
    for u in (.097, .886):
        thigh.trim(shell, LIP, u=u, r=3.1, n=5)
        x, y, z = thigh.place(shell, u, .881, .51)[0]
        anchor = (side*73., 23., z*.76)
        belts.keeper(thigh, anchor, (x, y-9., z*1.03), size=.78, mat=SUEDE, tip=False)
    for i in range(5):
        for j in range(3):
            x, y = shell.xy(.33+.081*i, .19+.08*j+.031*cos(i*1.91))
            shell.mark("hole", x=x, y=y, r=.0038, depth=.0027, rim=RIM)
    stain(shell, 9, 634+side)
    filets(shell, count=7, tint=RIM)
    thigh.trim(shell, LIP, r=2.74, n=5)
    for u in (.12, .87):
        for v in (.229, .816):
            thigh.pin(shell, LIP, u, v, r=5.1, n=6)


def _shin(h, side):
    h.loft(SUEDE, [(-398, 44, 49), (-378, 49, 53), (-342, 51, 56), (-311, 54, 57),
                   (-227, 57, 59), (-191, 62, 66, 0, 7), (-121, 67, 72, 0, 8),
                   (-81, 69, 74, 0, 6), (-29, 66, 67), (18, 61, 64)],
           20, caps="lh")
    shell = h.loft(SILT, [(-367, 57, 61), (-352, 58, 63), (-281, 62, 66),
                      (-181, 73, 73), (-97, 77, 78), (-53, 77, 76)],
                   19, span=(-1.87, 1.87), free="u0 u1 v0 v1")
    h.lining(shell, SUEDE)
    filets(shell, count=7, tint=RIM)
    stain(shell, 16, 6311+side)
    h.trim(shell, LIP, u=.5, r=3.61, n=6)
    for y, r in ((-326, 63), (-247, 66), (-161, 79), (-76, 80)):
        band(h, SUEDE, y, r, r+4., 24., n=19,
             warp=lambda p, a, t:(p[0], p[1]+11.*sin(a+.72*side), p[2]))
    for y, r in ((-326, 63), (-161, 79)):
        hoop(h, LIP, (side*r, y, -9.), (12., 13.), 3.1, normal=X, guide=Y, n=11, k=5)


def ensemble(b):
    head(b)
    _body(b)
    for side, arm, leg in ((-1, 4, 10), (1, 7, 13)):
        _upper(b.form(arm), side)
        _cuff(b.form(arm+1), side)
        arms.gauntlet(b.form(arm+2), side, rich=False, bare=True)
        _skirt(b, leg, side)
        _shin(b.form(leg+1), side)
        legs.last(b.form(leg+2), side, armored=False)
    vigil.sword(b)
    reel.shield(b)
