"""Pearwood cut along its fibres. The furls of the cambium flow up into
the branch tips. Narrow cracks survive as colour and relief on the maps.
"""
from math import cos, sin, tau
from random import Random

from atelier.cut import X, along, angles, arc, frame, lin, mesh, sub, unit
from atelier.palette import BRASS, FROST

PALE = dict(name="plain", colour=(204, 198, 185), rough=.69, vary=.32, bump=.00042,
            grime=.97, dirt=(61, 43, 26))
SILK = dict(PALE, colour=(226, 218, 198), rough=.53, vary=.24, bump=.00021)
AGED = dict(PALE, colour=(153, 138, 116), rough=.74, vary=.34, bump=.00052)
SAP = dict(PALE, colour=(152, 72, 39), rough=.49, vary=.41, bump=.00027)
DRY = dict(PALE, colour=(74, 47, 33), rough=.82, vary=.44)
PITCH = dict(DRY, colour=(42, 30, 25), rough=.53)
GOLD = dict(BRASS, tint=(240, 182, 91), rough=.33, film=.39, wear=.39)
VERDIGRIS = dict(BRASS, tint=(197, 139, 66), rough=.45, film=.79, wear=.71,
                 patina=dict(amount=.54, bloom=(78, 105, 78), deep=(36, 41, 31)))
IRON = dict(FROST, tint=(141, 141, 136), rough=.497, film=.76, wear=.78,
            patina=dict(amount=.46, bloom=(129, 66, 34), deep=(49, 27, 21)))
AMBER = dict(name="plain", colour=(239, 154, 52), rough=.21, metal=.33, vary=.21, bump=.00013)


def scars(c, seed, amount=1., *, wet=False, light=1.):
    """Erosion exposes a dark inner layer and lifts the pale lip next to it."""
    r = Random(48622+143*seed)
    area = c.w*c.h*amount
    count = round(area*37)
    for i in range(count):
        x, y = r.uniform(0, c.w), r.uniform(0, c.h)
        hue = r.choice([(229, 210, 178), (79, 45, 28), (122, 91, 68), (79, 78, 56)])
        size = min(c.w*.18, r.uniform(.008, .076))
        spread = r.uniform(.88, 2.71)
        c.mark("blot", x=x, y=y, r=size, run=spread, colour=hue, detail=r.uniform(35, 92),
               opacity=r.uniform(.09, .41)*light, hard=.16, h=-size*.008)
        if i%5:
            continue
        # A patch of dried lichen breaks into smaller islands at its edges.
        for _ in range(13):
            dx, dy = r.gauss(.0, size*.64), r.gauss(.0, size*spread*.46)
            radius = size*r.uniform(.055, .38)
            tint = r.choice([(125, 120, 78), (110, 108, 78), (188, 177, 115)])
            c.mark("blot", x=x+dx, y=y+dy, r=radius, run=r.uniform(.6, 1.2), colour=tint,
                   detail=187, hard=.63, opacity=.57*light, rough=.87, h=.00062)

    # The long axes of the cracks follow V on the bent surface.
    length = max(.032, min(c.h*.419, .381))
    for k in range(round(228*area)+1):
        reach = length*r.uniform(.087, 1.)**1.18
        width = r.uniform(.0018, .0096)*(.35+reach*2.7)
        x, y = r.random()*c.w, r.uniform(-.079*c.h, c.h)
        pts = [(x, y)]
        spread = reach*(.031+r.random()*.032)
        lean = r.uniform(-.11, .11)
        for t in lin(6)[1:]:
            x += r.uniform(-spread, spread)*.44+lean*reach*.17
            pts.append((x, y+t*reach))
        shade = r.uniform(.17, .72)*light
        if width > .0042:
            c.mark("line", pts=pts, width=width*3.1, colour=(99, 60, 33),
                   opacity=shade*.72, taper=.028, depth=-.00043)
            lip = [(x-width*.92, y) for x, y in pts]
            c.mark("line", pts=lip, width=width*.81, colour=(246, 222, 178),
                   opacity=shade*.72, depth=.00092, taper=.019)
        c.mark("line", pts=pts, width=width, colour=(48, 30, 19), opacity=shade, taper=.014,
               depth=-width*.34, shade=.46*light, rough=.82)
        if k%5==1:
            a = pts[2]
            side = [a, (a[0]+width*2.5, a[1]+.011), (a[0]+width*3.2, a[1]+.029)]
            c.mark("line", pts=side, width=width*.41, colour=(58, 38, 21),
                   opacity=.51*light, depth=-width*.17, taper=.003)
    # Long parallel lines in the outer bark are less broken than the
    # erosion cracks. Lay a fine shadow beside each pale ridge.
    if min(c.w, c.h)>.053:
        for i in range(round(95*c.w*amount)):
            x = c.w*r.random()
            y = r.uniform(-.27, .87)*c.h
            length = min(c.h-y, r.uniform(.22, 1.42))
            width = r.uniform(.0019, .0057)
            offset = r.uniform(-.029, .026)*max(.31, c.w)
            key = r.uniform(0., tau)
            path = []
            for t in lin(9):
                bend = sin(6*t+key)*.0057+sin(11*t+key)*.0031
                path.append((x+offset*t+bend, y+t*length))
            c.mark("line", pts=path, width=width, colour=(65, 44, 31), opacity=.39*light,
                   depth=-.00086, shade=.17, rough=.79, taper=.043)
            c.mark("line", pts=[(a+width*1.17, b) for a, b in path], width=width*.84,
                   colour=(237, 223, 187), opacity=.26*light, depth=.00063, taper=.061)
    if wet:
        for i in range(round(c.w*140)):
            x, y = r.random()*c.w, r.random()*.124
            c.mark("blot", x=x, y=y, r=r.uniform(.019, .147), colour=(69, 58, 45),
                   run=r.uniform(.83, 2.13), opacity=.26, rough=.62, detail=57, hard=.17)
    return c


