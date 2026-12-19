"""Pigment, heat scars and the traces left at the edge of a hot mould."""
from math import cos, sin, pi
from random import Random

from atelier.cut import lin, mesh, sub


def wax(rgb, rough=.42, *, uneven=.23, bump=.000072, grime=.76):
    return dict(name="plain", colour=rgb, rough=rough, vary=uneven, bump=bump, grime=grime,
                dirt=(83, 48, 23))


SKIN = wax((224, 187, 127), .36, bump=.000045)
CREAM = wax((238, 209, 157), .37, bump=.00005)
TALLOW = wax((219, 180, 119), .445)
DARK = wax((160, 112, 62), .55)
AGED = wax((178, 126, 67), .47)
THICK = wax((215, 164, 83), .41, uneven=.33, bump=.000095)
HONEY = wax((244, 191, 101), .25, bump=.00003)
WET = wax((248, 216, 151), .21, bump=.000017)
LIP = wax((178, 116, 67), .39, bump=.000035)
OCHRE = wax((118, 71, 33), .55)
CRUST = wax((89, 46, 26), .52, uneven=.47)
SMOKE = wax((57, 34, 24), .73, uneven=.39)
SUNK = wax((34, 19, 17), .84)
THREAD = dict(name="metal", tint=(247, 185, 87), rough=.28, wear=.81, grime=.27, hammer=.00003)
BRASS = dict(name="metal", tint=(207, 151, 68), rough=.39, wear=.73, film=.74,
             patina=dict(bloom=(79, 104, 78), deep=(50, 59, 49), amount=.48))
IRON = dict(name="metal", tint=(146, 133, 111), rough=.47, wear=.39,
            coat=dict(colour=(66, 49, 39), hold=.12, rough=.51))


def run(chart, pts, width, colour, *, depth=0, opacity=.77, **options):
    chart.mark("line", pts=pts, colour=colour, width=width, depth=depth, opacity=opacity, **options)


def aged(chart, seed, *, density=1., strength=1., scorched=False):
    """Ripples, streaked soot and trapped bubbles. Very small pieces have
    less room for long cracks but retain the same physical grain.
    """
    r = Random(5411+seed*479)
    w, h = chart.w, chart.h
    area = w*h*density
    for _ in range(round(153*area)):
        size = min(.029, w*.09, h*.07)*r.uniform(.13, 1)
        if size < .001:
            continue
        x, y = r.random()*w, r.random()*h
        tint = r.choice([(153, 85, 24), (253, 226, 146), (161, 98, 36), (129, 83, 38)])
        chart.mark("blot", x=x, y=y, r=size, run=r.uniform(.71, 3.8), colour=tint, hard=.09,
                   opacity=r.uniform(.08, .27)*strength, rough=r.uniform(.27, .61),
                   detail=r.uniform(53, 117), h=r.uniform(-.00016, .0003))
    for _ in range(round(320*area)):
        # Tiny cups left by gas. Pin holes often follow a much larger bubble.
        x, y = r.random()*w, r.random()*h
        size = r.uniform(.00049, .00291)
        for k in range(r.choice((1, 1, 1, 2, 4))):
            a, b = x+k*.0015, y+k*r.uniform(.0018, .0057)
            chart.mark("dent", x=a, y=b, r=size, depth=size*.31*strength)
            chart.mark("blot", x=a, y=b, r=size*.81, colour=(103, 56, 23),
                       opacity=r.uniform(.18, .4)*strength, hard=.26)
            size *= .75
    for _ in range(round(53*area)):
        x, y = r.random()*w, r.random()*h
        size = r.uniform(.004, .023)
        path = [(x+r.uniform(-.004, .004)*k/5, y-size*k) for k in range(6)]
        run(chart, path, r.uniform(.0015, .006), (241, 212, 139), opacity=.28*strength,
            rough=.34, depth=r.uniform(.00017, .00061), taper=.014)
    for _ in range(round(10*area)):
        length = r.uniform(.013, .147)
        x, y = r.random()*w, r.random()*h
        a = r.uniform(0, 2*pi)
        pts = [(x, y)]
        for k in range(8):
            b = a+r.uniform(-.81, .81)
            x, y = x+length*cos(b)/8, y+length*sin(b)/8
            pts.append((x, y))
        run(chart, pts, .0044, (116, 68, 34), opacity=.13*strength, taper=.011)
        run(chart, pts, .00096, (88, 52, 23), opacity=.53*strength, taper=.017,
            depth=-.00072*strength, shade=.34, rough=.66)
        x, y = pts[4]
        run(chart, [(x, y), (x+.006, y+.005), (x+.016, y+.009)], .00078, (95, 55, 27),
            opacity=.4*strength, depth=-.00043, taper=.006)
    if scorched:
        for i in range(round(27*area)+1):
            x = r.random()*w
            chart.mark("blot", x=x, y=h*r.uniform(.83, 1.04), r=r.uniform(.018, .059),
                       run=r.uniform(.53, 2), colour=(79, 48, 35), detail=75,
                       opacity=r.uniform(.18, .47), hard=.19, rough=.67)
    return chart


