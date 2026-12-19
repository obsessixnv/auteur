"""Memorial vestments of the choir guard. One eye has been struck from the mask."""
from math import cos, sin, exp, pi, tau
from .cut import X, Y, Z, sub, along, band, hoop, arc, lin, locus, mesh, pair, smooth
from .palette import (SABLE, OLD, BRASS, HIDE, GILT, WHEAT, GLOVE, VOID, filets, dash, stroke,
                      leaf, chase)
from . import portrait, legs, arms, vigil, bearings
from .bearings import GOLD, ONYX

VIOLET = dict(vigil.ASH, colour=(40, 35, 44), weft=(37, 32, 38), pitch=.00141,
              fade=.171, grime=.61, rough=.78, fuzz=.29)
HEMP = dict(vigil.ASH, colour=(199, 186, 152), weft=(183, 162, 133), fade=.164, grime=.71)
SHADE = dict(HEMP, colour=(116, 95, 72), weft=(96, 76, 63), rough=.84)
GESSO = dict(name="metal", tint=(193, 169, 117), rough=.46, hammer=.000076,
             coat=dict(colour=(222, 209, 177), rough=.41, metal=.16, hold=.37),
             wear=.29, scratch=.78, grime=.55,
             patina=dict(amount=.24, bloom=(123, 82, 37), deep=(53, 46, 37)))
PEARL = dict(name="plain", colour=(240, 224, 188), rough=.37, metal=.16, bump=.000027, vary=.15)
TIN = dict(SABLE, coat=dict(colour=(61, 58, 55), rough=.38, metal=.82, hold=.29))
FOIL = dict(colour=(207, 165, 92), dull=(119, 88, 59), silk=(101, 69, 37),
            rough=.54, wear=.241, metal=.47, tied=.47, tarnish=.25, h=.00061)


def _point(x, y, lift=0.):
    """The visor is cut into a pierced ivory shell over a blackened liner."""
    tip = smooth(y, 3., -139.)
    peak = smooth(y, 32., 133.)
    width = 87.-68.*tip**1.61-32.*peak
    t = x/width
    midrib = 8.7*exp(-((x/8.)**2))+14.*exp(-((x/15.)**2)-((y+26.)/21.)**2)
    d = 146.-41.*tip-33.*peak+8.*exp(-((y+36.)/27.)**2)
    flutes = smooth(y, -31., -117.)*(1.9+3.1*cos(7*pi*t))
    turn = smooth(abs(x), 49., 83.)
    return x*(1.-.19*turn), y, -d+63.*t*t-midrib-flutes-lift+29.*turn


def _width(y):
    return 87.-68.*smooth(y, 3., -139.)**1.61-32.*smooth(y, 32., 133.)


def _socket(x, y):
    """Narrow left slit. The fracture on the other side has struck out the rim."""
    if x < 0:
        t = (x+32.)/22.
        v = (y-7.+t*4.9)/6.7
        return t*t+v*v < 1.
    t, v = (x-32.)/20., (y-6.)/21.
    return t*t+v*v < 1.+.147*cos(5.3*t-7*v)+.107*sin(13*t+9*v)


