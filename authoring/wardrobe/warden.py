"""The Ossuary Warden: an inherited white harness kept by a chapter of grave wardens.

The cuirass is two generations old and was refitted with a keeled plackart.
The left pauldron is a plainer, blackened replacement with a standing guard.
Each keeper rivets a lead name tag to its rim. A woad half mantle hangs from
a dagged yoke over the sword-side shoulder and is strapped down at the hip.
It is couched in gold and copper with the chapter's device, the charnel door
and its key, and has torn at the hem down to a pale lining. The sallet wears
a latten circlet and comb, a twisted torse and two tie tails. A pale pleated
base hangs from the sword belt.
"""
from math import cos, sin, pi, tau, sqrt, exp, atan2, radians

from .mesh import (X, Y, Z, add, sub, mul, dot, cross, along, lerp, mix, clamp, lin, spow, smooth, unit, curve,
                   pulse, around_x, around_y, around_z, compose, posed, rotate, frame, length)
from .figure import Body, fist, shoe, last, seat
from .plates import Limb, cannon, cup, wing, ball, shell, hinge, torso_point, joint
from . import kit
from .kit import metal, leather, cloth, quilt, plain, worn, RUST, TARNISH, VERDIGRIS

NAME = "warden"
TITLE = "Ossuary warden"

# Old steel under lamp light: darker than a parade harness, bright only where it rubs.
STEEL = metal((124, 130, 139), .36, patina=dict(RUST, amount=.44), wear=.68, film=.9, filmColour=(60, 56, 54))
OLD = worn(STEEL, patina=dict(amount=.38), wear=.7, hammer=1e-4, film=.8)
BLACK = metal((150, 152, 156), .4, patina=dict(RUST, amount=.5), wear=.6, hammer=1.3e-4,
              coat=dict(colour=(34, 36, 41), rough=.52, metal=.55, hold=.18))
LATTEN = metal((172, 138, 82), .4, patina=dict(TARNISH, amount=.5), wear=.6, hammer=3e-5)
LEAD = metal((158, 160, 158), .55, patina=dict(bloom=(190, 192, 186), deep=(96, 98, 100), amount=.5,
             rough=.7, metal=.4), wear=.3, hammer=1.5e-4, film=.2)
MAIL = dict(name="mail", tint=(148, 152, 156), pitch=.0086, patina=dict(RUST, amount=.34))
LINEN = quilt((116, 98, 76), .03, weave="plain", pitch=.0012, fade=.3, grime=.9, thread=(92, 80, 62))
HOSE = cloth((104, 92, 80), "twill", .0015, fuzz=.5, fade=.35, wrinkle=.8,
             mud=dict(level=.3, depth=.3, amount=.8))
BASE = cloth((124, 116, 100), "plain", .0017, fuzz=.35, fade=.3, wrinkle=1.1,
             mud=dict(level=.78, depth=.3, amount=.9, colour=(74, 66, 56)), grime=.8)
MANTLE = cloth((58, 84, 138), "twill", .0019, fuzz=.6, fade=.5, wrinkle=.9, weft=(60, 74, 102),
               damp=dict(level=.11, depth=.1, edge=True, sky=.3))
YOKE = cloth((33, 42, 72), "twill", .0019, fuzz=.6, fade=.45, wrinkle=.8, weft=(46, 54, 82),
             damp=dict(level=0., sky=.75))
PALE = cloth((124, 116, 102), "plain", .0017, fuzz=.4, fade=.2, wrinkle=.8, grime=.8,
             damp=dict(level=.07, depth=.07, edge=True, sky=.2),
             mud=dict(level=1.02, depth=.09, amount=.6, colour=(72, 64, 54)))
GOLD, COPPER = (206, 164, 88), (176, 104, 62)
BRASS = metal((188, 148, 80), .4, patina=dict(VERDIGRIS, amount=.66), wear=.55, hammer=4e-5, film=.3)
TORSE = plain((52, 72, 122), .86, twist=.026, lay=1.25, second=(122, 114, 100), vary=.22, bump=7e-5, grime=.7)
TIE = cloth((78, 96, 140), "plain", .0015, fuzz=.5, fade=.45, wrinkle=.7, damp=dict(level=.04, depth=.04, edge=True, sky=.3))
LINING = cloth((92, 84, 74), "plain", .0016, fade=.2)
STRAP = leather((62, 42, 30), .55, wear=.6, crease=.7)
SHOE = leather((48, 37, 30), .6, wear=.7, crease=.9, grime=.9)
SOLE = leather((36, 29, 24), .7, wear=.8)
GLOVE = leather((70, 52, 38), .6, wear=.7)
PAD = plain((20, 18, 17), .9, vary=.2)
WOOD = dict(name="wood", colour=(92, 66, 44), board=.2, rough=.6)
CORD = plain((92, 78, 58), .8, twist=.004, vary=.2)
BAND = cloth((150, 112, 54), "herringbone", .0016, fuzz=.3, fade=.3, weft=(92, 70, 44))
POUCH = leather((92, 62, 40), .58, wear=.7, crease=.8)
GRIP = leather((74, 38, 30), .52, wear=.75, crease=.3)
IRON = metal((132, 134, 138), .42, patina=dict(RUST, amount=.44), wear=.7, hammer=1.2e-4)
BLADE = metal((188, 192, 196), .24, patina=dict(RUST, amount=.2), wear=.75, hammer=1.4e-5, lean=.08, grime=.3)


def under(o, b):
    """Arming clothes: everything a gap between plates can show."""
    top, legs = o.bodice(), o.legs()
    # Quilted doublet. The hem tucks under the hose so the waist can turn inside it.
    def tuck(y): return .011-.026*smooth(y, 1.06, .985)
    rows = b.trunk_rows(.985, 1.548, 26, 40, tuck)
    doublet = top.grid(rows, LINEN, skin=b.spine, wrap=True, density=.55)
    kit.cap(top, rows[0][:-1], LINEN, (0., -1., 0.), skin=b.spine)
    # Mail gussets fill the armholes behind the shoulder plates.
    doublet.zone(MAIL, .12, .38, .6, .93)
    doublet.zone(MAIL, .62, .88, .6, .93)
    for side in (-1, 1):
        def wrinkle(p, a, d):
            fold = .0035*sin(d*95+2.2*sin(a))*pulse(d, .2, .29, .35, .44)*(.4+.6*max(0., -cos(a)))
            return (p[0]+fold*sin(a), p[1], p[2]+fold*cos(a))
        rows = b.limb_rows("arm", side, -.04, .6, 30, 18, lambda d: .006-.002*smooth(d, .5, .6), wrinkle)
        sleeve = top.grid(rows, LINEN, skin=b.sleeve(side), wrap=True, density=.75)
        top.fan(rows[-1][:-1], MAIL, skin=2, density=.5)
        # Mail voiders laced over the elbow and into the armpit.
        sleeve.zone(MAIL, 0., 1., .35, .55)
        sleeve.zone(MAIL, 0., 1., .78, 1.)
        # The wrist carries on into the palm.
        stem = b.limb_rows("arm", side, .595, .652, 4, 12, lambda d: -.004*smooth(d, .6, .65))
        top.grid(stem, GLOVE, skin=8 if side > 0 else 5, wrap=True)
    # A standing mail collar.
    # It reaches up inside the helm, so no lean of the head opens the neck.
    collar = [(1.512, .098, .092), (1.535, .086, .084), (1.56, .078, .078), (1.585, .076, .078), (1.612, .073, .076),
              (1.64, .07, .074)]
    kit.lathe(top, MAIL, collar, 28, skin=2, cap="top")
    seat(legs, b, HOSE)
    # A dagged mail apron closes the front between the fauld and the thighs.
    def apron(a, y):
        w, f, bk = b.torso(max(y, .84))
        g = .03+.004*sin(9*a)*smooth(y, .95, .82)
        return ((w+g)*spow(sin(a), .84), y, ((bk if cos(a) >= 0 else f)+g)*spow(cos(a), .84))
    rows = kit.shell(apron, kit.arc(1.86, tau-1.86, 49), lambda a: .805+.022*abs(sin(7*a)), lambda a: .962, 9)
    legs.grid(rows, MAIL, skin=b.skirt(.2, .03), free="v0u0u1")
    for side in (-1, 1):
        # The hose runs on into the shoe, so no slit opens above its rim.
        rows = b.limb_rows("leg", side, -.05, .905, 36, 18, .006)
        hose = legs.grid(rows, HOSE, skin=b.hose(side), wrap=True)
        hose.zone(MAIL, 0., 1., .435, .568)
        shoe(legs, b, 15 if side > 0 else 12, side, SHOE, SOLE, skin=15 if side > 0 else 12, height=.1)


