"""The Lock Reeve: an officer of a sluice company who keeps the gates of a canal town.

A deep kettle hat with sight slits keeps rain and quarrels off the face. A
madder muffler and a padded coif close what the hat leaves open. The body is
a brigandine of oxblood hide on small plates, shut with straps, under a
tarred cape with its hood let down. Wading boots are folded below the knee
and shod with half greaves. The gate keys and a throwing line hang from the
belt, and the hand pavise carries the company's gate over water.
"""
from math import cos, sin, pi, tau, sqrt, exp, radians

from .mesh import (X, Y, Z, add, sub, mul, dot, cross, along, lerp, mix, clamp, lin, spow, smooth, unit, curve,
                   pulse, around_x, around_y, around_z, compose, frame, length)
from .figure import Body, fist, shoe, seat
from .plates import Limb, cannon, cup, joint, sleeve, torso_point
from . import kit
from .kit import metal, leather, cloth, quilt, plain, worn, RUST, TARNISH

NAME = "reeve"
TITLE = "Lock reeve"

RUSSET = metal((146, 144, 142), .46, patina=dict(RUST, amount=.4), wear=.5, hammer=1.5e-4, scratch=.4,
               coat=dict(colour=(62, 42, 31), rough=.6, metal=.45, hold=.2))
# The hat is old bare steel under a brown film of oil and rust.
KETTLE = metal((138, 141, 146), .33, patina=dict(RUST, amount=.5), wear=.7, hammer=1.6e-4, scratch=.7, film=.9,
               filmColour=(58, 50, 44))
IRON = metal((126, 126, 128), .48, patina=dict(RUST, amount=.46), wear=.6, hammer=1.2e-4, film=.9)
LATTEN = metal((198, 160, 92), .34, patina=dict(TARNISH, amount=.5), wear=.6, hammer=3e-5)
LEAD = metal((132, 134, 134), .58, patina=dict(bloom=(168, 170, 164), deep=(88, 90, 92), amount=.5,
             rough=.7, metal=.4), wear=.3, hammer=1.5e-4, film=.3)
BRIG = leather((106, 38, 33), .5, wear=.62, crease=.4, grain=.0018)
BUFF = leather((100, 70, 45), .58, wear=.55, crease=.9)
BOOT = leather((64, 47, 35), .5, wear=.8, crease=1., grime=.9)
SUEDE = leather((146, 114, 84), .82, wear=.3, crease=.3)
SOLE = leather((38, 30, 24), .7, wear=.8)
GLOVE = leather((86, 62, 42), .6, wear=.7)
STRAP = leather((72, 48, 31), .55, wear=.6, crease=.6)
OILCLOTH = cloth((70, 62, 48), "plain", .0014, rough=.5, fuzz=.08, fade=.65, wrinkle=1.3, grime=.5)
PATCH = cloth((98, 84, 62), "plain", .0014, rough=.6, fuzz=.15, fade=.5, wrinkle=1.)
MUFFLER = cloth((112, 50, 40), "basket", .0032, fuzz=.9, fade=.5, wrinkle=1.2, relief=1.4, weft=(90, 42, 36))
COIF = quilt((150, 140, 118), .022, weave="plain", pitch=.0013, fade=.3, grime=.9)
PADDING = quilt((124, 104, 80), .032, weave="plain", pitch=.0013)
BREECH = cloth((78, 74, 66), "twill", .0016, fuzz=.5, fade=.3, wrinkle=.9)
SKIN = plain((150, 112, 90), .6, vary=.1)
ROPE = plain((132, 112, 78), .85, twist=.006, vary=.2, grime=.8)
BOARD = dict(name="wood", colour=(104, 78, 52), board=.075, rough=.7)
PAINT = dict(name="paint", colour=(166, 158, 136), chip=.5, rough=.55,
             ground=dict(name="wood", colour=(112, 86, 58), board=.075))
HORN = plain((58, 48, 38), .42, vary=.35)
TOKEN = plain((84, 86, 88), .6, vary=.25, metal=.55)
BLADE = metal((176, 180, 184), .27, patina=dict(RUST, amount=.26), wear=.7, hammer=2e-5, lean=.08, grime=.3)
BRASS = (198, 160, 92)

# height, half width, front, back of the brigandine
JACK = [(1.04, .176, .134, .128), (1.075, .170, .130, .122), (1.14, .176, .140, .124), (1.22, .188, .152, .130),
        (1.30, .196, .158, .136), (1.38, .198, .154, .138), (1.45, .193, .138, .133), (1.50, .176, .116, .121)]
HEAD_Z = -.006


def triplets(chart, levels, pitch, skip=None, r=.003):
    """Rows of rivets in threes, as the plates inside a brigandine are held."""
    for v in levels:
        count = max(1, round(chart.w/pitch))
        for k in range(count):
            u = (k+.5)/count
            if skip and skip(u, v):
                continue
            x, y = chart.xy(u, v)
            for dx, dy in ((-.0082, -.0038), (0., .0048), (.0082, -.0038)):
                chart.mark("rivet", x=x+dx, y=y+dy, r=r, h=r*.55, colour=BRASS, metal=1., rough=.36, seat=1.7)


