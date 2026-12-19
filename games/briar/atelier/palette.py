"""The Grafter's finishes. Values for the engine's metric surface baker."""
from math import sin, pi
from .cut import arc, lin

GILT = (217, 171, 96)
WHEAT = (184, 141, 78)
MILK = (238, 219, 171)
EDGE = (166, 172, 173)
SLATE = (65, 69, 76)
INK = (33, 25, 23)
RUST = dict(amount=.31, bloom=(120, 63, 35), deep=(53, 32, 27))

# Reflections on an exposed edge and in the hollows of the bluing differ.
BLUE = dict(name="metal", tint=(169, 172, 174), rough=.36, hammer=.000125,
            coat=dict(colour=(72, 74, 81), metal=.69, rough=.395, hold=.115),
            patina=RUST, grime=.72, wear=.43, scratch=.86)
SABLE = dict(BLUE, coat=dict(colour=(48, 47, 53), metal=.67, rough=.45, hold=.21),
             wear=.29, scratch=.65)
FROST = dict(name="metal", tint=(180, 183, 183), filmColour=(75, 76, 80),
             rough=.33, film=.45, wear=.5, scratch=.8, patina=dict(RUST, amount=.2))
HONE = dict(FROST, tint=(221, 222, 217), rough=.24, hammer=.000023, film=.16)
BRASS = dict(name="metal", tint=(211, 166, 94), filmColour=(95, 55, 24),
             rough=.41, wear=.55, film=.65, patina=dict(amount=.33, bloom=(69, 96, 83), deep=(53, 41, 28)))
OLD = dict(BRASS, tint=(172, 119, 62), rough=.44, film=.72)
VOID = dict(name="plain", colour=(12, 9, 9), rough=.85)
GARNET = dict(name="plain", colour=(129, 25, 17), rough=.18, metal=.26, vary=.6)
RUSSET = dict(name="leather", colour=(106, 65, 41), raw=(158, 113, 70), rough=.47, wear=.46)
HIDE = dict(RUSSET, colour=(61, 43, 35), raw=(116, 87, 67), rough=.5, wear=.37)
GLOVE = dict(HIDE, colour=(41, 32, 30), raw=(82, 59, 49), rough=.62)
SOLE = dict(HIDE, colour=(44, 37, 32), raw=(78, 64, 49), rough=.78, wear=.72)
CORD = dict(name="plain", colour=(114, 78, 48), second=(79, 46, 27), twist=.004, lay=.37)
WIRE = dict(name="mail", tint=(116, 117, 118), pitch=.0096, under=(27, 21, 21), rough=.41, patina=RUST)
CINDER = dict(name="quilt", channel=.027, colour=(57, 48, 47), thread=(103, 80, 68),
              puff=.0026, fade=.08, weave="twill", rough=.87)
WINE = dict(name="cloth", colour=(124, 26, 24), weft=(86, 20, 23),
            weave="herringbone", relief=.74, wrinkle=.82, fade=.13, fuzz=.46, grime=.47,
            damp=dict(level=.58, depth=.27, amount=.71, sky=.3),
            mud=dict(level=.52, depth=.3, amount=.82, colour=(57, 37, 29)))
MADDER = dict(WINE, colour=(126, 40, 29), weft=(107, 42, 37), fade=.17, grime=.63)
LINING = dict(WINE, colour=(60, 16, 23), weft=(51, 19, 20), fade=.09)


def stroke(c, pts, width, colour=None, *, smooth=0, **kw):
    path = arc(pts, smooth) if smooth else pts
    return c.mark("line", pts=[c.xy(x, y) for x, y in path], width=.001*width, colour=colour, **kw)


def dash(c, side="v", inset=4., pitch=5., colour=(186, 142, 90), width=.85):
    for sign in (-1, 1):
        a = .5+sign*(.5-.001*inset/(c.h if side == "v" else c.w))
        path = ((0., a), (1., a)) if side == "v" else ((a, 0.), (a, 1.))
        stroke(c, path, width, colour, dash=.001*pitch, proud=.00032)
    return c


def nail(c, u, v, r=3., colour=WHEAT, **kw):
    x, y = c.xy(u, v)
    return c.mark("rivet", x=x, y=y, r=r*.001, colour=colour, **kw)


