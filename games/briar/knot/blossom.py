"""A living sprig presents an amber bud to the palm. The family of pear
flowers is furled at rest. Each petal unfolds about its own attachment.
"""
from math import cos, sin, pi

from atelier.cut import Form, Z, add, along, dot, frame, lin, mesh, mul, pair, sub, unit
from atelier.palette import MILK, stroke
from .bench import FLOWERS, petal
from .prunings import fall
from .grain import AGED, AMBER, GOLD, SAP, SILK, VERDIGRIS, grow, welt

BLUSH = dict(SILK, colour=(223, 167, 130), bump=.000056, rough=.54, vary=.183)
BLOOM = dict(BLUSH, colour=(248, 231, 199), rough=.43, vary=.117)
CRIMSON = dict(BLUSH, colour=(151, 42, 28), bump=.000103, vary=.26)
SHELL = dict(BLUSH, colour=(94, 69, 37), rough=.71, vary=.42)
CINNAMON = (161, 67, 43)
BUTTER = (255, 224, 141)


def corolla(f, i, j):
    slot, origin, (out, side, up) = petal(i, j)
    regular = i!=0
    size = FLOWERS[i][3]*(1+.038*cos(i*27+j*7.13))
    bend = .27+.039*cos(i*7+j*31)
    # The cut edge is scalloped in the middle and curls back on one side.
    def fitted(u, t):
        x = u*2-1
        radius = .045+.235*sin(t*pi)
        across = x*(.017+.363*(.63+.55*t)*sin(t*pi)**.592)
        run = t*(1.-.081*x*x)+.023*sin(3*x+t)*t*t
        bulge = radius+(.019*sin(2*t+x*6)+.036*x-bend*x*x*.54)*sin(t*pi)
        if not regular:
            bulge += .143*(1-t*t)
        p = add(mul(up, run), add(mul(side, across+.042*t*t), mul(out, bulge)))
        return along(origin, p, size)
    g = Form(f.part, skin=slot)
    rows = [[fitted(u, t) for u in lin(7)] for t in lin(10)]
    for reverse, mat in ((False, CRIMSON if regular else BLUSH), (True, BLOOM)):
        c = g.sheet(rows, mat, flip=reverse, density=1.16 if regular else 1.77)
        x, y = c.xy(.5, .11)
        c.mark("blot", x=x, y=y, r=c.w*.47, run=1.38, opacity=.71,
               colour=CINNAMON if reverse else (91, 48, 29), hard=.28, detail=179)
        for t in (.11, .29, .49, .79, .92):
            pts = [(.5, .07), (.5*(t+.5), .43), (t, .91)]
            stroke(c, pts, .98, CINNAMON if reverse else BUTTER, taper=.011,
                   smooth=7, opacity=.35, depth=.00019)
        stroke(c, [(0, .91), (.5, .99), (1, .9)], 1.74, MILK, opacity=.43, depth=.00029, smooth=6)


def middle(f, i):
    parent, p, normal, width, _ = FLOWERS[i]
    n = unit(normal)
    g = f.turn(p, frame(n))
    if i:
        g.loft(SHELL, [(-21, 5, 5), (-9, 17, 17), (1, 21, 21), (11, 11, 11), (13, 0, 0)], 10)
    r = 11 if i else 15.1
    g.bead(AMBER, (0, 3, 0), (r, .81*r, r), 11, 6, density=1.19)
    for k in range(7):
        a = 2*pi*k/7
        x, z = sin(a), cos(a)
        h = width*(.279+.083*sin(k*7+i*19)) if i else 18.+3.*sin(k*4.)
        R = (.148 if i else .251)*width
        s = 2.8 if i else 1.51
        path = [(x*4, 4, z*4, s*.51), (x*R*.5, h*.5, z*R*.5, s*.51), (x*R, h, z*R, .49*s)]
        g.pipe(SILK, path, n=4)
        g.bead(GOLD, (x*R, h, z*R), (s*1.22, s*.77, s), n=5, steps=3)
    if i:
        for j in range(5):
            phi = 2*pi*(j+.5)/5
            out = (sin(phi), 0, cos(phi))
            side = (cos(phi), 0, -sin(phi))
            size = width*.47
            rows = []
            for t in lin(6):
                a = add(mul(out, width*(.096+.28*t)), (0, -14+t*size, 0))
                row = [along(along(a, side, (u-.5)*size*.36*sin(t*pi)**.68),
                             out, -2.7*sin(u*pi)*sin(t*pi)) for u in lin(4)]
                rows.append(row)
            for d, mat in enumerate((SHELL, AGED)):
                g.sheet(rows, mat, flip=bool(d), density=.66)