def under(o, b):
    top, legs = o.bodice(), o.legs()
    # A padded jack. Only the collar and the armholes show.
    rows = b.trunk_rows(.985, 1.548, 22, 36, lambda y: .011-.026*smooth(y, 1.06, .985))
    top.grid(rows, PADDING, skin=b.spine, wrap=True)
    kit.cap(top, rows[0][:-1], PADDING, (0., -1., 0.), skin=b.spine)
    # A standing collar fixed to the chest stays inside the coif however far the head leans.
    kit.lathe(top, PADDING, [(1.508, .094, .088), (1.54, .08, .078), (1.575, .074, .075), (1.605, .072, .074),
                             (1.634, .07, .072)], 24, skin=2, cap="top")
    seat(legs, b, BREECH)
    for side in (-1, 1):
        def crease(p, a, d):
            r = .006*sin(d*85+2.*sin(a))*pulse(d, .22, .29, .35, .43)*(.4+.6*max(0., -cos(a)))
            r += .012*pulse(d, -.02, .06, .2, .3)+.006*pulse(d, .3, .36, .5, .58)
            # Six stuffed channels stand between their stitch lines.
            r += .0035*abs(sin(3*a))**.6*pulse(d, .0, .06, .52, .6)
            return (p[0]+r*sin(a), p[1], p[2]+r*cos(a))
        rows = b.limb_rows("arm", side, -.04, .6, 30, 24, lambda d: .0115-.006*smooth(d, .5, .6), crease)
        arm = top.grid(rows, BUFF, skin=b.sleeve(side), wrap=True)
        top.fan(rows[-1][:-1], BUFF, skin=2, density=.5)
        # The head of the sleeve keeps its fullness on the arm when it is raised.
        kit.orb(top, BUFF, b.c[7 if side > 0 else 4], .062, sides=18, rows=10, skin=7 if side > 0 else 4)
        # Quilted in channels down the arm, so it reads as a sleeve at any distance.
        for k in range(6):
            u = k/6+1e-3
            kit.groove(arm, [(u, v) for v in lin(14)], width=.004, depth=-2.2e-4, round=True)
            kit.seam(arm, [(u, v) for v in lin(14)], colour=(140, 112, 76), width=.0014, dash=.005)
        stem = b.limb_rows("arm", side, .595, .652, 4, 12, lambda d: -.004*smooth(d, .6, .65))
        top.grid(stem, GLOVE, skin=8 if side > 0 else 5, wrap=True)
        limb = Limb(b, "leg", side)
        k = limb.slots[0]
        def bag(p, a, d):
            r = (.016*pulse(d, -.05, .05, .16, .26)+.004)*(1+.3*sin(7*a+3*sin(d*40)))
            ax = limb.axis(d)
            return along(p, unit((p[0]-ax[0], 0., p[2]-ax[2])), r)
        rows = b.limb_rows("leg", side, -.05, .3, 16, 28, .006, bag)
        legs.grid(rows, BREECH, skin=b.hose(side), wrap=True)
        # Wading boots drawn to the thigh and folded back below the knee.
        def sag(p, a, d):
            r = .0045*sin(d*75+1.7*sin(2*a))*(pulse(d, .37, .42, .47, .53)+.8*pulse(d, .76, .8, .84, .87))
            ax = limb.axis(d)
            out = unit((p[0]-ax[0], 0., p[2]-ax[2]))
            return along(p, out, r)
        stations = [(mix(.872, .2, v), .0115) for v in lin(30)]
        sleeve(legs, limb, BOOT, stations, skin=b.hose(side), shape=sag)
        flare = lambda d: .0165+.024*smooth(d, .2, .405)**1.2
        cuff = [(mix(.405, .2, v), flare(mix(.405, .2, v))) for v in lin(8)]
        outer = sleeve(legs, limb, BOOT, cuff, skin=k, free="v0")
        kit.seam(outer, [(u, .08) for u in lin(25)], colour=(120, 98, 70))
        sleeve(legs, limb, SUEDE, [(d, g-.0045) for d, g in cuff], skin=k, inside=True)
        sleeve(legs, limb, BOOT, [(.405, flare(.405)-.0045), (.409, flare(.405)-.002), (.405, flare(.405))], skin=k)
        sleeve(legs, limb, BOOT, [(.2, .0165), (.193, .0145), (.2, .0115)], skin=k)
        shoe(legs, b, limb.slots[2], side, BOOT, SOLE, skin=limb.slots[2], height=.118, welt=.006)


