"""Hanging gonfalons. Both cuts have real holes, split tails and pulled yarn."""
from collections import Counter
from math import cos, pi, sin
from random import Random

from atelier.cut import Z, add, along, cross, lerp, lin, mix, mul, smooth, sub, unit
from atelier.palette import stroke

from .staff import LOOPS, THONG


RED = dict(name="cloth", colour=(148, 29, 32), weft=(102, 14, 21), weave="twill",
           rough=.847, fade=.21, relief=.93, wrinkle=.82, fuzz=.61, grime=.71,
           damp=dict(level=.971, depth=.58, amount=.72, sky=.32, rough=.636),
           mud=dict(level=.53, depth=.237, amount=.44, colour=(73, 43, 35)))
VENETIAN = dict(RED, colour=(119, 26, 29), weft=(79, 14, 18), fade=.39)
SABLE = dict(RED, colour=(31, 26, 32), weft=(44, 32, 34), weave="basket", fade=.27)
RED_LINE = dict(name="plain", colour=(116, 22, 23), second=(82, 16, 23), rough=.81,
                twist=.0093, lay=.37)
ROPE = dict(name="plain", colour=(159, 113, 56), second=(88, 52, 29), rough=.54, metal=.41,
            twist=.0081, lay=.37)
LINT = dict(ROPE, colour=(184, 137, 83), second=(101, 57, 42), metal=.13, rough=.68)


def snag(u, center, width, power=.88):
    return max(0., 1-abs(u-center)/width)**power


def pattern(torn):
    # Dimension the field from the crossbar down. The device above the
    # swallowtail stays square to the weave even where a long tear divides it.
    def point(u, v):
        rag = 36*sin(115*u+.72)+11*sin(42*u)+22*sin(91*u)
        if torn:
            notch = (476*snag(u, .159, .051) + 531*snag(u, .5, .164) +
                     282*snag(u, .7727, .044) + 163*snag(u, .864, .105))
            low = 461 + rag + 98*cos(5.5*pi*u+.56) + notch
        else:
            notch = (302*snag(u, .205, .056) + 198*snag(u, .7727, .047))
            low = 399 + rag*.71 + 234*(abs(2*u-1)**.75) + notch
        y = 418 + (3220-418)*v + (low-418)*max(0., 1-v/.41)
        y -= (8+8*cos(13*pi*u))*smooth(v, .84, 1)
        v = (y-418)/2802
        t = 1-v
        wave = sin(8*pi*u+2.36*v+.367*torn)
        under = cos(15*pi*u-5.31*v+.76*torn)
        wind = sin(4*pi*u+6.72*v+.49*torn)
        high = smooth(t, 0, .23)
        # Loose wool is pulled in between the tab positions at the bar.
        y += (8*wave+14*wind)*high
        x = mix(220, 1740, u)
        x += high * (7*wind + 9*sin(5.1*v+.49) + 15*(.5-u))
        x += t*t * (9*under + 54*sin(4.16*v+.78*torn))
        z = high*((38+31*t)*wave + 15*under + (24+22*t)*wind)
        z += 41*t*t*cos(3*u+6.87*v+.17*torn)
        return x, y, z
    return point


