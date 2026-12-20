"""Dressed flagstones. The tread, perimeter and finish share one surface chart."""
from dataclasses import replace
from math import hypot, sin, tau

from .space import scalar, unit, vector


GRID = 4


def passages(traffic, width, length):
    """Swept strips [x0,y0,x1,y1,radius] in the plane of the course."""
    if traffic is None:
        return [(0, -length*.5, 0, length*.5, min(2.42, width*.39))]
    if not isinstance(traffic, (tuple, list)) or len(traffic) > 64:
        raise ValueError("use at most 64 traffic strips")
    lines = []
    for strip in traffic:
        a, b, c, d, r = vector(strip, 5)
        lines.append((a, b, c, d, scalar(r, .001, 100)))
    return lines


def use_at(x, y, lines):
    strength = 0.
    for a, b, c, d, r in lines:
        dx, dy = c-a, d-b
        t = min(1., max(0., ((x-a)*dx+(y-b)*dy) / max(1e-14, dx*dx+dy*dy)))
        f = max(0., 1.-hypot(x-a-dx*t, y-b-dy*t)/r)
        strength = max(strength, f*f*(3-2*f))
    return strength


def _bed(face, width, height, bottom, top, edge):
    x, y = .5*width-edge, .5*height-edge
    lower = [(-x, -y, bottom), (x, -y, bottom), (x, y, bottom), (-x, y, bottom)]
    upper = [(a, b, top) for a, b, _ in lower]
    face.facet(lower[::-1])
    if face.stock.spec.kind == "flagstone":
        # A deck has one material and one collider. Keep the exposed bed
        # inside the dark, rough lime border of that same material.
        face = replace(face, shift=(0., 0.))
        dy = face.stock.spec.span*.005/GRID
        face.facet(upper, uv=[(a, b/y*dy) for a, b, _ in upper])
    else:
        face.facet(upper)
    for i in range(4):
        face.facet([lower[i-1], lower[i], upper[i], upper[i-1]])


def chart_for(face, rng, tile):
    u0, v0 = tile%GRID+.5, tile//GRID+.5
    scale = face.stock.spec.span/GRID
    turns = rng.randrange(4)

    def chart(u, v):
        for _ in range(turns):
            u, v = -v, u
        return ((u0+u)*scale, (v0-v)*scale)

    return chart


def _slab(face, rng, at, size, tile, bevel, wear, recess, bed_top, split=None):
    """A closed fan on sixteen rays. Two chipped margins and a slightly
    rounded shoulder on each edge. Every ray keeps its angular order."""
    cx, cy, shear, lower, upper = at
    w, h, d = size
    chart = chart_for(face, rng, tile)

    def point(dx, dy, z):
        # Both adjoining courses follow the same pitched joint. Interpolate
        # through a slab so the two ends of a row can have different heights.
        pitch = lower+(.5+dy/h)*(upper-lower)
        return (cx+dx, cy+dy+dx*shear+(cx+dx)*pitch, z)

    top = .5*d-rng.random()*recess
    foot = -.5*d
    crown = point(0, 0, top)
    centre = chart(0, 0)
    origin = point(0, 0, foot)
    boundary = []

    def corner(length):
        return min(.127, (.72+wear*(rng.random()+5*rng.random()**8))*bevel/length)

    for side in range(4):
        length = w if side%2 == 0 else h
        steps = [corner(length), rng.uniform(.17, .43), rng.uniform(.55, .82), 1.-corner(length)]
        for t in steps:
            a = 2*t-1.
            u, v = ((a, -1.), (1., a), (-a, 1.), (-1., -a))[side]
            x, y = .5*w*u, .5*h*v
            r = hypot(x, y)
            nx, ny = x/r, y/r
            fracture = wear*rng.random()**8
            loss = min(.091, bevel*(wear*rng.random()*.32+2.31*fracture)/r)
            shoulder = min(.132, bevel*(.97+1.52*wear*rng.random()+1.3*fracture)/r)
            lip = 1.-loss
            inner = lip-shoulder
            drop = min(.0059, .25*d, bevel*(.36+.44*rng.random()+.52*fracture))
            # A lip a millimetre above its bed produces an unresolved line
            # of dark vertical faces. Roll it into the mortar when close.
            if bed_top is not None:
                drop = max(drop, min(top-bed_top+.0004, .36*d, bevel, .009))
            grade = min(.28, drop/(r*shoulder))
            low = point(x*lip, y*lip, foot)
            rim = point(x*lip, y*lip, top-drop)
            shoulder_top = point(x*inner, y*inner, top-drop*.132)
            n1 = unit((nx*grade, ny*grade, 1.))
            n2 = unit((nx*grade*.128, ny*grade*.128, 1.))
            boundary.append((low, rim, shoulder_top, n1, n2,
                chart(.494*u, .494*v), chart(.477*u, .477*v), chart(.477*u*inner, .477*v*inner)))
    if split is not None:
        # Draw the ordinary margins first to keep subsequent flags on
        # the same random sequence. Only emit the two dressed halves.
        from .cleft import broken
        return broken(face, split, size, point, chart, top, bevel, wear, bed_top)
    for i, b in enumerate(boundary):
        a = boundary[i-1]
        face.facet([origin, b[0], a[0]], uv=[centre, b[5], a[5]])
        face.facet([a[0], b[0], b[1], a[1]], uv=[a[5], b[5], b[6], a[6]])
        face.facet([a[1], b[1], b[2], a[2]], normals=[a[3], b[3], b[4], a[4]],
                   uv=[a[6], b[6], b[7], a[7]])
        face.facet([crown, a[2], b[2]], normals=[(0., 0., 1.), a[4], b[4]], uv=[centre, a[7], b[7]])


