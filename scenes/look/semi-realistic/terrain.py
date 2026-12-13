"""Broken ridgelines, banks, scree and conifers for Last post at the tarn."""
from math import cos, sin, pi
from random import Random
from forms import SEED, Mesh, add, sub, mul, cross, norm, turn_y
from paint import N


def ridge(name, profile, depth, rows, cols, hue, seed):
    # Lay a fan of scree ribs down the profile. Each rib erodes at a
    # different rate, so the snow breaks into fingers below the crest.
    rnd = Random(seed+SEED)
    points = []
    for i in range(cols+1):
        u = i/cols
        x = profile[0][0]+u*(profile[-1][0]-profile[0][0])
        x += rnd.uniform(-.12, .12)
        for (x0, y0), (x1, y1) in zip(profile, profile[1:]):
            if x < x1:
                break
        h = y0+(y1-y0)*(x-x0)/(x1-x0)
        h += rnd.uniform(-.47, .47)+.47*sin(2*x)
        foot = x+3*sin(.37*x)+1.2*sin(x)
        row = []
        for j in range(rows+1):
            t = j/rows
            v = 1-t
            # Keep within the importer's ninety-nine metre strip.
            a = x+t*(foot-x)*.47+.42*N(u, t, 19, 6)
            y = h*(1-t**.82)-t+.56*N(u, t, 47, 10)+.47*N(u, t, 31, 5)
            z = depth*t+(2*sin(x*.53)+1.3*sin(1.34*x)+.67*N(u, t, 97, 5))*(.5+v)
            row.append((a, y, z))
        points.append(row)
    m = Mesh()
    for i in range(cols):
        for j in range(rows):
            a, b = points[i][j:j+2]
            d, c = points[i+1][j:j+2]
            for p in ((a, b, d), (b, c, d)):
                x, y, z = p[0]
                normal = norm(cross(sub(p[1], p[0]), sub(p[2], p[0])))
                l = rnd.uniform(.33, .56)+.1*sin(.75*x)
                if hue == 0:
                    l += .14*normal[0]+.12*normal[1]+.3*max(0, 1-y/13)
                    snowline = 17.4+1.4*sin(x*1.54)+2.7*sin(x*.43)
                    snow = y > snowline+4*normal[0]+rnd.uniform(-2, 2)-3*normal[1]
                    m.wash(p, int(snow), min(.95, l+(.25 if snow else 0)))
                else:
                    m.wash(p, hue, l+.27*max(0, 1-y/8))
    return m.save(name, "granite")


def ring(x, y, r, z, sides=8):
    return [(x+cos(i*pi*2/sides)*r, y, z+sin(i*pi*2/sides)*r) for i in range(sides)]


def conifer(name, h, larch=False, far=False):
    rnd = Random(SEED+round(h*100))
    m = Mesh()
    levels = 9 if far else 19
    sides = 5 if far else 7
    lean = rnd.uniform(-.032, .032)
    r = .012*h
    base = ring(0, 0, r*1.25, 0, sides)
    for k in range(levels+1):
        t = k/levels
        y = h*(.11+t*.86)
        spine = ring(lean*y, y, r*(1.02-.97*t), 0, sides)
        for i in range(sides):
            m.wash((base[i-1], spine[i-1], spine[i], base[i]), 6, rnd.uniform(.18, .62))
        base = spine
        length = h*(.025+.192*(1-t)**.81)*(.9+.13*sin(1.73*k))
        for i, origin in enumerate(spine):
            if k < levels-1 and rnd.random() < (.18 if larch else .09):
                continue
            a = i*2*pi/sides+1.77*k+rnd.uniform(-.42, .42)
            reach = length*rnd.uniform(.63, 1.08)
            def branch(d, w, dy):
                return add(origin, mul((d*cos(a)-w*sin(a), dy, w*cos(a)+d*sin(a)), reach))
            lift = rnd.uniform(-.57, -.09)+.26*t
            half = branch(.48, 0, lift*.75+.06)
            tip = branch(1, 0, lift)
            l = .3+.3*t+rnd.uniform(-.17, .16)
            pigment = 2 if far else (5 if larch else 4)
            # Pitched sprays have an upper and a lower face, both meeting
            # at the branch. Side fans hang below the central needles.
            for direction in (-1, 1):
                edge = branch(.66, .445*direction, lift-.23)
                for f in ((origin, half, edge), (half, tip, edge)):
                    front = f if direction == -1 else f[::-1]
                    m.wash(front, pigment, l+.08)
                    m.wash(front[::-1], pigment, l-.13)
                if far:
                    continue
                for j, root in enumerate((origin, half, edge, tip)):
                    d = (.35, .65, .76, 1.04)[j]+rnd.uniform(-.07, .05)
                    w = (.28, .34, .43, .14)[j]*direction
                    droop = lift*d+rnd.uniform(-.28, -.04)
                    outer = branch(d, w, droop)
                    inner = branch(d-.15, w*.7, droop+.21)
                    f = (root, inner, outer)
                    m.wash(f, pigment, l+rnd.uniform(-.09, .22))
                    m.wash(f[::-1], pigment, l+rnd.uniform(-.14, .11))
                    tuft = branch(d+.19, w*.92, droop+.05)
                    for tri in ((root, inner, tuft), (outer, tuft, inner)):
                        m.wash(tri, pigment, l+rnd.uniform(-.05, .25))
                        m.wash(tri[::-1], pigment, l+rnd.uniform(-.17, .08))
    return m.save(name, "wash")