def brigandine(o, b):
    chest, waist, legs = o.on(2), o.on(1), o.legs()
    middle = (0., 1.3, 0.)
    point = torso_point(JACK, .86)
    angles = [pi+tau*t for t in lin(73)]          # the join runs down the front
    armhole = lambda a: 1.5-.165*smooth(abs(sin(a)), .78, .985)
    rows = kit.shell(point, angles, lambda a: 1.215, armhole, 14)
    upper = kit.plate(chest, BRIG, rows, wrap=True, thick=.006, flip=kit.facing(rows, middle))
    away = lambda u, v: u < .03 or u > .97
    triplets(upper, (.1, .26, .42, .58, .74, .9), .04, away)
    for v in (.18, .34, .5, .66, .82):
        kit.groove(upper, [(k/36, v) for k in range(37)], width=.006, depth=4.5e-5, round=True)
    for v in (.03, .97):
        kit.seam(upper, [(k/48, v) for k in range(49)], colour=(86, 62, 44))
    kit.groove(upper, [(.012, k/12) for k in range(13)], width=.0018, depth=-1.6e-4)
    tucked = torso_point(JACK, .86, lambda p, a, y: (p[0]*.965, p[1], p[2]*.965))
    rows = kit.shell(tucked, angles, lambda a: 1.045, lambda a: 1.245, 8)
    lower = kit.plate(waist, BRIG, rows, wrap=True, thick=.006, flip=kit.facing(rows, middle))
    triplets(lower, (.16, .42, .68), .04, away)
    for v in (.29, .55):
        kit.groove(lower, [(k/36, v) for k in range(37)], width=.006, depth=4.5e-5, round=True)
    kit.groove(lower, [(.012, k/12) for k in range(13)], width=.0018, depth=-1.6e-4)
    lower.mark("shade", edge="v1", depth=.035, strength=.55)
    # Straps and latten buckles shut the front.
    for part, chart, levels in ((chest, upper, (.2, .52, .84)), (waist, lower, (.36,))):
        for v in levels:
            pairs = [chart.at(u % 1., v) for u in (.95, .965, .98, .995, 1.01, 1.025, 1.04)]
            path = [along(p, n, .0012) for p, n in pairs]
            kit.strap(part, STRAP, path, [n for _, n in pairs], .019, .003)
            p, n = pairs[-2]
            kit.torus(part, LATTEN, along(p, n, .0052), (.0135, .011), .0022, frame(n, sub(path[-1], path[-3])),
                      sides=14, rows=5)
            kit.dome(part, LATTEN, along(pairs[0][0], pairs[0][1], .004), pairs[0][1], .0034)
    # Six hanging panels cover the hips and move with the thighs.
    def flare(a, y):
        w, f, bk = curve(JACK, max(y, 1.04))
        drop = max(0., 1.07-y)
        depth = (bk if cos(a) >= 0 else f)-.012+.2*drop
        return ((w-.012+.3*drop)*spow(sin(a), .86), y, depth*spow(cos(a), .86))
    for k in range(6):
        a0, a1 = k*tau/6+.03, (k+1)*tau/6-.03
        low = lambda a: .862+.034*(2*abs((a-a0)/(a1-a0)-.5))**2.6
        rows = kit.shell(flare, kit.arc(a0, a1, 13), low, lambda a: 1.075, 9)
        panel = kit.sheet(legs, BRIG, rows, thick=.0055, lining=SUEDE, skin=b.skirt(.24, .02), free="u0u1v0")
        triplets(panel, (.2, .46, .72), .04)
        for v in (.33, .59):
            kit.groove(panel, [(i/12, v) for i in range(13)], width=.006, depth=4.5e-5, round=True)
        kit.seam(panel, [(.06, .9), (.06, .1), (.5, .035), (.94, .1), (.94, .9)], colour=(86, 62, 44))
    return upper


def belt(o, b):
    waist = o.on(1)
    girth = torso_point(JACK, .86, lambda p, a, y: (p[0]*.978, p[1], p[2]*.978))
    where = lambda a: girth(a, 1.074-.014*cos(a-2.2))
    out = lambda q: unit((q[0], 0., q[2]))
    start = pi-.3
    path = [where(start+tau*t) for t in lin(49)]
    kit.strap(waist, STRAP, path, [out(q) for q in path], .044, .0045)
    p, n = path[0], out(path[0])
    run = unit(sub(path[1], path[0]))
    kit.torus(waist, LATTEN, along(p, n, .006), (.031, .025), .0038, frame(n, run), sides=20, rows=6)
    kit.tube(waist, LATTEN, [along(along(p, n, .0085), run, t) for t in (-.026, 0., .026)], .0026, 6)
    # The gate keys hang at the left hip, clear of the sword arm.
    a = pi+.98
    p, n = where(a), out(where(a))
    run = cross((0., 1., 0.), n)
    hub = add(along(p, n, .011), (0., -.05, 0.))
    kit.torus(waist, IRON, hub, .034, .0034, frame(n, Y), sides=20, rows=6)
    kit.strap(waist, STRAP, [along(add(p, (0., dy, 0.)), n, .0065) for dy in (.024, .0, -.02)], [n]*3, .016, .003)
    for k, (dx, drop) in enumerate(((-.014, .092), (-.004, .078), (.006, .1), (.016, .084))):
        q = along(along(add(hub, (0., -.034, 0.)), run, dx), n, .003*k-.004)
        kit.torus(waist, IRON, add(q, (0., -.01, 0.)), .0095, .0022, frame(n, Y), sides=10, rows=5)
        kit.tube(waist, IRON, [add(q, (0., -.019, 0.)), add(q, (0., -drop, 0.))], .0028, 6, right=n)
        kit.block(waist, IRON, along(add(q, (0., -drop+.01, 0.)), run, .0085), (.015, .003, .017),
                  (run, n, cross(run, n)), .0008)
    # A throwing line, coiled and tied off behind the right hip.
    a = .92
    p, n = where(a), out(where(a))
    hub = add(along(p, n, .016), (0., -.088, 0.))
    for k in range(5):
        basis = compose(frame(n, Y), around_y(.09*(k-2)))
        kit.torus(waist, ROPE, add(along(hub, n, .0045*k), (0., .004*(k % 2), 0.)), (.086, .06), .0074, basis,
                  sides=22, rows=6)
    kit.tube(waist, ROPE, [along(add(p, (0., dy, 0.)), n, g) for dy, g in ((.03, .006), (.0, .03), (-.03, .034),
             (-.045, .012))], .0078, 6, right=n)


