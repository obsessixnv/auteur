"""Orchard labourers. A wedge for splitting and a hook for bringing down limbs."""
from math import cos, sin, pi, tau
from random import Random

from .cut import (X, Y, Z, O, add, along, frame, band, hoop, smooth, lin, locus, mesh, compose,
                  ry, rz, pair)
from .palette import (HONE, FROST, OLD, BRASS, RUSSET, HIDE, GLOVE, VOID, CORD, filets, dash,
                      stroke, nail, score)
from . import portrait, belts, legs, arms, mantle, vigil

BURL = dict(vigil.BARK, colour=(119, 74, 43), board=.141)
EYE = dict(vigil.IRON, tint=(133, 125, 110), rough=.5,
           coat=dict(colour=(77, 66, 59), rough=.45, metal=.67), wear=.72)
BLOOM = dict(EYE, tint=(172, 157, 139), rough=.4,
             coat=dict(colour=(74, 70, 68), rough=.38, metal=.79, hold=.07))
TURNED = dict(vigil.DUN, colour=(158, 131, 95), weft=(140, 121, 99), grime=.96, fade=.16)
PINE = dict(vigil.DUN, colour=(62, 65, 56), weft=(50, 54, 49), grime=.85, fade=.14)
OIL = dict(RUSSET, colour=(117, 62, 32), raw=(179, 113, 63), rough=.53, wear=.7)


def _beard(h):
    """The back of the hook comes close to a broken beak at the heel.
    The terminal row is the honed crown, continuous with the upper bit."""
    # Inner and outer profiles follow the grain of the forging. Each section
    # crosses its ridge once, giving the bevel a single unbroken highlight.
    sections = [
        # heel x,y    working edge x,y   half thickness
        (150, 450,       150, 450,             0.),
        (150, 469,       161, 469,             3.),
        (148, 486,       171, 488,             5.),
        (145, 504,       180, 507,             6.),
        (141, 523,       194, 530,             9.),
        (132, 545,       205, 554,            12.),
        (117, 566,       214, 581,            15.),
        (94, 586,        220, 610,            17.),
        (69, 597,        220, 635,            19.),
        (37, 606,        215, 668,            20.),
        (13, 612,        208, 699,            21.),
        (-1, 624,        200, 721,            23.),
        (-6, 646,        191, 744,            24.),
        (-6, 674,        180, 760,            24.),
        (-4, 701,        153, 763,            22.),
        (-4, 719,        116, 768,            20.),
        (-5, 729,         78, 774,            18.),
        (-6, 735,         39, 782,            17.),
        (-7, 739,          0, 790,            14.)]
    profile = [(0., 0.), (.043, .58), (.16, .97), (.4, 1.), (.52, .87),
             (.66, .79), (.78, .76), (.827, .71), (.965, .15), (1., 0.)]
    def point(row, j, side):
        x, y, a, b, d = sections[row]
        u, w = profile[j]
        if j==0:
            w = .54*smooth(row, 5., 12.)
        return x+(a-x)*u, y+(b-y)*u, side*d*w
    for side in (-1, 1):
        for start, end, mat in ((0, 1, HONE), (1, 2, BLOOM), (2, 6, EYE), (6, 7, BLOOM), (7, 8, FROST), (8, 9, HONE)):
            rows = [[point(i, j, side) for j in range(start, end+1)] for i in range(len(sections))]
            c = h.sheet(rows, mat, flip=side<0, density=1.6, free="u0 u1 v1")
            if start==2:
                for shift in (0., .042):
                    stroke(c, [(.61+shift, .08), (.81+shift, .38), (.82+shift, .77), (.9+shift, .945)],
                           1.65, (152, 118, 74), depth=-.00043, smooth=11)
                for t in (.404, .481, .567, .642, .734, .823):
                    nail(c, .685, t, 2.1, (133, 104, 64))
                for u, v in ((.39, .51), (.46, .606), (.26, .567)):
                    x, y = c.xy(u, v)
                    c.mark("hole", x=x, y=y, r=.0061, rim=(132, 104, 71), depth=.005)
            if start==7:
                for v in (.108, .276, .329, .338, .48, .673, .767, .818):
                    score(c, (1., v), (.04, v+.023), 1.83)
    h.sheet([[point(i, 0, -1), point(i, 0, 1)] for i in range(5, len(sections))], EYE)
    h.sheet([[point(len(sections)-1, j, side) for side in (-1, 1)]
             for j in range(len(profile))], BLOOM, density=1.1)