def grow(form, path, seed, *, n=14, steps=17, mat=PALE, density=.8, twist=1., caps="", wet=False,
         grain=1., crag=1., guide=X):
    """A gnarl with axial fluting. The transported frame gives clean seams
    even where a branch curves right round and returns toward its stem.
    """
    rings = arc(path, steps)
    phase = seed*1.521
    rows = []
    ridges = max(3, min(11, n//4))
    for i, k in enumerate(rings):
        t = i/(steps-1)
        p = k[:3]
        tangent = unit(sub(rings[min(steps-1, i+1)], rings[max(i-1, 0)]))
        u, _, v = frame(tangent, guide)
        guide = u
        s = twist*(.41*t+.095*sin(t*8+phase)+.051*sin(17*t-phase))
        u, _, v = frame(tangent, along(u, v, s))
        radius = max(0, k[3])
        depth = max(0, k[4]) if len(k)>4 else radius
        row = []
        for a in angles(n):
            key = a+.061*cos(4*a+phase+t*4)+.04*sin(8*t+a*3)
            crease = sin(key*ridges+phase+.62*sin(t*9))
            d = crag*(.087*sin(3*a+phase+t*5)+.043*sin(5*a-phase+7*t))
            d += crag*(.081*crease-.068*max(.0, .35-crease)**2+.03*sin(a*13+t*19))
            row.append(along(along(p, u, (1+d)*radius*sin(a)), v, -(1+d)*depth*cos(a)))
        rows.append(row)
    c = form.sheet(rows, mat, flip=True, wrap=True, caps=caps, density=density)
    return scars(c, seed, grain, wet=wet) if grain else c


def welt(form, c, seed, count, *, max_radius=16., lo=.012, hi=.985):
    """Long peeling seams sit just proud of the bark. Some expose old resin."""
    r = Random(21412+seed)
    for i in range(count):
        radius = max_radius*r.uniform(.34, 1.)
        start = (i+r.uniform(.21, .79))/count
        v0 = r.uniform(lo, hi-.21)
        length = min(hi-v0, r.uniform(.11, .75))
        lean = r.uniform(-.041, .041)
        path = []
        for t in lin(11):
            a = mesh.clamp(start+lean*(t-.5)+.0074*sin(t*6+seed))
            v = v0+length*t
            w = radius*max(.016, sin(t*tau/2))**.61
            p = form.place(c, a, v, (-.91 if t in (0., 1.) else -.19)*radius)[0]
            path.append((*p, w))
        form.pipe(r.choice([AGED, SILK, AGED, DRY, SAP if seed%3==0 else PALE]), path,
                  n=6, density=.76)
