"""The body under the equipment: proportions, weights and close-fitting layers.

Lengths are bare measurements at the 1.84 m bind. Garments add their own
thickness. Arms and legs hang straight down in the bind, so every limb is
turned about a vertical axis through its joints.
"""
from math import cos, sin, pi, tau, sqrt, atan2

from .mesh import (X, Y, Z, add, sub, mul, dot, along, lerp, mix, clamp, lin, spow, smooth, unit, curve,
                   pulse, around_x, around_y, around_z, compose, posed, rotate, frame)
from . import kit

# height, half width, front depth, back depth
TORSO = [(.84, .150, .095, .110), (.90, .172, .104, .118), (.958, .178, .110, .121),
         (1.02, .166, .108, .106), (1.10, .143, .100, .092), (1.20, .153, .108, .099),
         (1.30, .168, .121, .108), (1.38, .177, .125, .113), (1.45, .184, .108, .108),
         (1.50, .160, .084, .098), (1.535, .078, .062, .072), (1.56, .060, .058, .064)]
# distance below the shoulder, radius across, radius fore and aft
ARM = [(-.05, .046, .050), (0., .055, .060), (.07, .054, .058), (.17, .049, .053), (.27, .042, .046),
       (.317, .040, .043), (.36, .045, .047), (.42, .045, .046), (.51, .037, .036), (.585, .030, .026),
       (.66, .027, .024)]
# distance below the hip, radius across, radius fore and aft, shift to the rear
LEG = [(-.06, .086, .098, 0.), (0., .092, .102, 0.), (.09, .090, .099, 0.), (.21, .081, .089, 0.),
       (.33, .066, .071, 0.), (.41, .057, .060, 0.), (.438, .054, .058, 0.), (.50, .052, .056, .006),
       (.585, .056, .063, .013), (.70, .047, .050, .008), (.80, .038, .042, .003), (.865, .036, .040, 0.),
       (.90, .036, .040, 0.)]


class Body:
    def __init__(self, outfit):
        c = self.c = outfit.c
        b = self.block = outfit.block
        self.hip, self.waist, self.chest = c[0][1], c[1][1], c[2][1]
        self.shoulder, self.elbow, self.fist = c[4][1], c[5][1], c[6][1]
        self.knee, self.ankle, self.head = c[11][1], b["ankle"], c[3]
        self.neck = self.chest+b["collar"]
        self.sx, self.hx = c[7][0], c[13][0]

    # -- measurements --------------------------------------------------------
    def torso(self, y):
        return curve(TORSO, y)

    def arm(self, d):
        return curve(ARM, d)

    def leg(self, d):
        return curve(LEG, d)

    def trunk(self, y, a, grow=0., power=.84, sway=0.):
        """A point on the trunk at height y. Angle zero is the spine."""
        w, f, b = self.torso(y)
        depth = (b if cos(a) >= 0 else f)+grow
        return ((w+grow)*spow(sin(a), power), y, depth*spow(cos(a), power)+sway)

    # -- weights -------------------------------------------------------------
    def spine(self, p):
        t = smooth(p[1], self.waist+.045, self.chest-.07)
        return [(1, 1-t), (2, t)]

    def sleeve(self, side):
        """Chest to upper arm to forearm, for a point in the bind."""
        k = 7 if side > 0 else 4
        def weights(p):
            d = self.shoulder-p[1]
            across = (p[0]-side*self.sx)*side
            inward, outward = clamp(-across/.05), clamp(across/.045)   # toward the ribs, away from them
            top = smooth(d, -.02-.02*inward-.05*outward, .075+.07*inward-.045*outward)
            bend = smooth(d, .317-.07, .317+.07)
            return [(2, 1-top), (k, top*(1-bend)), (k+1, top*bend)]
        return weights

    def hose(self, side):
        """Pelvis to thigh to shin to foot."""
        k = 13 if side > 0 else 10
        def weights(p):
            d = self.hip-p[1]
            inward = clamp(-(p[0]-side*self.hx)*side/.07)
            top = smooth(d, -.03+.05*inward, .17+.07*inward)
            bend = smooth(d, .438-.075, .438+.075)
            foot = smooth(d, self.hip-self.ankle-.035, self.hip-self.ankle+.04)
            return [(0, 1-top), (k, top*(1-bend)), (k+1, top*bend*(1-foot)), (k+2, top*bend*foot)]
        return weights

    def skirt(self, reach=.26, start=.0):
        """Pelvis at the belt, each thigh further down, shared across the middle."""
        def weights(p):
            d = self.hip-p[1]
            t = smooth(d, start-.02, start+reach)
            right = smooth(p[0], -.085, .085)
            return [(0, 1-t), (10, t*(1-right)), (13, t*right)]
        return weights

    def drape(self, side, reach=.26, start=0.):
        """A panel that follows one thigh only."""
        k = 13 if side > 0 else 10
        def weights(p):
            t = smooth(self.hip-p[1], start-.02, start+reach)
            return [(0, 1-t), (k, t)]
        return weights

    # -- close layers --------------------------------------------------------
    def trunk_rows(self, y0, y1, rows, sides, grow, shape=None, power=.84):
        out = []
        for j, v in enumerate(lin(rows)):
            y = mix(y0, y1, v)
            g = grow(y) if callable(grow) else grow
            row = []
            for t in lin(sides+1):
                a = t*tau
                p = self.trunk(y, a, g, power)
                row.append(shape(p, a, y) if shape else p)
            out.append(row)
        return out

    def limb_rows(self, kind, side, d0, d1, rows, sides, grow, shape=None, a0=0.):
        """Rings of an arm or leg between two distances below its top joint."""
        arm = kind == "arm"
        cx = side*(self.sx if arm else self.hx)
        top = self.shoulder if arm else self.hip
        out = []
        for v in lin(rows):
            d = mix(d0, d1, v)
            if arm:
                rx, rz = self.arm(d); back = 0.
            else:
                rx, rz, back = self.leg(d)
            g = grow(d) if callable(grow) else grow
            row = []
            for t in lin(sides+1):
                a = a0+t*tau
                p = (cx+(rx+g)*sin(a), top-d, back+(rz+g)*cos(a))
                row.append(shape(p, a, d) if shape else p)
            out.append(row)
        return out[::-1]         # ascending, so the faces look outward