def cape(o, b):
    """Tarred canvas over the shoulders. The sides lift with the arms."""
    part = o.bodice()
    gap = .11
    angles = kit.arc(-pi+gap, pi-gap, 73)
    def point(a, t):
        back = cos(a) >= 0
        out = 1-(1-t)**3
        low = 1.325-.1*max(0., cos(a))**2
        swell = 1+(.06*sin(10*a+1.)+.025*sin(17*a+.4))*t*t
        x = mix(.098, .325, out)*spow(sin(a), .9)*swell
        z = mix(.104 if back else .09, .202 if back else .19, out)*spow(cos(a), .9)*swell
        return (x, 1.538-(1.538-low)*t**2.2, z)
    # With sway the back of the cape hangs from the nape and lifts in a lunge.
    hung = o.swing(part, 2, (0., 1.5, .11), .2, keep=(0., 0., 1.), stiffness=70., damping=6., limit=.45)
    def weights(p):
        k = 7 if p[0] > 0 else 4
        over = smooth(abs(p[0]), .2, .285)*smooth(p[1], 1.5, 1.4)*.85
        if hung is None:
            return [(2, 1-over), (k, over)]
        s = .7*smooth(p[1], 1.49, 1.34)*smooth(p[2], .02, .13)
        return [(2, (1-over)*(1-s)), (k, over*(1-s)), (hung, s)]
    rows = [[point(a, 1-v) for a in angles] for v in lin(20)]
    chart = kit.sheet(part, OILCLOTH, rows, thick=.003, skin=weights, free="u0u1v0")
    kit.seam(chart, [(k/72, .045) for k in range(73)], colour=(112, 98, 72))
    # A lighter patch sewn over the right shoulder.
    x0, y0 = chart.xy(.68, .52)
    chart.zone(PATCH, .68, .76, .52, .7, h=3e-4, inset=True)
    kit.seam(chart, [(.685, .53), (.755, .53), (.755, .69), (.685, .69), (.685, .53)], colour=(132, 116, 84))
    # A horn toggle through a cord loop holds the throat.
    left, right = point(-pi+gap, .2), point(pi-gap, .2)
    kit.tube(part, HORN, [along(right, (0., 0., -1.), .007), along(lerp(right, left, .5), (0., 0., -1.), .012),
                          along(left, (0., 0., -1.), .007)], [.0045, .007, .0045], 7, skin=2)
    # The hood lies rolled at the nape and hangs down the back.
    path = [(.116*sin(a), 1.548+.01*cos(a), .012+.124*cos(a)) for a in kit.arc(-2.25, 2.25, 19)]
    kit.tube(part, OILCLOTH, path, [.013+.019*cos(a/2.25*pi/2)**.7 for a in kit.arc(-2.25, 2.25, 19)], 8, skin=2,
             right=Y)
    rows = []
    for v in lin(9):
        spread = .62*(1-v)**.8+.07
        row = []
        for share in kit.arc(-1., 1., 11):
            p = point(spread*share, .06+.66*v)
            row.append(along(p, unit((p[0], .35, p[2])), .003+.026*sin(pi*min(1., v+.12))*(1-share*share)))
        rows.append(row)
    bag = part.grid(rows[::-1], OILCLOTH, skin=weights, free="u0u1v0")
    kit.seam(bag, [(.5, k/8) for k in range(9)], colour=(112, 98, 72))
    return chart


# height, half width, front, back
HAT = [(1.716, .111, .119, .123), (1.756, .109, .117, .120), (1.795, .097, .105, .108), (1.826, .075, .082, .085),
       (1.848, .043, .048, .05), (1.859, 0., 0., 0.)]
HOOD = [(1.50, .122, .108, .12), (1.52, .104, .094, .106), (1.545, .086, .082, .092), (1.575, .09, .094, .1),
        (1.605, .096, .104, .108), (1.65, .101, .110, .114), (1.70, .104, .113, .117), (1.745, .105, .114, .118)]


def around(knots, a, y, grow=0., power=.92):
    rx, rf, rb = curve(knots, y)
    return ((rx+grow)*spow(sin(a), power), y, HEAD_Z+((rb if cos(a) >= 0 else rf)+grow)*spow(cos(a), power))


