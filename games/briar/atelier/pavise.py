"""The gate shield, shaped around the office's fixed grip and working face."""
from math import cos, exp, pi, sin
from random import Random
from . import vigil
from .cut import Z, lin, locus, mix, smooth
from .palette import BRASS, HIDE, INK, OLD, WHEAT, nail, score, stroke

# Black pitch over elm, protected by an iron binding. The waxy gilding
# on the three pears has worn through to the softer metal at the waist.
ELM = dict(vigil.BARK, colour=(113, 81, 57), board=.089, rough=.62)
PITCH = dict(vigil.BLACK, ground=ELM, colour=(36, 36, 39), chip=.502, rough=.536, soil=.895)
STRAP = dict(vigil.IRON, tint=(161, 151, 129), rough=.427, wear=.81, scratch=.79,
             coat=dict(colour=(63, 54, 46), rough=.409, metal=.68, hold=-.037))
COPPER = dict(OLD, tint=(173, 125, 74), rough=.459, film=.89,
              patina=dict(amount=.44, bloom=(78, 105, 85), deep=(56, 38, 23)))
LEAF = dict(BRASS, tint=(225, 178, 98), film=.48, filmColour=(124, 84, 37), rough=.426)
GOLD = dict(name="plain", colour=(237, 191, 112), rough=.399, metal=.569, vary=.62, bump=.00021)
SMUT = (55, 39, 23)


def _depth(x, y):
    """Press inward at the impact and roll the metal up at the lip."""
    z = vigil._depth(x)+.67*sin(x*.057)+.42*cos(x*.012+y*.046)
    for dx, dy, rx, ry, depth in ((-171, -74, 47, 57, 14), (242, 205, 48, 85, 9.2),
                                  (-231, 354, 72, 39, 13), (-127, -252, 29, 68, 11),
                                  (35, -287, 73, 31, 8.3), (286, 479, 43, 35, 8)):
        r = ((x-dx)/rx)**2+((y-dy)/ry)**2
        z += depth*(1.16*exp(-r*1.67)-.16*exp(-r*.36))
    return z


def _outline():
    outline = vigil._OUTLINE
    for j in range(len(outline)-1):
        a, b = outline[j], outline[j+1]
        steps = max(1, round((b[0]-a[0])/35.))
        for i in range(steps):
            t = i/steps
            yield mix(a[0], b[0], t), mix(a[1], b[1], t), 47*smooth(j+t, 11, 16)
    yield *outline[-1], 47.


def _rows(side, cols):
    rows = []
    for y, width, rise in _outline():
        points = []
        for u in locus(-1., 1., cols):
            # Axe bites fold the rim at the leading corner.
            notch = (10.3*exp(-((y-384)/27)**2)+7.2*exp(-((y+83)/31)**2)) if u<0 else (
                     12.5*exp(-((y-214)/28)**2)+6.7*exp(-((y+269)/33)**2))
            x = (width-notch*u**8)*u
            dy = y+rise*(1.-abs(u))
            z = _depth(x, dy)
            points.append((x, dy, z if side<0 else mix(z, vigil._depth(x), .67)+25.))
        rows.append(points)
    return rows


