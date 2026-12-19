"""Two household devices on the Gate Warden's shield frame."""
from math import cos, sin, pi, tau
from random import Random
from .cut import X, Y, Z, frame, lin, locus, mesh
from .palette import BRASS, OLD, GILT, MILK, stroke
from . import vigil

COPPER = dict(name="metal", tint=(190, 105, 61), rough=.43, filmColour=(77, 42, 27),
              hammer=.000147, film=.49, scratch=.78, wear=.37, grime=.71,
              patina=dict(amount=.47, bloom=(58, 97, 81), deep=(53, 38, 29)))
RED = dict(COPPER, tint=(221, 130, 73), film=.36, wear=.42, rough=.35)
BLACK = dict(vigil.BLACK, colour=(41, 43, 41), chip=.44, soil=.6)
OCHRE = (209, 157, 69)
GOLD = dict(BRASS, tint=(236, 183, 85), film=.41, rough=.36, wear=.42)
LACQUER = dict(vigil.BLACK, colour=(205, 182, 136), chip=.27, soil=.41, rough=.51)
ONYX = dict(name="plain", colour=(22, 21, 21), metal=.34, rough=.25, bump=.000034)
PITCH = (39, 32, 24)


def _mapping(h, hull):
    """Project painted lines through the curved boards to their UVs."""
    spans = []
    for v in hull.vs:
        w, y, _ = h.place(hull, 1., v)[0]
        top = h.place(hull, .5, v)[0][1]
        spans.append((y, w, top-y))
    def uv(x, y):
        for j in range(len(spans)-1):
            y1, w1, h1 = spans[j]
            y2, w2, h2 = spans[j+1]
            y1 += h1*(1.-abs(x/w1))
            y2 += h2*(1.-abs(x/w2))
            if y2 >= y:
                t = mesh.clamp((y-y1)/(y2-y1))
                u = mesh.clamp(.5+.5*x/(w1+(w2-w1)*t))
                s = u*(len(hull.us)-1)
                k = min(len(hull.us)-2, int(s))
                return (hull.us[k]+(hull.us[k+1]-hull.us[k])*(s-k),
                        hull.vs[j]+(hull.vs[j+1]-hull.vs[j])*t)
        return (.5, 1.)
    return uv


def _stud(h, mat):
    """The common centre fastener projects as far as the Gate pear relief."""
    x = 1.04*27.*sin(-.034)
    y = 294.-1.04*27.*cos(.034)
    rear = vigil._depth(x)
    boss = h.turn((x, y, rear), frame((0., 0., -1.), X))
    boss.loft(mat, [(0., 14., 14.), (5., 16., 16.), (8., 14., 14.),
                   (11., 13., 13.), (13., 14., 14.), (16., 10., 10.),
                   (20., 7., 7.), (21.76, 0., 0.)], 12)


