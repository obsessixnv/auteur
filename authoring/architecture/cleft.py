"""Broken paving. Two weathered pieces keep the parent stone's grain."""

from math import hypot

from .space import unit


def halves(rng, w, h):
    # Work in the parent chart [-.5,.5]. Pair both sides of the break
    # before dressing the edges independently. Cut across the long axis.
    vertical = w > h if max(w,h) > 1.53*min(w,h) else rng.random() < .58
    a = rng.uniform(-.275,.275)
    b = rng.uniform(-.275,.275)
    gap = min(.029, rng.uniform(.0028,.0068)/(w if vertical else h))
    for sign in (-1, 1):
        p = a+gap*sign
        q = b+gap*sign
        end = .5*sign
        corners = [(p,-.5), (end,-.5), (end,.5), (q,.5)]
        if sign < 0:
            corners.reverse()
        if not vertical:
            corners = [(-y,x) for x,y in corners]
        yield [(w*x,h*y) for x,y in corners]


def edges(rng, outline, bevel, wear, irregular):
    """Clip the ends of each edge. Short polygon sides get fewer samples."""
    for i, (x,y) in enumerate(outline):
        u,v = outline[i-1]
        a,b = x-u, y-v
        length = hypot(a,b)
        corners = [min(.162, bevel*(.61+wear*(.55+5*rng.random()**3))/length)
                   for _ in range(2)]
        if irregular:
            middle = (rng.uniform(.24,.45), rng.uniform(.53,.72)) if length>.162 else ()
        else:
            middle = (rng.uniform(.186,.334), rng.uniform(.362,.515),
                      rng.uniform(.546,.667), rng.uniform(.689,.814))
        for t in (corners[0], *middle, 1-corners[1]):
            yield u+a*t, v+b*t


def broken(face, rng, size, point, chart, top, bevel, wear, bed, outlines=None):
    """Build closed solids with dark mortar visible in the gaps.

    All setbacks follow rays from the centre of one piece, preserving
    the angular order even on the short end of a skewed cut. UVs on the
    remaining face still follow one common chart across the fault.
    """
    w,h,d = size
    for outline in (halves(rng,w,h) if outlines is None else outlines):
        x0 = sum(x for x,_ in outline)/len(outline)
        y0 = sum(y for _,y in outline)/len(outline)
        centre = chart(.946*x0/w,.946*y0/h)
        crown = point(x0,y0,top)
        base = point(x0,y0,-.5*d)
        boundary = []
        for x,y in edges(rng,outline,bevel,wear,outlines is not None):
            dx,dy = x-x0, y-y0
            length = hypot(dx,dy)
            chip = wear*rng.random()**5
            edge = 1.-min(.147,bevel*(.064+wear*.16*rng.random()+1.86*chip)/length)
            width = min(.213,bevel*(.82+wear*rng.random()+1.27*chip)/length)
            inner = edge-width
            fall = min(.0079,.29*d,bevel*(.286+.52*rng.random()+.74*chip))
            if bed is not None:
                fall = max(fall,min(.34*d,top-bed+.0004))
            slope = min(.23,fall/(length*width))

            def at(k, z):
                return point(x0+dx*k,y0+dy*k,z)

            def normal(k):
                return unit((k*dx/length,k*dy/length,1.))

            def tex(k):
                return chart(.946*(x0+dx*k)/w,.946*(y0+dy*k)/h)

            boundary.append((at(edge,-.5*d),at(edge,top-fall),at(inner,top-.182*fall),
                             normal(slope),normal(.22*slope),
                             tex(edge*1.034),tex(edge),tex(inner)))
        for j,b in enumerate(boundary):
            a = boundary[j-1]
            face.facet([base,b[0],a[0]],uv=[centre,b[5],a[5]])
            face.facet([a[0],b[0],b[1],a[1]],uv=[a[5],b[5],b[6],a[6]])
            face.facet([a[1],b[1],b[2],a[2]],normals=[a[3],b[3],b[4],a[4]],
                       uv=[a[6],b[6],b[7],a[7]])
            face.facet([crown,a[2],b[2]],normals=[(0.,0.,1.),a[4],b[4]],
                       uv=[centre,a[7],b[7]])