def hatchet(b):
    h = b.form(16)
    core = h.loft(BURL, [(-163, 14, 13, -13), (-154, 22, 17, -12), (-117, 19, 17, -6),
                      (-68, 16, 14, -1), (-7, 15, 13), (88, 16, 14), (137, 17, 14),
                      (198, 19, 16, 4), (291, 20, 16, 9), (369, 21, 17, 12),
                      (457, 23, 19, 10), (531, 25, 19, 5), (610, 26, 19, 1), (742, 30, 19)],
                18, power=.86, caps="lh", density=1.43)
    stroke(core, [(.27, .064), (.26, .381), (.251, .726)], 1.9, (55, 33, 23), depth=-.0006, smooth=9)
    for i in range(13):
        y = i*14.-85.
        strap = band(h, HIDE if i%4 else OIL, y, 17.+.02*abs(y), 15.+.02*abs(y), 16, n=12,
                   warp=lambda p, a, t:(p[0], p[1]+4*sin(a+.37*i), p[2]))
        if i%3==0:
            dash(strap, inset=4., colour=(131, 86, 54))
    band(h, EYE, 111, 21, 18, 18, n=12)
    band(h, EYE, -115, 22, 19, 21, n=12, shift=(-6, 0))
    h.loft(EYE, [(-183, 8, 7, -16), (-167, 22, 18, -15), (-145, 25, 21, -12),
                 (-121, 22, 19, -7)], 13, caps="lh")
    hoop(h, OLD, (-29, -172, 0), (15, 19), 3.7, n=15, k=6)
    for side in (-1, 1):
        h.bead(BLOOM, (-12, -146, side*19), (5.5, 6.6, 3), n=10, steps=6)
    # Braided repair binding below the socket with two iron splints.
    for sign in (-1, 1):
        h.pipe(EYE, [(15., 394., sign*14., 2., 6.), (12., 411., sign*16., 3., 9.),
                    (7., 518., sign*19., 3., 12.), (0., 612., sign*22., 3., 15.)],
               guide=Z, n=8)
        knots = []
        for t in lin(144):
            a = t*tau*9.
            y = 423+96*t
            x = 11.-6*t
            knots.append((x+(26+t)*cos(a), y, sign*(23.+t)*sin(a)))
        h.pipe(CORD, knots, r=2.86, n=6, guide=Y)
    band(h, EYE, 402, 26, 21, 23, shift=(11, 0), n=16)
    band(h, EYE, 542, 29, 25, 30, shift=(4, 0), n=16)
    for i in range(4):
        band(h, OIL, 566+i*9, 28, 21, 11, shift=(2, 0), n=16)
    _beard(h)
    # The split wood sits inside an oblong eye, pinned across both cheeks.
    eye = h.loft(EYE, [(584, 31, 24), (593, 35, 27), (626, 36, 31), (689, 41, 33),
                    (723, 40, 32), (744, 37, 29), (759, 31, 25)], 16, power=.61, caps="lh", free="v0 v1")
    filets(eye, count=4, tint=(123, 101, 78))
    h.loft(BURL, [(753, 28, 19), (762, 27, 19), (769, 24, 17)], 14, caps="h")
    for sign in (-1, 1):
        for y in (619, 696):
            h.bead(BLOOM, (0, y, sign*31), (12, 12, 8), n=10, steps=5)
        h.pipe(OLD, [(-24, 600, sign*24, 3), (-29, 641, sign*29, 3), (-27, 731, sign*28, 3)], n=7)
    hammer = h.turn((0, 665, 0), frame((-1, 0, 0), Z))
    hammer.loft(BLOOM, [(23, 29, 56), (44, 25, 51), (68, 20, 41), (94, 22, 36),
                        (128, 27, 37), (137, 24, 32)], 12, power=.54, caps="lh", free="v1")
    band(hammer, EYE, 91, 25, 39, 13, n=12)
    # Blunted tooth used to pry a log apart after cutting.
    portrait.bud(h, [(-63, 701, 0, 24), (-79, 732, 0, 15), (-108, 750, 0, 7),
                    (-133, 751, 0, 0)], sides=9, steps=11, mat=EYE)