def seat(part, body, material):
    """Close the body between the legs, so nothing shows through from below.

    The rim stands outside the tucked hem of the body garment. A ball on
    each hip keeps the seat full when a thigh is raised.
    """
    for side in (-1, 1):
        kit.orb(part, material, (side*body.hx, body.hip, 0.), .094, .084, X, sides=18, rows=10, skin=0)
    rows = []
    for y, share in ((1.04, 1.), (.99, 1.), (.95, .96), (.91, .8), (.875, .5), (.852, .2)):
        w, f, bk = body.torso(max(y, .84))
        rows.append([(w*share*.98*spow(sin(a), .84), y, (bk if cos(a) >= 0 else f)*(.55+.45*share)*spow(cos(a), .84))
                     for a in (t*tau for t in lin(25))])
    rows.append([(0., .845, 0.)]*25)
    # Closed above as well: a deep bend of the waist opens the hem behind, onto this.
    kit.cap(part, rows[0][:-1], material, Y, skin=0)
    return part.grid(rows[::-1], material, skin=0, wrap=True, density=.5)


def fist(part, body, slot, side, glove, *, plate=None, edge=None, knuckle=None, splint=None):
    """A closed hand around the grip axis. Local +Y runs along the shaft and
    the wrist lies toward local -X. The forearm ends inside the palm."""
    o = body.c[slot]
    at = lambda x, y, z: add(o, (x, y, z*side))
    flip = side < 0
    # Palm and heel of the hand.
    profile = [(-.049, .012, .010), (-.044, .024, .020), (-.03, .0315, .0265), (-.01, .0345, .029),
               (.012, .0345, .029), (.03, .0315, .0265), (.044, .024, .020), (.049, .012, .010)]
    rows = [[at(-.013+rx*sin(a), y, rz*cos(a)) for a in (t*tau for t in lin(17))] for y, rx, rz in profile]
    part.grid(rows, glove, wrap=True, flip=flip)
    part.fan(rows[0][:-1], glove, flip=not flip, density=.5)
    part.fan(rows[-1][:-1], glove, flip=flip, density=.5)
    finger = plate or glove
    shared = None
    for i in range(4):
        y = .0345-.023*i
        r = .0112-.0006*i
        reach = 1-.05*abs(i-1.2)
        path = [(-.028, y, -.0275), (-.006, y, -.0335), (.016*reach, y, -.0335), (.034*reach, y, -.019),
                (.0395*reach, y, .001), (.031*reach, y, .0195), (.014*reach, y, .0275), (-.002, y, .0265)]
        chart = kit.tube(part, finger, [at(*p) for p in path], [r*.9, r, r*1.04, r, r*.97, r*.93, r*.88, r*.8],
                         8, right=Y, cap=True)
        if plate:
            # Lames across each finger and a raised knuckle.
            for u in (.2, .36, .52, .68, .84):
                kit.groove(chart, [(k/8, u) for k in range(9)], width=.0011, depth=-1.6e-4)
        if knuckle:
            shared = kit.dome(part, knuckle, at(.017*reach, y, -.0445), (.35, 0, -side), .0075, .0062, 6, chart=shared)
    # The thumb closes over the first finger.
    thumb = [(-.03, .042, .006), (-.012, .052, .018), (.01, .053, .0245), (.027, .044, .019), (.036, .03, .006)]
    chart = kit.tube(part, finger, [at(*p) for p in thumb], [.0135, .0138, .013, .0118, .0098], 8, right=Z, cap=True)
    if plate:
        for u in (.3, .55, .8):
            kit.groove(chart, [(k/8, u) for k in range(9)], width=.0011, depth=-1.6e-4)
        # One plate over the back of the hand, turned up to meet the cuff.
        rows = []
        for v in lin(8):
            x = mix(-.056, .013, v)
            lift = .004*smooth(v, .7, 0.)+.0025
            row = []
            for u in lin(11):
                y = mix(-.056, .056, u)
                bow = sqrt(max(0., 1-(y/.064)**2))
                row.append(at(x+.004*(1-bow), y, -(.0305+lift)*bow-.0045-.006*smooth(v, .35, 0.)))
            rows.append(row)
        chart = kit.plate(part, plate, rows, thick=.0022, roll="v0", bead=.0022, flip=flip, edge=edge)
        kit.groove(chart, [(k/10, .78) for k in range(11)], width=.0012, depth=-1.5e-4)
    if splint:
        # A leather glove with iron bars riveted along the back.
        for k in range(4):
            kit.block(part, splint, at(-.021, .036-.024*k, -.0338), (.05, .013, .0036), bevel=.0012)
    return part