def icicle(form, start, length, radius, *, lean=(0, 0), mat=CREAM, n=8):
    """A gravitational drip. The pendant bulb widens below its narrow neck."""
    x, y, z = start
    dx, dz = lean
    profile = [(0, 0), (.04, .72), (.17, 1), (.31, .75), (.5, .57),
               (.78, .76), (.93, 1.28), (1, .49)]
    rings = [(y-length+t*length, radius*a, radius*(a*.84),
              x+dx*(1-t), z+dz*(1-t)) for t, a in profile]
    return form.loft(mat, rings, n, density=.88)


def rivulet(form, chart, u, v, reach, width, *, drift=.009, mat=CREAM, n=7):
    points = []
    for t, b in [(0, .13), (.053, .88), (.136, 1.), (.24, .69), (.49, .55),
                (.72, .89), (.92, 1.4), (1, .23)]:
        a = u+drift*sin(5*t)*(1-t)
        p, q = form.place(chart, a, v-reach*(1-t), -.03*width)
        points.append((*p, width*b, width*b*.83))
    return form.pipe(mat, points, n=n, density=.82)


def dewdrop(form, middle):
    x, y, z = middle
    rings = [(y+dy, r, .9*r, x, z+dz) for dy, r, dz in [
        (-20, 0, 3), (-18, 8, 3), (-14, 12, 3), (-8, 14, 2), (0, 12, 2),
        (9, 6, 0), (17, 2.4, -2), (23, 0, -4)]]
    form.loft(WET, [(y+(v-y)*.77, w*.72, d*.72, x, z) for v, w, d, x, z in rings], 16, density=1.75)


def overflow(form, chart, u, v, reach, width, seed, *, mat=CREAM, count=4):
    """Build a skin of fresh wax over the mould. It breaks into wet fingers
    of unequal length, with a round, heavier end to each strand.
    """
    r = Random(2998+seed*3)
    span = width*.001/chart.w
    def coord(a, t):
        x = u+span*(a-.5)+.0006*sin(t*4.5+seed)
        y = v-reach*(1-t)*(.57+.112*sin(a*7+seed)+.061*cos(a*13))
        return x, y
    rows = []
    for t in lin(7):
        row = []
        for a in lin(13):
            height = 5.2*sin(a*pi)**.48*sin(t*pi)**.47-1.6
            height += 1.12*sin(a*15.3+t*4.3)
            row.append(form.place(chart, *coord(a, t), height)[0])
        rows.append(row)
    a, b = rows[2][4], rows[2][5]
    c = rows[3][4]
    _, n = form.place(chart, *coord(1/3, 1/3))
    flip = mesh.dot(mesh.cross(sub(b, a), sub(c, a)), n)<0
    form.sheet(rows, mat, flip=flip)
    for j in range(count):
        radius = r.uniform(3.32, 5.61)
        a, b = coord((j+.56)/count, .29)
        q = max(v-reach*1.56, b-reach*r.uniform(.42, .95))
        points = []
        for t, k in [(0, .13), (.035, .76), (.085, 1.1), (.15, .83), (.31, .59), (.52, .72),
                    (.67, .81), (.78, .89), (.86, 1.09), (.96, 1.46), (1, .42)]:
            p, n = form.place(chart, a+.0019*sin(t*7+j), mesh.mix(q, b, t), .84)
            points.append((*p, radius*k))
        form.pipe(mat if j else WET, points, n=6)