def sprig(k):
    # A vertex keeps the same location along the curved twig even if the
    # final control arrives at a different angle on the rising palm.
    joints = [k.pos[i] for i in range(7, 16)]
    spans = [(a, sub(b, a)) for a, b in zip(joints, joints[1:])]
    def skin(p):
        best = (1e20, 0, .0)
        for i, (a, d) in enumerate(spans):
            h = mesh.clamp(dot(sub(p, a), d)/dot(d, d))
            off = sub(p, along(a, d, h))
            best = min(best, (dot(off, off), i, h))
        _, i, t = best
        return pair(7+i, 8+i, t)
    g = k.form("sprig", 2, range(7, 16), skin)
    profile = (51, 42, 37, 29, 25, 19, 15, 9, 3)
    body = grow(g, [(*p, r) for p, r in zip(joints, profile)],
                784, n=20, steps=38, mat=SILK, density=1.36, guide=Z, caps="h")
    welt(g, body, 814, 11, max_radius=7.)
    # Living gold filaments thread the deadwood and hold the bud in place.
    for i in range(3):
        path = []
        for t in lin(49):
            a = (.09+.31*i+1.04*t+.077*sin(16*t))%1.
            p = g.place(body, a, t, .45)[0]
            path.append((*p, 3.8-2.1*t))
        g.pipe(GOLD if i else SAP, path, n=6, guide=Z, density=1.24)
    # New leaves spread from nodes of different ages. Keep a leaf on
    # its own pedicel when the shoot straightens for the hand.
    spurs = [
        [(-11, 44, 13, 16), (-56, 87, 31, 9), (-60, 124, 39, .63)],
        [(-24, 52, 19, 11), (-11, 91, 36, 6), (44, 129, 51, .1)],
        [(-8, 34, 11, 8), (28, 47, 19, 5), (48, 69, 32, .7)]]
    for i, controls in enumerate(spurs):
        p = add(joints[3+i], (0, 0, 9))
        branch = [(*p, 17-i*3)]+[(*add(p, v), v[3]) for v in controls]
        g.pipe(AGED, branch, n=8, steps=11)
        for t in range(2 if i==1 else 1):
            stem = add(p, controls[1-t])
            aim = [(-37, 51, 9), (68, 22, 17), (39, 12, 22)][i]
            if t:
                aim = (-47, 9, 23)
            fixed = skin(stem)
            leaf = Form(g.part, skin=lambda _, bind=fixed:bind)
            fall(leaf, stem, aim, 179+i*3+t)
    for t in (.68, .73, .756):
        g.trim(body, VERDIGRIS if t==.73 else GOLD, v=t, r=2.61, lift=1.41, n=6, samples=19)


def blossom(b):
    sprig(b)
    cups = {side:b.form(name, 2, side) for side, name in
            ((16, "seed"), (1, "early"), (2, "late"))}
    petals = b.form("petals", 2, range(17, 17+len(FLOWERS)*5))
    for i, blossom in enumerate(FLOWERS):
        middle(cups[blossom[0]], i)
        for j in range(5):
            corolla(petals, i, j)