def _field(c, rng):
    # The grain is not laid out parallel to the taper of the shield.
    for x in (-260, -175, -88, 0, 88, 175, 260):
        guide = [(.5+x/(2*w), t) for t, (_, w, _) in zip(c.vs, _outline()) if w>abs(x)+4]
        stroke(c, guide, 3.2, (19, 16, 15), depth=-.00126, shade=.64)
        stroke(c, [(u+.003, t) for u, t in guide], 1.4, (92, 75, 58), opacity=.52, depth=.00035)
    # A thin band of chased thorns follows both sloping sides. Near the
    # heel the thorns disappear below the shoe.
    for sign in (-1, 1):
        def uv(d, v):
            width = c.at(1., v)[0][0]-c.at(0., v)[0][0]
            return .5+sign*(.5-d*.001/max(.001, width)), v
        for pad in (42, 69):
            stroke(c, [uv(pad, t) for t in locus(.224, .945, 31)], 2.4, (161, 119, 72),
                   opacity=.85, metal=.6, rough=.42, depth=-.00043)
        for t in locus(.254, .936, 14):
            stroke(c, [uv(55, t-.027), uv(44, t-.004), uv(55, t+.014),
                       uv(64, t-.003), uv(55, t-.014)], 1.84, (131, 95, 55),
                   metal=.62, shade=.16, depth=-.00058)
            nail(c, *uv(55, t-.002), 3.2, (176, 136, 81))
        # Rain has washed down from those studs.
        for t in locus(.312, .934, 18):
            u, v = uv(rng.uniform(38., 62.), t)
            c.mark("blot", x=u*c.w, y=v*c.h, r=rng.uniform(.004, .011),
                   run=rng.uniform(1.7, 5.), hard=.18, opacity=.47,
                   colour=rng.choice(((87, 48, 30), (26, 22, 21))), rough=.71, metal=.02)
    # Compressed fibres where a strike drags off the black coat. Split
    # the broken pitch on the side the blow exits. The bare tracks
    # show the bright edges of a few embedded fragments.
    blows = ((.024, .79, .306, .077, 9.1), (.108, .767, .144, .049, 5.),
             (.431, .429, .56, .198, 10.1), (.512, .387, .312, .141, 4.),
             (.042, .317, .184, .05, 7.3), (.743, .31, .178, -.136, 8.6),
             (.746, .774, .189, .058, 6.1), (.081, .561, .126, -.056, 5.3))
    for u, v, dx, dy, w in blows:
        def rag(t, offset):
            return u+dx*t, v+dy*t+.0014*sin(14*t)+offset
        colour = rng.choice(((118, 79, 45), (155, 106, 62), (126, 91, 61)))
        for j in range(13):
            t = rng.uniform(.071, .89)
            dt = rng.uniform(.037, .142)
            a, d = rng.uniform(-.0023, .0037), rng.uniform(-.003, .003)
            stroke(c, [rag(t, a), rag(t+dt*.5, a+d*.32), rag(t+dt, a+d)],
                   rng.uniform(.83, w), colour, depth=-.00084, taper=.011,
                   rough=.72, shade=.51, opacity=rng.uniform(.31, .88))
        stroke(c, [rag(t, .0011) for t in lin(17)], w*.24, (34, 22, 14),
               depth=-.0025, rough=.88, shade=.63, taper=.076)
        for j in range(44):
            t = rng.random()
            x, y = c.xy(*rag(t, rng.uniform(-.006, .01)))
            c.mark("blot", x=x, y=y, r=rng.uniform(.00077, .0046), hard=.66,
                   run=rng.uniform(.56, 1.16), opacity=.73, h=-.00061,
                   colour=rng.choice((INK, (151, 107, 54), (74, 49, 29))))
            if j%7==0:
                stroke(c, [rag(t, 0.), rag(t+.081, -.0014)], 1.84,
                       (167, 146, 115), metal=.46, depth=.00071, taper=.013, opacity=.69)
    for _ in range(52):
        u, v = rng.uniform(.012, .988), rng.uniform(.09, .956)
        r = rng.uniform(.006, .047)
        stroke(c, [(u, v), (u+r, v+r*rng.uniform(-1.6, .85))],
               rng.uniform(.9, 3.2), (121, 93, 66), depth=-.00071,
               shade=.42, taper=.018, opacity=rng.uniform(.36, .55))
    # Capillary staining above the toe and old rain down the planks.
    for _ in range(182):
        u, v = rng.uniform(.06, .94), rng.uniform(.12, .344)
        x, y = c.xy(u, v)
        c.mark("blot", x=x, y=y, r=rng.uniform(.0015, .012),
               run=rng.uniform(1., 4.6), opacity=.86*(1.-smooth(v, .19, .36)), hard=.47,
               colour=rng.choice(((64, 51, 35), (86, 62, 42), (23, 18, 19))), rough=.692)
    for _ in range(92):
        v = rng.uniform(.32, .969)
        u = rng.uniform(.11, .89)
        dv = rng.uniform(.024, .2)
        stroke(c, [(u, v), (u-.005, v-dv*.51), (u+(u-.5)*dv, v-dv)],
               rng.uniform(.71, 3.71), rng.choice(((25, 16, 15), (88, 61, 43))),
               opacity=rng.uniform(.18, .41), rough=rng.uniform(.49, .74),
               depth=-.00035, shade=.18, taper=.038)