def _paint_wheel(h, hull):
    uv = _mapping(h, hull)
    def line(path, width, colour, **kw):
        stroke(hull, [uv(x, y) for x, y in path], width, colour, **kw)
    def circle(r):
        return [(r*cos(a), 144.+r*sin(a)) for a in locus(0, tau, 73)]
    for radius, width, paint in ((183, 3.1, OCHRE), (161, 17., OCHRE),
                                  (141, 2.71, MILK), (52, 14., OCHRE), (33, 2.1, MILK)):
        line(circle(radius), width, paint, depth=.00054, rough=.76, opacity=.84)
    for k in range(10):
        a = (k+.2)*tau/10
        x, y = cos(a), sin(a)
        blade = [(x*r-y*d, 144+y*r+x*d) for r, d in
                 ((53, -8), (143, -11), (172, 9), (133, 31), (131, 7), (53, 6))]
        hull.mark("poly", pts=[hull.xy(*uv(*p)) for p in blade],
                  h=.00031, colour=OCHRE, rough=.7, opacity=.88)
    # A millstone's edge has scoured the paint almost through.
    rng = Random(20199)
    for _ in range(81):
        x0, y0 = rng.uniform(-205., 92.), rng.uniform(-51., 312.)
        x1 = x0+rng.uniform(29., 116.)
        y1 = y0+rng.uniform(12., 39.)
        a, b = hull.xy(*uv(x0, y0))
        c, d = hull.xy(*uv(x1, y1))
        hull.mark("scrape", x0=a, y0=b, x1=c, y1=d, width=rng.uniform(.0018, .0096),
                  colour=(86, 61, 43), under=(33, 28, 26), opacity=.78)
    cleft = [(64., 580.), (83., 510.), (62., 408.), (87., 361.),
             (39., 197.), (62., 144.), (43., 37.), (84., -97.), (74., -231.)]
    for path in (cleft, [(82, 361), (104, 344), (119, 269), (228, 237)],
                 [(40, 194), (7, 137), (-12, 118), (-44, 44)],
                 [(60, 140), (87, 47), (144, 28), (179, -31)]):
        split = [path[0]]
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            for f in (.311, .51, .79):
                x = x0+f*(x1-x0)+rng.uniform(-5., 5.)
                y = y0+f*(y1-y0)+rng.uniform(-5., 5.)
                split.append((x, y))
                line([(x, y), (x+rng.uniform(-18., 18.), y+29.)], 2.21,
                     (31, 25, 16), depth=-.00092, rough=.85, taper=.011)
            split.append((x1, y1))
        line(split, 6.71, (113, 72, 43), depth=.00063, rough=.87, opacity=.69)
        line(split, 2.69, (18, 15, 11), depth=-.0021, rough=.85, opacity=.91)
    for _ in range(63):
        x, y = hull.xy(*uv(rng.uniform(-213., 233.), rng.uniform(-76., 431.)))
        hull.mark("blot", x=x, y=y, r=rng.uniform(.002, .015), rough=.79,
                  run=rng.uniform(.52, 2.97), colour=(39, 32, 24), opacity=rng.uniform(.47, .76))
    for u in (.044, .956):
        stroke(hull, [(u, .081), (u, .976)], 4.7, OCHRE, opacity=.51, rough=.66)


def _brace(h, x, low, high, width, seed):
    rng = Random(seed)
    rows = []
    for t in (0., .013, .04, .157, .29, .41, .553, .723, .851, .973, .989, 1.):
        d = width*(.74+.26*min(1., 71*t, 71*(1.-t)))
        center = x+2.7*sin(t*9.4+seed)
        rows.append((low+(high-low)*t, d, 4.71+rng.uniform(-.38, .56), center))
    def fit(p, a, t):
        x, y, z = p
        return x, y, vigil._depth(x)-4.5+z
    stave = h.loft(COPPER, rows, 8, warp=fit, power=.46, free="v0 v1", caps="lh")
    for u in (.411, .589):
        stroke(stave, [(u, .019), (u, .979)], 1.42, (96, 56, 32), depth=-.00043)
    for y in locus(low+14., high-15., 7):
        x0 = x+1.6*sin(.018*y)
        if abs(x0)<13 and abs(y-266.)<19.:
            continue
        p = x0, y, vigil._depth(x0)-10.3
        h.bead(OLD if seed%2 else vigil.IRON, p, (5.8, 6.3, 4.5), n=7, steps=4)


def _bridge(h, x, y, slope, length):
    # Forged dog across the split with two peened nails. The metal sits
    # clear of the splintered wood and bends back in at the fasteners.
    knots = []
    for t in locus(-1., 1., 11):
        u = x+t*length
        v = y+t*slope
        depth = 11.+4.11*cos(pi*.5*t)
        knots.append((u, v, vigil._depth(u)-depth, 4.6, 8.8-3.71*t*t))
    h.pipe(RED, knots, n=8, guide=Z, caps="lh")
    for a in (1, -2):
        u, v, q = knots[a][:3]
        h.pipe(vigil.IRON, [(u, v, vigil._depth(u)+1.4), (u, v, q-1.)],
               n=6, r=4.26, guide=Y)
        h.bead(vigil.IRON, (u, v, q-3.), (6.2, 6.2, 4.1), n=8, steps=4)


