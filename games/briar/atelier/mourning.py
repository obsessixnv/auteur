"""Avel's court dress. Pewter wool, silk voided work and gold couching."""
from math import cos, sin, pi
from .cut import X, Y, pair, smooth, arc, locus
from .palette import OLD, WHEAT, stroke, leaf, dash
from .likeness import VEIL, DAMASK, GRIEF
from .crescent import GOLD

# A continuous repeat woven in the same wool. Only the borders and detached
# drops have any true metal thread. The relief catches the light on the bias.
SILVER = dict(colour=(91, 80, 63), dull=(58, 52, 48), silk=(57, 48, 42),
              wear=.143, tied=.43, tarnish=.15, metal=.16, h=.00062, rough=.61)
DARK = dict(SILVER, colour=(69, 61, 52), dull=(41, 38, 35), silk=(41, 38, 35))
COUCH = dict(SILVER, colour=(213, 164, 87), dull=(133, 87, 47), silk=(107, 70, 38),
             wear=.203, metal=.57, rough=.45, tarnish=.17)
SMOKE = dict(VEIL, colour=(37, 34, 33), weft=(31, 29, 27), rough=.68, wrinkle=.56)


def brocade(chart, count, repeats, u0=.061, u1=.939, v0=.101, v1=.834, tint=DARK):
    """Staggered pear ogives with a sprout taking root in each knot."""
    width, length = (u1-u0)/count, (v1-v0)/repeats
    for j in range(repeats):
        v = v0+length*j
        for i in range(count):
            u = u0+width*(i+.5)
            def point(x, y):
                return chart.xy(u+x*width, v+y*length)
            for sign in (-1, 1):
                line = [(0., 0.), (.27, .16), (.47, .24), (.49, .42),
                        (.42, .61), (.19, .727), (0., 1.)]
                chart.mark("stitch", pts=[point(sign*x, y) for x, y in arc(line, 14)],
                           angle=-.67*sign, width=.00297, **tint)
                for x, y, a, b in ((.05, .112, .331, .41), (.32, .663, .47, .858)):
                    blade, _ = leaf(point(sign*x, y), point(sign*a, b),
                                    .109*width*chart.w, bow=-.23*sign)
                    chart.mark("stitch", pts=blade, angle=.48*sign, **tint)
            outline = [(-.09, .264), (-.19, .345), (-.16, .455), (-.07, .562), (-.02, .651),
                       (.06, .628), (.083, .525), (.188, .441), (.198, .32), (.113, .266)]
            chart.mark("stitch", pts=[point(x, y) for x, y in outline], **tint)
            line = [(.012, .426), (-.022, .541), (.061, .663), (.194, .715)]
            stroke(chart, [(u+x*width, v+y*length) for x, y in line], 1.77, (46, 34, 27),
                   depth=-.00043, smooth=9)


def border(chart, count, start=.052, end=.948, v=.075):
    """An applied cord with paired leaves following the seam."""
    chart.mark("stitch", pts=[chart.xy(start, v), chart.xy(end, v)], width=.0052, **COUCH)
    for j, u in enumerate(locus(start, end, count*2+1)[1:-1]):
        d = (end-start)/(count*2)
        for side in (-1, 1):
            x = u+side*.78*d
            y = v+(.039 if j%2 else -.029)
            blade, _ = leaf(chart.xy(u, v), chart.xy(x, y), .0098, bow=.22*side)
            chart.mark("stitch", pts=blade, angle=side*.51, **COUCH)