# height, half width, front, back of the cuirass
BREAST = [(1.02, .170, .128, .120), (1.075, .160, .123, .113), (1.14, .167, .141, .118), (1.22, .181, .161, .127),
          (1.30, .190, .169, .134), (1.38, .192, .160, .137), (1.45, .186, .138, .133),
          (1.50, .172, .114, .121), (1.54, .150, .092, .106)]
NECKLINE = [(0., 1.466), (.2, 1.474), (.36, 1.5), (.5, 1.522), (.62, 1.516), (.8, 1.44), (1., 1.372),
            (1.25, 1.342), (1.5708, 1.336)]
BACKLINE = [(0., 1.512), (.3, 1.516), (.5, 1.524), (.62, 1.518), (.85, 1.47), (1.05, 1.43), (1.3, 1.38),
            (1.5708, 1.336)]


def hip(a, y, grow):
    """The bell of the fauld. It flares over the hips more than fore and aft."""
    w, f, bk = curve(BREAST, clamp(y, 1.02, 1.1))
    drop = max(0., 1.066-y)
    depth = (bk if cos(a) >= 0 else f)+grow+.16*drop
    return ((w+grow+.27*drop)*spow(sin(a), .86), y, depth*spow(cos(a), .86))


def cuirass(o, b):
    chest, waist, pelvis = o.on(2), o.on(1), o.on(0)
    flutes = (.2, .4, .62, .86)
    def fluted(p, a, y):
        phi = a-pi
        rise = clamp((y-1.17)/.3)
        swell = 0.
        for f in flutes:
            for s in (-1, 1):
                at = s*f*(.3+.7*rise)
                swell += .0026*exp(-((phi-at)/.045)**2)*smooth(rise, 0., .25)*(1-smooth(rise, .78, 1.))
        keel = .007*exp(-(phi/.07)**2)*(1-.5*smooth(y, 1.4, 1.5))
        k = 1+(swell+keel)/.17
        return (p[0]*k, p[1], p[2]*k)
    point = torso_point(BREAST, .86, fluted)
    angles = kit.arc(pi/2-.02, 3*pi/2+.02, 57)
    rows = kit.shell(point, angles, lambda a: 1.18, lambda a: curve(NECKLINE, abs(a-pi)), 26,
                     lambda v: v**.85)
    breast = kit.plate(chest, STEEL, rows, roll="v1", thick=.003, bead=.0036)
    # Crisp crests for the flutes, cut where the geometry only swells.
    for f in flutes:
        for s in (-1, 1):
            pts = []
            for k in range(13):
                y = 1.2+.21*k/12
                rise = clamp((y-1.17)/.3)
                phi = s*f*(.3+.7*rise)
                u = (phi+pi/2+.02)/(pi+.04)
                top = curve(NECKLINE, abs(phi))
                v = ((y-1.18)/(top-1.18))**(1/.85)
                pts.append((u, clamp(v)))
            kit.groove(breast, pts, width=.0042, depth=3.2e-4, round=True, taper=.02)
            kit.groove(breast, [(u+.006*s, v) for u, v in pts], width=.0016, depth=-9e-5, taper=.02)
    kit.border_lines(breast, ["v1"], [.009, .012], width=.0009, depth=-9e-5)
    breast.mark("shade", edge="v0", depth=.05, strength=.5)
    # Old strikes: a thrust that skated off the left breast and two edge cuts.
    breast.mark("dent", x=breast.w*.36, y=breast.h*.62, r=.019, depth=.0011, sx=1.6)
    breast.mark("cut", x0=breast.w*.6, y0=breast.h*.7, x1=breast.w*.69, y1=breast.h*.58, width=.0011,
                depth=2.2e-4, colour=(120, 76, 46), metal=.2, rough=.7)
    breast.mark("cut", x0=breast.w*.27, y0=breast.h*.42, x1=breast.w*.31, y1=breast.h*.5, width=.0009,
                depth=1.6e-4, colour=(196, 198, 200), metal=1., rough=.25)

    # The back, a hand lower at the armholes and plain.
    def spine(p, a, y):
        groove = -.004*exp(-(a/.09)**2)*smooth(y, 1.5, 1.4)
        blade = .004*exp(-((abs(a)-.55)/.22)**2)*pulse(y, 1.28, 1.36, 1.44, 1.5)
        k = 1+(groove+blade)/.13
        return (p[0]*k, p[1], p[2]*k)
    back_point = torso_point(BREAST, .86, spine)
    angles = kit.arc(-pi/2+.02, pi/2-.02, 45)
    rows = kit.shell(back_point, angles, lambda a: 1.2, lambda a: curve(BACKLINE, abs(a)), 22, lambda v: v**.9)
    back = kit.plate(chest, STEEL, rows, roll="v1", thick=.003, bead=.0036)
    back.mark("shade", edge="v0", depth=.05, strength=.5)
    kit.border_lines(back, ["v1"], [.009], width=.0009, depth=-9e-5)

    # Keeled plackart, riveted over the breast and rising to a cusp.
    def lifted(grow, keel=.006):
        def shape(p, a, y):
            phi = a-pi
            k = 1+(grow+keel*exp(-(phi/.06)**2)*(1 if cos(a) < 0 else 0))/.16
            return (p[0]*k, p[1], p[2]*k)
        return shape
    point = torso_point(BREAST, .86, lifted(.0048))
    angles = kit.arc(pi/2-.06, 3*pi/2+.06, 49)
    cusp = lambda a: 1.238+.1*exp(-((a-pi)/.2)**2)+.012*cos(2*(a-pi))
    rows = kit.shell(point, angles, lambda a: 1.066, cusp, 12)
    plackart = kit.plate(waist, OLD, rows, roll="v1v0", thick=.003, bead=.0034)
    kit.border_lines(plackart, ["v1"], [.008, .0105, .019], width=.0009, depth=-1e-4)
    kit.studs(waist, plackart, LATTEN, [(.5+s*d, .52+.3*(1-abs(d)/.36)**2*0) for s in (-1, 1) for d in (.1, .23, .36)],
              .0042)
    # Two waist lames at the back, overlapping upward.
    point = torso_point(BREAST, .86, lifted(.0048, 0.))
    angles = kit.arc(-pi/2+.06, pi/2-.06, 37)
    for k in range(2):
        y0 = 1.066+.062*k
        rows = kit.shell(torso_point(BREAST, .86, lifted(.0048+.003*(1-k), 0.)), angles, lambda a: y0,
                         lambda a: y0+.082+.012*cos(a)*k, 6)
        lame = kit.plate(waist, STEEL, rows, roll="v1", thick=.0028, bead=.003)
        lame.mark("shade", edge="v0", depth=.02, strength=.35)
        kit.studs(waist, lame, STEEL, [(.5+s*.42, .5) for s in (-1, 1)], .0036)

    # The fauld: one lame on the waist, three on the hips, each a finger wider.
    lame_point = lambda grow: (lambda a, y: hip(a, y, grow))
    for k in range(4):
        part = waist if k == 0 else pelvis
        top = 1.082-.047*k
        low = top-.066
        arch = (lambda a: low+(.034*pulse(abs(a-pi), .22, .5, .78, 1.05)-.012*exp(-((a-pi)/.14)**2) if k == 3 else 0.))
        for front in (True, False):
            if front:
                angles = kit.arc(pi/2-.03, 3*pi/2+.03, 45)
                rows = kit.shell(lame_point(.006+.0035*k), angles, arch, lambda a: top+.022, 6)
            else:
                angles = kit.arc(-pi/2+.05, pi/2-.05, 37)
                rows = kit.shell(lame_point(.006+.0035*k), angles, lambda a: low-.012*k*cos(a),
                                 lambda a: top+.022, 6)
            lame = kit.plate(part, STEEL if k != 1 else OLD, rows, roll="v0", thick=.0028, bead=.0031,
                             inner=PAD if k == 3 else None)
            lame.mark("shade", edge="v1", depth=.03, strength=.6)
            places = [(u, .34) for u in ((.08, .5, .92) if front else (.1, .9))]
            kit.studs(part, lame, STEEL, places, .0038)
    return breast


