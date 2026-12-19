"""Paint vector cartoons into one colour, normal and finish set for a glass stock."""

from math import ceil, hypot, sin
from random import Random

from .materials import _byte, _clamp, _colour, _noise, _surface, png


def _fill(colour, lead, n, clip, points, rgb):
    """Even-odd fill of a simple or self-intersecting region, sampled at centres."""
    x0, y0, x1, y1 = clip
    rows = {}
    for i, p in enumerate(points):
        (x, y), (a, b) = sorted((p, points[i-1]), key=lambda v: v[1])
        for j in range(max(y0, ceil(y-.5)), min(y1, ceil(b-.5))):
            rows.setdefault(j, []).append(x+(j+.5-y)*(a-x)/(b-y))
    for j, row in rows.items():
        row.sort()
        for a, b in zip(row[::2], row[1::2]):
            l, r = max(x0, ceil(a-.5)), min(x1, ceil(b-.5))
            if r > l:
                start, stop = j*n+l, j*n+r
                colour[3*start:3*stop] = rgb*(stop-start)
                lead[start:stop] = bytes(stop-start)


def _line(colour, lead, n, clip, points, rgb, radius, metal, stretch):
    """Round joins and a one-pixel coverage ramp on all the freehand work."""
    x0, y0, x1, y1 = clip
    sx, sy = stretch
    pad_x, pad_y = radius*sx+1., radius*sy+1.
    for (x, y), (a, b) in zip(points, points[1:]):
        dx, dy = a-x, b-y
        u, v = dx/sx, dy/sy
        k = 1./max(1e-12, u*u+v*v)
        # Bound each row to the part of the stroke that can touch it.
        for j in range(max(y0, int(min(y, b)-pad_y)), min(y1, ceil(max(y, b)+pad_y))):
            yy = j+.5-y
            if abs(dy) < pad_y:
                l, r = min(x, a)-pad_x, max(x, a)+pad_x
            else:
                first, last = sorted(((yy-pad_y)/dy, (yy+pad_y)/dy))
                l, r = sorted((x+dx*_clamp(first), x+dx*_clamp(last)))
                l, r = l-pad_x, r+pad_x
            yy /= sy
            for i in range(max(x0, int(l)), min(x1, ceil(r))):
                # The lead is round on paper. Undo atlas stretch to find
                # the closest point, then convert the edge ramp to pixels.
                xx = (i+.5-x)/sx
                t = _clamp((xx*u+yy*v)*k)
                ex, ey = xx-t*u, yy-t*v
                distance = hypot(ex, ey)
                coverage = radius+.5-distance
                if sx != sy and distance:
                    coverage = .5+(radius-distance)*distance/hypot(ex/sx, ey/sy)
                if coverage <= 0:
                    continue
                at = j*n+i
                if coverage >= 1:
                    colour[3*at:3*at+3] = rgb
                    lead[at] = metal
                else:
                    lead[at] = _byte(lead[at]+coverage*(metal-lead[at]))
                    for c, channel in enumerate(rgb):
                        pos = 3*at+c
                        colour[pos] = _byte(colour[pos]+coverage*(channel-colour[pos]))


def draw(panes, n):
    """Composite the pieces in drawing order. Clip excess paint to its atlas box."""
    colour, lead = bytearray(3*n*n), bytearray(n*n)
    for name, pane in panes.items():
        u, v, w, h = pane["box"]
        x, y = u*n, v*n
        bounds = (round(x), round(y), round(x+w*n), round(y+h*n))
        sx, sy = w*n/pane["size"][0], h*n/pane["size"][1]
        l, top, r, bottom = bounds
        if l >= r or top >= bottom:
            raise ValueError(f"{name} has no atlas pixels at resolution {n}")
        scale = (sx*sy)**.5
        # A proportional box rounded to the closest texel is still square
        # in drawing units. Larger differences stretch the painted stroke.
        stretch = ((1., 1.) if abs(sx-sy)*min(pane["size"]) <= .5
                   else (sx/scale, sy/scale))
        row = bytes(_colour(pane["ground"]))*(r-l)
        for j in range(top, bottom):
            colour[3*(j*n+l):3*(j*n+r)] = row
        for path in pane["paths"]:
            rgb = bytes(_colour(path["colour"]))
            points = [(x+a*sx, y+b*sy) for a, b in path["points"]]
            if path["kind"] == "fill":
                _fill(colour, lead, n, bounds, points, rgb)
            else:
                radius = .5*path["width"]*scale
                _line(colour, lead, n, bounds, points, rgb, radius,
                      0 if path["kind"] == "paint" else 255, stretch)
    return colour, lead