def head(b):
    h = b.form(3)
    h.loft(VOID, [(-123, 57, 79), (-111, 76, 88), (-67, 89, 101), (-22, 95, 113),
                 (2, 94, 115), (43, 91, 117), (78, 69, 81), (93, 43, 51), (103, 0, 0)],
           24, caps="l")
    # A peasant's cap hides the eye sockets. Two small amber drops
    # are sunk under the folded lip of the cap in the leather lining.
    for sign in (-1, 1):
        m = h.turn((sign*34, 16, -111), compose(ry(-sign*.31), rz(.15*sign)))
        m.bead(GLOVE, O, (25, 16, 6))
        m.bead(VOID, (0, 1, -3), (20, 7., 6))
        m.bead(dict(vigil.WAX, colour=(224, 146, 65)), (0, 0, -9), (5.1, 2.77, 1.5), n=10, steps=5)
        m.bead(BRASS, (-sign*3, 1, -10), (1.6, 1.3, 1.1), n=6, steps=4)
    crown = h.loft(HIDE, [(21, 94, 119), (25, 99, 124), (41, 101, 119),
                      (56, 92, 103), (77, 78, 82), (94, 60, 54), (101, 37, 44), (112, 0, 0)],
                 24, warp=lambda p, a, t:(p[0], p[1]+13*sin(a*2.)**2*(1-t), p[2]),
                 free="v0")
    dash(crown, inset=6.)
    # Three broad staves meet the pointed lower half of an iron face.
    # A raised centre blade follows the bridge of the nose.
    mouth = h.loft(GLOVE, [(-116, 58, 87, 0, -14), (-101, 73, 104, 0, -11), (-75, 84, 108, 0, -9),
                        (-32, 91, 116, 0, -8), (-9, 92, 118, 0, -6), (1, 94, 116, 0, -5)], 25, caps="lh")
    dash(mouth)
    for k in range(-2, 3):
        a = k*.304
        def apron(p, angle, t):
            x, y, z = p
            bridge = max(0., cos(angle))**21
            return x, y+(18.*t-17.)*bridge, z-26.*bridge
        c = h.loft(BURL if abs(k)>0 else EYE,
                 [(-108+5*abs(k), 71, 104, 0, -18), (-96, 76, 112, 0, -14),
                  (-68, 86, 117, 0, -12), (-33, 93, 122, 0, -10), (-13, 99, 124, 0, -7), (-8, 98, 122, 0, -5)],
                 6, warp=apron, span=(a-.139, a+.139), free="u0 u1 v0 v1", density=1.38)
        h.lining(c, GLOVE)
        for t in (.23, .82):
            h.pin(c, OLD, .5, t, 3.8, n=7)
        stroke(c, [(.5, .36), (.5, .688)], 3., (32, 23, 20), depth=-.0021)
    bridge = h.loft(EYE, [(-63, 3, 7, 0, -154), (-40, 11, 11, 0, -155), (-8, 10, 22, 0, -142),
                    (14, 6, 12, 0, -122), (29, 10, 10, 0, -119), (36, 14, 9, 0, -116)],
                  n=4, power=.91, caps="lh")
    stroke(bridge, [(.5, .04), (.5, .91)], 1.89, (135, 104, 78), depth=.001)
    for sign in (-1, 1):
        h.pipe(EYE, [(sign*x, y, z, 4., 3.) for x, y, z in
                    ((9, 20, -122), (28, 23, -119), (42, 28, -112), (69, 32, -97))],
               guide=Y, n=7, steps=9)
    for sign in (-1, 1):
        h.pipe(EYE, [(sign*x, y, z, 4.7) for x, y, z in
                    ((0, -93, -151), (32, -89, -134), (58, -87, -107), (84, -75, -57))],
               guide=Y, n=7, steps=12)
    # Oiled canvas is drawn back and pegged with a length of bone.
    def cloth(p, a, t):
        x, y, z = p
        fall = smooth(y, 51., 148.)
        f = 1.+(.037*sin(9*a+2*t)+.028*cos(13*a-1.42*t))*smooth(y, 165, 146)
        brim = max(0., cos(a))**4
        return (x*f-24*fall**2,
                y+(6*sin(a*2+.6)+12*cos(a*3+1.4))*smooth(y, 156, 61)+8*brim*smooth(y, 165, 83),
                z*f+fall*82-(16+13*fall)*brim*smooth(y, 165, 106))
    # Cut a shallow opening, narrower at the brow and pinned on one side.
    profile = [(-178, 146, 136, 18, .73), (-153, 153, 138, 17, .683), (-126, 142, 137, 14, .62),
             (-82, 133, 141, 12, .54), (-48, 128, 138, 9, .505), (-11, 122, 138, 8, .516),
             (25, 121, 141, 4, .514), (44, 119, 147, 4, .376), (59, 119, 152, 5, .256),
             (71, 118, 156, 3, 0.), (88, 115, 151, 3, 0.), (105, 111, 143, 4, 0.),
             (126, 99, 121, 4, 0.), (143, 84, 99, 6, 0.), (156, 64, 69, 11, 0.),
             (163, 34, 41, 17, 0.), (165, 0, 0, 24, 0.)]
    surface = []
    for j, (y, w, d, z, gap) in enumerate(profile):
        surface.append([cloth((w*sin(a), y, z-d*cos(a)), a, j/(len(profile)-1))
                        for a in locus(gap, tau-gap, 38)])
    shell = h.sheet(surface, PINE, flip=True, free="v0 u0 u1", density=1.3)
    h.lining(shell, vigil.BIND)
    for sign in (-1, 1):
        k = 0 if sign<0 else -1
        h.pipe(HIDE, [r[k] for r in surface[:10]], r=5., guide=X, n=6)
        for i in range(4):
            h.pin(shell, OLD, .5+sign*.477, .113+i*.063, 3.35)
        stroke(shell, [(.5+.474*sign, .011), (.5+.473*sign, .671), (.5+.453*sign, .881)],
               2., (126, 84, 51), depth=.0014, dash=.009)
    h.pipe(TURNED, [r[0] for r in surface[9:]], r=3., guide=X, n=6)
    # A second seam tapers from temple to nape.
    for u in (.214, .806):
        stroke(shell, [(u, .04), (u, .37), (u+.05, .584), (u, .91)],
               3., (38, 33, 26), depth=-.0013, smooth=11)
    for t in (.207, .247, .286):
        stroke(shell, [(.673, t+.029), (.717, t), (.834, t-.055)], 5.,
               (122, 96, 63), depth=.0019, dash=.0087)
    for i in range(2):
        u = .729+i*.1
        h.pin(shell, OLD, u, .246, 4.6)
    p, n = h.place(shell, .041, .506)
    h.pipe(CORD, [p, add(p, (2, -33, 1)), add(p, (4, -68, 8))], r=3.2, n=6)
    h.pipe(vigil.WAX, [(*add(p, (4, -68, 8)), 5), (*add(p, (8, -79, 6)), 9),
                       (*add(p, (6, -101, 1)), 5), (*add(p, (3, -114, -8)), 0)],
           guide=X, n=7, steps=7)