def _mask(h):
    levels = [-137., -132., -124., -112., -102., -93., -81., -67., -53., -43., -34.,
              *locus(-29., 39., 33), 43., 49., 61., 78., 93., 113., 129.]
    grid = [[_point(_width(y)*t, y) for t in locus(-1., 1., 67)] for y in levels]
    first = len(h.part.tris)
    visor = h.sheet(grid, GESSO, flip=True, density=1.84, free="u0 u1 v0")
    def keep(tri):
        points = [sub(h.part.verts[i][0], h.part.origin) for i in tri]
        x, y, _ = [sum(a)*1000./3. for a in zip(*points)]
        return not _socket(x, y)
    h.part.tris[first:] = [t for t in h.part.tris[first:] if keep(t)]
    for sign in (-1, 1):
        inset_rows = [[_point(x+sign*32., y+6., -8.7)
                       for x in locus(-26., 26., 14)] for y in locus(-24., 24., 11)]
        h.sheet(inset_rows, VOID, flip=True, density=.6)
    def uv(x, y):
        u = 33.+33.*x/_width(y)
        i = min(len(visor.us)-2, max(0, int(u)))
        for j in range(len(levels)-1):
            if y <= levels[j+1]:
                v = (y-levels[j])/(levels[j+1]-levels[j])
                return (visor.us[i]+(visor.us[i+1]-visor.us[i])*(u-i),
                        visor.vs[j]+(visor.vs[j+1]-visor.vs[j])*v)
    def inset(path, width=1.36, shade=(81, 52, 33)):
        stroke(visor, [uv(x, y) for x, y in path], width, shade,
               depth=-.00043, rough=.47, taper=.0041)
    def wire(path, mat=GOLD, w=1.41, n=6):
        knots = [(*_point(x, y, .97), r*w) for x, y, r in arc(path, 19)]
        h.pipe(mat, knots, n=n, guide=Z)
    # The lost eye has blackened the glaze. One twisted brass strip remains
    # at its lower corner. The sound eye keeps the filigree of the other half.
    for a in locus(0., tau, 12)[:-1]:
        x, y = visor.xy(*uv(32.+20.*cos(a), 6.+21.*sin(a)))
        visor.mark("blot", x=x, y=y, r=.0076, run=1.39, colour=(53, 36, 24),
                   rough=.72, opacity=.81, h=-.00061)
    wire([(15, 16, .43), (18, 27, 1.41), (32, 30, 1.14),
          (41, 28, 1.26), (51, 35, .29)], mat=OLD)
    wire([(54, 6, 1.), (57, -7, 1.31), (46, -16, 1.52), (36, -23, .36)], mat=OLD)
    for path in ([(14, 17), (8, 24), (11, 33), (9, 44), (16, 53)],
                 [(42, 24), (47, 33), (43, 41), (53, 56)],
                 [(49, 16), (58, 9), (57, 1), (64, -6)],
                 [(38, -11), (45, -24), (41, -37), (47, -46), (41, -67)],
                 [(44, -32), (55, -34), (57, -42)],
                 [(25, -11), (19, -20), (22, -32), (13, -39), (16, -58), (9, -77)]):
        inset(path, 2.71, (92, 63, 42))
        inset(path, 1.11, (27, 24, 21))
    for x, y in ((22, -23), (20, -32), (14, -43)):
        a, b = _point(x-5.3, y-2., 2.), _point(x+5.3, y+1.6, 2.)
        h.pipe(OLD, [a, b], n=7, guide=Z, r=1.76)
        for p in (a, b):
            h.bead(GOLD, p, (2.31, 2.31, 2.41), n=7, steps=4)
    for sign in (-1, 1):
        wire([(-11, 3, 1.01), (-21, 5+4*sign, 1.81), (-33, 7+7*sign, 1.41),
              (-46, 9+6*sign, 1.21), (-54, 11, .71)], mat=GOLD)
        wire([(sign*x, y, r) for x, y, r in
              ((2, 19, .71), (14, 38, 1.87), (38, 48, 1.31), (51, 61, 1.71), (39, 73, .21))], w=1.71)
        wire([(sign*x, y, r) for x, y, r in
              ((17, 39, 1.1), (11, 51, 1.13), (21, 65, 1.), (25, 82, .33))])
        wire([(sign*x, y, r) for x, y, r in
              ((1, -127, .81), (16, -103, 1.81), (35, -75, 1.21),
               (47, -53, 1.51), (58, -45, .79))])
        for x, y in ((9, -94), (22, -72), (34, -56)):
            a, b = (sign*x, y), (sign*(x-3.), y+12.)
            inset([a, b], 2.43)
    # Fine punched vents follow the flutes below the nose. The wire crest
    # above them disappears into the underside of the hood.
    for j in (-3, -2, -1, 1, 2, 3):
        x, y = visor.xy(*uv(j*7.9, -67.+abs(j)*3.))
        visor.mark("hole", x=x, y=y, r=.00239, sy=3.12, depth=.00257,
                   rim=(141, 101, 61))
    wire([(0, -131, .61), (0, -79, 1.21), (0, -48, 1.46),
          (0, -24, 2.27), (0, 9, 1.67), (0, 56, 1.13), (0, 89, .35)], mat=OLD, w=2.1)
    h.bead(OLD, _point(0, 68, 3.), (8.3, 14., 4.3), n=9, steps=6)
    h.bead(PEARL, _point(0, 68, 6.), (5.7, 9.7, 4.1), n=9, steps=6)


