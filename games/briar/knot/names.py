"""Names from the House of Wax, carried on couched silk. The pith and
severed fibres on either side of the crossing recoil around a softer joint.
"""
from math import cos, sin, pi
from random import Random

from atelier.cut import Form, Y, add, along, arc, cross, lin, mul, pair, smooth, sub, unit
from atelier.palette import GILT, INK, WINE, dash, stroke
from effigies.altar import LETTERS

from .grain import AGED, DRY, GOLD, PALE, SAP, SILK, VERDIGRIS

RIBBON = dict(WINE, colour=(103, 23, 24), weft=(72, 15, 17), fade=.17, grime=.27,
              relief=.88, wrinkle=.46, damp=None, mud=None)
SILVER = dict(RIBBON, colour=(179, 145, 95), weft=(106, 79, 45), fade=.29)
GOLDEN = (252, 218, 147)


def sign(c, name, centre, span):
    """The letterforms echo those on the three cast memorials."""
    alphabet = [LETTERS[ch] for ch in name]
    advance = sum(w for w, _ in alphabet)+24*(len(name)-1)
    left = centre-advance*.5*span
    for w, lines in alphabet:
        for i, path in enumerate(lines):
            uv = [c.xy(left+span*u, .208+.00586*v) for u, v in path]
            size = c.h*(.084 if i==0 else .058)
            c.mark("line", pts=uv, width=size*1.72, colour=(41, 12, 14), depth=-.00085,
                   taper=.0014, shade=.46)
            c.mark("stitch", pts=uv, width=size, colour=GOLDEN, h=.00163,
                   wear=.12, tarnish=.09, metal=.31, rough=.447, tie=.008)
        left += span*(w+24)


def scroll(f, path, width, name, seed, *, centre=.52, portion=.59):
    points = arc(path, 40)
    def at(j, t):
        p = points[j]
        along_edge = unit(sub(points[min(39, j+1)], points[max(0, j-1)]))
        up = unit(sub(Y, mul(along_edge, along_edge[1])))
        outward = cross(along_edge, up)
        fold = p[3]+.13*sin(1.7*seed+.24*j)
        spread = width*(t-.5)*(.96+.047*cos(.57*j+seed))
        bow = sin(t*pi)*2.7+.61*sin(t*9+j*.44)
        return along(along(p, up, cos(fold)*spread), outward, sin(fold)*spread+bow)
    rows = [[at(j, t) for j in range(len(points))] for t in lin(9)]
    c = f.sheet(rows, RIBBON, density=2.61, free="v0 v1")
    f.sheet(rows, SILVER, flip=True, density=.9, free="v0 v1")
    r = Random(231+seed)
    for i in range(43):
        x, y = r.random()*c.w, r.choice((.02, .98))*c.h
        c.mark("blot", x=x, y=y, r=r.uniform(.0016, .009), colour=r.choice([INK, GILT]),
               opacity=r.uniform(.13, .41), detail=163, hard=.28, rough=.83, h=.00027)
    for t in (.067, .933):
        stroke(c, [(0, t), (1, t)], 2.3, GILT, metal=.46, rough=.42, depth=.00063)
        f.trim(c, GOLD, v=t, r=1.47, n=5, samples=35, lift=.71)
    dash(c, inset=9.4, width=1.52, pitch=5.8, colour=GOLDEN)
    size = portion/(sum(LETTERS[ch][0] for ch in name)+24*(len(name)-1))
    sign(c, name, centre, size)
    for d in (-1, 1):
        a, b = centre+d*(portion*.5+.057), .5
        if not .066<a<.934:
            continue
        x, y = c.xy(a, b)
        w, h = .012, .022
        uv = [(x-w, y), (x, y+h), (x+w, y), (x, y-h), (x-w, y)]
        c.mark("stitch", pts=uv, width=.0024, colour=GILT, rough=.47, metal=.51, h=.00079)
        f.pin(c, GOLD, a, b, 4., 8, lift=1.)
    return c