def _binding(h, edge, side):
    # Traverse the front inwards over both returns of a forged U-section.
    # The edge rises at every point where a rivet draws it down to the elm.
    rows = []
    for t, (x, y, z) in zip(lin(len(edge)), edge):
        taper = .18+.82*smooth(y, -591, -405) if side else 1.
        sections = []
        for inset, lift in ((0, 1), (2, 7), (8, 8.5), (11, 5), (23, 5), (28, 7), (32, 1.6)):
            u = x-side*inset*taper
            v = y-(0 if side else inset)
            sections.append((u, v, _depth(u, v)-lift*taper-1.6*sin(21*t+.56)*taper))
        rows.append(sections)
    trim = h.sheet(rows, STRAP, flip=side<=0, density=1.03, free="u0 u1 v0 v1")
    h.trim(trim, COPPER, u=.24, r=2.7, n=5)
    stroke(trim, [(.41, .02), (.41, .98)], 1.54, WHEAT, metal=.81, depth=-.0004)
    for t in locus(.155 if side else .044, .941 if side else .956, 14 if side else 8):
        h.pin(trim, LEAF if side else COPPER, .599, t, 7.3, n=8, lift=.41)
        nail(trim, .599, t, 10.1, (86, 61, 43), h=.0011)
    rng = Random(1586+side)
    for t in (.235, .412, .731, .858):
        for j in range(11):
            v = t+rng.uniform(-.015, .015)
            score(trim, (.046, v), (rng.uniform(.26, .97), v+rng.uniform(-.017, .017)),
                  rng.uniform(.79, 3.61), (184, 176, 148), depth=.76)


def _returns(h, rear):
    # The iron wraps back onto the elbow side of the pavise. Clinched
    # spikes sit in staggered rows to avoid splitting narrow boards.
    for sign in (-1, 1):
        rows = []
        for row in rear:
            x, y, z = row[0 if sign<0 else -1]
            t = .19+.81*smooth(y, -590, -354)
            r = []
            for inset, up in ((0, -3), (3, 4), (24, 6), (30, 2)):
                u = x-sign*inset*t
                r.append((u, y, z+up+vigil._depth(u)-vigil._depth(x)))
            rows.append(r)
        edge = h.sheet(rows, STRAP, flip=sign>0, free="u0 u1", density=.696)
        for i, v in enumerate(locus(.15, .948, 14)):
            u = .491+.132*(i%2)
            nail(edge, u, v, 6.14, (139, 106, 65))
            score(edge, (u-.073, v-.009), (u+.092, v+.008), 2.13)
    rows = []
    for x, y, z in rear[-1]:
        rows.append([(x, y-d, z+offset) for d, offset in
                     ((0, -3.), (2., 4.), (19., 5.), (23., -2.))])
    cross = h.sheet(rows, STRAP, free="u0 u1", density=.63)
    for v in locus(.054, .946, 8):
        nail(cross, .49, v, 5.62, (139, 106, 65))