# fraction from toe to heel, half width, height of the upper
LAST = [(0., .019, .020), (.06, .033, .033), (.2, .0455, .046), (.36, .0495, .056), (.52, .044, .078),
        (.64, .039, .1), (.84, .036, .1), (.94, .031, .097), (1., .021, .086)]


def last(body, slot, side, s, a, *, toe=1., height=.1, grow=0.):
    """A point on the shoe. s runs from the toe to the heel and angle zero is
    the top of the foot."""
    o, b = body.c[slot], body.block
    front, rear = -b["toe"]*toe, b["rear"]
    w, top = curve(LAST, clamp(s))
    top *= mix(1., height/.1, smooth(s, .3, .64))
    lift = .012+(top-.012)*.5*(1+spow(cos(a), .75))
    return add(o, ((w+grow)*spow(sin(a), .8)-side*.004*s, lift+grow*max(0., cos(a)), mix(front, rear, s)))


def shoe(part, body, slot, side, upper, sole, *, skin=None, toe=1., height=.1, rows=16, sides=18,
         welt=.004):
    """Footwear around the sole pivot. The tread touches Y = 0 in the bind and
    spans the same toe and heel lines the solver rolls about."""
    o, b = body.c[slot], body.block
    front, rear = -b["toe"]*toe, b["rear"]
    grid = []
    for v in lin(rows):
        s = smooth(v)*.4+v*.6
        grid.append([last(body, slot, side, s, a, toe=toe, height=height) for a in (t*tau for t in lin(sides+1))])
    chart = part.grid(grid, upper, skin=skin, wrap=True, flip=True)
    part.fan(grid[0][:-1], upper, skin=skin, density=.6)
    part.fan(grid[-1][:-1], upper, skin=skin, flip=True, density=.6)
    # A welted sole, a little wider than the upper.
    tread = []
    for lift, grow in ((0., 0.), (.005, welt), (.013, welt), (.017, 0.)):
        row = []
        for t in lin(2*rows+1):
            a = t*tau
            s = .5-.5*cos(a)
            w, _ = curve(LAST, s)
            row.append(add(o, ((w+grow)*sin(a)-side*.004*s, lift, mix(front, rear, s)-grow*cos(a))))
        tread.append(row)
    part.grid(tread, sole, skin=skin, wrap=True, flip=True)
    part.fan(tread[0][:-1], sole, skin=skin, density=.5)
    return chart