def _border(c, u0, u1, y, count, rise=.104):
    """Couching in little paired arches and a pendant bud."""
    c.mark("stitch", pts=[c.xy(u0, y), c.xy(u1, y)], width=.0052, **FOIL)
    step = (u1-u0)/count
    for j in range(count):
        u = u0+(j+.5)*step
        line = [(u-.48*step, y), (u-.31*step, y+.27*rise),
                (u-.21*step, y+.66*rise), (u, y+rise),
                (u+.21*step, y+.66*rise), (u+.31*step, y+.27*rise), (u+.48*step, y)]
        c.mark("stitch", pts=[c.xy(*p) for p in arc(line, 11)], width=.00322, **FOIL)
        bud, _ = leaf(c.xy(u, y+.07*rise), c.xy(u, y+.63*rise), .0087)
        c.mark("stitch", pts=bud, **FOIL)


def head(b):
    h = b.form(3)
    h.loft(VIOLET, [(-151, 77, 74), (-114, 81, 92), (-57, 83, 106),
                  (-19, 88, 117), (44, 92, 112), (88, 84, 98),
                  (119, 69, 76), (148, 0, 0)], 24, caps="l")
    h.loft(VOID, [(-55, 81, 106), (-24, 84, 119), (37, 87, 124),
                   (59, 83, 119), (88, 79, 103)], 26)
    _mask(h)
    silk = vigil.hood(h, VIOLET, SHADE, slouch=-.18)
    for side in (-1, 1):
        u = .5+.5*side
        stroke(silk, [(u-.021*side, .067), (u-.021*side, .811)], 3.2,
               GILT, rough=.5, metal=.42, depth=.00054)
        wire = []
        for v in locus(.107, .756, 19):
            pos, _ = h.place(silk, u, v, 3.1)
            wire.append(pos)
        h.pipe(GOLD, wire, n=6, guide=X, r=2.11)
        for v in (.156, .241, .332, .427, .514):
            h.pin(silk, BRASS, u-.029*side, v, 4.13, n=7)


def _bell(h, r, *, facets=11):
    """A turned lip, a black hollow and a small visible clapper."""
    sections = [(-3.17, .99), (-3.03, 1.), (-2.91, .94), (-2.61, .71),
                (-2.23, .601), (-1.84, .57), (-1.53, .49), (-1.32, .33), (-1.29, .16)]
    c = h.loft(GOLD, [(y*r, w*r, w*r) for y, w in sections], facets,
               free="v0", caps="h")
    for v in (.125, .723):
        stroke(c, [(0., v), (1., v)], 1.47, (106, 68, 34), depth=-.00043)
    h.loft(ONYX, [(-3.16*r, .918*r, .918*r), (-2.98*r, .772*r, .772*r)], facets,
           caps="l")
    h.bead(BRASS, (0., -3.09*r, 0.), (.311*r, .46*r, .311*r), n=7, steps=4)
    hoop(h, OLD, (0., -.722*r, 0.), (.449*r, .684*r), .144*r, n=10, k=5)


