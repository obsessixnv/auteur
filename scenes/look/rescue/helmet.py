"""Composite whitewater helmet, soft ear covers, lamp and smoked eye shield."""
from math import cos, exp, sin, tau

from scenes.body.porter.loom import unit
from .model import mul
from .parts import Gear, X, Y, Z, shift

# Y along the crown, XZ radii, Z bias, upturn at brow.
PROFILE = [
    (1623, 110, 125, -4, 70), (1627, 114, 131, -3, 69),
    (1631, 116, 135, -2, 68), (1638, 118, 136, -1, 66),
    (1654, 119, 137, -1, 57), (1671, 119, 136, -1, 47),
    (1690, 118, 134, -2, 35), (1710, 116, 131, -2, 24),
    (1729, 113, 127, -3, 13), (1747, 106, 118, -4, 6),
    (1762, 97, 108, -5, 2), (1776, 86, 97, -5, 1),
    (1789, 71, 81, -6, 0), (1799, 54, 60, -6, 0),
    (1806, 35, 40, -7, 0), (1809, 14, 17, -7, 0)
]


def dome(a, row, offset=0):
    y, w, r, z, lift = PROFILE[row]
    x, f = sin(a), cos(a)
    up = max(0, f)**1.17
    rib = (4*exp(-((abs(x)-.54)/.11)**2)+2*exp(-((abs(x)-.83)/.095)**2))
    t = min(1., (y-1623)/90, (1810-y)/22)
    rim = max(0, 1-(y-1623)/37)*max(f, 0)**4*24
    return ((w+offset+t*rib)*x, y+lift*up+t*rib*.8+offset*max(0, (y-1720)/90),
            z+(r+offset)*f+rim)


def shell(g):
    n = 56
    rows = [[dome(tau*(i/n-.5), j) for i in range(n)] for j in range(len(PROFILE))]
    g.grid(rows, "shell", closed=True)
    g.cap((0, 1810, -7), rows[-1], "arc", False)
    inner = [dome(tau*(i/n-.5), 0, -17) for i in range(n)]
    g.grid([inner, rows[0]], "seal", closed=True)
    g.tube(rows[0], 4.2, "basalt", 8, loop=True)
    for a in (-2.84, -2.04, -1.32, -.96, .96, 1.32, 2.04, 2.84):
        p = dome(a, 4)
        w = unit((sin(a), .15, cos(a)))
        g.tube([shift(p, (w, -1)), shift(p, (w, 2.1))], 4.7, "matte", 10)
        g.tube([shift(p, (w, 2)), shift(p, (w, 2.6))], 2.9, "steel", 8, end="slot")
    # Two parallel strips of retroreflective sheeting over the crown.
    for side in (-1, 1):
        for centre, width, lo, hi in [(.73, .106, 4, 12), (2.43, .132, 3, 12)]:
            v = [[dome(side*centre+(i/4-.5)*width*2, j, 1.2) for i in range(5)]
                 for j in range(lo, hi+1)]
            g.grid(v, "silver")
        plate = [[dome(side*1.74 + (i/7-.5)*.51, j, 1.8) for i in range(8)] for j in range(5, 10)]
        g.grid(plate, "serial")
        # Graduated drainage slots are recessed into the side field.
        for k in range(4):
            a = side*(2.15+.135*k)
            vent = [[dome(a+(i/3-.5)*.080, j, 2) for i in range(4)] for j in range(3, 6)]
            g.grid(vent, "slot")
    g.grid([[dome(tau/2+(i/10-.5)*.65, j, 1.) for i in range(11)] for j in range(3, 6)], "silver")
    g.box((0, 1671, -138), (37, 59, 12), "matte", axes=(mul(X, -1), Y, mul(Z, -1)),
          radius=6, bevel=1.2, front="label")
    g.box((0, 1638, -138), (52, 18, 12), "seal", radius=4, bevel=1.7)
    for k in (-1, 1):
        wire = [dome(k*.35, j, 1.7) for j in range(8, 15)]
        g.tube(wire, 2.9, "arc", 8)
    for i in (-1, 1):
        g.tube([(i*17, 1637, -141), (i*17, 1637, -146)], 3.2, "steel", 8)


def shield(u, v, depth=0):
    a = u*1.30
    b = 1598+14*u*u+20*exp(-(u/.185)**2)
    t = 1683+6*cos(1.7*u)-6*u*u
    r = depth+5*(1-v*v)
    return ((124+r)*sin(a), (b+t)*.5+v*(t-b)*.5, 19+(139+r)*cos(a))


