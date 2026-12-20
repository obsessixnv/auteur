"""Random polygonal flags. Cut adjacent stones to a shared joint in metric space."""
from math import hypot, tau
from random import Random

from . import cleft
from .paving import chart_for, choose_tile


def _trim(points, a, b, d):
    """Keep the part of a convex cell on or behind a line."""
    result = []
    x, y = points[-1]
    h = a*x+b*y-d
    for u, v in points:
        k = a*u+b*v-d
        if h*k < 0:
            t = h/(h-k)
            result.append((x+(u-x)*t, y+(v-y)*t))
        if k <= 0:
            result.append((u, v))
        x, y, h = u, v, k
    return result


def _simplify(points, minimum):
    """Discard tiny facets where adjoining bisectors meet near a tip."""
    while len(points) > 3:
        for i, (x, y) in enumerate(points):
            u, v = points[i-1]
            if hypot(x-u, y-v) < minimum:
                points[i-1] = ((x+u)*.5, (y+v)*.5)
                points.pop(i)
                break
        else:
            break
    return points


def cells(rng, w, h, rows, columns, joint, variation):
    # Work in paving pitches. Limit jitter to keep a stone around every
    # centre. Convert back to metres before opening each joint.
    sx, sy = w/columns, h/rows
    offset = variation*.79
    centres = {}
    for j in range(rows):
        for i in range(columns+j%2):
            x = i+(.5 if j%2==0 else .0)
            x = max(.26, min(columns-.26, x+rng.uniform(-offset, offset)))
            y = j+.5+rng.uniform(-offset, offset)
            centres[j, i] = x, y
    # Each point lies within sqrt(2)*(.5+.356) pitches of a centre.
    # At centre distance sqrt(8) the bisector stays at least 1.31
    # pitches away even after the maximum tenth-pitch inset.
    for (j, i), (x, y) in centres.items():
        u, v = .5*(w-joint), .5*(h-joint)
        cell = [(-u,-v),(u,-v),(u,v),(-u,v)]
        cx, cy = x*sx-w/2, y*sy-h/2
        for row in range(j-3, j+4):
            for col in range(i-4, i+5):
                if (row, col) == (j, i) or (row, col) not in centres:
                    continue
                u, v = centres[row, col]
                dx, dy = u-x, v-y
                if dx*dx+dy*dy > 8:
                    continue
                a, b = dx/sx, dy/sy
                cell = _trim(cell, a, b, a*cx+b*cy+.5*(dx*dx+dy*dy-joint*hypot(a,b)))
        yield (j, i), _simplify(cell, min(sx,sy)*.045)


def _split(rng, points, w, h):
    # Cut through the middle of the stone. Leave two matching edges.
    vertical = w > h if max(w,h) > 1.53*min(w,h) else rng.random() < .58
    a, b = rng.uniform(-.42,.42), 1.
    if vertical:
        a, b = b, a
    gap = rng.uniform(.0028,.0068)*hypot(a,b)
    d = rng.uniform(-.121,.121)*min(w,h)
    for sign in (-1, 1):
        half = _trim(points, sign*a, sign*b, d*sign-gap)
        yield _simplify(half,.019*min(w,h))


def lay_cells(rng, face, size, rows, columns, joint, bevel, wear, variation,
              recess, holes, bed, lines, fracture):
    w, h, depth = size
    previous = {}
    a, b = rng.random()*tau, rng.random()*tau
    for (row, col), cell in cells(rng, w, h, rows, columns, joint, variation):
        if (row, col) in holes:
            continue
        xs, ys = zip(*cell)
        width, height = max(xs)-min(xs), max(ys)-min(ys)
        cx, cy = .5*(max(xs)+min(xs)), .5*(max(ys)+min(ys))
        tile = choose_tile(rng, previous, col, row, cx, cy, lines, a, b)
        chart = chart_for(face, rng, tile)

        def point(dx, dy, z):
            return cx+dx, cy+dy, z

        # A fault or a long edge can consume different amounts of random
        # detail. Isolate that work so the next stone keeps the same finish.
        top = depth*.5-rng.uniform(0., recess)
        carving = Random(rng.getrandbits(64))
        pieces = [[(x-cx, y-cy) for x,y in cell]]
        if carving.random() < fracture and min(width,height) >= .31:
            halves = list(_split(carving, pieces[0], width, height))
            if all(len(piece)>=3 for piece in halves):
                pieces = halves
        cleft.broken(face, carving, (width,height,depth), point, chart, top, bevel, wear, bed, pieces)