def body(b):
    h = b.form(2)
    def drape(p, a, t):
        x, y, z = p
        f = 1.+.041*cos(13*a+.66*t)+.019*sin(21*a-.94*t)
        return x*f, y+6*cos(6*a-2.37*t), z*f
    coat = h.loft(HEMP, [(-263, 134, 97), (-242, 139, 102), (-217, 142, 106),
                   (-183, 162, 122), (-136, 166, 131), (-92, 175, 137),
                   (-51, 178, 142), (-19, 186, 141), (11, 189, 142),
                   (59, 195, 141), (99, 201, 127), (137, 181, 111), (153, 128, 97)],
                  36, warp=drape, caps="lh")
    dash(coat, side="u")
    # Nine pale ribs spring out of a dark silk casing. The narrow point
    # crosses the front of the waistband in a deep bow or recovery.
    def ribs(p, a, t):
        x, y, z = p
        f = 1.+.031*cos(10*a)
        core = max(0., cos(a))
        return x*f, y-(49.*core**8+19.)*(1.-t)+16*cos(3*a)*t*t, z*f-9.*core**9
    shell = h.loft(GESSO, [(-122, 176, 142), (-117, 179, 146), (-103, 176, 143),
                    (-69, 181, 153), (-32, 189, 157), (2, 194, 161),
                    (38, 196, 151), (66, 201, 138), (101, 205, 122)],
                 38, warp=ribs, free="v0 v1", density=1.09)
    h.lining(shell, TIN)
    h.trim(shell, OLD, v=.032, r=3.14)
    filets(shell, count=17, tint=(108, 78, 42))
    for k in range(-4, 5):
        edge = .5+.047*k
        path = [(edge, .113), (.5+.048*k, .267), (.5+.054*k, .63), (.5+.062*k, .918)]
        knots = [(*h.place(shell, u, v, 1.13)[0], r)
                 for (u, v), r in zip(arc(path, 13), locus(1.41, 5.73, 13))]
        h.pipe(OLD if k%2 else PEARL, knots, n=6, guide=X)
        h.pin(shell, GOLD, edge, .129, 4.12)
    # The hood flares into a dark, scalloped shoulder cape, heavily worked
    # in gilt thread. The shoulder joints sit outside the finished edge.
    def collar(p, a, t):
        x, y, z = p
        over = 1.-t
        front, back = max(0., cos(a)), max(0., -cos(a))
        f = 1.+.041*sin(13*a+1.63*t)+.026*cos(6*a-.74*t)
        scallop = 19.*cos(12*a)
        outward = 18.*front**5*smooth(t, .866, .51)
        return x*f, y-(53*front**6+121*back**5+scallop)*over-31.*front**7*t, z*f-outward
    cowl = h.loft(VIOLET, [(55, 209, 179), (64, 211, 183), (91, 206, 173),
                    (109, 202, 163), (127, 191, 157), (153, 171, 137),
                    (178, 148, 129), (193, 139, 124), (212, 129, 112)],
                  52, warp=collar, free="v0 v1", density=1.32)
    h.lining(cowl, HEMP, density=.6)
    _border(cowl, .013, .987, .099, 24, .148)
    h.trim(cowl, GOLD, v=.023, r=3.38)
    h.trim(cowl, OLD, v=.923, r=3.11)
    for i in range(2):
        y = 151+31*i
        w, d = (166, 149) if not i else (152, 136)
        wrap = h.loft(VIOLET, [(y-31, w-16, d-17), (y-16, w-2, d-5), (y, w+2, d+1),
                       (y+15, w, d-1), (y+27, w-12, d-14)],
                      32, warp=lambda p, a, t:(p[0], p[1]+13*sin(3*a+i)-33*max(0., cos(a))**4,
                       p[2]*(1.+.046*sin(8*a+.81*t))), density=.97)
        h.lining(wrap, SHADE)
        dash(wrap, pitch=6.2, inset=9.)
    for sign in (-1, 1):
        for i in range(2):
            line = [(sign*137, 79, -117, 4), (sign*105, 56, -166, 4.21),
                    (sign*81, 33-16*i, -186, 3.81), (sign*41, 12-15*i, -198, 3.57),
                    (0., -14, -202, 3.84)]
            h.pipe(GOLD if not i else BRASS, line, n=6, steps=15, guide=Z)
    portrait.boss(h, (0., -16., -202.), (0, 0, -1), 23., n=14)
    _bell(h.turn((0., -32., -209.)), 19., facets=14)
    waist = b.form(1)
    waist.loft(HEMP, [(-49, 165, 126), (-19, 165, 128), (12, 161, 127),
                     (39, 153, 121), (92, 156, 118), (126, 158, 118),
                     (177, 152, 116)], 29, warp=drape, caps="lh")
    for k in range(3):
        y, w, d = -16+43*k, 177.-5*k, 146.-4*k
        l = band(waist, VIOLET if k==1 else TIN, y, w, d, 54., n=29,
                 warp=lambda p, a, t:(p[0], p[1]-17.*cos(a)**4+8*sin(2*a+.41*k), p[2]))
        filets(l, count=13, tint=WHEAT, width=1.34)
        waist.trim(l, GOLD, v=.043, r=2.24, n=5)