def choose_tile(rng, previous, i, j, cx, cy, lines, a, b):
    """Match foot traffic and wetness while avoiding adjacent repeats."""
    used = {previous.get((i+k, j-1)) for k in (-1, 0, 1)}
    used.add(previous.get((i-1, j)))
    usage = .13+.74*use_at(cx, cy, lines)+rng.uniform(-.17, .17)
    wet = .52+.25*sin(a+.62*cx+1.23*cy)+.28*sin(b+1.51*cx-.57*cy)

    def cost(k):
        row, col = divmod(k, GRID)
        distance = abs(usage-(row+.5)/GRID)+.84*abs(wet-(col+.5)/GRID)
        return distance+rng.random()*.29+(k in used)

    tile = min(range(GRID*GRID), key=cost)
    previous[i, j] = tile
    return tile


def lay(cut, size, rows, columns, joint, bevel, wear, variation,
        recess, holes, bed, flush, lines, fracture=0, irregular=False, scour=0):
    w, h, d = size
    if min(w/columns, h/rows) < .095 or bevel < .0005:
        raise ValueError("flagstone courses need a pitch of 95 mm and a bevel of at least 0.5 mm")
    face = replace(cut.face, shift=(0., 0.))
    bed_top = None
    if bed is not None:
        inset = min(d*.22, .1*w, .1*h, max(joint*.72, bevel*.54))
        bed_top = d*.5-min(.82*d, recess+inset)
        _bed(cut.bed(bed), w, h, -.5*d+inset*.5, bed_top, 0. if flush else inset)
    if scour and lines:
        from .scour import WornEdge
        # Keep the worn face above the mortar, even at maximum recess.
        if bed_top is not None:
            scour = min(scour, .85*(d*.5-recess-bed_top))
        face = WornEdge(face, lines, scour, h, d, rows)
    if irregular:
        from .fieldstone import lay_cells
        return lay_cells(cut.rng, face, size, rows, columns, joint, bevel, wear,
                         variation, recess, holes, bed_top, lines, fracture)
    rng = cut.rng
    # Change the pitch of each course independently. Limit the tilt of
    # each flag to less than half the joint at either end.
    weights = [rng.uniform(1-.55*variation, 1+.55*variation) for _ in range(rows)]
    row_scale = h/sum(weights)
    bottom = -.5*h
    lower = 0.
    previous = {}
    # Use two intersecting, metre-scale waves to group nearby damp flags.
    # This weather field is evaluated here, separate from the wear tracks.
    a, b = rng.random()*tau, rng.random()*tau
    for j, weight in enumerate(weights):
        rise = weight*row_scale
        upper = 0. if j == rows-1 else rng.uniform(-.17, .17)*variation*rise/w
        pieces = [rng.uniform(1-variation, 1+variation) for _ in range(columns+j%2)]
        if j%2:
            pieces[0] *= .5
            pieces[-1] *= .5
        scale = w/sum(pieces)
        x = -.5*w
        for i, piece in enumerate(pieces):
            width = piece*scale
            if min(width, rise) <= joint+.01:
                raise ValueError("the joint leaves too little room for a flag")
            cx, cy = x+.5*width, bottom+.5*rise
            x += width
            if (j, i) in holes:
                continue
            tile = choose_tile(rng, previous, i, j, cx, cy, lines, a, b)
            shear = rng.uniform(-.82, .82)*joint/width
            split = None
            if fracture and min(width, rise)-joint >= .19:
                # Take a copy of the sequence here. More or fewer faults
                # must never shuffle the course or its neighbours' grain.
                from random import Random
                split = Random(0)
                split.setstate(rng.getstate())
                if split.random() >= fracture:
                    split = None
            _slab(face, rng, (cx, cy, shear, lower, upper), (width-joint, rise-joint, d),
                  tile, bevel, wear, recess, bed_top, split)
        bottom += rise
        lower = upper


