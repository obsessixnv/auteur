"""Small traces of other seasons. Shrinking leaves and copper staples along
the rifts help the front growth meet the older, pale boughs behind it.
"""
from math import cos, sin, pi
from random import Random

from atelier.cut import Y, Z, along, cross, lerp, lin, mesh, mul, unit
from atelier.palette import stroke
from .grain import DRY, GOLD, SAP, VERDIGRIS

RUST = dict(SAP, colour=(138, 37, 29), bump=.00014, vary=.31, rough=.61)
BROWN = dict(RUST, colour=(85, 37, 25), rough=.68)
VEIN = (201, 117, 51)


def fall(f, origin, aim, seed, root=1):
    r = Random(4589+seed)
    tangent = unit(aim)
    side = unit(cross(tangent, Z), Y)
    back = cross(side, tangent)
    scale = mesh.length(aim)
    up = r.uniform(-.74, .44)
    bow = r.uniform(-.17, .23)
    rows = []
    for j, t in enumerate(lin(7)):
        row = []
        along_leaf = sin(t*pi)**.57
        phi = up+(t-.24)*1.12
        for u in (-1., -.43, 0., .43, 1.):
            width = (.31-.17*t)*u
            if (j==4 or j==5) and u==1. and seed%3==0:
                width *= .55
            fold = -.046*abs(u)+.037*width*sin(j*4.)+.06*sin(pi*t)
            xx = (width*cos(phi)+fold*sin(phi)+bow)*along_leaf
            zz = (fold*cos(phi)-width*sin(phi))*along_leaf
            centre = along(origin, aim, t)
            row.append(along(along(centre, side, scale*xx), back, scale*zz))
        rows.append(row)
    for flip, mat in enumerate((RUST if seed%3 else BROWN, BROWN)):
        c = f.sheet(rows, mat, flip=bool(flip), density=.78)
        stroke(c, [(.5, 0), (.5, 1)], 1.49*root, VEIN, opacity=.71, depth=.00034, taper=.008)
        for t in (.23, .43, .59):
            for d in (-1, 1):
                stroke(c, [(.5, t), (.5+.39*d, t+.19)], .97*root, VEIN, opacity=.4, depth=.00019)


def autumn(f, stem, tip, index):
    r = Random(913*index+7)
    sign = -1 if stem[0]<0 else 1
    for i in range(3+index%4):
        t = r.uniform(.08, .98)
        p = lerp(stem, tip, t)
        size = r.uniform(48., 102.)
        a = i*2.39+index*1.697
        swing = r.uniform(-.58, .22)
        direction = unit((cos(a), sin(a)*.69+swing, r.uniform(-.24, .64)))
        origin = along(p, direction, size*.21)
        end = along(origin, direction, size)
        if abs(end[0])>1356 or end[1]>3508:
            continue
        f.pipe(DRY, [(*p, 2.52), (*origin, 1.94), (*lerp(origin, end, .35), .47)], n=4)
        fall(f, origin, mul(direction, size), index*31+i)


def repaired(f, c, index):
    # A short run of staples on either side of one split. The repairs follow
    # the actual grain surface, including its changing radius.
    at = (.067 if index%2 else .932)
    first = (.145, .249, .461, .577)[index%4]
    r = Random(index*549+4)
    for j in range(5):
        h = first+.113*j
        u = at+.011*sin(2.71*j+index)
        w = r.uniform(.031, .063)
        if h>.92:
            break
        pts = []
        for t in lin(9):
            b = h+.024*(t-.5)
            p = f.place(c, u+w*(t-.5), b, -5.7+12.1*sin(t*pi)**.47)[0]
            pts.append((*p, 3.8))
        f.pipe(GOLD if j!=3 else VERDIGRIS, pts, n=6, density=1.1)
        for end in (1, 7):
            f.bead(VERDIGRIS, pts[end][:3], (6.7, 6.3, 4.7), n=7, steps=4)