def head(o, b):
    part = o.on(3, prompt="Deep kettle hat over a padded coif and a muffler")
    centre = b.head
    # What little of the face shows stays in the shade of the brim.
    kit.lathe(part, SKIN, [(1.6, .05, .06, 0., -.012), (1.63, .078, .092, 0., -.012), (1.67, .086, .1, 0., -.012),
                           (1.71, .085, .099, 0., -.012), (1.745, .07, .08, 0., -.012)], 16)
    rows = [[around(HOOD, t*tau, y) for t in lin(41)] for y in (1.5, 1.512, 1.528, 1.545, 1.56, 1.58, 1.605)]
    part.grid(rows, COIF, wrap=True, free="v0")
    rows = [[around(HOOD, a, y) for a in kit.arc(-2.5, 2.5, 41)] for y in (1.605, 1.63, 1.66, 1.69, 1.72, 1.745)]
    part.grid(rows, COIF, free="u0u1")
    # The muffler is wound twice and stands higher over the nose.
    def wound(a, y):
        low, high = 1.552, 1.668+.018*max(0., -cos(a))**2
        s = (y-low)/(high-low)
        g = .013+.012*abs(sin(pi*2*s+.4*sin(3*a)))+.004*sin(5*a+9*s)
        return around(HOOD, a, y, g)
    rows = kit.shell(wound, [t*tau for t in lin(49)], lambda a: 1.552, lambda a: 1.668+.018*max(0., -cos(a))**2, 13)
    part.grid(rows, MUFFLER, wrap=True, free="v0v1", flip=kit.facing(rows, centre))
    # The crown is raised from one piece and the brim comes down to the eyes.
    ys = [1.716, 1.73, 1.748, 1.768, 1.788, 1.806, 1.822, 1.836, 1.847, 1.855, 1.859]
    rows = [[around(HAT, t*tau, y) for t in lin(57)] for y in ys]
    crown = part.grid(rows, KETTLE, wrap=True, flip=kit.facing(rows, centre))
    def brim(a, v):
        p = around(HAT, a, 1.716, .086*v**.85)
        return (p[0], 1.716-.058*v**1.6-.016*v*max(0., -cos(a))**2, p[2])
    rows = [[brim(t*tau, 1-v) for t in lin(57)] for v in lin(9)]
    rim = kit.plate(part, KETTLE, rows, wrap=True, free="v0", roll="v0", thick=.003, bead=.0036, inner=RUSSET,
                    flip=kit.facing(rows, (0., 1.6, 0.)))
    for side in (-1, 1):
        x, y = rim.xy(.5+side*.05, .56)
        rim.mark("hole", x=x, y=y, r=.0034, sx=5.2, depth=.003)
    kit.studs(part, crown, LATTEN, [((k+.5)/14, .035) for k in range(14)], .0042)
    # A strap of iron is riveted over the crown from front to back.
    line = [around(HAT, pi, y, .0012) for y in ys[:-1]]+[around(HAT, 0., y, .0012) for y in ys[-2::-1]]
    kit.strap(part, RUSSET, line, [unit(sub(q, (0., 1.74, HEAD_Z))) for q in line], .027, .003)
    for q in line[1::3]:
        kit.dome(part, LATTEN, along(q, unit(sub(q, (0., 1.74, HEAD_Z))), .003), unit(sub(q, (0., 1.74, HEAD_Z))),
                 .0036)
    # The company's lead token is pinned to the left of the crown.
    q = around(HAT, pi+.52, 1.768, .0022)
    n = unit((q[0], .25*q[1]-.44, q[2]-HEAD_Z))
    n = unit((q[0], .02, q[2]-HEAD_Z))
    side = unit(cross((0., 1., 0.), n))
    up = cross(n, side)
    token = kit.block(part, TOKEN, q, (.026, .0026, .033), (side, n, up), .0012)
    face = token.caps[1]
    at = lambda sx, sy: list(kit.on_face(face, add(add(q, mul(n, .0014)), add(mul(side, sx), mul(up, sy)))))
    for sx in (-.009, 0., .009):
        face.mark("line", pts=[at(sx, -.01), at(sx, .008)], width=.0016, depth=1e-4, colour=(150, 152, 150))
    for sy in (-.003, .008):
        face.mark("line", pts=[at(-.0105, sy), at(.0105, sy)], width=.0016, depth=1e-4, colour=(150, 152, 150))