def stone(name, r, h):
    rnd = Random(SEED+round(h*100))
    m = Mesh()
    base = ring(0, -.55*h, r*.72, 0)
    for scale, y in ((1, .0), (.86, .43), (.52, .75), (.23, .91)):
        crest = [(x+r*rnd.uniform(-.14, .14), h*(y+rnd.uniform(-.13, .14)), z*.83)
               for x, _, z in ring(y*.23*r, 0, r*scale, 0)]
        for i in range(8):
            for f in ((base[i-1], crest[i-1], base[i]), (base[i], crest[i-1], crest[i])):
                m.wash(f, 7, rnd.uniform(.15, .39)+.22*y)
        base = crest
    for i in range(8):
        m.wash((base[i], base[i-1], (.25*r, h, 0)), 7, rnd.uniform(.44, .67))
    return m.save(name, "wash")


def landscape(w):
    rnd = Random(SEED+1)
    lake = Mesh()
    lake.face(((-49, 0, 49), (49, 0, 49), (49, 0, -49), (-49, 0, -49)), [(0, 10), (14, 10), (14, 0), (0, 0)])
    lake.save("tarn", "water")
    w.body((0, 0, -32), (98, .02, 98), model="tarn")
    w.body((-17, 0, -93), (92, 20, 20), model=ridge("ice",
        [(-46, 20), (-39, 16), (-34, 19), (-28, 15), (-23, 17), (-18, 20), (-15, 23),
         (-12, 25.1), (-10, 21), (-8, 19), (-5, 15), (-2, 20), (4, 16), (7, 19),
         (8, 21), (10, 22), (14, 18), (19, 18), (26, 14), (37, 23), (46, 18)], 20, 21, 181, 0, 1))
    w.body((0, 0, -65), (92, 12, 16), model=ridge("foothills",
        [(-46, 14), (-41, 13), (-37, 14), (-30, 10), (-27, 8), (-22, 6), (-16, 4),
         (-13, 5), (-8, 6), (-3, 6), (4, 9), (16, 7), (28, 15), (35, 18), (46, 17)], 16, 7, 111, 2, 2))
    w.body((-12, 0, -40), (64, 5, 9), model=ridge("bank",
        [(-32, 9), (-26, 8), (-20, 6), (-17, 5), (-12, 3.8), (-9, 2.4), (-4, 1),
         (1, -.9), (8, -1), (15, 3), (22, 7), (32, 8)], 9, 5, 94, 3, 3))
    conifer("spruce", 2.5, far=True)
    for i in range(91):
        x = rnd.uniform(-30, -9)
        z = -34+rnd.uniform(-3, 3)
        w.body((x, max(-.65, .17*(-x-11)+rnd.uniform(-1, .35)), z),
               (.4, 2.5, .4), rnd.choice(("939D9D", "7C9395", "779393")), turn_y(i), "spruce")
    for name, r, h in (("skerry", 1.3, 1.32), ("talus", .76, .81), ("scree", .33, .29), ("cliff", 3.3, 2.6)):
        stone(name, r, h)
    for i in range(48):
        x = rnd.uniform(-14, -4)
        z = rnd.uniform(-15, -11)+.87*(x+7)
        w.body((x, rnd.uniform(-.44, -.13), z), (1, .6, 1), rnd.choice(("EEF3F9", "B6C5D0")), turn_y(i),
               rnd.choice(("skerry", "talus")))
        if x < -7:
            w.body((x, -.08, z-1), (.4, 2.5, .4), rnd.choice(("606B5A", "6B7656", "465B62")), turn_y(i), "spruce")
    conifer("fir", 7.75)
    conifer("larch", 6.35, larch=True)
    for i, (x, z) in enumerate(((-11, -15), (-8.8, -14), (-7.3, -14), (-6.5, -13),
                            (1, -16), (3, -14), (6, -13), (8, -13), (11, -9), (13, -9), (14, -11))):
        w.body((x, -.7, z), (.45, 7, .45), None, turn_y(i), "larch" if i in (0, 3, 9) else "fir")
    for i in range(18):
        w.body((rnd.uniform(7.5, 14), rnd.uniform(-1.35, -.67), rnd.uniform(-10, -2)),
               (4, 2, 4), None, turn_y(i), "cliff")
    for i in range(42):
        w.body((rnd.uniform(7.1, 12), rnd.uniform(-.2, .37), rnd.uniform(.2, 4.1)),
               (1, .6, 1), None, turn_y(i), rnd.choice(("skerry", "talus", "scree")))
    for i, (x, y, z, tree) in enumerate(((9, .4, 1, "fir"), (8.5, .6, 2.6, "larch"),
                              (10, 0, -3, "larch"), (9.6, .24, -3.3, "fir"), (9.1, .4, 0, "larch"),
                              (1, .2, -6.5, "larch"), (6.6, .7, -8, "fir"), (8, 0, -10, "larch"))):
        w.body((x, y, z), (.3, 6, .3), None, turn_y(i*1.9), tree)


def swift(w):
    # A gliding bird, with swept, tapering wings and a forked tail.
    m = Mesh()
    centre = (0, .022, 0)
    head = (0, .017, .32)
    tail = (0, -.045, -.36)
    for sign in (-1, 1):
        shoulder = (sign*.121, .054, .097)
        wrist = (sign*.489, .203, .157)
        elbow = (sign*.496, .147, -.092)
        wingtip = (sign*1.024, .279, -.19)
        feather = (sign*.24, .017, -.168)
        fork = (sign*.149, -.027, -.47)
        for tri in ((centre, shoulder, head), (centre, shoulder, wrist), (centre, wrist, elbow),
                    (wrist, wingtip, elbow), (centre, feather, elbow), (centre, fork, tail)):
            m.face(tri)
            m.face(tri[::-1])
    m.save("swift")
    for x, y, z in ((-31, 18, -54), (-34.8, 17.5, -58), (-29.25, 19.5, -60)):
        w.body((x, y, z), (2, .31, .8), "263640", turn_y(.77), "swift")
