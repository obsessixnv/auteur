"""Ilex arms. Three pears held in a lancet of black wool by aged gold vines."""
from random import Random

from atelier.cut import arc
from atelier.palette import leaf, stroke


IVORY = (245, 220, 168)
SILK = (234, 188, 123)
GILT = (210, 149, 62)
OCHRE = (171, 105, 46)
DARK = (63, 24, 21)
BLACK = (21, 19, 28)
RUSSET = (104, 35, 18)


def work(c, pts, colour, *, width=None, angle=.5, wear=.28):
    """Couching. The wrapped gilt catches light where silk would stay dull."""
    wool = colour in (IVORY, SILK)
    kw = dict(pts=pts, colour=colour, silk=(175, 109, 53) if wool else DARK,
              dull=(151, 110, 67) if wool else (83, 54, 29),
              pitch=.0037, tie=.0087, h=.00127, tied=.47 if wool else .76,
              wear=wear, angle=angle, metal=.09 if wool else .57,
              rough=.628 if wool else .453, tarnish=.14 if wool else .29)
    if width:
        kw["width"] = width
    c.mark("stitch", **kw)


def chain(c, pts, width, colour=GILT, *, steps=0, wear=.28):
    path = arc(pts, steps) if steps else pts
    coords = [c.xy(u, v) for u, v in path]
    for k in range(0, len(coords)-1, 4):
        work(c, coords[k:k+5], colour, width=width*.001, wear=wear)


def sprout(c, start, end, size, colour, bend=.15):
    points, rib = leaf(c.xy(*start), c.xy(*end), size*.001, bow=bend)
    work(c, points, colour, angle=.95 if bend>0 else -.54)
    c.mark("line", pts=rib, width=.0047, colour=RUSSET,
           taper=.014, opacity=.84, depth=-.00043)


def field(c):
    # The point below the fruit repeats the shield borne by the guards.
    half = [(.5, .902), (.677, .824), (.801, .731), (.852, .633), (.845, .526),
            (.785, .423), (.65, .347), (.5, .274)]
    outline = [*half, *((1-u, v) for u, v in reversed(half[1:-1]))]
    c.mark("poly", pts=[c.xy(u, v) for u, v in outline], colour=BLACK,
           opacity=.883, rough=.791, h=.0005, metal=.01)
    for s in (-1, 1):
        outside = [(.5+(u-.5)*s, v) for u, v in half]
        stroke(c, outside, 33, DARK, depth=-.00126, opacity=.67, shade=.18)
        chain(c, outside, 18.7, wear=.36)
        plait = [(.5+(u-.5)*.906, .59+(v-.59)*.91) for u, v in outside]
        chain(c, plait, 6.7, SILK, wear=.39)
        for k in range(1, len(half)-1):
            u, v = outside[k]
            lozenge(c, u, v, .0167, .0127, GILT)
        # Thin ascending branch to the sides of the arch.
        bough = [(.5, .23), (.5+s*.147, .311), (.5+s*.292, .361),
                 (.5+s*.372, .441), (.5+s*.404, .568)]
        chain(c, bough, 17.4, OCHRE, steps=17)
        for u, v, dx, dy, size in [(.092, .285, .157, -.041, 72),
                                   (.196, .327, .145, -.026, 66),
                                   (.292, .364, .096, -.027, 47),
                                   (.371, .438, .017, -.081, 33)]:
            sprout(c, (.5+s*u, v), (.5+s*(u+dx), v+dy), size, GILT, .146*s)


def pear(c, u, v, w, h, tilt):
    def xy(x, y):
        return c.xy(u+x*w+y*tilt, v+y*h)
    contours = [(-.09, -.84), (-.54, -.84), (-.89, -.61), (-1, -.28),
                (-.88, .019), (-.62, .398), (-.48, .731), (-.27, .972),
                (.03, 1.), (.34, .943), (.53, .714), (.64, .377),
                (.87, .04), (1., -.346), (.91, -.637), (.637, -.82), (.281, -.891)]
    shape = [xy(x, y) for x, y in contours]
    closed = shape + [shape[0]]
    c.mark("line", pts=closed, colour=RUSSET, width=.032, depth=.00053, opacity=.68)
    work(c, shape, IVORY, wear=.157, angle=.27+17*tilt)
    work(c, closed, GILT, width=.0124, wear=.202)
    # A lunule at one edge suggests the volume of the fruit at close range.
    pale = [xy(x, y) for x, y in [(-.79, -.44), (-.76, -.132), (-.46, .347),
                                 (-.58, -.143), (-.547, -.479)]]
    c.mark("poly", pts=pale, colour=(255, 242, 206), h=.00047, rough=.577, opacity=.69)
    shadow = [xy(x, y) for x, y in [(.54, .323), (.86, -.233), (.81, -.531),
                                   (.59, -.711), (.13, -.81), (.48, -.571),
                                   (.64, -.288)]]
    work(c, shadow, OCHRE, wear=.291, angle=-.31)
    for s in (-1, 1):
        c.mark("line", pts=[xy(0, -.862), xy(.193*s, -.931)], colour=OCHRE,
               width=.0096, depth=.00056, taper=.011)