def goggles(g):
    boundary = [(i/14-1, -1) for i in range(28)]
    boundary += [(1, i/4-1) for i in range(8)]
    boundary += [(1-i/14, 1) for i in range(28)]
    boundary += [(-1, 1-i/4) for i in range(8)]

    def surface(u, v, w, h, depth):
        corner = max(0, (abs(v)-.68)*3.125)**2
        return shield(u*w*(1-.056*corner), v*h, depth)

    profiles = [
        (1.025, 1.20, -32), (1.052, 1.20, -12), (1.05, 1.13, 1.3),
        (1.033, 1.09, 4.5), (1.016, 1.043, 4.2), (1., 1., 1.7),
        (.985, .954, 1.8), (.98, .948, -1.)
    ]
    rings = [[surface(u, v, *p) for u, v in boundary] for p in profiles]
    for j, mat in enumerate(["seal", "matte", "basalt", "matte", "seal", "edge", "black"]):
        g.grid(rings[j:j+2], mat, closed=True)
    g.patch(lambda u, v: surface(u*2-1, v*2-1, *profiles[-1]), 28, 8, "visor")
    for side in (-1, 1):
        # Temple hinge, rubber strap, holes in the ear protector and
        # chin webbing tucked into the seal.
        axes = (mul(Z, -side), Y, mul(X, side))
        g.box((103*side, 1612, 0), (106, 107, 30), "seal", radius=38, facets=5,
              bevel=7, axes=axes, front="foam")
        g.box((115*side, 1640, 26), (58, 60, 18), "matte", radius=12, bevel=3, axes=axes)
        g.box((119*side, 1640, 58), (23, 49, 16), "basalt",
              radius=6, bevel=2, axes=axes, front="tread")
        g.tube([(121*side, 1640, 29), (128*side, 1640, 29)], 14, "matte", 16, end="coating")
        g.tube([(128*side, 1640, 29), (130*side, 1640, 29)], 7, "steel", 10, end="slot")
        g.tube([(114*side, 1599, -5), (121*side, 1599, -5)], 29, "basalt", 20, end="foam")
        g.tube([(120*side, 1599, -5), (123*side, 1599, -5)], 21, "arc", 20, end="tread")
        for i in (-1, 0, 1):
            g.box((124*side, 1599+i*8, -5), (27-abs(i)*5, 4, 3), "black",
                  axes=axes, radius=1.8, facets=1)
        g.strap([(55*side, 1539, 72), (84*side, 1546, 61),
                 (101*side, 1563, 42), (108*side, 1589, 30)], 21, 4, "web", axes[0])
        g.box((93*side, 1557, 49), (25, 16, 11), "basalt", axes=axes, radius=3, bevel=1.2)
        g.box((99*side, 1558, 49), (14, 11, 3), "red", axes=axes, radius=3, bevel=.8)


def lamp(g):
    x, y = -124, 1712
    g.box((-108, y, 10), (28, 44, 71), "seal", radius=7, bevel=3)
    g.tube([(x, y, z) for z in (-42, -37, 46, 61)], [13, 16, 16, 18], "basalt", 18)
    for z in (-38, -30, -22, 21, 27, 33):
        g.tube([(x, y, z), (x, y, z+3)], 17.5, "matte", 14)
    g.tube([(x, y, 49), (x, y, 57), (x, y, 78)], [18, 22, 22], "arc", 18)
    g.tube([(x, y, 76), (x, y, 86)], 22.8, "matte", 18)
    # Silver reflector, dark seal, small phosphor window under a glare lip.
    g.tube([(x, y, 85), (x, y, 87)], 19, "matte", 24, end="steel")
    g.tube([(x, y, 86), (x, y, 88)], 16, "steel", 24, end="lamp")
    g.tube([(x, y, 88), (x, y, 88.6)], 6, "steel", 12, end="led")
    for k in range(8):
        a = tau*k/8
        g.tube([(x+18*cos(a), y+18*sin(a), z) for z in (86.5, 87.6)], 1.45, "basalt", 6)
    g.box((x-16, y, 2), (18, 20, 6), "matte", axes=(Z, Y, mul(X, -1)), radius=5, bevel=1.4)
    g.box((x-19, y, 2), (9, 12, 3), "red", axes=(Z, Y, mul(X, -1)), radius=3, bevel=1)
    # Small side clips on the opposite side.
    for i in range(2):
        axes = (mul(Z, -1), Y, X)
        g.box((117, 1702+i*19, 34), (45, 12, 9), "matte", axes=axes, bevel=1, radius=5)
        g.box((122, 1702+i*19, 34), (26, 6, 2), "black", axes=axes, radius=2)


def make(out):
    g = Gear(1)
    shell(g)
    goggles(g)
    lamp(g)
    g.save(out, "helmet", "Moulded rescue helmet, smoked visor, drainage slots, retained lamp and ear covers")