def wheel(h, hull):
    _paint_wheel(h, hull)
    for i, (x, y0, y1, w) in enumerate(((-218., -164., 532., 10.), (-107., -392., 432., 8.),
                    (0., -522., 548., 11.), (125., -344., 531., 8.), (245., -86., 512., 10.))):
        _brace(h, x, y0, y1, w, i+317)
    for x, y, slope, length in ((89., 486., 16., 73.), (83., 395., -14., 57.),
                                 (76., 158., -16., 47.), (69., 94., -17., 57.),
                                 (53., 32., -17., 46.), (74., -117., 10., 39.)):
        _bridge(h, x, y, slope, length)
    _stud(h, RED)
    # The replacement board is new oak. Its short grain is exposed on
    # one step of the broken join. Two diagonal straps pin it to the stile.
    rows = []
    for y, a, b in ((-228, -169, -129), (-211, -208, -125), (-152, -215, -123),
                    (-67, -216, -126), (6, -209, -130), (77, -202, -138),
                    (105, -194, -146)):
        rows.append([(x, y+1.7*sin(x*.11), vigil._depth(x)-3.1) for x in locus(a, b, 7)])
    board = h.sheet(rows, dict(vigil.BARK, colour=(113, 81, 52)), flip=True, free="u0 u1 v1")
    edge = rows[0]+[r[-1] for r in rows[1:]]+list(reversed(rows[-1][:-1]))+[r[0] for r in reversed(rows[1:-1])]
    edge.append(edge[0])
    h.sheet([edge, [(x, y, z+5.) for x, y, z in edge]], vigil.BARK, wrap=True, flip=True)
    for u in (.111, .84):
        stroke(board, [(u, .01), (u+.021, .945)], 1.2, (91, 61, 36), depth=-.00031)
    for y in (-137., -65.):
        _bridge(h, -161., y, 11., 68.)


def _eyepoint(x, y, rise):
    return x, y, vigil._depth(x)-rise


def _lid(t, sign):
    x = t*248.
    y = 151.+sign*126.*(1.-t*t)**1.14+13.*t*t
    return x, y


def _iris(h):
    rows = []
    for v in lin(9):
        row = []
        for t in locus(-1., 1., 37):
            x, y0 = _lid(t, -1.)
            y1 = _lid(t, 1.)[1]
            row.append(_eyepoint(x, y0+(y1-y0)*v, 3.18))
        rows.append(row)
    eye = h.sheet(rows, ONYX, flip=True, density=1.18)
    for v in (.11, .863):
        stroke(eye, [(.043, v), (.972, v)], 3.25, (118, 89, 46), metal=.7, rough=.42)
    for sign in (-1, 1):
        rail = [(*_eyepoint(*_lid(t, sign), 8.14), 4.8+5.73*(1.-t*t)) for t in locus(-1., 1., 35)]
        h.pipe(GOLD, rail, n=8, guide=Z, caps="lh")
        inner = []
        for t in locus(-1., 1., 27):
            x, y = _lid(t, sign)
            inner.append(_eyepoint(x, y+sign*16.*(1.-t*t), 3.86))
        h.pipe(OLD, inner, n=6, guide=Z, r=3.37)
    # Metal petals are set at alternating heights under the band of the iris.
    for radius0, radius1, z, mat in ((104., 113., 9., OLD), (96., 104., 11.6, GOLD),
                                     (46., 96., 8., GOLD), (39., 46., 13., OLD)):
        rows = []
        for a in locus(0., tau, 89):
            row = []
            for t in lin(4):
                r = radius0+(radius1-radius0)*t
                rib = (1.-.7*t)*cos(22*a) if radius0==46. else sin(pi*t)
                row.append(_eyepoint(r*cos(a), 151.+r*sin(a), z+3.3*rib))
            rows.append(row)
        c = h.sheet(rows, mat, flip=True, loop=True, density=1.19)
        if radius0==46.:
            for v in locus(.012, .988, 23):
                stroke(c, [(.1, v), (.924, v+.004)], 2.47, (117, 69, 32), depth=-.00074)
    for a in locus(0, tau, 19)[:-1]:
        x, y = 79.*cos(a), 151.+79.*sin(a)
        h.bead(OLD, _eyepoint(x, y, 11.4), (5.44, 5.44, 3.14), n=7, steps=4)
    h.bead(ONYX, (0., 151., -150.), (42., 44., 9.71), n=18, steps=10)
    crescent = [(-19., 175., 4.29), (-11., 179., 5.74), (-3., 181., 3.74), (3., 181., 0.)]
    h.pipe(GOLD, [(x, y, -157., r*.49, r) for x, y, r in crescent], n=7, guide=Z)
    _stud(h, GOLD)