GROUND = dict(vigil.DUN, colour=(82, 58, 38), weft=(85, 62, 47), relief=.4, fuzz=.62)
PELTS = [dict(name="plain", colour=c, rough=.89, metal=0., vary=.67, bump=.00028)
         for c in ((62, 44, 31), (80, 56, 37), (93, 67, 46), (109, 81, 56),
                   (128, 96, 63), (143, 108, 76), (164, 127, 86))]


def pelt(h, base, counts, rng, *, angle=(0., 1.), length=1., light=0):
    """Layers start under the fleece, comb out on the normal and turn
    down in the last third of their length. Flat fibres catch side light."""
    for j, count in enumerate(counts):
        v = .05+.832*j/(len(counts)-1)
        for i in range(count):
            u = angle[0]+(angle[1]-angle[0])*(i+rng.random())/count
            p, n = h.place(base, u, v+rng.uniform(-.041, .051))
            r = mesh.unit((p[0], 0., p[2]), n)
            tangent = mesh.unit((r[2], 0., -r[0]))
            ext = rng.uniform(17., 36.)*length
            fall = rng.uniform(59., 109.)*length
            width = rng.uniform(8.2, 15.2)*length
            bias = rng.uniform(-.31, .31)*fall
            def knot(t, w, proud):
                spread = ext*proud
                c = along(along(along(p, r, spread), Y, -t*fall), tangent, bias*t)
                return (*c, width*w, width*w*.45)
            path = [knot(0., .61, -.19), knot(.22, 1., .452),
                  knot(.53, .71, .83), knot(1., 0., 1.02)]
            rank = round(1.71+light+v*1.95+rng.uniform(-1.53, 1.41)+.76*cos(u*tau*7))
            colour = PELTS[min(6, max(0, rank))]
            tuft = h.pipe(colour, path, n=4, guide=tangent, density=.57)
            if i%2!=1 or j%3==0:
                def wisps(t, w, splay):
                    c = knot(t, w, 1.17*splay)
                    d = along(c, tangent, rng.uniform(-.24, .24)*width)
                    return (*d, c[3], c[4])
                bunch = [wisps(.17, .33, .31), wisps(.58, .42, .892), wisps(rng.uniform(.91, 1.24), 0., 1.16)]
                h.pipe(PELTS[min(6, max(0, rank+1))], bunch, n=4, guide=tangent, density=.43)
            if i%4==0:
                stroke(tuft, [(.421, .06), (.47, .687), (.5, .96)], 1.74,
                       (84, 61, 44), depth=-.00043)