def tatter(f, c, torn):
    """Cut out slivers of the sheet on existing edges, on both faces."""
    w, h = c.cols, c.rows
    breaches = [(0, 7, .9, 2.71, .21), (43, 19, .9, 1.77, -.32),
                (25, 4, .77, 2.7, -.38), (3, 10, .621, 1.48, .47)]
    if torn:
        breaches += [(8, 8, 1.2, 4.1, -.41), (40, 4, 1.7, 2.71, .45),
                     (43, 12, 1.3, 2.88, -.47), (2, 25, .75, 2.77, .39),
                     (0, 16, 1.6, 2.14, -.44), (28, 12, .72, 1.82, .31),
                     (18, 30, .71, 2.77, .31)]
    def hole(tri):
        x = sum(k%w for k in tri)/3-.5
        y = sum((k%(w*h))//w for k in tri)/3-.5
        for a, b, rx, ry, slant in breaches:
            if ((x-a-(y-b)*slant)/rx)**2+((y-b)/ry)**2 < 1:
                return True
        return False

    f.part.tris = [t for t in f.part.tris if not hole(t)]
    unravel(f, c, torn)
    for a, b, rx, ry, slant in breaches:
        u0, v0 = (a+.5)/44, (b+.5)/42
        # A desaturated halo follows the broken weft.
        for k in range(7):
            t = (k-3)/3
            x, y = c.xy(u0+t*slant*ry/44, v0+t*ry/42)
            c.mark("blot", x=x, y=y, r=.049*rx, run=1.48, hard=.09, detail=98,
                   colour=(53, 26, 23), rough=.924, opacity=.43)
    # The importer requires every vertex to be referenced.
    used = sorted({i for tri in f.part.tris for i in tri})
    index = {k: i for i, k in enumerate(used)}
    f.part.verts = [f.part.verts[k] for k in used]
    f.part.tris = [tuple(index[k] for k in tri) for tri in f.part.tris]


def unravel(f, c, torn):
    """Find actual cut edges and bind the ends of yarn to their two vertices."""
    thread = dict(RED_LINE, colour=(113, 56, 38), second=(72, 39, 29))
    rng = Random(15802+torn)
    front = f.part.tris[:len(f.part.tris)//2]
    edges = [(a, b) for i, j, k in front for a, b in ((i, j), (j, k), (k, i))]
    use = Counter(tuple(sorted(edge)) for edge in edges)
    for a, b in edges:
        if use[tuple(sorted((a, b)))] > 1:
            continue
        pa, na, _, u, v, _ = f.part.verts[a]
        pb, nb, _, r, s, _ = f.part.verts[b]
        if (u == r and u in (0., 1.)) or (v == s and v in (0., 1.)):
            continue
        p, q = mul(pa, 1000), mul(pb, 1000)
        normal = unit(add(na, nb), Z)
        across = unit(cross(sub(q, p), normal))
        centre = lerp(p, q, rng.uniform(.26, .79))
        centre = along(along(centre, across, rng.uniform(1, 9)), normal, rng.uniform(-5, 6))
        radius = rng.uniform(1.43, 3.67)
        f.pipe(thread, [(*p, radius), (*centre, radius*1.63), (*q, radius)],
               n=4, guide=normal, density=.57)
        if rng.random()<.214:
            fork = along(centre, across, rng.uniform(5, 18))
            drift = (rng.uniform(-13, 14), rng.uniform(-61, -31), rng.uniform(-23, 24))
            tip = add(fork, drift)
            f.pipe(rng.choice((LINT, RED_LINE)), [(*centre, 2.4), (*lerp(fork, tip, .37), 1.94),
                                                  (*tip, .74)], n=4, density=.56)
        stroke(c, [(u, v), (r, s)], 8.6, (87, 52, 33), depth=-.00043, opacity=.659)


def binding(f, c, torn):
    # Loosen the warp close to the torn edge. Conical ends thin into the air.
    rng = Random(783 + torn)
    for k in range(33 if torn else 21):
        u = rng.uniform(.002, .997)
        p, normal = f.place(c, u, 0)
        length = rng.uniform(27, 128 if torn else 86)
        drift = rng.uniform(-12, 28)
        a = along(add(p, (drift*.41, -length*.54, 2)), normal, 4)
        end = add(p, (drift, -length, 13))
        f.pipe(rng.choice((LINT, RED_LINE, RED_LINE)),
               [(*p, 3.2), (*a, 2.7), (*end, .67)], n=4, caps="h")
    for i, t in enumerate(LOOPS):
        # A reinforced patch traps each tab at the upper edge.
        p, normal = f.place(c, t, 1)
        x = mix(220, 1740, t)
        f.loft(THONG, [(3176, 25, 9, x), (3185, 28, 16, x),
                       (3213, 27, 22, x), (3221, 24, 21, x)], 8, power=.71)
    for side in (-1, 1):
        u = .019 if side<0 else .981
        spans = [(.012, .089), (.237, .322), (.453, .981)] if side<0 else (
            [(.19, .224), (.4, .413), (.566, .982)] if torn else [(.03, .391), (.541, .976)])
        for a, b in spans:
            if b-a < .018:
                continue
            f.trim(c, ROPE, u=u, r=6.9, n=5, interval=(a, b), lift=.52,
                   samples=3+int(37*(b-a)), caps="lh")
    if torn:
        # Loose remnant of the gilt piping, held at one end.
        p, _ = f.place(c, .98, .562)
        f.pipe(ROPE, [(*p, 6), (*add(p, (36, -106, 16)), 5),
                      (*add(p, (45, -197, 8)), 4.7),
                      (*add(p, (52, -238, 29)), .97)], n=5, caps="h")


def dress(f, torn):
    pt = pattern(torn)
    rows = [[pt(u, v) for u in lin(45)] for v in lin(43)]
    cloth = VENETIAN if torn else RED
    c = f.sheet(rows, cloth, free="u0 u1 v0 v1")
    f.sheet(rows, cloth, chart=c, flip=True)
    # Use the woven coordinates on both faces. A diagonal cut across the
    # weft changes the silhouette without pulling the arms out of shape.
    c.us, c.vs = lin(c.cols), lin(c.rows)
    c.w, c.h = 1.76, 2.82
    f.part.verts = [(p, n, chart, c.us[i%c.cols], c.vs[i//c.cols%c.rows], weight)
                    for i, (p, n, chart, u, v, weight) in enumerate(f.part.verts)]
    c.zone(SABLE, v0=.919, h=.0018)
    c.zone(SABLE, u1=.075, h=.0012)
    c.zone(SABLE, u0=.925, h=.0012)
    tatter(f, c, torn)
    binding(f, c, torn)
    from .arms import embroider
    embroider(c, torn)