def arms(o, b):
    for side in (-1, 1):
        limb = Limb(b, "arm", side)
        fore = o.on(limb.slots[1])
        # The sleeve is doubled over the point of the elbow under a small russet cop.
        e = limb.joint()
        joint(fore, limb, BUFF)
        cop = cup(fore, RUSSET, e, side, 1, (.057, .088, .069), reach=.78, spread=.3, keel=.004, point=.005,
                  rows=7, sides=22)
        kit.border_lines(cop, ["v0"], [.006], width=.001, depth=-1e-4)
        for across in (-1, 1):
            kit.dome(fore, LATTEN, (e[0]+across*.056, e[1], e[2]+.012), (across, 0., .2), .0046)
        grow = lambda d, a: .0125+.004*smooth(d, .57, .598)
        brace = cannon(fore, limb, RUSSET, .375, .598, grow, rows=10, sides=28, thick=.0028, bead=.003)
        kit.border_lines(brace, ["v0", "v1"], [.007], width=.001, depth=-1e-4)
        kit.groove(brace, [(.5, k/10) for k in range(11)], width=.0014, depth=-1.4e-4)
        for d in (.42, .55):
            path = [limb.at(d, radians(a), grow(d, 0.)+.0034) for a in range(-90, 271, 20)]
            kit.strap(fore, STRAP, path, [unit(sub(q, limb.axis(d))) for q in path], .017, .003)
            q = limb.at(d, radians(125), grow(d, 0.)+.0085)
            n = unit(sub(q, limb.axis(d)))
            kit.torus(fore, LATTEN, q, (.0125, .01), .002, frame(n, Y), sides=12, rows=5)
        slot = limb.slots[2]
        fist(o.on(slot), b, slot, side, GLOVE, splint=RUSSET)


def greaves(o, b):
    for side in (-1, 1):
        limb = Limb(b, "leg", side)
        shin = o.on(limb.slots[1])
        joint(shin, limb, BOOT)
        grow = lambda d, a: .0165+.003*exp(-((a-pi)/.12)**2)+.006*smooth(d, .8, .845)
        plate = cannon(shin, limb, RUSSET, .5, .845, grow, a0=radians(92), a1=radians(268), rows=14, sides=24,
                       roll="u0u1v0v1", thick=.0028, bead=.003,
                       top=lambda a: .5-.02*exp(-((a-pi)/.5)**2))
        kit.border_lines(plate, ["u0", "u1"], [.008], width=.001, depth=-1e-4)
        for d in (.56, .68, .8):
            path = [limb.at(d, radians(a), .0145) for a in range(262, 460, 18)]
            kit.strap(shin, STRAP, path, [unit(sub(q, limb.axis(d))) for q in path], .019, .003)
            q = limb.at(d, radians(292), .0195)
            kit.torus(shin, LATTEN, q, (.013, .0105), .0021, frame(unit(sub(q, limb.axis(d))), Y), sides=12, rows=5)
            for u in (.07, .93):
                kit.studs(shin, plate, LATTEN, [(u, 1-(d-.49)/(.845-.49))], .0034)


def hanger(o):
    """A single-edged hanger. The edge lies toward local +X."""
    part = o.on(16, prompt="Single-edged hanger")
    tip, base = o.weapon["tip"], .078
    profile = [(-1., .92), (-.86, 1.), (-.35, .94), (.25, .62), (.72, .27), (1., 0.)]
    stations = [base+(tip-base)*t for t in lin(30)]
    def lines(y):
        t = (y-base)/(tip-base)
        edge = .019+.007*smooth(t, .2, .75)-.014*smooth(t, .86, 1.)
        spine = -.017+(.012+.017)*clamp((t-.7)/.3)**1.7
        return spine, edge, mix(.0042, .0021, t)
    for face in (1, -1):
        rows = []
        for y in stations:
            spine, edge, thick = lines(y)
            rows.append([(mix(spine, edge, (s+1)/2), y, face*thick*z) for s, z in profile])
        rows[-1] = [(lines(tip)[1], tip, 0.)]*len(profile)
        chart = part.grid(rows, BLADE, flip=face < 0, free="u1")
        kit.groove(chart, [(.2, .04+.5*k/12) for k in range(13)], width=.0042, depth=-1.5e-4, round=True,
                   taper=.03)
        for v in (.38, .52, .7):
            chart.mark("cut", x0=chart.w*.995, y0=chart.h*(v+.02*face), x1=chart.w*.88, y1=chart.h*(v+.02*face)+.004,
                       width=.0008, depth=2e-4, colour=(212, 214, 216), metal=1., rough=.2)
    rows = [[(lines(y)[0], y, s*lines(y)[2]*.92) for s in (-1., 0., 1.)] for y in stations[:-1]]
    part.grid(rows, BLADE, flip=True)
    # A short cross with a nail on the outside of the hand.
    kit.block(part, IRON, (0., base-.005, 0.), (.132, .013, .017), bevel=.004)
    kit.lathe(part, IRON, [(0., .0075), (.012, .0068), (.026, .0046), (.031, .002)], 8, centre=(0., base-.005, -.008),
              basis=frame((0., 0., -1.)), cap="top")
    # Horn scales riveted to the tang, and a beaked cap.
    grip = kit.block(part, HORN, (0., -.018, 0.), (.031, .176, .0195), bevel=.006)
    for y in (-.075, -.02, .035):
        for face in (1, -1):
            kit.dome(part, LATTEN, (0., y, face*.0094), (0., 0., face), .0042, .002)
    kit.block(part, IRON, (.004, -.113, 0.), (.04, .024, .022), around_z(-.22), .006)
    kit.block(part, IRON, (0., .0665, 0.), (.033, .011, .0215), bevel=.003)


SHOE, WING = .108, .2985          # half width of the shod middle board, height of the wing tops