def gorget(o, b):
    chest = o.on(2)
    # Three collar lames, the lowest spreading onto the breast and back.
    rings = [[(1.492, .146, .121), (1.503, .139, .114), (1.524, .116, .099), (1.538, .104, .091)],
             [(1.527, .118, .1), (1.535, .112, .095), (1.556, .094, .084), (1.566, .088, .081)],
             [(1.556, .096, .086), (1.563, .091, .082), (1.586, .081, .08), (1.6, .08, .081)]]
    for k, ring in enumerate(rings):
        def dip(p, a, j, k=k):
            # The lowest lame drops to a point over the sternum.
            front = max(0., -cos(a))**4
            return (p[0], p[1]-(.03 if k == 0 else .008)*front*(1 if j < 2 else .4), p[2]-.006*front)
        rows = [kit.ring(y, rx, rz, 0., .006, 40, shape=dip, j=j) for j, (y, rx, rz) in enumerate(ring)]
        lame = kit.plate(chest, STEEL, rows, wrap=True, roll="v0" if k else "v0", thick=.0028, bead=.0032)
        lame.mark("shade", edge="v1", depth=.014, strength=.5)
        kit.studs(chest, lame, LATTEN if k == 0 else STEEL, [((i+.5)/8, .4) for i in range(8)], .0036)
    # A rolled top with an engraved latten binding.
    top = kit.torus(chest, LATTEN, (0, 1.601, .006), (.0805, .0815), .0048, sides=36, rows=6)




def shoulders(o, b):
    chest = o.on(2)
    for side in (-1, 1):
        left = side < 0
        k = 7 if side > 0 else 4
        c, arm, limb = b.c[k], o.on(k), Limb(b, "arm", side)
        point = ball(c, side)
        # Mail over the point of the shoulder. It turns with the arm, which shrugs clear of
        # the chest when raised overhead.
        kit.orb(arm, MAIL, c, .061, sides=18, rows=10)
        steel = BLACK if left else STEEL
        R = .0885 if left else .0855
        # Two lames fixed to the cuirass arch over the top of the joint.
        def over(beta, gamma, r):
            return (c[0]+side*r*cos(gamma)*sin(beta), c[1]+r*cos(gamma)*cos(beta), c[2]+r*sin(gamma))
        for j, (b0, b1, grow) in enumerate(((-1.02, -.1, .0085), (-.24, .5, .005))):
            rows = [[over(mix(b0, b1, v), g, R+grow) for g in kit.arc(-1.08, 1.08, 25)] for v in lin(7)]
            lame = kit.plate(chest, steel, rows, roll="v1", thick=.0028, bead=.0032, flip=kit.facing(rows, c))
            lame.mark("shade", edge="v0", depth=.016, strength=.5)
            kit.studs(chest, lame, STEEL if left else LATTEN, [(.1, .55), (.9, .55)], .0036)
        if left:
            # A standing guard turned up from the inner lame keeps a cut from the neck.
            rows = []
            for v in lin(8):
                row = []
                for g in kit.arc(-.98, .98, 29):
                    foot = over(-.7, g, R+.009)
                    rise = .066*max(0., cos(g*1.12))**.55
                    row.append(add(foot, (side*(.004+.016*v*v), rise*v, 0.)))
                rows.append(row)
            guard = kit.plate(chest, steel, rows, roll="v1", thick=.003, bead=.0036, inner=steel,
                              flip=kit.facing(rows, (0., c[1]+.05, 0.)))
            kit.border_lines(guard, ["v1"], [.008], width=.001, depth=-1e-4)
            kit.studs(chest, guard, STEEL, [(u, .1) for u in (.14, .38, .62, .86)], .0036)
        # The cap turns with the arm about the joint it is centred on.
        lon0, lon1 = (radians(-66), radians(232)) if left else (radians(-52), radians(218))
        def low(lon): return radians(-13)-.12*exp(-((lon-pi/2)/.42)**2)
        def radius(lat, lon):
            return R if left else R*(1+.032*cos(7*(lon-pi/2))*smooth(lat, 1., .25))
        main = shell(arm, steel, point, low, radians(55), lon0, lon1, radius, rows=13, sides=40, centre=c,
                     roll="v0u0u1", inner=PAD)
        kit.border_lines(main, ["v0"], [.009, .012], width=.0009, depth=-9e-5)
        main.mark("shade", edge="v1", depth=.03, strength=.45)
        lame = shell(arm, steel, point, radians(-35), radians(-8), lon0+.1, lon1-.1, R-.0035, rows=5, sides=36,
                     centre=c, roll="")
        lame.mark("shade", edge="v1", depth=.02, strength=.55)
        kit.studs(arm, lame, STEEL, [(.05, .5), (.95, .5)], .0034)
        for d0, d1, g0, g1 in ((.04, .098, .0105, .013), (.086, .138, .0095, .012)):
            lame = cannon(arm, limb, steel, d0, d1,
                          lambda d, a, d0=d0, d1=d1, g0=g0, g1=g1: mix(g0, g1, (d-d0)/(d1-d0)),
                          a0=lon0+.2, a1=lon1-.2, rows=5, sides=34, roll="")
            lame.mark("shade", edge="v1", depth=.018, strength=.55)
            kit.studs(arm, lame, STEEL, [(.05, .5), (.95, .5)], .0034)
        upper = cannon(arm, limb, STEEL, .125, .283, lambda d, a: .009+.004*smooth(d, .2, .283), rows=9, sides=30)
        kit.border_lines(upper, ["v0", "v1"], [.007, .0095], width=.0009, depth=-9e-5)
        upper.mark("shade", edge="v1", depth=.02, strength=.5)
        for v in (.25, .75):
            hinge(arm, IRON, upper, .5, v)
        if left:
            tags(arm, c, point, low, R)