def _bloom(lead, n):
    """Shade the accretions around lead with a separable box filter."""
    radius = max(1, round(n*.005))
    size = 2*radius+1
    work = bytearray(n*n)
    for row in range(n):
        x = row*n
        raster = bytes(radius)+lead[x:x+n]+bytes(radius+1)
        total = sum(raster[:size])
        for i in range(n):
            work[x+i] = total//size
            total += raster[i+size]-raster[i]
    for x in range(n):
        raster = bytes(radius)+work[x::n]+bytes(radius+1)
        total = sum(raster[:size])
        for i in range(n):
            work[x+i*n] = total//size
            total += raster[i+size]-raster[i]
    return work


def bake_glass(spec, seed):
    n = spec.resolution
    colour, lead = draw(spec.panes, n)
    height, finish = bytearray(), bytearray()
    rng = Random(seed)
    fields = zip(_noise(n, rng, 39, 29), _noise(n, rng, 133, 87),
                 _noise(n, rng, 46, 218), _noise(n, rng, 328, 327),
                 _noise(n, rng, 619, 710), lead, _bloom(lead, n))
    # A warped cord in the glass catches the side light. Seeds and bubbles
    # disturb both transmission and reflection. Raised lead stays opaque.
    for i, (body, sheet, cord, grit, seed_glass, mask, proximity) in enumerate(fields):
        metal = mask/255.
        dust = rng.random()-.5
        band = sin(384.*(i//n)/n+3.17*body+1.28*sheet+.65*cord+.11*grit)
        # A long dark cord, sometimes twisted, is entrained in the glass.
        fold = _clamp((band+.53*body+.35*cord-.92)*2.1)
        bubble = _clamp((seed_glass+.46*grit+.29*dust-1.035)*7.)
        edge = proximity/255.*spec.wear
        grime = edge*(.46+.33*sheet+.23*grit+.26*dust)
        cloud = .15*body+.084*sheet+.089*cord+.065*band+.069*grit+.037*seed_glass
        value = (1.-metal)*(.988+cloud+.09*dust-.42*bubble*spec.wear-.25*fold-grime)
        value += metal*(.93+.26*grit+.36*sheet+.26*dust)
        tint = (.073*body-.038*cord+.022*dust)*(1.-metal)
        colour[3*i] = _byte(colour[3*i]*(value+tint))
        colour[3*i+1] = _byte(colour[3*i+1]*value)
        colour[3*i+2] = _byte(colour[3*i+2]*(value-tint))
        raised = .42+.078*body+.073*sheet+.055*cord+.041*band+.016*grit+.064*fold
        raised -= .21*bubble*spec.wear+.11*edge
        height.append(_byte(255*(raised*(1.-metal)+metal*(.817+.043*grit))))
        rough = spec.roughness+.046*grit+.033*sheet+.17*bubble-.052*spec.wet+.23*grime
        finish.extend((0, _byte(255*(rough*(1.-metal)+metal*(.49+.08*grit))),
                       _byte(222*metal)))
    normal, ao = _surface(spec, height, finish)
    result = dict(base=png(n, n, colour), normal=png(n, n, normal),
                  finish=png(n, n, finish), height=png(n, n, height, 1))
    if spec.relief:
        result["occlusion"] = png(n, n, ao)
    return result