def mantlepiece(h):
    def tuck(p, a, t):
        x, y, z = p
        fold = 1.+.064*sin(9*a+1.3*t)+.024*sin(15*a-.99*t)
        open_front = 53*max(0., cos(a))**6
        return (x*fold, y+(33*sin(a)+open_front-45*cos(a)**6)*(1.-t)+6*cos(4*a+t), z*fold)
    c = h.loft(GROUND, [(57, 222, 167), (89, 218, 162), (121, 209, 154), (144, 189, 147),
                  (172, 176, 145), (190, 158, 138), (204, 142, 127)], 38,
             warp=tuck, free="v0 v1")
    h.lining(c, GLOVE)
    # The pelt is cut away over the throat to leave room for the mask.
    pelt(h, c, [51, 48, 42, 38, 33], Random(9189), angle=(.01, .432))
    pelt(h, c, [42, 36, 32, 28, 21], Random(3291), angle=(.58, .99), length=.88)
    pelt(h, c, [22, 21, 19, 18], Random(719), angle=(.414, .603), length=.58)
    h.pipe(CORD, [(-162, 94, -116), (-109, 53, -161), (-61, 38, -180),
                 (0, 24, -189), (72, 45, -171), (119, 72, -143), (161, 113, -111)],
           r=6., n=8, steps=23)
    for i in range(7):
        a = (i-3)/3.
        x = a*74.
        y = 25+23*abs(a)
        z = -190+22*a*a
        h.pipe(vigil.WAX, [(x, y, z, 6.), (x, y-12, z-2, 9.), (x-1.2, y-26, z-4, 5.1),
                           (x-7., y-46+11*abs(a), z-3., 0.)], n=7, steps=6)
        h.pipe(OIL, [(x, y, z+1, 8.), (x, y-7., z-2, 9.5)], n=7)


def shoulder(h, side):
    def fold(p, a, t):
        x, y, z = p
        sf = 1.+.091*sin(a*9+1.9*t)+.039*sin(4*a+2*t)
        return x*sf, y+6*cos(4*a+.71*t)*smooth(t, 1., .79), z*sf
    h.loft(PINE, [(-326, 44, 42), (-293, 58, 58), (-267, 66, 64), (-241, 62, 62),
                 (-204, 68, 67), (-181, 66, 71), (-111, 74, 79), (-73, 88, 83),
                 (-16, 92, 95), (41, 79, 77), (62, 62, 65), (89, 0, 0)],
           22, warp=fold, caps="l")
    band(h, OIL, -211, 74, 74, 31, n=19)
    for i in range(3):
        band(h, TURNED, -273+i*17, 74+i, 73+i, 22, n=18,
             warp=lambda p, a, t:(p[0], p[1]+side*15*sin(a+.37*i), p[2]))
    if side<0:
        skin = h.loft(GROUND, [(-125, 107, 119), (-99, 115, 122), (-43, 126, 133), (5, 124, 131),
                             (39, 117, 123), (58, 101, 109), (82, 84, 92), (103, 61, 64), (110, 0, 0)],
                    28, warp=fold, free="v0")
        h.lining(skin, GLOVE)
        pelt(h, skin, [40, 41, 38, 35, 32, 29, 25, 22], Random(123), angle=(.004, .532), length=1.12)
        pelt(h, skin, [33, 31, 29, 25, 23, 21], Random(327), angle=(.512, .963), length=.86)
        # A hide keeper and its two pins break up the surface of the fur.
        band(h, HIDE, -124, 119, 126, 36, n=24)
        for u in (.128, .352):
            h.pin(skin, EYE, u, .186, 9.)
    else:
        cap = h.loft(OIL, [(-113, 95, 95), (-89, 105, 107), (-48, 108, 112), (-7, 109, 117),
                        (31, 101, 110), (62, 85, 91), (86, 57, 66), (99, 32, 38), (105, 0, 0)],
                   24, free="v0")
        h.lining(cap, HIDE)
        dash(cap, pitch=5., inset=6.)
        h.trim(cap, HIDE, v=.022, r=5.)
        for k in range(4):
            a = .57+k*.092
            h.trim(cap, EYE, u=a, r=4.2, samples=15, interval=(.081, .912))
            for v in (.108, .36, .723):
                h.pin(cap, BLOOM, a, v, 5.)
        for v in (.67, .862):
            stroke(cap, [(.51, v), (.93, v+.071)], 4., (134, 94, 55), depth=-.00092)