def pavise(o):
    """A hand pavise: a tall middle board shod with iron over a hollow ridge for the
    hand, and a painted wing on each side."""
    part = o.on(17, "shield", prompt="Hand pavise painted with the company gate")
    # The three boards lie as the three contact volumes do. The wings stop at the
    # shoulder and the shod ridge runs on to a point.
    outline = [(0., .3), (.2, .3), (.25, .29), (.28, .272), (.292, .258), (WING, .243), (.3025, SHOE), (.339, SHOE),
               (.37, .098), (.41, .066), (.44, .03), (.448, 0.)]
    half = lambda y: curve(outline, abs(y))
    def front(x, y):
        # The ridge sinks toward both ends, so the shod tips stay within the contact volume.
        ridge = smooth(abs(x), .078, .042)*(1-.55*smooth(abs(y), .3, .448))
        return (x, y, -.088+.42*x*x-.107*ridge+.05*max(0., abs(y)-.3)**1.3)
    behind = lambda rows: [[add(p, (0., 0., .014)) for p in row] for row in rows]
    ys = [-.448+.896*t for t in lin(49)]
    rows = [[front(min(SHOE, half(y))*x, y) for x in kit.arc(-1., 1., 17)] for y in ys]
    shoe = part.grid(rows, PAINT, flip=True, free="u0u1")
    # Only the crest of the ridge is shod. The boards beside it carry the paint through.
    shoe.zone(IRON, .5-.5*.04/SHOE, .5+.5*.04/SHOE, 0., 1.)
    part.grid(behind(rows), BOARD)
    wings = {}
    for side in (-1, 1):
        rows = [[front(side*mix(SHOE, half(y), x), y) for x in lin(15)] for y in kit.arc(-WING, WING, 33)]
        flip = kit.facing(rows, (side*.2, 0., .3))
        wings[side] = part.grid(rows, PAINT, flip=flip, free="u1v0v1")
        part.grid(behind(rows), BOARD, flip=not flip)
    edge = []
    # The rim turns two square corners at each shoulder. No other point may crowd them.
    corners = (-.3025, -WING, WING, .3025)
    heights = sorted([y for y in ys if min(abs(y-q) for q in corners) > .006]+list(corners))
    for q in [front(half(y), y) for y in heights]+[front(-half(y), y) for y in reversed(heights)]:
        if not edge or length(sub(q, edge[-1])) > 1e-6:
            edge.append(q)
    if length(sub(edge[0], edge[-1])) > 1e-6:
        edge.append(edge[0])
    kit.tube(part, IRON, [add(p, (0., 0., .007)) for p in edge], .0105, 7, right=Z, cap=False)

    def on(x, y):
        # The board under a place on the face, and the metres of that place on its chart.
        if abs(x) < SHOE-1e-9:
            return shoe, shoe.xy(*kit.spot(shoe, .5+.5*x/min(SHOE, half(y)), (y+.448)/.896))
        wing = wings[1 if x > 0 else -1]
        return wing, wing.xy(*kit.spot(wing, (abs(x)-SHOE)/(half(y)-SHOE), (y+WING)/(2*WING)))
    def within(points, lo, hi):
        # The part of an outline between two upright lines.
        for bound, keep in ((lo, lambda x: x >= lo), (hi, lambda x: x <= hi)):
            out = []
            for p, q in zip(points, points[1:]+points[:1]):
                if keep(p[0]):
                    out.append(p)
                if keep(p[0]) != keep(q[0]):
                    out.append((bound, mix(p[1], q[1], (bound-p[0])/(q[0]-p[0]))))
            points = out
        return points
    def mark(kind, places, **values):
        if kind == "poly":
            # Paint runs over the joint between two boards, and each board keeps its share.
            for lo, hi in ((-1., -SHOE), (-SHOE, SHOE), (SHOE, 1.)):
                share = within(list(places), lo, hi)
                if len(share) > 2:
                    middle = (sum(x for x, _ in share)/len(share), sum(y for _, y in share)/len(share))
                    inward = [(mix(x, middle[0], 1e-6), y) for x, y in share]
                    on(*middle)[0].mark("poly", pts=[list(on(x, y)[1]) for x, y in inward], **values)
            return
        board = on(*places[0])[0]
        spots = [on(x, y)[1] for x, y in places]
        if kind == "line":
            values["pts"] = [list(p) for p in spots]
        elif len(spots) == 2:
            values.update(x0=spots[0][0], y0=spots[0][1], x1=spots[1][0], y1=spots[1][1])
        else:
            values.update(x=spots[0][0], y=spots[0][1])
        board.mark(kind, **values)
    black, blue, gesso, raw = (40, 37, 36), (52, 84, 116), (146, 138, 124), (124, 92, 60)
    # Blades dragged across the boards took everything off down to the wood. The gate
    # was last painted before most of that, so it is missing where the board shows.
    for x0, y0, x1, y1, width, amount in ((-.25, .27, -.115, .15, .04, 1.1), (.12, .13, .26, -.04, .05, 1.2),
                                           (.14, -.2, .24, -.29, .045, 1.1), (-.27, .0, -.15, -.13, .05, 1.2),
                                           (-.22, -.2, -.115, -.285, .035, 1.), (.115, .29, .2, .26, .03, 1.)):
        mark("scrape", [(x0, y0), (x1, y1)], width=width, amount=amount, colour=gesso, under=raw, deep=1.)
    # The gate of the company over water, in tar black and woad on bone white. It is
    # drawn across both wings and the iron between them stands in for its middle.
    for side in (-1, 1):
        paint = lambda points, colour: mark("poly", [(side*x, y) for x, y in points], colour=colour)
        # A pointed head, a painted cross bar and three bars shod with spikes. The upper
        # cross bar is iron: a strap riveted through to the grip bar behind.
        paint([(0., .208)]+[(x, .208+.074*(1-(x/.268)**1.7)) for x in (0., .05, .1, .15, .2, .24, .268)]
              +[(.268, .208)], black)
        paint([(0., .058), (.268, .058), (.268, .082), (0., .082)], black)
        for x in (.112, .168, .224):
            paint([(x, -.012), (x+.027, -.012), (x+.027, .21), (x, .21)], black)
            paint([(x, -.012), (x+.027, -.012), (x+.0135, -.05)], black)
        # Water in three waves, each narrower than the last.
        for k, (y, reach) in enumerate(((-.098, .268), (-.205, .25), (-.262, .2))):
            top = [(x, y+.012*sin(52*x+1.3*k)) for x in kit.arc(0., reach, 17)]
            paint([(x, yy+.014) for x, yy in top]+[(x, yy-.014) for x, yy in reversed(top)], blue)
        mark("line", [(side*(half(y)-.028), y) for y in kit.arc(-.285, .285, 13)], width=.007, depth=2e-5,
             colour=blue, opacity=.9)
    # Years at the lock. The device has been rubbed back to the white under it.
    for x0, y0, x1, y1, width, amount in ((-.27, .2, -.115, .06, .05, 1.), (.115, .25, .27, .1, .06, 1.1),
                                           (.115, -.02, .25, -.15, .045, .9), (-.26, -.06, -.12, -.2, .055, 1.)):
        mark("scrape", [(x0, y0), (x1, y1)], width=width, amount=amount*.45, colour=(186, 176, 152), deep=0.,
             depth=3e-5, rough=.6)
    for x0, y0, x1, y1 in ((-.2, .17, -.12, .1), (.13, .19, .23, .16), (.2, -.03, .14, -.12),
                           (-.16, -.1, -.23, -.17), (.24, .08, .19, .0), (-.12, .26, -.2, .22)):
        mark("cut", [(x0, y0), (x1, y1)], width=.0026, depth=5e-4, colour=(150, 116, 76), metal=0., rough=.85)
    for x, y, r in ((-.19, .02, .02), (.2, -.2, .024), (.16, .27, .016), (-.14, -.26, .018)):
        mark("dent", [(x, y)], r=r, depth=9e-4)
        mark("blot", [(x, y)], r=r*.55, colour=raw, opacity=.75, hard=.35, rough=.85)
    for x, r in ((-.21, .06), (-.14, .045), (.15, .07), (.22, .05)):
        mark("blot", [(x, -.25)], r=r, colour=(64, 54, 44), opacity=.7, hard=.3, rough=.9, detail=120)
    # Two iron straps across each wing, riveted through to the bars of the grip.
    for y in (-.15, .15):
        for side in (-1, 1):
            xs = [side*x for x in kit.arc(SHOE-.004, half(y)-.014, 9)]
            path = [add(front(x, y), (0., 0., -.0004)) for x in xs]
            kit.strap(part, IRON, path, [unit((.84*x, 0., -1.)) for x in xs], .027, .0036)
            for x in (xs[1], xs[4], xs[7]):
                kit.dome(part, IRON, add(front(x, y), (0., 0., -.0036)), unit((.84*x, 0., -1.)), .0052, .003)
                mark("blot", [(x, y-.036)], r=.0065, run=3.6, colour=(118, 62, 34), opacity=.5, hard=.2, rough=.8)
    for k in range(13):
        y = -.39+.065*k
        for side in (-1, 1):
            x = side*min(.094, half(y)*.86)
            kit.dome(part, IRON, front(x, y), unit((side*.2, 0., -1.)), .0058, .0034)
    # Two iron bars and a wrapped grip across the hollow.
    for y in (-.15, .15):
        path = [add(front(x, y), (0., 0., .0155)) for x in kit.arc(-.26, .26, 15)]
        path = [(p[0], p[1], max(p[2], -.076)) for p in path]
        kit.strap(part, IRON, path, [Z]*len(path), .03, .004)
    kit.lathe(part, STRAP, [(-.1, .013), (-.06, .0165), (0., .0178), (.06, .0165), (.1, .013)], 12)
    for end in (-1, 1):
        kit.tube(part, IRON, [(0., end*.092, 0.), (0., end*.125, -.024), (0., end*.15, -.07)], .0085, 7, right=X)
    return shoe


def build(o):
    b = Body(o)
    under(o, b)
    brigandine(o, b)
    belt(o, b)
    cape(o, b)
    head(o, b)
    arms(o, b)
    greaves(o, b)
    hanger(o)
    pavise(o)