def _stroke(data, n, p, q, radius, depth):
    """Rasterise a short chipped groove with a coverage ramp at each edge."""
    x, y = p
    a, b = q
    dx, dy = a-x, b-y
    k = 1./max(1e-12, dx*dx+dy*dy)
    pad = radius+1.
    left = max(0, int(min(x, a)-pad))
    right = min(n, int(max(x, a)+pad)+1)
    for j in range(max(0, int(min(y, b)-pad)), min(n, int(max(y, b)+pad)+1)):
        py = j+.5-y
        for i in range(left, right):
            px = i+.5-x
            t = (px*dx+py*dy)*k
            t = 0. if t < 0 else 1. if t > 1 else t
            s = (radius+.55-hypot(px-dx*t, py-dy*t))/max(.9, radius*.72)
            if s > 0:
                data[j*n+i] = max(data[j*n+i], depth*min(1., s))


def _marks(n, tooth, use, rng):
    """Branching splits, drifted stone-dresser strokes and deep edge flakes."""
    from array import array
    from math import cos
    splits = array("f", [0.])*(n*n)
    marks = array("f", [0.])*(n*n)

    def branch(a, b, r, depth=0):
        dx, dy = b[0]-a[0], b[1]-a[1]
        if depth >= 6 or hypot(dx, dy) < n/54:
            _stroke(splits, n, a, b, r*rng.uniform(.66, 1.3), rng.uniform(.68, 1.))
            return
        t = rng.uniform(.38, .62)
        u = rng.uniform(-.206, .206)
        c = (a[0]+t*dx-u*dy, a[1]+t*dy+u*dx)
        branch(a, c, r, depth+1)
        branch(c, b, .91*r, depth+1)
        if depth < 3 and rng.random() < .54:
            sign = rng.choice([-1, 1])*rng.uniform(.16, .38)
            branch(c, (c[0]+.28*dx-sign*dy, c[1]+.28*dy+sign*dx), r*.64, depth+2)

    split = rng.random()
    if split < .67:
        y = n*rng.uniform(.13, .82)
        if split < .22:
            tip = (1.02*n, n*rng.uniform(.09, .86))
        else:
            tip = (n*rng.uniform(.29, .74), y+n*rng.uniform(-.62, .62))
        branch((0., y), tip, tooth*rng.uniform(.0021, .0054))
    # Rows of short dragged tooth marks survive on protected corners.
    for _ in range(rng.randint(2, 7)):
        x, y = rng.random()*n, rng.random()*n
        t = rng.uniform(.12, 1.32)
        dx, dy = cos(t), sin(t)
        for k in range(rng.randrange(4, 11)):
            length = tooth*rng.uniform(.013, .073)
            offset = tooth*rng.uniform(-.004, .004)
            a, b = x+offset*dx, y+offset*dy
            _stroke(marks, n, (a, b), (a+dx*length, b+dy*length),
                    tooth*rng.uniform(.0008, .0023), rng.uniform(.21, .7)*(1-.62*use))
            drift = tooth*rng.uniform(.006, .011)
            x -= dy*drift
            y += dx*drift
    return splits, marks