def chest(b):
    h = b.form(2)
    def crease(p, a, t):
        x, y, z = p
        f = 1.+.037*sin(13*a+.57*t)+.014*cos(8*a-4*t)
        return x*f, y+8*sin(a*3+2*t), z*f
    coat = h.loft(PINE, [(-256, 153, 119), (-222, 168, 122), (-166, 169, 129), (-111, 177, 139),
                      (-68, 187, 144), (-21, 195, 148), (32, 204, 147), (72, 211, 137),
                      (126, 192, 113), (153, 144, 99)],
                33, warp=crease, caps="lh")
    coat.zone(OIL, v0=.19, v1=.29, h=.003)
    # A stained apron rises into a yoke of crossed leather straps.
    apron = h.loft(OIL, [(-236, 173, 133), (-211, 178, 137), (-171, 180, 139), (-116, 188, 149),
                      (-82, 195, 157), (-44, 200, 162), (-7, 201, 163), (25, 201, 161),
                      (58, 197, 158), (73, 194, 154)],
                 22, span=(-1.12, 1.12), free="u0 u1 v1",
                 warp=lambda p, a, t:(p[0], p[1]+17*sin(a)*t, p[2]*(1.+.031*sin(9*a+t))))
    h.lining(apron, GLOVE)
    dash(apron, side="u", inset=8.)
    dash(apron, inset=6.)
    # An accumulation of dried sap and punch marks where the axe rests.
    rng = Random(72)
    for i in range(41):
        x = rng.gauss(.66, .09)*apron.w
        y = rng.gauss(.46, .19)*apron.h
        apron.mark("blot", x=x, y=y, r=rng.uniform(.0017, .013),
                   run=rng.uniform(.43, 1.51), colour=(73, 36, 19), opacity=.6,
                   rough=.34, h=.00048)
    for u in (.092, .881):
        for v in (.11, .336, .577, .841):
            h.pin(apron, EYE, u, v, r=4.2)
    for sign in (-1, 1):
        for rear in (False, True):
            def strap(p, a, t):
                x, y, z = p
                q = pi if rear else 0
                offset = .556*sign*(2*t-1)
                x = sin(a+q+offset)*x
                z = -cos(a+q+offset)*z
                return x, y, z
            rows = []
            for j, (y, w, d) in enumerate(((-228, 190, 144), (-161, 195, 155), (-112, 204, 164),
                                        (-57, 210, 177), (-1, 215, 179), (51, 224, 174), (93, 218, 162))):
                rows.append([strap((w, y, d), a, j/6.) for a in locus(-.084, .084, 6)])
            if rear or sign>0:
                c = h.sheet(rows, HIDE, flip=True, free="u0 u1")
                h.lining(c, GLOVE)
                dash(c, side="u", inset=5.)
                for t in (.241, .571, .869):
                    h.pin(c, EYE, .5, t, 5.3)
                if sign>0:
                    p, n = h.place(c, .5, .518, 1.)
                    hoop(h, OLD, p, (25, 17), 4.3, normal=n, n=16, k=6)
    mantlepiece(h)
    w = b.form(1)
    w.loft(GLOVE, [(-71, 155, 122), (-52, 164, 129), (25, 171, 134),
                   (102, 167, 133), (144, 155, 117)], 28, caps="lh")
    for i in range(5):
        c = band(w, HIDE if i%2 else vigil.BIND, -48+i*29, 170+3*i, 133+3*i, 36, n=25,
               warp=lambda p, a, t:(p[0], p[1]+(29-9*i)*sin(a+.3), p[2]))
        dash(c, pitch=6., colour=(104, 77, 51))
    for k in range(2):
        band(w, EYE, -31+k*87, 173+k*11, 137+k*8, 18, n=25,
             warp=lambda p, a, t:(p[0], p[1]+19*sin(a+.33), p[2]))


def upper(b):
    head(b)
    chest(b)
    for sign, slot in ((-1, 4), (1, 7)):
        shoulder(b.form(slot), sign)


def brace(h, side):
    def bunch(p, a, t):
        x, y, z = p
        d = 1.+.042*cos(7*a-2*t)+.019*sin(11*a+.86*t)
        return x*d, y+6*sin(3*a+3*t)*smooth(t, 1., .79), z*d
    h.loft(PINE, [(-319, 38, 38), (-281, 45, 46), (-239, 47, 45), (-173, 54, 51),
                 (-121, 61, 57), (-91, 69, 67), (-68, 68, 64), (-36, 70, 69), (-1, 66, 66),
                 (16, 63, 61), (38, 51, 48), (54, 31, 34), (63, 0, 0)],
           22, warp=bunch, caps="l")
    for j in range(10):
        y = -298+j*26
        r = 48+(j**1.18)*1.96
        wrap = band(h, TURNED if j%4 else vigil.DUN, y, r, r-2, 33, n=19,
                  warp=lambda p, a, t:(p[0], p[1]+13*sin(2*a+.63*j), p[2]))
        dash(wrap, inset=6., pitch=6., colour=(98, 71, 44))
    band(h, HIDE, -312, 46, 46, 41, n=16, lip=5.)
    band(h, OIL, -295, 51, 49, 21, n=16)
    if side<0:
        h.loft(OIL, [(-253, 53, 52), (-225, 56, 55), (-164, 65, 66),
                    (-116, 73, 71), (-87, 74, 72)], 19, free="v0 v1")
        for i in range(4):
            a = side*pi/2+(i-1.5)*.81
            rail = h.loft(EYE, [(-222+i*8, 59, 58), (-194, 63, 63), (-136, 76, 76),
                             (-68, 80, 81), (-34, 81, 76)],
                        5, span=(a-.348, a+.348), free="u0 u1 v0 v1",
                        warp=lambda p, x, t:(p[0], p[1]+19*cos(4*(a-x))*t, p[2]))
            h.lining(rail, HIDE)
            stroke(rail, [(.5, .11), (.5, .863)], 3., (127, 99, 66), depth=-.00031)
            for t in (.23, .82):
                h.pin(rail, BLOOM, .5, t, 5.)
        end = band(h, HIDE, -121, 81, 81, 23, n=20)
        dash(end)
    else:
        for i in range(3):
            y = -232+i*64.
            r = 57+7*i
            band(h, HIDE, y, r, r, 26, n=18, warp=lambda p, a, t:(p[0], p[1]+9*sin(2*a+1.3*i), p[2]))
            hoop(h, EYE, (r, y-4, 2), (14, 13), 3., normal=X, guide=Z, n=10, k=6)