def tags(part, c, point, low, R):
    """Lead tablets riveted in a row along the rim, one for each keeper of the harness."""
    shared = [None, None]
    for k in range(7):
        lon = .22+.44*k
        lat = low(lon)+.05
        base = point(lat, lon, R+.0016)
        n = unit(sub(base, c))
        down = unit(sub(point(lat-.02, lon, R), point(lat, lon, R)))
        turn = (.1, -.07, .04, -.12, .08, -.03, .11)[k]
        down = unit(add(mul(down, cos(turn)), mul(cross(n, down), sin(turn))))
        across = cross(n, down)
        centre = add(add(base, mul(down, .013)), mul(n, .0014))
        tag = kit.block(part, LEAD, centre, (.0195, .0024, .034), (across, n, down), .001, chart=shared[k % 2])
        if shared[k % 2] is None:
            shared[k % 2] = tag
            face = tag.caps[1]
            # Each name was scratched in with a knife point.
            for line in range(4):
                pts = []
                for i in range(8):
                    q = add(add(centre, mul(n, .0012)), add(mul(across, (i/7-.5)*.0135),
                            mul(down, -.004+.0052*line+.0012*((i*(3+k)+line) % 3-1))))
                    pts.append(list(kit.on_face(face, q)))
                face.mark("line", pts=pts, width=.0005, depth=-7e-5, colour=(70, 72, 74), opacity=.6)
        kit.dome(part, LEAD, add(base, mul(n, .0012)), n, .0031)


def arms(o, b):
    for side in (-1, 1):
        limb = Limb(b, "arm", side)
        fore = o.on(limb.slots[1])
        e = limb.joint()
        joint(fore, limb, MAIL)
        bowl = cup(fore, STEEL, e, side, 1, (.056, .115, .074), reach=.9, spread=.38, keel=.007, point=.005)
        kit.border_lines(bowl, ["v0"], [.007], width=.0009, depth=-9e-5)
        hub = (e[0]+side*.058, e[1], e[2]+.006)
        wing(fore, STEEL, hub, side, .055, lobes=9)
        kit.dome(fore, LATTEN, add(hub, (side*.0115, 0, 0)), (side, 0, 0), .0065)
        def grow(d, a):
            return .0075+.003*smooth(d, .4, .47)+.008*smooth(d, .572, .602)
        def ridge(p, a, d):
            ax = limb.axis(d)
            out = unit((p[0]-ax[0], 0., p[2]-ax[2]))
            return along(p, out, .0026*exp(-((a-.85)/.1)**2)*smooth(d, .37, .42))
        lower = cannon(fore, limb, STEEL, .36, .602, grow, rows=13, sides=30, shape=ridge)
        kit.border_lines(lower, ["v0", "v1"], [.006, .0085], width=.0009, depth=-9e-5)
        lower.mark("shade", edge="v1", depth=.03, strength=.5)
        for v in (.2, .72):
            hinge(fore, IRON, lower, .5, v)
        fist(o.on(limb.slots[2]), b, limb.slots[2], side, GLOVE, plate=STEEL, knuckle=LATTEN)


def legs(o, b):
    for side in (-1, 1):
        limb = Limb(b, "leg", side)
        thigh, shin, foot = (o.on(k) for k in limb.slots)
        # Cuisse over the front and outside of the thigh, with a stop rib.
        def top(a): return .078+.05*smooth(a, pi/2+.3, pi+.5)
        def low(a): return .398+.012*exp(-((a-pi)/.5)**2)
        def ridge(p, a, d):
            ax = limb.axis(d)
            out = unit((p[0]-ax[0], 0., p[2]-ax[2]))
            rib = .0034*exp(-((d-top(a)-.024)/.0065)**2)
            keel = .004*exp(-((a-pi)/.11)**2)*smooth(d, top(a)+.03, top(a)+.09)*smooth(d, .4, .36)
            return along(p, out, rib+keel)
        cuisse = cannon(thigh, limb, STEEL, .078, .398, lambda d, a: .0105-.0035*smooth(d, .33, .4),
                        a0=radians(18), a1=radians(262), rows=24, sides=36, shape=ridge, top=top, low=low,
                        roll="v1u0u1")
        kit.border_lines(cuisse, ["u0", "u1"], [.008], width=.0009, depth=-9e-5)
        cuisse.mark("shade", edge="v1", depth=.05, strength=.4)
        for d in (.17, .335):
            path = [limb.at(d, radians(a), .0082) for a in range(256, 386, 10)]
            normals = [unit(sub(q, limb.axis(d))) for q in path]
            kit.strap(thigh, STRAP, path, normals, .021, .003)
            kit.block(thigh, LATTEN, limb.at(d, radians(24), .0125), (.02, .022, .004),
                      around_y(side*radians(24)), .0012)
        # Poleyn fixed to the shin, with a fan on the outside of the hinge.
        kc = limb.joint()
        joint(shin, limb, MAIL)
        bowl = cup(shin, STEEL, kc, side, -1, (.072, .12, .084), reach=.88, spread=.4, keel=.008, point=.004,
                   rows=10, sides=32)
        kit.border_lines(bowl, ["v0"], [.008], width=.0009, depth=-9e-5)
        hub = (kc[0]+side*.0715, kc[1]+.004, kc[2]+.012)
        wing(shin, STEEL, hub, side, .057, lobes=9, oval=1.12)
        kit.dome(shin, LATTEN, add(hub, (side*.0115, 0, 0)), (side, 0, 0), .0065)
        lame = cannon(shin, limb, STEEL, .468, .512, .0155, a0=radians(62), a1=radians(298), rows=5, sides=24,
                      low=lambda a: .512+.022*exp(-((a-pi)/.34)**2), roll="v0")
        lame.mark("shade", edge="v1", depth=.02, strength=.5)
        def grow(d, a):
            return .009+.008*smooth(d, .8, .85)+.0035*exp(-((a-pi)/.1)**2)*smooth(d, .5, .56)
        greave = cannon(shin, limb, STEEL, .482, .85, grow, rows=18, sides=32)
        kit.border_lines(greave, ["v0", "v1"], [.007, .0095], width=.0009, depth=-9e-5)
        greave.mark("shade", edge="v1", depth=.04, strength=.5)
        for v in (.18, .5, .8):
            hinge(shin, IRON, greave, .5, v)
        # Sabaton lames, each lapped over the one nearer the toe.
        slot = limb.slots[2]
        inside = add(b.c[slot], (0., .03, -.02))
        edges = [.1, .19, .28, .37, .47, .58]
        for s0, s1 in zip(edges, edges[1:]):
            rows = [[last(b, slot, side, mix(s0, s1+.035, v), a, grow=.0078-.0032*v)
                     for a in kit.arc(-1.95, 1.95, 19)] for v in lin(4)]
            lame = kit.plate(foot, STEEL, rows, thick=.002, flip=kit.facing(rows, inside))
            kit.studs(foot, lame, STEEL, [(.05, .45), (.95, .45)], .0026)
        tip = add(last(b, slot, side, 0., 0.), (0., -.006, -.058))
        rows = []
        for v in lin(8):
            s = mix(.135, 0., min(1., v*1.5))
            pull = smooth(v, .3, 1.)**1.5
            rows.append([lerp(last(b, slot, side, s, a, grow=.0078-.004*(1-v)), tip, pull)
                         for a in kit.arc(-1.95, 1.95, 19)])
        kit.plate(foot, STEEL, rows[::-1], thick=.002, free="v1u0u1", flip=kit.facing(rows[::-1], inside))