def _sleeve(h, side):
    def fold(p, a, t):
        x, y, z = p
        f = 1.+.049*cos(9*a+1.43*t)
        return x*f, y+(7.51*sin(4*a+t)-7*side*sin(a))*smooth(t, 1., .711), z*f
    body = h.loft(HEMP, [(-298, 54, 51), (-277, 59, 56), (-267, 66, 68),
                  (-252, 71, 72), (-232, 69, 72), (-207, 73, 77),
                  (-164, 71, 74), (-131, 77, 79), (-78, 81, 83),
                  (-17, 91, 91), (33, 75, 78), (74, 58, 52), (86, 0, 0)],
                 21, warp=fold, caps="l")
    dash(body, side="u")
    for y, w in ((-251, 76), (-204, 79)):
        band(h, VIOLET, y, w, w+4., 23., n=21)
        band(h, OLD, y-9., w+.9, w+4.9, 6., n=21, lip=1.11)
    # The fluted guards overlap. Their pale points slope away from the head.
    for i in range(2):
        y, r = -172.+54*i, 88.+8*i
        c = h.loft(TIN if not i else GESSO, [(y, r, r+4), (y+6, r+3, r+7),
                  (y+14, r+1, r+3), (y+43, r, r+3), (y+78, r-1, r+2)],
                20, warp=fold, free="v0")
        h.lining(c, HIDE)
        h.trim(c, GOLD, v=.051, r=2.47)
        for u in locus(.071, .936, 11):
            h.pin(c, BRASS, u, .24, 3.7)
    def flute(p, a, t):
        x, y, z = p
        fluting = 1.+.049*cos(10*a)
        side_line = sin(a)*side
        return x*fluting+side*(4.+12.*t), y-18.*side_line*(1.-t), z*fluting
    cap = h.loft(GESSO, [(-91, 107, 112), (-83, 109, 114), (-47, 105, 111),
                 (-11, 103, 109), (21, 94, 103), (48, 86, 86), (71, 69, 64),
                 (96, 42, 38), (104, 0, 0)],
                30, warp=flute, density=1.12, free="v0")
    h.lining(cap, VIOLET)
    filets(cap, count=16, tint=(117, 87, 47))
    h.trim(cap, GOLD, v=.021, r=3.56)
    center = .5+.248*side
    for i in range(5):
        u = center+(i-2)*.091
        h.trim(cap, BRASS if i%2 else OLD, u=u, lift=.94, r=2.43,
               n=6, samples=13, interval=(.09, .892))
        h.pin(cap, GOLD, u, .141, 4.19)
    for sign in (-1, 1):
        line = [(center+sign*x, v) for x, v in
                ((.091, .487), (.064, .411), (.031, .36), (0., .349))]
        h.pipe(OLD, [h.place(cap, u, v, 2.)[0] for u, v in arc(line, 11)],
               r=2.83, n=6, guide=Y)
    p, n = h.place(cap, center, .51)
    portrait.boss(h, p, n, 22., n=13)