def _petal(h, points, mat=GOLD):
    """Forged relief. Raised midrib and feathered edges on the curved field."""
    rows = []
    for i, (x, y, w) in enumerate(points):
        u, v = points[min(i+1, len(points)-1)][:2]
        a, b = points[max(i-1, 0)][:2]
        d = max(.001, ((u-a)**2+(v-b)**2)**.5)
        nx, ny = (v-b)/d, (a-u)/d
        row = []
        for t in (-1., -.81, -.126, 0., .126, .81, 1.):
            rib = (1.-abs(t))**.81
            row.append(_eyepoint(x+t*w*nx, y+t*w*ny, -.83+rib*min(1., w/15.)*15.3))
        rows.append(row)
    c = h.sheet(rows, mat, flip=True, density=1.12)
    stroke(c, [(.5, .04), (.5, .917)], 1.41, (133, 79, 38), depth=-.00043)


def iris(h, hull):
    uv = _mapping(h, hull)
    for side in (-1., 1.):
        for u in (.064, .092):
            q = .5+(.5-u)*side
            stroke(hull, [(q, .123), (q, .897), (.5, .964)], 5.4 if u==.064 else 2.19,
                   (100, 79, 50), rough=.55, metal=.31, depth=-.00047)
        for t in locus(.09, .903, 9):
            x, y = _lid(t*side, 1.)
            endpoint = x*1.193, y+81.+69.*sin(4.3*t)**2
            line = [uv(x, y+17.), uv(x*1.14, y+64.), uv(*endpoint)]
            stroke(hull, line, 9., PITCH, depth=-.00052, smooth=9, taper=.025)
            stroke(hull, line, 4., GILT, depth=.00035, metal=.74, smooth=9, taper=.028)
        for t in locus(.19, .892, 7):
            x, y = _lid(t*side, -1.)
            q = x*.857, y-56.-112.*(1.-t)
            stroke(hull, [uv(x, y-16.), uv(*q)], 5.7, PITCH, depth=-.00049, taper=.016)
    # Age gathers in narrow tongues where rain drains down the rim.
    rng = Random(6218)
    for end in (0., 1.):
        for _ in range(68):
            u = end+(1.-2.*end)*(.033+rng.random()**2*.113)
            v = .066+rng.random()**1.3*.877
            x, y = hull.xy(u, v)
            hull.mark("blot", x=x, y=y, r=rng.uniform(.0018, .0096),
                      run=rng.uniform(1.02, 4.6), opacity=rng.uniform(.19, .49),
                      colour=(97, 63, 32), rough=.69)
    for u, v in ((.22, .58), (.049, .91), (.863, .434), (.096, .173)):
        for _ in range(7):
            x = rng.uniform(-.027, .027)
            y = rng.uniform(-.026, .026)
            a, b = hull.xy(u+x, v+y)
            hull.mark("scrape", x0=a, y0=b, x1=a+rng.uniform(.023, .074),
                      y1=b+rng.uniform(-.028, -.037), opacity=.77,
                      width=rng.uniform(.0014, .0057), colour=(127, 83, 45),
                      under=(43, 32, 25))
    _iris(h)
    _petal(h, [(0., 297., 2.), (0., 327., 14.), (0., 368., 19.), (0., 405., 31.),
               (0., 433., 36.), (0., 469., 23.), (0., 512., 0.)])
    for s in (-1., 1.):
        _petal(h, [(s*x, y, w) for x, y, w in
                   ((0., 304., 1.), (26., 332., 11.), (58., 358., 16.),
                    (93., 376., 21.), (123., 412., 18.), (141., 468., 0.))], OLD)
        _petal(h, [(s*x, y, w) for x, y, w in
                   ((0., 15., 2.), (24., -64., 18.), (67., -133., 21.),
                    (72., -183., 22.), (49., -225., 15.), (0., -251., 0.))], OLD)
    _petal(h, [(0., 18., 0.), (0., -52., 13.), (0., -128., 31.),
               (0., -174., 38.), (0., -203., 21.), (0., -224., 0.)])
    for y, r in ((-261., 12.), (-307., 8.), (-349., 6.), (-383., 4.)):
        h.bead(GOLD, _eyepoint(0., y, 3.1), (r, 1.41*r, .72*r), n=11, steps=5)


def miller(b):
    vigil.shield(b, facing=BLACK, emblem=wheel)


def cantor(b):
    vigil.shield(b, facing=LACQUER, emblem=iris)