def _shoe(h):
    rows = []
    for y, width, _ in _outline():
        if y>-305.: break
        pts = []
        for u in locus(-1., 1., 17):
            t = smooth(y, -537, -316)
            x = u*width*(.96-.212*t)
            v = y + t*(97.*(1.-abs(u))**2-36.*cos(pi*u)**2)
            pts.append((x, v, _depth(x, v)-4.5-(1.-abs(u))**3*(1.44-.95*t)))
        rows.append(pts)
    rest = h.sheet(rows, STRAP, flip=True, density=1.14, free="u0 u1 v1")
    h.trim(rest, COPPER, v=1., r=2.74)
    for sign in (-1, 1):
        for t in (.29, .72):
            h.pin(rest, LEAF, .5+sign*.334, t, 5.61)
        stroke(rest, [(.5+sign*.46, .124), (.5+sign*.41, .53), (.5+sign*.438, .974)],
               2.7, WHEAT, depth=.00043, metal=.73)
    h.pipe(COPPER, [row[8] for row in rows], r=2.78, n=6, guide=Z)
    h.bead(COPPER, (0, -571, -139), (15, 19, 10.6), n=12, steps=5)


def _fruit(h, x, y, tilt, size):
    """Chased castings. The veins turn with each side of the fruit."""
    def at(u, v, height):
        a = x+size*(u*cos(tilt)-v*sin(tilt))
        b = y+size*(u*sin(tilt)+v*cos(tilt))
        # Leave the ends of the stem and the shoe inside the plane
        # of the returned rim when the shield falls on its face.
        depth = _depth(a, b)
        return a, b, depth-height*(.574-.175*exp(-a*a/2700.))
    rng = Random(round(981+x))
    bend = rng.uniform(-4., 7.)
    form = [(-67, 1, 1), (-66, 22, 8), (-61, 38, 13), (-52, 48, 16),
            (-39, 57, 19), (-19, 58, 18), (-6, 54, 17), (8, 44, 14),
            (24, 31, 12), (43, 23, 9), (57, 21, 7), (69, 14, 5), (72, 0, 0)]
    def curve(v):
        return 2.4*sin(v*.05)+bend*(v/72.)**3
    def pear(p, a, t):
        u, v, z = p
        w = 1.+.041*cos(5*a+.486*t)+.014*cos(7*a)
        return at(u*w+curve(v), v, 3.-z*w)
    cast = h.loft(GOLD, form, 22, warp=pear, density=1.79, caps="l")
    for sign in (-1, 1):
        for j in range(2 if sign<0 else 1):
            u = sign*(j*.041+.103)
            stroke(cast, [(.5+u*.36, .046), (.5+u*.97, .264), (.5+u, .496),
                          (.5+u*.69, .623), (.5+u*.51, .733-.108*j)],
                   1.5, (149, 91, 39), smooth=19, metal=.63, depth=-.00059,
                   opacity=.68, taper=.027, shade=.14)
    for _ in range(69):
        u = .5+rng.choice((-1, 1))*rng.uniform(.09, .259)
        v = rng.uniform(.038, .863)
        a, d = cast.xy(u, v)
        cast.mark("blot", x=a, y=d, r=rng.uniform(.00091, .0043), h=-.00051,
                  opacity=rng.uniform(.39, .87), metal=.346, rough=.537,
                  colour=rng.choice((SMUT, (101, 57, 31), (179, 123, 66))))
    stroke(cast, [(.476, .031), (.502, .088), (.534, .031)], 2.5,
           (134, 91, 44), depth=-.00123, taper=.01)
    # Fold the edge of the gilding under the casting and set into pitch.
    rim = [at(w+1.7+curve(v), v, 3.8) for v, w, _ in form[:-1]]
    rim.append(at(curve(72), 72, 3.8))
    rim += [at(-w-1.7+curve(v), v, 3.8) for v, w, _ in reversed(form[:-1])]
    h.pipe(COPPER, rim, r=3.92, n=6, guide=Z, loop=True)
    h.pipe(COPPER, [(*at(dx, dy, 5.), r) for dx, dy, r in
                   ((curve(57), 57, 7.8), (bend*.5, 72, 6.6), (-2, 81, 5.6),
                    (7, 94, 5), (21, 102, 4.1), (26, 95, 1.))], n=7, steps=10, guide=Z)
    for sign in (-1, 1):
        points = []
        for t in lin(10):
            mid = -2+sign*(1+66*t)
            spread = .91+13.5*sin(t*pi)
            level = 81+t*23+sin(pi*t)*11-7*sign*t
            points.append([at(mid, level-spread, 3.6), at(mid, level, 4+8*sin(t*pi)),
                           at(mid, level+spread, 3.6)])
        leaf = h.sheet(points, LEAF, flip=sign<0, free="u0 u1")
        h.pipe(GOLD, [p[1] for p in points], r=1.7, n=5, guide=Z)
        for j in range(4):
            for u in (.072, .928):
                stroke(leaf, [(.5, .131+.152*j), (u, .25+.152*j)], 1.36,
                       (128, 87, 46), metal=.56, depth=-.00043, taper=.005)