def score(c, a, b, w=1.25, colour=EDGE, depth=.36):
    x, y = c.xy(*a)
    end, top = c.xy(*b)
    return c.mark("cut", x0=x, y0=y, x1=end, y1=top, width=w*.001, depth=depth*.001,
                  colour=colour, metal=.86, rough=.3)


def filets(c, *, border="v0", count=0, tint=WHEAT, width=1.65):
    """Twin chasing with a line of rivets at the third pass."""
    reverse = border.endswith("1")
    def uv(t, mm):
        d = .001*mm / (c.w if border.startswith("u") else c.h)
        if reverse:
            d = 1-d
        return (d, t) if border.startswith("u") else (t, d)
    for distance, w, colour in [(4., width, tint), (8., width*.65, INK)]:
        stroke(c, [uv(0, distance), uv(1, distance)], w, colour,
               metal=.77, rough=.4, depth=-.00022, shade=.21)
    for k in range(count):
        nail(c, *uv((k+.5)/count, 14), 3.35, tint)
    return c


def leaf(start, tip, breadth, bow=.12):
    """Pear leaf perimeter and midrib on a tangent plane, in the caller's units."""
    x, y = start
    dx, dy = tip[0]-x, tip[1]-y
    length = max(1e-8, (dx*dx+dy*dy)**.5)
    def pt(t, side):
        w = (bow+side*.5)*breadth*sin(t*pi)**(.66 if side else 1)*(1.37-.78*t)
        return x+t*dx-w*dy/length, y+t*dy+w*dx/length
    ts = lin(12)
    return [pt(t, 1) for t in ts]+[pt(t, -1) for t in reversed(ts[1:-1])], [pt(t, 0) for t in ts]


def chase(c, start, tip, breadth=13., tint=GILT):
    border, rib = leaf(c.xy(*start), c.xy(*tip), breadth*.001)
    c.mark("line", pts=border+[border[0]], width=.00135, colour=tint, rough=.39,
           metal=.83, depth=-.00022, shade=.18)
    c.mark("line", pts=rib, width=.00085, colour=tint, rough=.43, depth=-.00028, taper=.006)

def battle_wear(b):
    """The exposed ends of plates scar first. Dirt adheres to cloth, dark
    iron and wet leather at different heights along the shins."""
    from random import Random
    for slot, p in b.rigid.items():
        rng = Random(3783+slot)
        done = set()
        for _, _, c, *_ in p.verts:
            if c in done:
                continue
            done.add(c)
            if min(c.w, c.h) < .024 or c.w*c.h < .003:
                continue
            if c.material["name"] == "metal" and ("v0" in c.free or "v1" in c.free):
                upper = "v0" not in c.free
                for _ in range(max(1, round(7*c.w))):
                    base = rng.uniform(.03, .97)*c.w
                    for i in range(7):
                        x = base + rng.uniform(-.021, .023)
                        y = rng.uniform(.001, .014)
                        up = rng.uniform(.001, .017)
                        slope = rng.uniform(-.016, .009)
                        if upper:
                            y, up = c.h-y, -up
                        if i < 3:
                            c.mark("cut", x0=x, y0=y, x1=x+slope, y1=y+up,
                                   width=rng.uniform(.00046, .0021), depth=.00046,
                                   colour=EDGE, rough=.42, metal=.79)
                        else:
                            c.mark("blot", x=x, y=y, r=rng.uniform(.001, .006),
                                   run=rng.uniform(.47, 1.66), colour=(101, 51, 27),
                                   opacity=.49, rough=.76, metal=.21, h=.000043)
            if slot in (11, 12, 14, 15) and c.material["name"] in ("metal", "leather"):
                bottom = min(point[1] for point in c.points)
                spread = .91 if bottom < .076 else .68 if bottom < .198 else .33
                for _ in range(round(4800*c.w*c.h*spread)):
                    c.mark("blot", x=rng.random()*c.w, y=rng.random()**1.7*c.h,
                           r=rng.uniform(.00065, .0063), run=rng.uniform(.48, 1.9),
                           colour=rng.choice(((73, 51, 37), (114, 92, 68), (47, 35, 27))),
                           opacity=.68, rough=.86, metal=.03, h=.0001)
