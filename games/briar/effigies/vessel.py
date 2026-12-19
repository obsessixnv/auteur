"""The drowned wicks, overflow on the cornice and Rhea's broken jug."""
from math import cos, pi, sin
from random import Random

from atelier.cut import X, Z, angles, mul, ry
from .tallow import AGED, BRASS, CREAM, HONEY, SKIN, SMOKE, TALLOW, aged, icicle, run, wax


def pool(f, x, z, w, d, thick, phase):
    def flow(p, a, t):
        u, v, k = p
        r = 1+.08*cos(4*a+phase)+.05*sin(7*a+.7)+.07*cos(9*a)
        return u*r, v+(1.6*sin(3*a)+.84*sin(7*a))*sin(t*pi), k*r
    rings = [(-3, w*.92, d*.91), (2, w, d), (thick*.63, w*.95, d*.94),
             (thick, w*.62, d*.68), (thick*1.1, 0, 0)]
    plate = f.turn((x, 820, z)).loft(CREAM if phase<1 else TALLOW, rings, 33, warp=flow)
    aged(plate, round(x*1.9))


def candle(f, x, z, length, r, seed):
    h = f.turn((x, 825, z))
    def lean(p, a, t):
        x, y, z = p
        d = 1+.043*sin(4*a+.24*seed)+.022*cos(11*a+.013*y)
        y += (4*cos(2*a+.5)+5*sin(5*a-.2*seed)+2*cos(7*a))*(t**1.63)*min(1, (x*x+z*z)/(.73*r*r))
        return x*d+y*.026, y, z*d
    rings = [(-5, 1.18*r, 1.21*r), (13, r*1.08, r*1.07),
             (.42*length, r*.97, r), (.78*length, r*.97, r*1.01),
             (length-13, r*.99, r), (length-6, r*1.02, r*1.07),
             (length, r*.91, r*.95), (length-2, r*.71, r*.73), (length-9, r*.49, r*.48),
             (length-11, 0, 0)]
    chart = h.loft(CREAM, rings, 19, warp=lean)
    aged(chart, seed, density=2.3, scorched=True)
    chart.zone(HONEY, v0=chart.vs[-3])
    chart.zone(SMOKE, v0=chart.vs[-2])
    h.pipe(SMOKE, [(length*.026, length-13, 1, 3.8), (length*.026, length+5, 0, 2.4),
                  (length*.026+4, length+12, 1, 2.8)], n=7, caps="h")
    for j in range(5):
        a = seed*.94+j*2.39
        drop = (length-14)*(.43+.34*sin(9*a))
        source = (length*.026+(r+1)*cos(a), length-8, (r+1)*sin(a))
        icicle(h, source, drop, 6+(j%3)*1.3, lean=(-2.1, 1.6), mat=CREAM, n=7)


def cascade(f, x, seed):
    # Three intersecting sheets cover the thickness of the lip. The outer
    # beads separate at their lower tips and are smooth on the underside.
    r = Random(seed+644)
    for k in range(3):
        width = 43-7*k
        q = f.turn((x+(-1)**k*13*k, 0, 0))
        length = 105+32*k
        pts = [(0, 817, 420, width, 7), (0, 828, 468, width, 8.2), (1, 834, 519, width-2, 9.3),
             (0, 827, 546, width, 11), (0, 811, 556, width-5, 10), (0, 789, 570, width-10, 9),
             (1, 759, 575, width-9, 9), (-3, 723, 561, width-11, 7), (-1, 819-length, 548, width-17, 5)]
        q.pipe((AGED, TALLOW, CREAM)[k], pts, n=9, guide=X)
    for j in range(13):
        a = x+r.uniform(-53, 54)
        length = r.uniform(51, 214)
        z = 573+r.uniform(-3, 4)
        width = r.uniform(3.2, 11.44)
        f.pipe((TALLOW, CREAM, SKIN)[j%3],
               [(a, 804, 538, width*1.4), (a, 791, 563, width*1.36), (a, 777, z, width*1.16),
                (a, 768, z+1, width*.75)], n=6)
        icicle(f, (a, 774, z), length, width*.85, lean=(r.uniform(-7, 7), -5),
               mat=CREAM if j%3 else HONEY, n=7)