def _saddle(h):
    # The fist stays at the centre of the grip. The iron forks
    # return to one side so the forearm can lie across the handle.
    grip = h.loft(HIDE, [(-58, 14, 14), (-48, 16, 16), (-32, 15, 15),
                   (14, 15, 15), (43, 16, 16), (58, 14, 14)], 15, caps="lh")
    for v in lin(7):
        stroke(grip, [(0., .072+v*.74), (1., .178+v*.74)],
               2.8, INK, depth=-.00063, rough=.71)
    for sign in (-1, 1):
        turn = [(-1, 49, 0, 13), (-6, 55, -4, 12), (-17, 59, -14, 9.7),
                (-34, 60, -26, 10), (-50, 64, -39, 11), (-62, 77, -54, 11),
                (-69, 97, -68, 13), (-75, 129, -88, 14), (-77, 156, -114, 22)]
        fork = h.pipe(STRAP, [(x, y*sign, z, r) for x, y, z, r in turn],
                      guide=Z, steps=17, n=10, caps="lh", free="v0 v1")
        stroke(fork, [(.41, .15), (.41, .84)], 1.94, WHEAT, depth=-.00058, metal=.79)
        y = 154*sign
        length = 207. if sign>0 else 158.
        beam = h.pipe(STRAP, [(x, y, vigil._depth(x)+29., 11., 23.)
                          for x in locus(-length, length, 17)], n=9, guide=Z, caps="lh")
        for u in (.08, .361, .73, .92):
            # Flush nail heads on the elbow side.
            h.pin(beam, COPPER, .755, u, r=6.9, n=7)
        h.bead(COPPER, (-76., y, -91.), (22., 20., 9.), n=11, steps=4)


def gate(b):
    h = b.form(17)
    front = _rows(-1, 33)
    hull = h.sheet(front, PITCH, flip=True, density=1.46, free="u0 u1 v0 v1")
    _field(hull, Random(8199))
    rear = _rows(1, 33)
    wood = h.sheet([r[::2] for r in rear], ELM, density=.77)
    for u in (.166, .333, .5, .667, .834):
        stroke(wood, [(u, .04), (u, .951)], 2.72, INK, depth=-.0012)
    # Hold the outside faces apart with a mortised iron web.
    def ring(rows):
        return (rows[0]+[r[-1] for r in rows[1:]]+list(reversed(rows[-1][:-1]))
                +[r[0] for r in reversed(rows[1:-1])])
    a, d = ring(front), ring(rear)
    web = h.sheet([a+[a[0]], d+[d[0]]], STRAP, wrap=True, free="v0 v1")
    stroke(web, [(0., .51), (1., .51)], 2.41, (133, 95, 66), depth=-.00061, metal=.74)
    for side in (-1, 1):
        _binding(h, [r[0 if side<0 else -1] for r in front], side)
    _binding(h, front[-1], 0)
    _returns(h, rear)
    _shoe(h)
    _saddle(h)
    for x, y, tilt, s in ((0, 307, -.036, 1.168), (-106, 103, -.136, 1.095), (108, 108, .188, 1.107)):
        _fruit(h, x, y, tilt, s)