def base(o, b):
    """A pleated base of undyed wool, open at the front, hung from under the fauld."""
    part = o.legs()
    def point(a, y):
        w, f, bk = b.torso(max(y, .84))
        drop = smooth(y, .9, .6)
        # Heavy wool: the pleats differ in depth and the skirt hangs more than it flares.
        g = .014+.024*smooth(y, .955, .88)+.056*drop
        g += (.003+.019*drop)*sin(21*a+1.3*sin(3*a))*(.7+.3*sin(5*a+.8))+.008*drop*sin(4*a+2.1)
        return ((w+g)*spow(sin(a), .9), y, ((bk if cos(a) >= 0 else f)+g)*spow(cos(a), .9))
    rows = kit.shell(point, kit.arc(-2.04, 2.04, 105), lambda a: .598+.012*sin(5*a+.6), lambda a: .958, 22)
    # With sway the back of the skirt hangs from the belt and follows a step late.
    hung, held = o.swing(part, 0, (0., .93, .1), .33, keep=(0., 0., 1.), stiffness=60., damping=5., limit=.4), b.skirt(.3, 0.)
    def skin(p):
        if hung is None:
            return held(p)
        s = .6*smooth(p[1], .88, .63)*smooth(p[2], -.03, .1)
        return [(k, w*(1-s)) for k, w in held(p)]+[(hung, s)]
    chart = kit.sheet(part, BASE, rows, thick=.004, lining=LINING, skin=skin, free="u0u1v0")
    chart.zone(BAND, 0., 1., .035, .1)
    return chart


def mantle(o, b):
    """A half mantle of chapter blue in three layers, seen mostly from behind.

    A dagged yoke lies over both shoulders. The mantle hangs from under it
    across the left of the back, cut to a long tail and since torn, over a
    pale under-layer that shows at the hem and through the rips. The door
    of the ossuary and its key are couched on the back in gold and copper,
    the seven keepers on the yoke. A strap ties the free edge to the backplate.
    """
    part = o.bodice()
    a0, a1, top = -1.02, .6, 1.497
    share = lambda a: (a-a0)/(a1-a0)
    wave = lambda a: sin(tau*(3.4*share(a)+.3*sin(4.2*share(a))))
    def line(a):
        # The hem as it was cut: a long tail on the left, rising to the right hip.
        s = share(a)
        return .952+.19*s**1.3+.04*smooth(s, .09, 0.)
    cut = lambda a: line(a)-.012*wave(a)
    def torn(a):
        # Two rips and a frayed edge only ever take cloth away from the hem as cut.
        s = share(a)
        rips = .07*exp(-((s-.37)/.034)**2)+.035*exp(-((s-.77)/.024)**2)
        return cut(a)+rips+.007+.003*sin(61*s)+.0015*sin(139*s+1.)
    def surface(a, y, lift=0.):
        w, f, bk = curve(BREAST, max(y, 1.42))
        hang = smooth(y, 1.5, 1.02)
        # Gathered under the yoke, the folds open as they fall.
        # The couched panel is stiff with thread and hangs flat between the fluted sides.
        stiff = pulse(share(a), .14, .26, .56, .68)*pulse(y, 1.1, 1.16, 1.36, 1.42)
        # Wool this heavy falls in deep flutes. They stand off the plate far enough to keep
        # their valleys clear of it.
        g = .012+lift+.058*hang**.8+(.003+.05*hang)*wave(a)*(1-.6*stiff)+.007*hang*sin(tau*1.3*share(a)+1.)
        # Drag folds run down toward the strap that ties the free edge.
        g += .008*hang*smooth(share(a), .25, .9)*sin(tau*(1.5*share(a)-3.4*(y-1.)))
        return ((w+g)*spow(sin(a), .86), y, (bk+g)*spow(cos(a), .86))
    # With sway the sheet hangs from a pivot under the yoke and swings behind the turn.
    # The strap keeps its corner on the backplate.
    hung = o.swing(part, 2, (-.05, 1.44, .125), .44, keep=(-.15, 0., 1.), stiffness=48., damping=4.5, limit=.5)
    def sway(p):
        # Chest above and waist below. The ridges of the folds trail the valleys when the
        # body turns, and the left edge is drawn a little by the upper arm.
        a = atan2(p[0], p[2])
        hang = smooth(p[1], 1.5, 1.02)
        t = clamp(smooth(p[1], b.waist+.045, b.chest-.07)-.14*wave(a)*hang)
        q = .26*smooth(share(a), .3, .02)*smooth(p[1], 1., 1.18)*smooth(p[1], 1.47, 1.36)
        pairs = [(1, (1-t)*(1-q)), (2, t*(1-q)), (4, q)]
        if hung is None:
            return pairs
        s = .82*smooth(p[1], 1.4, 1.06)*(1-.75*smooth(share(a), .72, 1.))
        return [(k, w*(1-s)) for k, w in pairs]+[(hung, s)]
    angles = kit.arc(a0, a1, 73)
    # The rows keep to the hem as cut, so the embroidery lies true. Those that would fall
    # below a rip are gathered into its edge.
    rows = [[surface(a, max(mix(cut(a), top, j/21), torn(a)+.0006*j)) for a in angles] for j in range(22)]
    chart = kit.sheet(part, MANTLE, rows, thick=.0024, lining=PALE, skin=sway, free="u0u1v0", density=1.25)
    def under_hem(a):
        s = share(a)
        return line(a)-.052+.012*sin(23*s+.7)+.04*exp(-((s-.2)/.03)**2)+.004*sin(97*s)
    rows = kit.shell(lambda a, y: surface(a, y, -.007), angles[::2], under_hem, lambda a: torn(a)+.05, 5)
    kit.sheet(part, PALE, rows, thick=.002, skin=sway, free="u0u1v0")

    R = .22                                   # metres of cloth to a radian across the back
    def at(a, y):
        return kit.spot(chart, share(a), (y-cut(a))/(top-cut(a)))
    ac = a0+.4*(a1-a0)
    place = lambda x, y: at(ac+x/R, y)
    half, foot, spring = .075, 1.165, 1.25
    def jamb(sign, half=half, rise=.858, foot=foot):
        # One side of a pointed arch, from its foot to the apex.
        out = [(sign*half, foot)]
        for i in range(13):
            phi = radians(180-68*i/12)
            out.append((-sign*(half*.6+half*1.6*cos(phi)), spring+rise*half*1.6*sin(phi)))
        return out
    arch = jamb(-1)+jamb(1)[::-1]
    kit.embroider(chart, [place(-x, y) for x, y in arch], GOLD, width=.0115, wear=.34)
    inner = jamb(-1, half*.7, .74, foot+.01)+jamb(1, half*.7, .74, foot+.01)[::-1]
    kit.embroider(chart, [place(-x, y) for x, y in inner], COPPER, width=.004, wear=.42)
    kit.embroider(chart, [place(x, foot-.014) for x in (-.092, -.046, 0., .046, .092)], GOLD, width=.007, wear=.4)
    # The key hangs bit downward: a lozenge bow, and a broad bit of three wards turned
    # to the heart side.
    bow = [(0., 1.318), (.019, 1.295), (0., 1.272), (-.019, 1.295), (0., 1.318)]
    for pts, width in ((bow, .0065), ([(0., 1.272), (0., 1.23), (0., 1.186)], .007),
                       ([(0., 1.228), (-.036, 1.228)], .007), ([(0., 1.209), (-.036, 1.209)], .007),
                       ([(0., 1.19), (-.036, 1.19)], .007), ([(-.036, 1.186), (-.036, 1.232)], .006)):
        kit.embroider(chart, [place(x, y) for x, y in pts], COPPER, width=width, wear=.3, tarnish=.2)
    def lozenge(target, u, v, du, dv, colour, **more):
        kit.embroider(target, [(u-du, v), (u, v+dv), (u+du, v), (u, v-dv)], colour, **more)
    for side in (-1, 1):
        u, v = place(side*.04, 1.232)
        lozenge(chart, u, v, .009/chart.w, .013/chart.h, GOLD, wear=.3)
    # An orphrey along the hem as it was cut. The rips go through it.
    for lift, colour, width in ((.024, GOLD, .0045), (.066, GOLD, .0045), (.074, COPPER, .0025)):
        kit.embroider(chart, [at(a, line(a)+lift) for a in angles[::2]], colour, width=width, wear=.5)
    for k in range(12):
        a = a0+(k+.5)/12*(a1-a0)
        u, v = at(a, line(a)+.045)
        lozenge(chart, u, v, .0105/chart.w, .0135/chart.h, COPPER if k % 2 else GOLD, wear=.48)

    # The yoke: five lobes across the shoulders under the tail of the helm.
    y0, y1 = -1.02, 1.02
    part_of = lambda a: (a-y0)/(y1-y0)
    def lobes(a):
        s = part_of(a)
        # The ends climb to the collar and run in under the shoulder plates.
        return 1.382+.034*(1-abs(sin(pi*5*s)))**1.6+.06*smooth(abs(s-.5), .37, .5)**1.4
    def cape(a, y):
        w, f, bk = curve(BREAST, max(y, 1.42))
        fall = smooth(y, 1.5, 1.38)
        g = .021+.02*fall+.004*sin(pi*10*part_of(a))*fall
        return ((w+g)*spow(sin(a), .86), y, (bk+g)*spow(cos(a), .86))
    spread = kit.arc(y0, y1, 61)
    rows = kit.shell(cape, spread, lobes, lambda a: 1.505, 9)
    yoke = kit.sheet(part, YOKE, rows, thick=.0026, lining=PALE, skin=2, free="u0u1v0", density=1.25)
    on = lambda a, y: kit.spot(yoke, part_of(a), (y-lobes(a))/(1.505-lobes(a)))
    kit.embroider(yoke, [on(a, lobes(a)+.012) for a in spread], GOLD, width=.005, wear=.36)
    kit.embroider(yoke, [on(a, lobes(a)+.021) for a in spread], COPPER, width=.0025, wear=.45)
    for k in range(7):
        u, v = on((k-3)*.2, 1.462)
        lozenge(yoke, u, v, .011/yoke.w, .0165/yoke.h, GOLD, wear=.22, tarnish=.15)
    path = [along(cape(a, 1.503), (0., 0., 1.), .005) for a in spread[::4]]
    kit.tube(part, YOKE, path, .008, 8, skin=2, right=Y)

    # A strap and buckle tie the free edge down to a staple on the backplate.
    level = torn(a1)+.062
    def plate_at(a, y, g):
        w, f, bk = curve(BREAST, y)
        return ((w+g)*spow(sin(a), .86), y, (bk+g)*spow(cos(a), .86))
    path, normals = [], []
    for k in range(12):
        a = a1-.3+.56*k/11
        over = smooth(a, a1+.035, a1-.02)                 # one on the cloth, nought on the plate
        p = lerp(plate_at(a, level-.012*(1-over), .0065), surface(a, level, .0058), over)
        w, f, bk = curve(BREAST, level)
        path.append(p)
        normals.append(unit((p[0]/(w*w), 0., p[2]/(bk*bk))))
    kit.strap(part, STRAP, path, normals, .021, .0032, skin=b.spine)
    q, n = path[7], normals[7]
    kit.torus(part, LATTEN, along(q, n, .003), (.016, .0125), .0024, frame(n, Y), sides=14, rows=5, skin=b.spine)
    kit.dome(part, LATTEN, along(path[-2], normals[-2], .0034), normals[-2], .0052, skin=2)
    return chart