def _forearm(h, side):
    h.loft(VIOLET, [(-328, 36, 36), (-311, 43, 41), (-273, 42, 42),
                  (-203, 46, 46), (-132, 52, 48), (-89, 59, 56), (-66, 61, 58),
                  (-21, 63, 62), (12, 62, 62), (38, 54, 55), (54, 26, 29)],
           18, caps="lh")
    plate = h.loft(GESSO, [(-281, 49, 48), (-271, 51, 49), (-242, 48, 46),
                     (-189, 52, 49), (-126, 62, 57), (-85, 68, 65), (-62, 72, 67)],
                  23, free="v0 v1", warp=lambda p, a, t:
                  (p[0]*(1.+.039*cos(7*a)), p[1]-11.*sin(a)*side, p[2]*(1.+.041*cos(7*a))))
    h.lining(plate, HIDE)
    for v in (.049, .967):
        h.trim(plate, GOLD, v=v, r=2.64)
    filets(plate, count=11, tint=(101, 73, 42))
    for i in range(-1, 2):
        a = .5+side*.238+i*.112
        h.trim(plate, OLD, u=a, r=2.11, lift=1.13)
    for k in (-1, 1):
        u = .5+side*.238+k*.057
        chase(plate, (u, .33), (u, .717), 23., (109, 74, 43))
    cup = h.loft(TIN, [(-71, 71, 68), (-56, 76, 78), (-32, 74, 78),
                  (-7, 81, 82), (16, 73, 75), (43, 59, 64), (58, 43, 51)],
                 20, span=(side*2.39-1.784, side*2.39+1.784),
                 free="u0 u1 v0 v1", warp=lambda p, a, t:
                 (p[0], p[1]+18*cos(a-2.39*side)*t, p[2]))
    h.lining(cup, HIDE)
    for v in (.032, .947):
        h.trim(cup, OLD, v=v, r=3.17)
    for t in (.273, .5, .727):
        h.pin(cup, BRASS, t, .432, 6.)
    band(h, HIDE, -309, 45, 45, 23., n=17)
    band(h, OLD, -318, 46, 46, 6., n=17, lip=1.16)