def silk(f, sign):
    if sign<0:
        scroll(f, [(-607, 810, -107, .13), (-523, 773, 31, -.27), (-391, 744, 81, -.19),
                    (-270, 719, 71, .17), (-170, 652, 56, .19), (-116, 611, 9, -.17)],
                   98, "LIEN", 82, centre=.516, portion=.434)
        scroll(f, [(-663, 1246, -255, .73), (-598, 1218, 14, .27), (-492, 1190, 11, .11),
                  (-411, 1183, -39, -.18), (-315, 1231, -112, -.69)],
               69, "RHEA", 337, centre=.619, portion=.341)
        loop = [(-168, 598, 33), (-192, 497, 34), (-218, 463, 41), (-273, 451, 63),
              (-323, 477, 99), (-324, 563, 76), (-311, 649, 26), (-285, 729, 29)]
    else:
        scroll(f, [(117, 650, -58, -.38), (166, 633, 4, .06), (257, 619, 6, .17),
                    (386, 663, -57, -.15), (427, 726, -208, .17), (393, 806, -373, .52)],
                   91, "MAUD", 189, centre=.303, portion=.314)
        loop = [(222, 694, -26), (259, 592, -8), (307, 486, -21), (391, 439, -85),
              (461, 504, -126), (461, 598, -219), (409, 690, -273), (379, 764, -299)]
    for k in range(3):
        cord = [(*add(p, (8*sin(1.33*i+k), 13*k, 6*k)), 3.9 if k==1 else 2.2)
                for i, p in enumerate(loop)]
        f.pipe(GOLD if k else VERDIGRIS, cord, n=6, steps=29)
    # A torn piece of woven selvedge still caught on the outer loop.
    w = 31
    origin = (-399, 543, 53) if sign<0 else (451, 499, -151)
    rows = []
    for i, t in enumerate(lin(21)):
        x = sign*(43*t+22*sin(4*t))
        y = 33-(234 if sign<0 else 109)*t
        z = 17+48*sin(6*t+.071)+54*t
        row = []
        for j, u in enumerate(lin(13)):
            fall = smooth(t, .8, 1)*(9*sin(u*11)+27*sin(u*27)**2+15*u)*(.58 if sign>0 else 1.)
            row.append(add(origin, (x+w*(2*u-1)*cos(t*3), y+fall, z+w*(2*u-1)*sin(t*3))))
        rows.append(row)
    for reverse, mat in ((True, RIBBON), (False, SILVER)):
        c = f.sheet(rows, mat, flip=reverse, density=1.36, free="u0 u1 v1")
        dash(c, "u", 4., 6.1, GILT, 1.52)
    for j in (0, 1, 3, 7, 10, 12):
        p = rows[-1][j]
        end = add(p, (sign*13, -31-3*j if sign<0 else -23-j, -13))
        f.pipe(SILVER, [(*p, 1.52), (*end, .77)], n=4)


def core(f, sign):
    # The ragged ends meet before the sweep, then separate as complete
    # closed surfaces. End grain is much warmer than the grey outer bark.
    r = Random(327+sign)
    for i in range(5):
        d = (i-2)*.041
        h = (i-2)*10.4
        w = (10, 13, 16, 12, 8)[i]
        path = [
            (229, 665+h*1.42, -171 if sign>0 else -26, w*.33),
            (166, 646+h*1.62, -65 if sign>0 else -14, w*1.33),
            (107, 651+h*.88, -9+27*d, w),
            (58, 658+h, -7+38*d, w*1.18),
            (21, 658+h*.83, -1.5+17*d, w*1.11),
            (-1.6*sign*sin(i*7), 658+h*.93, .69*cos(i*6), w*.93),
        ]
        c = f.pipe((AGED, SAP, SILK, SAP, PALE)[i], [(x*sign, y, z, w) for x, y, z, w in path],
                   n=9, steps=17, guide=Y, caps="h", density=1.4)
        for t in (.081, .162, .371, .617, .826):
            stroke(c, [(t, .0), (t, .56), (t+.033, .91)], 1.8, INK, depth=-.00068, opacity=.56)
        for k in range(2):
            s = [(sign*x, y+r.uniform(-4, 4)+4*k, z+w*(.84+k*.24), r.uniform(1.4, 3.8))
                 for x, y, z, w in path]
            f.pipe(GOLD if k else DRY, s, n=5, steps=13, guide=Y)
    for j in range(6):
        path = []
        for t in lin(25):
            x = sign*(129-130*t)
            a = (x*.08+j*pi/3)
            z = (13+4*sin(11*t))*cos(a)
            y = (28+6*sin(14*t))*sin(a)
            path.append((x, 658+y, z, 3.53 if j%2 else 1.77))
        f.pipe(SILK if j%2 else GOLD, path, n=6, guide=Y)
    for k in range(10):
        y = r.uniform(635, 683)
        x = r.uniform(7, 38)
        d = r.uniform(-5, 5)
        fray = [(x*sign, y, 11+d, 2.4), (sign*x*.42, y+4, 18+d, 2.12),
                (-sign*r.uniform(4.2, 17), y+r.uniform(1, 11), 19+d, .06)]
        f.pipe(GOLD if k%3 else SAP, fray, n=6, steps=6, guide=Y)


def thread(b, branch, side):
    sign = 2*side-1
    g = b.form("kin" if side==0 else "pledge", 1, 3+side)
    silk(g, sign)
    f = Form(branch.part, skin=lambda p: pair(5+side, 3+side, smooth(abs(p[0]), 51, 189)))
    core(f, sign)