def tools(b):
    h = b.form(0)
    belts.belt(h, False)
    belts.pouch(h, (69, -63, 155), compose(ry(.29), rz(.161)), 78, 139, 49, rich=False)
    apron = b.seam(0, lambda p:[(0, 1-smooth(p[1], 0, -197)),
        (10, .5*smooth(p[1], 0, -197)), (13, .5*smooth(p[1], 0, -197))])
    rows = []
    for t in lin(12):
        row = []
        for u in lin(11):
            x = (u-.5)*(127.+55*t)
            y = -282+t*305+(1-t)*(24*sin(u*3*pi)-16*cos(9*u))
            z = -192.+t*67.+(9*sin(u*4*pi+1.23*t)-16)*smooth(t, 1., .84)
            row.append((x, y, z))
        rows.append(row)
    outer = apron.sheet(rows, HIDE, flip=True, free="u0 u1 v0", density=1.09)
    apron.lining(outer, GLOVE)
    dash(outer, side="u", inset=7.)
    outer.zone(OIL, v0=.061, v1=.086, h=.0031)
    for t in (.1, .342, .567, .683):
        for u in (.11, .89):
            nail(outer, u, t, 3.8, (129, 91, 57))
    mantle._distress(outer, 219, .54)
    # A roll holding spare wedges for tightening the eye of a tool.
    kit = h.turn((-177, -61, 82), compose(ry(-1.07), rz(.34)))
    roll = kit.loft(HIDE, [(-106, 41, 26), (-93, 54, 34), (-12, 63, 36), (29, 65, 37),
                      (41, 64, 36)], 16, caps="lh", power=.65, free="v1")
    dash(roll)
    for i in range(-1, 2):
        wedge = kit.turn((i*33, 42, 3), rz(-.104*i))
        wedge.loft(BURL, [(-16, 9, 13), (17, 11, 16), (49-i*9, 13, 16),
                          (56-i*9, 11, 15)], 9, power=.53, caps="h")
        band(wedge, EYE, 41-i*9, 14, 18, 16, n=10)
    for y in (-37, 31):
        band(kit, OIL, y, 65, 39, 23, n=14)
    # A single curved iron dog hangs from the right hip.
    loop = b.form(13).turn((133, -39, -31), compose(ry(1.81), rz(-.21)))
    loop.pipe(HIDE, [(-3, 19, -63, 13, 6), (-3, 18, -15, 13, 6), (-3, 16, 5, 13, 4),
                    (-3, 8, 7, 13, 4)], n=7, guide=X, caps="lh")
    hoop(loop, EYE, (0, 0, 0), (26, 26), 5.5, n=16, k=7)
    hoop(loop, EYE, (0, -31, 0), (12, 17), 4.5, normal=X, guide=Z, n=12, k=6)
    dog = loop.pipe(BLOOM, [(0, -47, 0, 9), (-4, -101, 1, 7), (-8, -167, 1, 7),
                        (1, -203, 1, 9), (24, -216, 1, 8), (41, -203, 0, 7),
                        (34, -178, 0, 5), (21, -167, 0, 0)], n=8, steps=23, guide=Z)
    for y in (-51, -69, -87):
        band(loop, OIL, y, 11, 11, 16, shift=(-2, 0), n=10)