def _robe(b, leg, side):
    def weight(p):
        x, y, z = p
        if y>-281:
            return pair(0, leg, smooth(y, 17., -197.))
        f = smooth(y, -337., -551.)
        heel = smooth(y, -549., -703.)*.167
        return [(leg, 1.-.91*f), (leg+1, .91*f-heel), (leg+2, heel)]
    cloth = b.seam(leg, weight)
    def fall(p, a, t):
        x, y, z = p
        d = 1.-t
        f = 1.+(.069+.039*d)*sin(11*a+.766*t)+.03*cos(7*a-2.41*t)
        hem = 49*cos(a)+17*sin(a*5+1.6)+29*cos(a*3+1.8*side)
        y += d*hem
        if side < 0:
            # Lift the foremost bells with the linen that carries them.
            tuck = smooth(cos(a), -.24, .69)*smooth(y, -31., -647.)
            x -= 16.*tuck
            y += 141.*tuck
            z += 39.*tuck
        return x*f, y, z*f
    drape = cloth.loft(HEMP, [(-686, 149, 174), (-671, 153, 182), (-642, 149, 188),
                 (-591, 146, 181), (-544, 139, 179), (-497, 136, 173), (-428, 132, 169),
                 (-358, 131, 167), (-292, 128, 164), (-218, 121, 160),
                 (-157, 118, 151), (-97, 112, 147), (-48, 101, 142),
                 (-13, 91, 135), (24, 67, 117)], 34,
                 span=(side*1.651-2.171, side*1.651+2.171), warp=fall,
                 free="u0 u1 v0", density=1.18)
    cloth.lining(drape, SHADE, density=.45)
    drape.zone(VIOLET, v0=.009, v1=.114, h=.0013)
    _border(drape, .027, .973, .039, 12, .064)
    dash(drape, side="u", pitch=6.9, inset=9.)
    for v in (.146, .171):
        stroke(drape, [(.017, v), (.983, v)], 3.17, (86, 59, 39),
               rough=.59, metal=.26, depth=.00071)
    for edge in ("u0", "u1"):
        drape.mark("shade", edge=edge, depth=.021, strength=.33)
    for i, u in enumerate((.157, .308, .465, .653, .837)):
        # Each bell is a little cast vessel. Keep one set of hem weights
        # through the lug, lip and clapper so the metal stays rigid in a step.
        pos, normal = cloth.place(drape, u, .011)
        weights = weight(pos)
        anchor = along(pos, normal, 9.1)
        cast = b.seam(leg, lambda p:weights)
        cast.pipe(GOLD, [along(pos, Y, 6.), anchor, along(anchor, Y, -9.)],
                  n=6, r=3.21, guide=X)
        _bell(cast.turn(anchor), 16.4 if i%2 else 13.9, facets=9)
    f = b.form(leg)
    for y, r in ((-131., 101.), (-262., 81.)):
        band(f, HIDE, y, r, r+4., 42., n=17, flare=4.)
    panel = f.loft(TIN, [(-157, 142, 175), (-151, 145, 179), (-126, 142, 174),
                   (-91, 128, 159), (-28, 117, 153), (14, 99, 138)], 11,
                   span=(side*1.57-.527, side*1.57+.527), free="u0 u1 v0")
    f.lining(panel, HIDE)
    f.trim(panel, GOLD, v=.032, r=3.17)
    for u in (.171, .5, .829):
        f.pin(panel, BRASS, u, .316, 4.93)
    filets(panel, count=3)


def _stole(b, front):
    def weight(p):
        f = smooth(p[1], 29., -296.)
        k = .48+.114*mesh.clamp(p[0]/91., -1., 1.)
        s = .29*smooth(p[1], -321., -647.) if front<0 else 0.
        # The front tape has a fixed attachment at the girdle.
        if front > 0:
            f *= .76
        return [(0, 1.-f), (10, k*(f-s)), (13, (1.-k)*(f-s)),
                (11, k*s), (14, (1.-k)*s)]
    cloth = b.seam(0, weight)
    rows = []
    for t in lin(17):
        row = []
        for u in lin(13):
            d = 1.-t
            x = (u-.5)*(162.+62.*d)
            y = 33.-d*(578.+(.5-.5*front)*38.+79.*sin(pi*u)**4)
            z = -front*(137.+96.*d+24.*sin(pi*t)+8.7*sin(4*pi*u+1.64*t))
            row.append((x, y, z))
        rows.append(row)
    c = cloth.sheet(rows, HEMP, flip=front>0, density=1.33, free="u0 u1 v0")
    cloth.sheet(rows, VIOLET, flip=front<0, density=.45)
    c.zone(VIOLET, u0=.037, u1=.963, h=.0014)
    for u in (.094, .906):
        stroke(c, [(u, .036), (u, .974)], 3.97, GILT,
               rough=.51, metal=.4, depth=.00036)
    # Rows of closed eyes, with one eye open above the pointed hem.
    for i in range(5):
        h = .217+.136*i
        pts = [(.167, h), (.31, h-.022), (.5, h-.034), (.69, h-.022), (.833, h)]
        c.mark("stitch", pts=[c.xy(*p) for p in arc(pts, 13)], width=.0061, **FOIL)
        if i==0:
            up = [(u, 2*h-v) for u, v in pts]
            c.mark("stitch", pts=[c.xy(*p) for p in arc(up, 13)], width=.0061, **FOIL)
            ring = [c.xy(.5+.096*sin(a), h+.028*cos(a)) for a in locus(0., tau, 23)]
            c.mark("stitch", pts=ring, width=.00624, **FOIL)
        for j in range(5):
            x = .5+(j-2)*.114
            a = (x, h-.031+.0036*(j-2)**2)
            q = (x+.016*(j-2), h-.084+.011*abs(j-2))
            c.mark("stitch", pts=[c.xy(*a), c.xy(*q)], width=.00396, **FOIL)
    dash(c, side="u", inset=4., pitch=5.1)