def strap(o, b, breast):
    """The mantle strap crosses the breast from the left shoulder to the right flank."""
    chest = o.on(2)
    places = [(mix(.73, .05, t), mix(.94, .2, t**1.15)) for t in lin(17)]
    path, normals = zip(*[breast.at(u, v) for u, v in places])
    path = [along(p, n, .0008) for p, n in zip(path, normals)]
    kit.strap(chest, STRAP, path, normals, .027, .0034)
    p, n = breast.at(*places[5])
    kit.torus(chest, LATTEN, along(p, n, .005), (.019, .015), .0028, frame(n, sub(path[6], path[4])),
              sides=18, rows=6)
    q, m = breast.at(*places[1])
    kit.torus(chest, LATTEN, along(q, m, .0058), .021, .0034, frame(m), sides=22, rows=6)
    kit.dome(chest, LATTEN, along(q, m, .003), m, .008, .004)
    for u, v in places[8:15:2]:
        s, sn = breast.at(u, v)
        kit.dome(chest, LATTEN, along(s, sn, .0036), sn, .0032)


def belt(o, b):
    """The sword belt rides the hips, low on the left."""
    pelvis = o.on(0)
    where = lambda a, g=.021: hip(a, 1.0-.03*cos(a-3.9), g)
    start = 2.55
    angles = [start+tau*t for t in lin(57)]
    path = [where(a) for a in angles]
    normals = [unit((q[0], 0., q[2])) for q in path]
    kit.strap(pelvis, STRAP, path, normals, .034, .004)
    p, n = path[0], normals[0]
    side = unit(sub(path[1], path[0]))
    kit.torus(pelvis, LATTEN, along(p, n, .0055), (.024, .019), .0032, frame(n, side), sides=20, rows=6)
    kit.tube(pelvis, LATTEN, [along(along(p, n, .0075), side, t) for t in (-.02, 0., .02)], .0022, 6)
    # The tail of the belt hangs from the buckle with a latten chape.
    tail = [hip(start+.07, 1.0-.03*cos(start+.07-3.9)-.021*k, .0255+.0006*k) for k in range(7)]
    kit.strap(pelvis, STRAP, tail, [unit((q[0], 0., q[2])) for q in tail], .03, .0035)
    kit.block(pelvis, LATTEN, along(tail[-1], unit((tail[-1][0], 0., tail[-1][2])), .002), (.033, .006, .03),
              frame(unit((tail[-1][0], 0., tail[-1][2]))), .0015)
    # A pouch for the chapter's burial roll rides behind the right hip.
    a = 1.08
    q = where(a, .041)
    out = unit((q[0], 0., q[2]))
    basis = (cross(out, (0., -1., 0.)), out, (0., -1., 0.))
    centre = add(q, (0., -.062, 0.))
    kit.block(pelvis, POUCH, centre, (.092, .036, .112), basis, .011)
    kit.block(pelvis, POUCH, add(along(centre, out, .017), (0., .028, 0.)), (.097, .009, .064), basis, .004)
    kit.dome(pelvis, LATTEN, add(along(centre, out, .0215), (0., .008, 0.)), out, .0062)
    for dx in (-.03, .03):
        loop = [add(along(q, basis[0], dx), (0., dy, 0.)) for dy in (.02, .005, -.01)]
        kit.strap(pelvis, STRAP, [along(point, out, .006) for point in loop], [out]*3, .014, .003)


SKULL = [(1.578, .104, .106, .150), (1.598, .104, .109, .136), (1.63, .107, .114, .125), (1.68, .110, .118, .122),
         (1.73, .108, .116, .119), (1.775, .098, .106, .110), (1.81, .079, .086, .090),
         (1.836, .047, .053, .056), (1.851, 0., 0., 0.)]
HEAD_Z = -.004


def skull(a, y, grow=0.):
    rx, rf, rb = curve(SKULL, y)
    grow *= smooth(y, 1.851, 1.83)
    x = (rx+grow)*spow(sin(a), .9)
    z = ((rb if cos(a) >= 0 else rf)+grow)*spow(cos(a), .9)
    comb = exp(-(x/.011)**2)
    return (x, y+.006*comb*smooth(y, 1.7, 1.8), HEAD_Z+z*(1+.045*comb*smooth(y, 1.6, 1.69)))