def _panel(spec, seed, index):
    from random import Random
    from .materials import _byte, _clamp, _noise
    from .space import seed_for
    n = spec.resolution//GRID
    use, retention = ((k+.5)/GRID for k in divmod(index, GRID))
    rng = Random(seed_for(seed, f"bed_{index}"))
    tone = rng.uniform(.923, 1.065)
    tint = rng.uniform(.061, .337)
    rim = rng.uniform(.72, 1.18)
    tilt = rng.uniform(-.012, .012)
    wear = spec.wear
    splits, marks = _marks(n, spec.resolution/spec.span, use, rng)
    fields = zip(_noise(n, rng, 3, 5), _noise(n, rng, 9, 13), _noise(n, rng, 18, 21),
                 _noise(n, rng, 52, 61), _noise(n, rng, 112, 137), _noise(n, rng, 238, 233),
                 _noise(n, rng, 29, 53), splits, marks)
    # Distinct weather scales. In a worn lane the coarse tooth is rubbed
    # smooth and rain can collect in the same hollows that darken the grain.
    for i, (bed, bands, c, d, e, f, flake, fault, pick) in enumerate(fields):
        x, y = (i%n+.5)/n, (i//n+.5)/n
        grain = rng.random()-.5
        margin = min(x, y, 1.-x, 1.-y)
        weak = .68*c+.36*d+.21*e
        spall = _clamp((weak-.217)*1.71)
        brink = rim*.014+wear*(.016*d+.006*e+.037*spall+.009*c)
        fade = _clamp((margin-brink)*51.)
        edge = 1.-fade*fade*(3.-2.*fade)
        soil = _clamp((.078-margin+.067*weak)*13.)*(1.-.49*use)
        joint = _clamp((.025-margin)*98.)
        pit = _clamp((.53*e+.64*f+.23*c+.27*grain-.493)*2.97)
        fossil = _clamp((.72*d+.51*e+.2*f+.19*grain-.63)*2.97)
        rift = fault*wear
        trace = abs(.86*bands+.33*bed+.31*c+.153*flake+.079*e+.03*grain)
        calcite = _clamp((.069-trace)*19.)*_clamp(.17+.71*bed+.34*d)
        # Keep the weathered faces of the joint matte even where pale lime
        # and a broken edge displace its dark border.
        apron = _clamp((.058-margin+.013*flake)*31.)
        exposed = _clamp(1.05-apron-.43*edge-.31*soil)
        polish = use*exposed
        scale = .94-.48*polish
        defects = wear*(.122*fossil+.26*pit+.126*pick)+.4*rift
        ridge = .074*bed+.064*bands+.028*c+.031*d+.012*flake
        height = .729+ridge+scale*(.026*e+.02*f+.033*grain)-defects
        height -= (.174+.079*d)*edge+.099*joint
        # Rain gathers in the same hollows visible when dry. Fill the pores
        # to a common level, leaving the edge of each puddle rougher.
        level = .59+.059*polish+.121*retention+tilt
        basin = _clamp((level-.713-ridge+.011*c)*26.)*exposed
        rain = spec.wet*_clamp(.45+.34*polish+.167*retention-.16*c+.49*basin+.13*weak-.31*soil)
        pool = spec.wet*basin
        height += pool*max(0., level-height)
        dye = _clamp(tint+.177*(1.-use)+.093*bands+.081*c+.128*flake+
                     .127*weak+.24*soil+.183*pool+.31*rift+.17*edge-.29*calcite)
        value = tone*(.998+.038*bed+.056*bands+.047*c+.068*d+.087*e+.114*f+
                      .123*grain+.047*flake+.229*calcite-.092*pool)
        value *= (1.-.15*rain)*(1.-.119*soil-.156*edge-.175*joint)
        value *= 1.-.61*rift-.316*pit-.16*fossil-.088*pick
        finish = spec.roughness+.074*c+.048*d+.034*e+.024*f+.144*soil
        finish += .194*apron+.161*edge+.086*pick+.227*rift+.115*pit
        finish -= .39*rain+.12*pool+.052*polish
        yield _byte(255*height), dye, value, _byte(255*max(.165, finish)), 0


def grains(spec, seed):
    """Interleave tool and weather studies into one indexed texture tile."""
    from itertools import islice
    side = spec.resolution//GRID
    for row in range(GRID):
        panels = [_panel(spec, seed, row*GRID+col) for col in range(GRID)]
        for _ in range(side):
            for panel in panels:
                yield from islice(panel, side)