def veil(b):
    # The crown holds the first pleats. The cloth goes over a low cut in
    # the standing collar, follows the back and comes free over the skirt.
    # No extra simulated joints are needed for the short court veil.
    def weight(p):
        y = p[1]
        if y > -195:
            return pair(3, 2, smooth(y, 62., -188.))
        if y > -553:
            return pair(2, 1, smooth(y, -407., -552.))
        return pair(1, 0, smooth(y, -598., -774.))
    cloth = b.seam(3, weight)
    # Centre-line drop, half spread, clearance from the spine and wrap.
    sections = [(112, 78, 100, 54), (92, 82, 124, 68), (67, 87, 139, 49),
                (35, 101, 162, 46), (0, 115, 181, 47), (-57, 132, 213, 46),
                (-106, 157, 229, 49), (-163, 187, 238, 57), (-221, 193, 231, 53),
                (-298, 206, 225, 57), (-364, 213, 219, 65), (-411, 221, 215, 72),
                (-484, 228, 213, 69), (-542, 231, 214, 75), (-606, 241, 238, 81),
                (-661, 248, 265, 87), (-715, 256, 291, 84), (-768, 268, 315, 86),
                (-807, 275, 341, 91), (-839, 278, 356, 92), (-849, 279, 357, 92)]
    surface = []
    for y, w, z, wrap in reversed(sections):
        row = []
        high = smooth(y, 48., -242.)
        loose = smooth(y, -381., -842.)
        for t in locus(-1., 1., 37):
            r = t*pi
            scallop = .5+.5*cos(r*6.)
            fold = sin(6*r+.004*y)+.46*cos(9*r-.002*y)+.19*cos(11*r)
            x = w*t+loose*(13*sin(3*r+.003*y)-32)
            drop = 23.7*scallop*high-12.4*cos(2*r)
            edge = 138.*abs(t)**3+drop+31*sin(3*r+.5)-14*cos(4*r)
            row.append((x, y+loose*edge+4.*sin(4*r)*high, z-wrap*t*t+fold*(4+17*high)))
        surface.append(row)
    front = cloth.sheet(surface, SMOKE, free="v0 u0 u1", density=1.23)
    cloth.sheet(surface, DAMASK, flip=True, density=.48)
    brocade(front, 4, 5, v0=.133, v1=.904, tint=SILVER)
    border(front, 9)
    for u in (.033, .967):
        stroke(front, [(u, .023), (u, .942)], 5.3, (196, 146, 77),
               metal=.49, rough=.53, depth=.00071)
        stroke(front, [(u+.013, .023), (u+.013, .942)], 2.4, (123, 92, 63), depth=.00039)
    for v in (.023, .11):
        stroke(front, [(.018, v), (.982, v)], 3.21, WHEAT, metal=.51, depth=.00065)
    cloth.trim(front, GOLD, v=0., n=5, r=3.12)
    for side in (0, -1):
        cloth.pipe(GRIEF, [row[side] for row in surface], n=6, r=4.21, guide=X)
    dash(front, side="u", pitch=6., inset=5.)


def bodice(h):
    # Separate stays cover the lames. The long point sits over the girdle
    # and accentuates the narrow natural waist above it on the recovery.
    rows = []
    pattern = [(-96, 7, 159), (-77, 29, 158), (-52, 58, 158), (-16, 86, 157),
               (12, 114, 157), (51, 135, 155), (99, 144, 151),
               (129, 145, 152), (156, 137, 152), (177, 108, 151)]
    for y, w, dist in pattern:
        row = []
        for u in locus(-1., 1., 27):
            x = u*w
            fall = .16*w*sin(pi*.5*u)**2
            d = 49*(x/141.)**2 + .031*w*abs(sin(4*pi*u))
            row.append((x, y+fall, -dist+d))
        rows.append(row)
    face = h.sheet(rows, SMOKE, flip=True, density=1.23, free="u0 u1 v0")
    h.lining(face, DAMASK)
    brocade(face, 3, 2, v0=.11, v1=.95, tint=SILVER)
    for u in (0., 1.):
        h.trim(face, GOLD, u=u, r=4.16, n=7, lift=1.2)
        v = .047+u*.906
        stroke(face, [(v, .121), (v, .963)], 3.22, WHEAT, metal=.5, depth=.00069)
    h.trim(face, GRIEF, u=.5, r=5.74, lift=1.8, n=7)
    for j in range(7):
        v = .2+j*.111
        for s in (-1, 1):
            u = .5+s*(.111 if j>0 else .19)
            h.pin(face, GOLD, u, v, 4.1)
            p, _ = h.place(face, u, v, 2.7)
            q, _ = h.place(face, .5, v-.072, 4.6)
            h.pipe(OLD, [p, q], r=2.31, n=5, guide=Y)
