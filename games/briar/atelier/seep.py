"""Rain-black materials of the Lower Root and combed, wax-tipped locks."""
from math import sin, pi
from random import Random
from .cut import X, lin, along, unit, sub
from .palette import HIDE, stroke
from .vigil import ASH

RIM = (162, 107, 62)
DEW = (89, 145, 128)
SILT = dict(name="metal", tint=(168, 115, 72), rough=.33, hammer=.000147,
            coat=dict(colour=(44, 80, 72), metal=.47, rough=.42, hold=.14),
            patina=dict(amount=.69, bloom=(78, 123, 108), deep=(32, 53, 47)),
            wear=.45, scratch=.86, grime=.76)
LIP = dict(SILT, coat=dict(colour=(105, 68, 42), metal=.67, rough=.41, hold=.09),
           patina=dict(amount=.59, bloom=(61, 110, 93), deep=(51, 37, 28)),
           tint=(203, 140, 80), scratch=.73, rough=.37)
WET = dict(ASH, colour=(40, 54, 51), weft=(31, 44, 41), weave="herringbone", pitch=.00157,
           damp=dict(level=1.41, depth=.51, amount=.72, sky=.42), fuzz=.24, rough=.67,
           grime=.74, fade=.14)
SUEDE = dict(HIDE, colour=(56, 49, 39), raw=(138, 106, 71), rough=.43, wear=.57)
SKEIN = dict(name="plain", colour=(54, 38, 29), second=(36, 27, 24), rough=.32, metal=.09,
             vary=.44, bump=.000066, twist=.0081, lay=.43)
TRESSES = [SKEIN, dict(SKEIN, colour=(77, 52, 33), second=(96, 65, 36)),
           dict(SKEIN, colour=(124, 92, 56), second=(147, 104, 60)),
           dict(SKEIN, colour=(49, 43, 35), second=(64, 54, 41)),
           dict(SKEIN, colour=(184, 159, 116), second=(142, 113, 78))]
DIP = dict(name="plain", colour=(218, 183, 118), rough=.33, metal=.073, bump=.00015, vary=.63)
DROPS = [DIP, dict(DIP, colour=(178, 113, 61)), dict(DIP, colour=(234, 213, 166))]


def stain(c, n, seed, *, rain=True):
    """Traces left by water running from rivets down to the exposed edge."""
    rng = Random(seed)
    for k in range(n):
        uv = rng.uniform(.026, .974), rng.uniform(.34, 1.)
        x, y = c.xy(*uv)
        colour = rng.choice([(47, 42, 33), (28, 31, 30), (124, 73, 37), DEW])
        c.mark("blot", x=x, y=y, r=rng.uniform(.0028, .011), run=rng.uniform(.86, 2.8),
               colour=colour, rough=.61, metal=.27, h=.00015, opacity=.57)
        if rain:
            length = rng.uniform(.16, .67)
            path = [(uv[0]+rng.uniform(-.005, .005), uv[1]-t*length) for t in lin(5)]
            for w, opacity in ((rng.uniform(4.7, 11.6), .28), (rng.uniform(.68, 2.84), .54)):
                stroke(c, path, w, colour, rough=.31, metal=.29, depth=-.00016,
                       opacity=opacity, taper=.011)
    return c


def pendant(h, path, rng, width, colour, *, dipped=True, guide=X, n=5):
    """A clipped lock with a teardrop of wax, or the bare severed end."""
    wave = rng.uniform(0., 4.)
    points = []
    for j, p in enumerate(path):
        t = j/(len(path)-1)
        w = width*(1.03+.132*sin(wave+4*pi*t)-.49*t*t)
        points.append((*p, w, .71*w))
    h.pipe(TRESSES[colour], points, n=n, guide=guide, density=.57, caps="" if dipped else "h")
    if not dipped:
        return
    axis = unit(sub(path[-1], path[-2]))
    knots = [(*along(path[-1], axis, y*width), r*width)
             for y, r in ((-3.1, .41), (-1.63, .82), (-.61, 1.24), (.38, 1.11), (1.51, 0.))]
    h.pipe(rng.choice(DROPS), knots, n=n+1, guide=guide, density=.64)