def nape(a, y, grow=0.):
    """The rear of the helm carried on below the bowl, where the tail lames hang."""
    if y >= 1.578:
        return skull(a, y, grow)
    rx, rf, rb = curve(SKULL, 1.578)
    flare = (1.578-y)*.62
    return ((rx+grow+.35*flare)*spow(sin(a), .9), y, HEAD_Z+(rb+grow+flare)*spow(cos(a), .9))


def engrave(part, chart, repeats, *, lengthwise="u", stud=None):
    """A running lozenge between two lines along a band, a punched pellet in
    each and a rivet in every fourth."""
    flip = (lambda u, v: (u, v)) if lengthwise == "u" else (lambda u, v: (v, u))
    for inset in (.2, .8):
        kit.groove(chart, [flip(k/48, inset) for k in range(49)], width=.0011, depth=-1.3e-4, fill=.8)
    zig = [(k/(2*repeats), .5+.2*(1 if k % 2 else -1)) for k in range(2*repeats+1)]
    for mirror in (False, True):
        kit.groove(chart, [flip(u, 1-v if mirror else v) for u, v in zig], width=.0013, depth=-1.5e-4, fill=.8)
    for k in range(1, 2*repeats):
        u, v = flip(k/(2*repeats), .5)
        if stud and k % 4 == 2:
            kit.studs(part, chart, stud, [(u, v)], .0036)
        else:
            x, y = chart.xy(u, v)
            chart.mark("hole", x=x, y=y, r=.0012, depth=.0005)


def crown(o, b, head, bowl):
    """What the camera behind the warden sees: the helm kept as a reliquary is.

    Two lames carry the tail down the nape. A brass circlet and a comb band
    are engraved with a running lozenge and have gone green in the cuts. A
    cresting stands on the comb. A torse of the chapter's blue and bone is
    knotted behind, and its two ends lie down the tail.
    """
    for k, (y1, y0, inset) in enumerate(((1.594, 1.561, -.0035), (1.571, 1.542, -.0075))):
        span = 1.28-.1*k
        def lame(a, y, y1=y1, y0=y0, inset=inset):
            return nape(a, y, inset+.0045*smooth(y, y1, y0))
        rows = kit.shell(lame, kit.arc(-span, span, 41), lambda a, y0=y0, span=span: y0+.017*(a/span)**2,
                         lambda a, y1=y1: y1, 5)
        plate = kit.plate(head, STEEL, rows, roll="v0", thick=.0028, bead=.0036, flip=kit.facing(rows, b.head))
        plate.mark("shade", edge="v1", depth=.014, strength=.55)
        kit.border_lines(plate, ["v0"], [.0075], width=.001, depth=-1e-4)
        kit.studs(head, plate, LATTEN, [(.04, .6), (.5, .62), (.96, .6)], .0036)
    rows = kit.shell(lambda a, y: skull(a, y, .0042), kit.arc(-1.93, 1.93, 57), lambda a: 1.652, lambda a: 1.688, 4)
    circlet = kit.plate(head, BRASS, rows, roll="v0v1", thick=.0024, bead=.0026, flip=kit.facing(rows, b.head))
    engrave(head, circlet, 18, stud=STEEL)
    # The comb band runs in the middle plane from the nape over the crown to the brow.
    climb, fall = 1.849-1.602, 1.849-1.8
    def spine(s):
        d = s*(climb+fall)
        return skull(0., 1.602+d) if d <= climb else skull(pi, 1.849-(d-climb))
    count = 61
    centre = [spine(k/(count-1)) for k in range(count)]
    out = []
    for k, c in enumerate(centre):
        before, after = centre[max(0, k-1)], centre[min(count-1, k+1)]
        aim = unit(sub(after, before))
        out.append(unit((0., aim[2], -aim[1])))             # outward in the middle plane
    half = .0135
    rows = []
    for c, n in zip(centre, out):
        across = max(.035, curve(SKULL, min(c[1], 1.84))[0])
        rows.append([add(c, add((x, 0., 0.), mul(n, .0046-x*x/(2*across)))) for x in kit.arc(-half, half, 5)])
    comb = kit.plate(head, BRASS, rows, roll="u0u1", thick=.0026, bead=.0028, flip=kit.facing(rows, b.head))
    engrave(head, comb, 13, lengthwise="v", stud=STEEL)
    first, last_ = 7, 53
    rows = [[], [], []]
    for k in range(first, last_+1):
        s = (k-first)/(last_-first)
        tall = .0165*(.28+.72*abs(sin(pi*8*s))**.8)*(.2+.8*smooth(s, 0., .05)*smooth(s, 1., .95))
        for j, lift in enumerate((.006, .006+.5*tall, .006+tall)):
            rows[j].append(add(centre[k], add((.0015, 0., 0.), mul(out[k], lift))))
    kit.plate(head, BRASS, rows, thick=.003, bead=0., roll="", flip=kit.facing(rows, (-1., 1.75, 0.)), inner=BRASS)
    # The torse, its knot and the two ends.
    kit.tube(head, TORSE, [skull(a, 1.716, .0125) for a in kit.arc(-1.98, 1.98, 41)], .0112, 9, right=Y)
    kit.orb(head, TORSE, skull(0., 1.714, .027), .0175, .012, Z, sides=12, rows=7)
    for end, low, width, stuff in ((-.25, 1.55, .037, TIE), (.18, 1.579, .031, PALE)):
        rows = []
        for v in lin(12):
            a, y = end*v**.8, mix(1.706, low, v)
            lift = .0158+.0035*sin(9.*v+20.*end)
            c = nape(a, y, lift)
            side = unit(sub(nape(a+.02, y, lift), c))
            reach = .5*width*(1-.22*v)
            rows.append([add(c, mul(side, reach*x)) for x in (-1., -.5, 0., .5, 1.)])
        rows[-1] = [add(p, (0., .008*((7*i) % 3-1), 0.)) for i, p in enumerate(rows[-1])]
        kit.sheet(head, stuff, rows, thick=.0022, flip=kit.facing(rows, b.head))
    # Old blows on the back of the bowl.
    for u, v, du, dv in ((.06, .5, .035, .05), (.93, .42, -.03, .07), (.14, .33, .02, -.03)):
        x0, y0 = bowl.xy(u, v)
        x1, y1 = bowl.xy(u+du, v+dv)
        bowl.mark("cut", x0=x0, y0=y0, x1=x1, y1=y1, width=.001, depth=2.4e-4, colour=(206, 208, 212),
                  metal=1., rough=.22)
    for u, v in ((.9, .3), (.1, .22)):
        x, y = bowl.xy(u, v)
        bowl.mark("dent", x=x, y=y, r=.014, depth=7e-4)