def broken(f):
    glaze = wax((82, 116, 117), .31, uneven=.42, bump=.000119)
    clay = wax((162, 116, 78), .78, uneven=.39, bump=.00034)
    bowl = f.turn((493, 824, 208), ry(.23))
    bowl.loft(BRASS, [(0, 67, 67), (5, 73, 73), (14, 77, 77), (21, 66, 66)], 21)
    # The break on a wheel-thrown vessel meanders across the glaze, and the
    # warm clay exposed along the edge has the actual wall thickness.
    radii = [(18, 64), (31, 88), (69, 122), (103, 126), (136, 120), (159, 111)]
    def shard(a, k):
        y, r = radii[k]
        phase = max(0, cos(a-.19))
        y+=((7*sin(5*a)+8*cos(9*a)+11*cos(13*a))-91*phase**6)*(k/5)**3
        return y, r
    out = []
    inner = []
    for k in range(6):
        outer_row, inner_row = [], []
        for a in angles(31):
            y, r = shard(a, k)
            outer_row.append((sin(a)*r, y, cos(a)*r))
            inner_row.append((sin(a)*(r-7), y-.23, cos(a)*(r-7)))
        out.append(outer_row)
        inner.append(inner_row)
    panel = bowl.sheet(out, glaze, wrap=True, density=1.36)
    bowl.sheet(inner, clay, wrap=True, flip=True)
    bowl.sheet([out[-1], inner[-1]], clay, wrap=True)
    bowl.part.fan([mul(bowl.at(p), .001) for p in inner[0][:-1]], clay)
    for y in [.21, .27, .68, .73]:
        run(panel, [panel.xy(0, y), panel.xy(1, y)], .0046, (221, 173, 81),
            rough=.34, metal=.81, opacity=.98, depth=.001)
    for k in range(18):
        u = (k+.5)/18
        run(panel, [panel.xy(u-.022, .42), panel.xy(u, .58), panel.xy(u+.022, .42)],
            .0034, (214, 188, 115), rough=.37, metal=.62, opacity=.94, depth=.00063)
    bowl.loft(HONEY, [(12, 45, 45), (34, 80, 80), (50, 98, 98), (54, 99, 99), (56, 97, 97), (57, 88, 88), (57, 0, 0)], 18)
    handle = [(113, 60, 0, 11), (151, 64, 2, 13), (180, 96, 0, 11),
              (184, 135, 0, 11), (160, 158, 0, 13), (111, 146, 0, 11)]
    bowl.pipe(BRASS, handle, steps=15, n=9, guide=Z)
    for k, (x, z, a, w) in enumerate([(484, 398, -.45, 62), (327, 444, .68, 39), (602, 367, 1.45, 50),
                                  (529, 461, -.31, 24), (597, 457, 1.38, 29), (429, 479, 2.12, 26)]):
        q = f.turn((x, 823, z), ry(a))
        pts = [(-w, 1, 0), (-w*.76, 3, w*.6), (0, 0, w*.5), (w, 2, -w*.31),
             (.3*w, 4, -.79*w), (-.32*w, 4, -.69*w)]
        lo = [mul(q.at(p), .001) for p in pts]
        hi = [mul(q.at((x, y+.17*abs(x)+7, z)), .001) for x, y, z in pts]
        q.part.fan(hi, glaze)
        q.part.fan(lo, clay, flip=True)
        q.part.grid([[*lo, lo[0]], [*hi, hi[0]]], clay, wrap=True)


def remains(cast):
    f = cast.rock
    i = cast.index
    pool(f, -506, 242, 163, 221, 15, .53)
    pool(f, -527, 426, 121, 125, 18, 1.57)
    for j, (x, z, length, radius) in enumerate([(-538, 148, 308, 46), (-477, 281, 218, 40), (-581, 315, 159, 38)]):
        if j<=i:
            candle(f, x, z, length, radius, 13*i+7*j)
    cascade(f, -501, 26+i)
    if i==2:
        pool(f, 453, 259, 176, 203, 12, 2.15)
        broken(f)
    elif i==1:
        pool(f, 455, 367, 138, 182, 14, 2.13)
        cascade(f, 444, 8)
    else:
        pool(f, 27, 392, 201, 125, 10, 2.67)