def _girdle(h):
    core = h.loft(VIOLET, [(-96, 182, 146), (-76, 192, 153), (-55, 193, 149),
                     (-9, 186, 147), (27, 181, 143), (54, 175, 139),
                     (78, 159, 129)], 29, caps="lh")
    dash(core, side="u")
    # Three lengths of cord plaited around the waist and knotted in front.
    for k in range(3):
        path = []
        for a in locus(-pi, pi, 78):
            q = a*7.+tau*k/3.
            r = 5.3*sin(q)
            path.append(((195.+r)*sin(a), 13.+11.9*cos(q)+14.*sin(a),
                         -(157.+r)*cos(a)))
        path[-1] = path[0]
        h.pipe(OLD if k==1 else BRASS, path, n=5, guide=Y, loop=True, r=6.84)
    portrait.boss(h, (0., 11., -160.), (0, 0, -1), 27., n=13)
    for s in (-1, 1):
        p = [(0., 0., -171., 7.), (s*42., -39., -176., 7.),
             (s*117., -68., -141., 6.), (s*168., -45., -92., 5.),
             (s*197., -21., -52., 4.)]
        h.pipe(GOLD, p, n=7, guide=Z, steps=17)


def _shin(h, side):
    h.loft(GLOVE, [(-398, 45, 54), (-361, 54, 57), (-331, 54, 56),
                  (-282, 54, 54), (-229, 56, 59), (-171, 63, 66, 0., 9.),
                  (-119, 68, 71, 0., 7.), (-66, 68, 71, 0., 4.), (0., 60, 59)],
           18, caps="lh")
    for y, r in ((-366., 57.), (-288., 59.), (-163., 74.)):
        band(h, HIDE, y, r, r+4., 26., n=17, flare=2.1)
    guard = h.loft(GESSO, [(-369, 51, 61), (-357, 56, 63), (-311, 54, 59),
                    (-256, 56, 58), (-216, 63, 64), (-151, 71, 68),
                    (-111, 73, 72), (-59, 76, 76)], 13,
                   span=(-1.61, 1.61), free="u0 u1 v0 v1",
                   warp=lambda p, a, t:(p[0], p[1]-19.*cos(a)**6*(1.-t), p[2]-6.*cos(a)**14))
    h.lining(guard, HIDE)
    h.trim(guard, BRASS, u=.5, r=2.71)
    h.trim(guard, OLD, v=.041, r=3.11)
    for u in (.131, .869):
        h.pin(guard, BRASS, u, .271, 4.14)


def ensemble(b):
    head(b)
    body(b)
    _girdle(b.form(0))
    for sign, arm, leg in ((-1, 4, 10), (1, 7, 13)):
        _sleeve(b.form(arm), sign)
        _forearm(b.form(arm+1), sign)
        arms.gauntlet(b.form(arm+2), sign, rich=False, bare=True)
        _robe(b, leg, sign)
        _shin(b.form(leg+1), sign)
        legs.last(b.form(leg+2), sign, armored=False)
    for front in (-1, 1):
        _stole(b, front)
    vigil.sword(b)
    bearings.cantor(b)