def helm(o, b):
    """A visored sallet. The breaths are cut as lancets on the right cheek only."""
    head = o.on(3, prompt="Visored sallet with a mail fringe")
    ys = [1.578, 1.588, 1.6, 1.615, 1.632, 1.648, 1.668, 1.692, 1.718, 1.745, 1.77, 1.792, 1.811, 1.826,
          1.838, 1.846, 1.851]
    rows = [[skull(t*tau, y) for t in lin(57)] for y in ys]
    bowl = kit.plate(head, STEEL, rows, wrap=True, free="v0", roll="v0", thick=.003, bead=.0042)
    bowl.zone(PAD, .32, .68, 0., bowl.vs[ys.index(1.745)])
    crown(o, b, head, bowl)
    kit.border_lines(bowl, ["v0"], [.012], width=.001, depth=-1e-4)
    near, far = pi-1.22, pi+1.22
    # The face of the visor comes forward to a keeled snout.
    def face(a, y):
        f = a-pi
        snout = .03*exp(-(f/.5)**2)*exp(-((y-1.652)/.05)**2)+.007*exp(-(f/.085)**2)*smooth(y, 1.59, 1.63)
        return skull(a, y, .0095+snout)
    rows = kit.shell(face, kit.arc(near, far, 45), lambda a: 1.586-.014*exp(-((a-pi)/.45)**2),
                     lambda a: 1.699, 13)
    visor = kit.plate(head, OLD, rows, roll="v1v0", thick=.003, bead=.0034, flip=kit.facing(rows, b.head))
    kit.border_lines(visor, ["v0"], [.009], width=.0009, depth=-9e-5)
    for k in range(5):
        x, y = visor.xy(.2+.04*k, .5-.02*k)
        visor.mark("hole", x=x, y=y, r=.0026, sy=4.6, depth=.002)
        visor.mark("hole", x=x, y=y+.0125, r=.0016, sy=2.2, depth=.0015)
    for row, count in enumerate((3, 4, 3)):
        for k in range(count):
            x, y = visor.xy(.66+.034*(k-(count-1)/2)+.02, .52-.07*(row-1))
            visor.mark("hole", x=x, y=y, r=.0019, depth=.0016)
    # The brow overhangs the sight and climbs the comb in a cusp.
    def brow(a, y):
        return skull(a, y, .0125+.012*smooth(y, 1.745, 1.708)*exp(-((a-pi)/.9)**2))
    rows = kit.shell(brow, kit.arc(near, far, 45), lambda a: 1.708,
                     lambda a: 1.764+.032*exp(-((a-pi)/.17)**2)-.012*((a-pi)/1.22)**2, 9)
    peak = kit.plate(head, STEEL, rows, roll="v0", thick=.003, bead=.0036, flip=kit.facing(rows, b.head))
    peak.zone(LATTEN, 0., 1., .8, 1., h=1.2e-4)
    kit.studs(head, peak, LATTEN, [(u, .9) for u in (.08, .22, .36, .64, .78, .92)], .0027)
    for u, side in ((0., 1), (1., -1)):
        p, n = peak.at(u, .12)
        hub = (p[0]+side*.004, p[1]-.004, p[2]+.004)
        kit.lathe(head, STEEL, [(0., .0185), (.003, .0185), (.0058, .0135), (.007, .0055)], 16, centre=hub,
                  basis=frame((side, 0., 0.)), cap="top", flip=side < 0)
        kit.dome(head, LATTEN, add(hub, (side*.0066, 0, 0)), (side, 0, 0), .0052)
    # A fringe of mail hangs inside the rim.
    def fringe(a, y):
        t = (1.602-y)/.064
        return skull(a, 1.598, -.006+.013*t+.0025*sin(13*a)*t)[0], y, skull(a, 1.598, -.006+.013*t+.0025*sin(13*a)*t)[2]
    rows = [[fringe(t*tau, y) for t in lin(49)] for y in (1.538, 1.556, 1.574, 1.59, 1.602)]
    head.grid(rows, MAIL, wrap=True, free="v0")


def sword(o):
    """A sword of war for both hands. The edge lies along local X."""
    part = o.on(16, prompt="Two-handed sword of war")
    w = o.weapon
    tip, cross_y = w["tip"], .074
    flat = [(-1., 0.), (-.6, .45), (-.3, .74), (-.12, .9), (0., 1.), (.12, .9), (.3, .74), (.6, .45), (1., 0.)]
    hollow = [(-1., 0.), (-.6, .62), (-.3, .95), (-.12, .78), (0., .5), (.12, .78), (.3, .95), (.6, .62), (1., 0.)]
    stations = [cross_y+(tip-cross_y)*t for t in lin(34)]
    def section(y):
        t = (y-cross_y)/(tip-cross_y)
        width = mix(.0265, .0125, t**1.15)*(1-.93*smooth(t, .9, 1.))
        thick = mix(.0052, .0024, t)*(1-.7*smooth(t, .93, 1.))
        share = 1-smooth(t, .26, .4)
        return [(x*width, mix(zf, zh, share)*thick) for (x, zf), (_, zh) in zip(flat, hollow)]
    for face in (1, -1):
        rows = [[(x, y, face*z) for x, z in section(y)] for y in stations]
        rows[-1] = [(0., tip, 0.)]*len(flat)
        chart = part.grid(rows, BLADE, flip=face < 0, free="u0u1")
        kit.groove(chart, [(k/8, (w["edge"]-cross_y)/(tip-cross_y)*.62) for k in range(9)], width=.0009,
                   depth=-8e-5)
        for k, (v, edge) in enumerate(((.34, 1), (.47, 0), (.58, 1), (.66, 1), (.81, 0))):
            x0 = chart.w*(.995 if edge else .005)
            x1 = chart.w*(.9 if edge else .1)
            y = chart.h*(v+.013*face)
            chart.mark("cut", x0=x0, y0=y, x1=x1, y1=y+.004, width=.0008, depth=2e-4, colour=(214, 216, 218),
                       metal=1., rough=.2)
        if face > 0:
            # The chapter's tally: three latten pegs set in the forte.
            for k in range(3):
                x, y = chart.xy(.5, .045+.012*k)
                chart.mark("rivet", x=x, y=y, r=.0019, h=3e-5, colour=(198, 160, 92), seat=1.3)
    # Cross, with the ends swelling to faceted knobs.
    path = [(x, cross_y-.004+.012*(x/.14)**2, 0.) for x in (-.14, -.105, -.07, -.035, 0., .035, .07, .105, .14)]
    kit.tube(part, IRON, path, [.0062, .0068, .0078, .0092, .0112, .0092, .0078, .0068, .0062], 10, right=Z,
             cap=False)
    for side in (-1, 1):
        end = path[-1] if side > 0 else path[0]
        aim = unit((side, .35, 0.))
        kit.lathe(part, IRON, [(0., .0062), (.004, .0098), (.011, .0098), (.016, .0045)], 8, centre=end,
                  basis=frame(aim), cap="top")
    kit.block(part, IRON, (0., cross_y-.003, 0.), (.04, .03, .027), bevel=.005)
    for face in (1, -1):
        kit.block(part, STRAP, (0., cross_y+.03, face*.0065), (.05, .04, .0045), bevel=.0016)
    # Grip in two stages, cord below and leather above, between latten risers.
    kit.lathe(part, GRIP, [(-.072, .0168), (-.03, .0182), (.01, .0185), (.045, .0172), (.06, .0165)], 14)
    kit.lathe(part, CORD, [(-.212, .0138), (-.19, .0152), (-.14, .0172), (-.1, .0172), (-.072, .0164)], 14)
    for y, r in ((-.072, .0172), (.059, .0172), (-.21, .0146)):
        kit.torus(part, LATTEN, (0., y, 0.), r, .0024, sides=16, rows=6)
    kit.lathe(part, IRON, [(-.213, .012), (-.221, .021), (-.238, .0268), (-.254, .0245), (-.267, .0155),
                           (-.273, .0075)][::-1], 8, cap="base", flip=True)
    kit.dome(part, LATTEN, (0., -.272, 0.), (0., -1., 0.), .0062, .004)


def build(o):
    b = Body(o)
    under(o, b)
    breast = cuirass(o, b)
    gorget(o, b)
    shoulders(o, b)
    arms(o, b)
    legs(o, b)
    base(o, b)
    mantle(o, b)
    strap(o, b, breast)
    belt(o, b)
    helm(o, b)
    sword(o)