def device(c):
    chain(c, [(.458, .781), (.504, .762), (.49, .702)], 19, GILT, steps=8)
    sprout(c, (.495, .761), (.393, .783), 57, SILK)
    sprout(c, (.494, .763), (.593, .812), 53, GILT, -.18)
    pear(c, .5, .639, .109, .081, -.009)
    for s in (-1, 1):
        u = .5+s*.153
        chain(c, [(u, .539), (u+s*.014, .609), (u-s*.041, .638)], 17, GILT, steps=9)
        sprout(c, (u+.014*s, .594), (u+s*.117, .67), 68, GILT, .16*s)
        sprout(c, (u+.011*s, .578), (u+s*.123, .597), 61, SILK, -.156*s)
        sprout(c, (u-.031*s, .574), (.5+s*.072, .539), 39, OCHRE, .105*s)
        pear(c, u, .484, .103, .077, s*.014)
    # The same three-leaf mark as the arch and the pommel seal.
    chain(c, [(.5, .301), (.5, .448)], 11.6)
    sprout(c, (.5, .384), (.5, .508), 81, IVORY, 0)
    for s in (-1, 1):
        sprout(c, (.5, .359), (.5+s*.107, .394), 60, GILT, -.13*s)
    for y, h in ((.233, .023), (.183, .016), (.147, .008)):
        lozenge(c, .5, y, h*1.67, h, GILT)


def lozenge(c, x, y, w, h, colour):
    work(c, [c.xy(x+dx, y+dy) for dx, dy in [(0, -h), (w, 0), (0, h), (-w, 0)]],
         colour, wear=.21)


def hem(c):
    for u in (.026, .974):
        stroke(c, [(u, .008), (u, .986)], 4.93, GILT, dash=.014, proud=.0006)
        inner = .5+(u-.5)*.904
        chain(c, [(inner, .016), (inner, .979)], 8.73, GILT, wear=.44)
        for i in range(11):
            v = .083 + i*.073
            lozenge(c, .5+(u-.5)*.957, v, .0129, .0177, SILK)
    chain(c, [(.038, .921), (.962, .921)], 18.2)
    chain(c, [(.028, .948), (.972, .948)], 5.3, OCHRE, wear=.38)
    stroke(c, [(.026, .906), (.974, .906)], 3.86, SILK, dash=.0145, proud=.00043)
    for side in (-1, 1):
        s = side
        chain(c, [(.49, .901), (.5+.132*s, .862), (.5+.347*s, .742),
                  (.5+.395*s, .691)], 11.6, OCHRE, steps=14)
        for j in range(3):
            u = .5+(.12+.083*j)*s
            v = .873-.051*j
            sprout(c, (u, v), (u+.091*s, v+.026), 52, GILT, -.21*s)


def distress(c, torn):
    rng = Random(99174 + torn)
    for i in range(178 if torn else 132):
        u = rng.random()
        v = (rng.random()**1.87 if i%4 else rng.random())
        x, y = c.xy(u, v)
        damp = 1-v
        c.mark("blot", x=x, y=y, r=rng.uniform(.003, .03), run=rng.uniform(.57, 4.1),
               colour=rng.choice(((66, 29, 21), (77, 42, 27), (178, 93, 53), BLACK)),
               h=-.0001, detail=144, rough=.844, metal=.04, opacity=.24+.36*damp)
    for u in (.042, .194, .348, .5, .652, .806, .958):
        for j in range(4):
            x, y = c.xy(u+rng.uniform(-.021, .021), .978-rng.random()*.056)
            c.mark("blot", x=x, y=y, r=.027, run=5.1, colour=BLACK, detail=73,
                   hard=.11, rough=.66, metal=.07, opacity=.36)
    # Sun reaches the ridges first. Loose threads come away in groups.
    for j in range(23):
        u, v = rng.random(), rng.random()**2*.51
        for i in range(rng.randint(2, 6)):
            x, y = c.xy(u+.013*rng.random(), v+.016*rng.random())
            c.mark("line", pts=[(x, y), (x+.0063, y+rng.uniform(.014, .071))],
                   colour=(206, 149, 91), width=.0031, depth=-.00057, opacity=.58)


def embroider(c, torn):
    hem(c)
    field(c)
    device(c)
    distress(c, torn)