def trousers(b, side, pivot):
    def waist(p):
        return pair(pivot, 0, smooth(p[1], -153., 29.)*.88)
    clothes = b.seam(pivot, waist)
    def folds(p, a, t):
        x, y, z = p
        f = 1.+.051*sin(9*a+2.81*t)+.022*cos(13*a+1.73*t)
        return x*f, y+8*cos(3*a+4*t), z*f
    cloth = clothes.loft(vigil.BIND, [(-428, 65, 67), (-391, 71, 74), (-366, 82, 82), (-338, 79, 79),
                          (-317, 87, 84), (-284, 88, 87), (-232, 91, 92), (-184, 102, 108),
                          (-111, 107, 117), (-64, 105, 124), (-18, 94, 117), (14, 68, 98)],
                       23, warp=folds, caps="lh")
    dash(cloth, inset=9.)
    apron = clothes.loft(OIL, [(-329, 119, 154), (-319, 119, 153), (-288, 118, 153),
                      (-251, 118, 151), (-216, 121, 153), (-165, 121, 154), (-71, 112, 147),
                      (-17, 92, 139), (23, 76, 119)],
                      21, warp=lambda p, a, t:(p[0]*(1.+.037*sin(11*a+t)),
                        p[1]+(27*cos(3*a)+19*sin(a*7)+side*21*sin(a))*(1.-t),
                        p[2]*(1+.072*sin(8*a+.79*t))),
                      span=(side*1.-1.77, side*1.+1.77), free="u0 u1 v0", density=1.1)
    clothes.lining(apron, HIDE, density=.5)
    dash(apron, side="u", inset=11.)
    dash(apron, inset=8.)
    mantle._distress(apron, 321+side, .64)
    apron.zone(HIDE, v1=.087, h=.0031)
    for u in locus(.062, .971, 12):
        nail(apron, u, .049, 4.2, (152, 116, 69))
    for k in range(3):
        a, bend = (.49+k*.019, .24+.09*k) if side>0 else (.51-k*.019, .36+.07*k)
        stroke(apron, [(a-.092, .57), (a, .421), (a+.024, bend)], 2.3, (60, 35, 22), depth=-.0013)
    # Rolled cuff and a single tear mended with a second layer of hemp.
    thigh = b.form(pivot)
    band(thigh, HIDE, -384, 78, 79, 33, n=18)
    band(thigh, TURNED, -357, 85, 87, 29, n=18, warp=lambda p, a, t:(p[0], p[1]-11*cos(a), p[2]))
    patch = thigh.loft(vigil.DUN, [(-302, 96, 98), (-221, 108, 116), (-142, 121, 125), (-94, 121, 127)],
                     11, span=(side*2.9-.76, side*2.9+.76), free="u0 u1 v0 v1")
    thigh.lining(patch, HIDE)
    dash(patch, side="u")
    dash(patch)
    for t in (.29, .48, .67):
        stroke(patch, [(.19, t-.04), (.79, t+.04)], 2., (46, 34, 29), depth=-.001)


def gaiter(h, side):
    skin = h.loft(HIDE, [(-394, 47, 52), (-381, 53, 59), (-353, 52, 54), (-324, 57, 58), (-295, 54, 54),
                        (-249, 57, 61), (-215, 64, 66, 0, 5), (-167, 69, 73, 0, 8), (-122, 71, 78, 0, 8),
                        (-98, 71, 79, 0, 4), (-67, 71, 73), (-38, 72, 71), (-6, 73, 68), (28, 69, 65)],
                18, warp=lambda p, a, t:(p[0], p[1]+7*sin(3*a+t), p[2]), caps="lh")
    dash(skin)
    band(h, PINE, 14, 75, 72, 28, n=18)
    kneecap = h.loft(OIL if side<0 else EYE, [(-83, 68, 71), (-74, 74, 78), (-37, 81, 84),
                 (-11, 81, 86), (16, 76, 80), (38, 65, 68), (54, 53, 51)], 19, span=(-1.51, 1.51),
                 free="u0 u1 v0 v1")
    h.lining(kneecap, HIDE)
    h.trim(kneecap, EYE, v=0., r=3.)
    h.trim(kneecap, HIDE, v=1., r=3.7)
    for u in (.138, .862):
        h.pin(kneecap, BLOOM, u, .531, 6.1)
    dash(kneecap)
    for i in range(4):
        a = (i-1.5)*.466
        top = -78-i*4
        low = -337+7*abs(i-2)
        splint = h.loft(BURL if i%2 else EYE, [(low, 62, 64), (-264, 68, 68), (-176, 76, 75),
                       (top-11, 82, 82), (top, 74, 76)], 5, span=(a-.19, a+.19), free="v0 v1")
        h.lining(splint, GLOVE)
        for t in (.16, .81):
            h.pin(splint, EYE, .5, t, 4.3, n=6)
    for y, r in ((-313, 66), (-258, 71), (-158, 81), (-52, 79)):
        c = band(h, OIL if y==-158 else HIDE, y, r, r+3, 23, n=17)
        dash(c)
        hoop(h, EYE, (side*r, y, 0), (11, 12), 2.2, normal=X, guide=Z, n=9, k=5)


def ensemble(b):
    upper(b)
    hatchet(b)
    tools(b)
    for sign, arm, leg in ((-1, 4, 10), (1, 7, 13)):
        brace(b.form(arm+1), sign)
        arms.gauntlet(b.form(arm+2), sign, rich=False, bare=True, relax=sign<0)
        trousers(b, sign, leg)
        gaiter(b.form(leg+1), sign)
        legs.last(b.form(leg+2), sign, armored=False)
