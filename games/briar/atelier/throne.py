"""Fitted thorn plate of the Regent, with painted recesses under the ivory."""
from math import cos, sin, pi, tau
from .cut import X, Y, Z, O, add, sub, along, frame, band, arc, lin, locus, mesh
from .palette import GLOVE, SABLE, OLD, BRASS, GILT, WHEAT, filets, dash, stroke, nail, chase, leaf
from .crescent import BONE, GOLD, ANTIQUE, ENAMEL, TARNISH, JET
from .likeness import VEIL, DAMASK, GRIEF
from .portrait import boss, bud
from . import crescent, likeness, mourning

MIDNIGHT = dict(SABLE, coat=dict(colour=(41, 38, 38), metal=.47, rough=.453, hold=.35), wear=.26)


def twin(c, u, v, tall, width):
    """Pairs of leaves worked into the shaft of an engraved rib."""
    for side in (-1, 1):
        for i in range(3):
            y = v+tall*.253*i
            chase(c, (u, y), (u+width*side*(1-.16*i), y+.282*tall), 11.-i, TARNISH)
    stroke(c, [(u, v-.011), (u, v+tall)], 2.14, TARNISH, depth=-.00043)


def _corselet(h):
    def fit(p, a, t):
        x, y, z = p
        radial = 1.+.017*cos(12*a)+.011*cos(6*a-.74*t)
        keel = max(0., cos(a))**22
        side = max(0., sin(a)**2)
        return x*radial, y-24*side*t**2, z*radial-13*keel
    body = h.loft(MIDNIGHT, [(-249, 119, 91), (-219, 134, 101), (-188, 144, 111),
               (-154, 155, 119), (-119, 164, 125), (-76, 172, 137), (-49, 177, 142),
               (-13, 184, 149), (18, 186, 148), (54, 189, 136), (89, 196, 125),
               (132, 184, 107), (151, 157, 94), (168, 102, 83)], 36,
               warp=fit, caps="lh", density=1.08)
    for u in (.043, .184, .284, .716, .816, .957):
        stroke(body, [(u, .096), (u, .913)], 2.6, TARNISH, depth=-.00083)
    # The upper and lower edges point down at the midline. All the ribs
    # are placed on this fitted plate so their tips remain attached.
    def shell(p, a, t):
        x, y, z = fit(p, a, t)
        center = abs(cos(a))
        drop = (49*center**6+16*center)*(1.-t)**2
        upper = (38*center**12-18*center**4)*t**3
        return x, y-drop-upper, z
    plate = h.loft(ENAMEL, [(-132, 163, 129), (-125, 168, 132), (-106, 169, 135),
                          (-78, 178, 143), (-52, 182, 151), (-29, 184, 155),
                          (2, 187, 154), (26, 190, 152), (53, 192, 145),
                          (79, 196, 135), (106, 200, 125), (123, 199, 119)],
                 48, warp=shell, free="v0 v1", density=1.37)
    h.lining(plate, MIDNIGHT)
    h.trim(plate, OLD, v=.018, r=3.1)
    h.trim(plate, GOLD, v=.983, r=3.8)
    filets(plate, count=24, tint=TARNISH)
    filets(plate, border="v1", count=12, tint=GILT)
    twin(plate, .5, .136, .58, .051)
    for side in (-1, 1):
        back = .5-.384*side
        twin(plate, back, .183, .617, .041)
        for i in range(3):
            if side<0 and i==2:
                continue
            u = .5+side*.014
            v = .096+i*.225
            path = [(u, v), (.5+.049*side, v+.038), (.5+.114*side, v+.214),
                  (.5+.151*side, v+.284), (.5+.187*side, v+.317)]
            pts = arc(path, 18)
            knots = []
            for j, (a, b) in enumerate(pts):
                d = sin(pi*j/17)
                knots.append((*h.place(plate, a, b, 1.3)[0], 2.1+d*7., 1.5+d*6.))
            h.pipe(GOLD if i==1 else ANTIQUE, knots, n=7, guide=Y, caps="lh")
            stroke(plate, [(a, b-.039) for a, b in path], 2.29, TARNISH, depth=-.00082, smooth=11)
            for k in (3, 7, 10):
                a, b = pts[k]
                _inlay(plate, (a, b+.016), (a-.014*side, b+.117), 13.)
        for u in (.5+side*.158, .5+side*.221):
            for v in (.23, .66, .91):
                h.pin(plate, GOLD, u, v, 3.8)
    # The spinal string of raised gilt leaves runs up the back.
    for i in range(4):
        v = .084+i*.19
        h.pin(plate, BRASS, 0., v, 6.)
        for sign in (-1, 1):
            start = .006 if sign>0 else .994
            chase(plate, (start, v), (start+.071*sign, v+.164), 27., TARNISH)
    h.trim(plate, GRIEF, u=.0, r=4.2, lift=1.)
    h.trim(plate, GOLD, u=.5, r=3.1, lift=1.)
    _graft(h, plate)
    path = [(.5, .812), (.524, .831), (.558, .907), (.599, .96), (.629, .951)]
    points = arc(path, 13)
    bud(h, [(*h.place(plate, a, b, 3.)[0], r) for (a, b), r in zip(points, locus(7, 0, 13))],
        steps=13, mat=BONE)


def _fan(h):
    # The throat is closed. Above, an open fan protects the rear of the
    # neck and sweeps back around the dark hood as the head turns.
    def throat(p, a, t):
        x, y, z = p
        bend = max(0., cos(a))**5
        # The forward edge sits below the chin with the head bowed.
        y = 101+(y-101)*(.621+.201*max(0., -cos(a))**2)
        # Raise and flare the tongue under the bezels. The chain runs
        # on the surface of the gorget, clear of the lower corselet.
        seat = sin(a)**2*mesh.smooth(cos(a), .0, .47)*mesh.pulse(t, .05, .27, .68, 1.)
        return x*(1.+.081*seat), y-(19.-15.*t)*bend+5.1*seat, z-(24.-7.*t)*bend-31.*seat
    throat_c = h.loft(MIDNIGHT, [(101, 180, 136), (128, 179, 128), (144, 138, 117),
                      (163, 124, 111), (188, 113, 104), (218, 109, 98), (222, 111, 101)],
                 33, warp=throat, free="v0 v1")
    filets(throat_c, count=16, tint=GILT)
    h.trim(throat_c, GOLD, v=.052, r=3.4)
    h.trim(throat_c, OLD, v=.982, r=2.8)
    _torque(h, throat_c)
    def flare(p, a, t):
        x, y, z = p
        wave = .81+.19*cos(11*a)
        back = max(0., -cos(a))
        ridge = 1.+.081*cos(11*a)*t
        # A fan opening behind the ears. Bring the high pleats to
        # the nape, then turn the two tips out over the shoulders.
        z = z*ridge+18*t
        sweep = mesh.smooth(t, .012, .456)
        x *= 1.+.21*sweep*(1.-back)
        # Dip the nape under the veil. The pleats turn forward at the
        # centre so the gold wire disappears below the falling brocade.
        z = mesh.mix(z, 155.+.284*z-83.*mesh.smooth(back, .28, 1.), sweep)
        return x*ridge, 104+(y-104)*(.87-.57*back**3)+t**2*(41*wave-12*cos(a)), z
    ruff = h.loft(DAMASK, [(104, 143, 124), (158, 139, 126), (188, 146, 129), (231, 159, 144),
                        (255, 171, 153), (263, 184, 168)],
                38, span=(.903, tau-.903), warp=flare, free="u0 u1 v1")
    h.lining(ruff, BONE, density=.86)
    h.trim(ruff, GOLD, v=1., r=3.65, n=6, samples=42)
    for u in locus(0., 1., 11):
        knots = []
        for t in lin(9):
            p, n = h.place(ruff, u, t, 2.)
            knots.append((*p, 3.11+t*2.7))
        h.pipe(ANTIQUE, knots, n=7, guide=X)
        p, _ = h.place(ruff, u, 1.)
        if .24 < u < .76:
            continue
        # Small gilt finials lean out behind the hanging earrings.
        thorn = add(p, (p[0]*.046, 13., 15.))
        tip = add(p, (p[0]*.118, 26.+8.*cos(tau*u), 42.))
        bud(h, [(*p, 8.), (*thorn, 5.), (*tip, 0.)], sides=6, steps=6, mat=GOLD)
    for u in (.118, .477, .862):
        chase(ruff, (u, .273), (u+.037, .814), 26., WHEAT)


def waist(h):
    def waisted(p, a, t):
        x, y, z = p
        return x*(1.+.021*cos(10*a)), y-6*cos(3*a), z*(1.+.04*cos(8*a))
    body = h.loft(VEIL, [(-61, 163, 126), (-19, 161, 121), (12, 152, 117),
                     (68, 149, 112), (99, 148, 113), (133, 149, 117),
                     (165, 155, 119), (191, 161, 123)],
                28, warp=waisted, caps="lh")
    dash(body)
    for i in range(4):
        y = -31+42*i
        w = (167, 161, 154, 157)[i]
        d = (134, 126, 122, 124)[i]
        def point(p, a, t):
            x, y, z = p
            drop = cos(a)**8
            return x, y-32*drop+13*sin(a)**2+5*cos(4*a), z-10*max(0., cos(a))**9
        c = h.loft(ENAMEL if i!=1 else MIDNIGHT, [(y, w+3, d+4), (y+5, w+5, d+6),
                 (y+15, w+2, d+4), (y+53, w, d)], 32, warp=point, free="v0")
        h.lining(c, MIDNIGHT)
        h.trim(c, GOLD if i%2 else GRIEF, v=.072, r=2.33, n=5)
        filets(c, count=12, tint=WHEAT)
        for u in (.0, .43, .57):
            h.pin(c, GOLD, u, .514, 4.2)


def shoulder(h, side):
    size = 1.027 if side<0 else 1.
    # The left interior edge is cut back where the lower lames pass
    # the broken collar. Keep the wide span between the outer thorns.
    def cutback(p, a, t):
        x, y, z = p
        # Relieve the front of the cap and matching sleeve in the
        # plane where the wrist leads across the body.
        if z<0:
            relief = .563*mesh.smooth(y, -91., 42.) if side>0 else .222*mesh.smooth(y, -42., 28.)
            z *= 1.-relief
        if side>0:
            return x, y, z
        # The forward lip rolls inward as the arm rises, while the
        # outside remains as broad as the other shoulder.
        press = mesh.smooth(y, -14., -60.)*mesh.smooth(x, -47., -7.)*mesh.smooth(z, 52., 19.)
        radius = (x*x+z*z)**.5
        excess = max(0., radius-40.)
        roll = .865+.064*mesh.smooth(y, -115., -153.)
        m = 1.-roll*press*excess*excess/((excess+11.)*max(1., radius))
        return x*m, y, z*m
    h.loft(VEIL, [(-292, 56, 52), (-233, 64, 61), (-174, 69, 68), (-83, 75, 78), (-37, 86, 83),
                 (13, 86, 85), (33, 81, 76), (62, 58, 56), (76, 0, 0)], 18, caps="l", warp=cutback)
    band(h, GRIEF, -247, 67, 65, 21, n=18)
    for i in range(3):
        y = -209+42*i
        w = (70+7*i)*size
        d = (75+9*i)*size
        folio = h.loft(ENAMEL if i%2==0 else MIDNIGHT,
                    [(y, w, d), (y+5, w+4, d+4), (y+14, w, d), (y+59, w-1, d-1)],
                    21, free="v0", density=1.36, warp=lambda p, a, t:
                    cutback((p[0], p[1]-17*sin(a)*side+9*cos(3*a), p[2]), a, t))
        # Rolled rims cast a dark shadow over the hinge between layers.
        h.lining(folio, GRIEF)
        edge = [h.place(folio, u, .0)[0] for u in folio.us]
        h.sheet([[(x*m, y+rise, z*m) for x, y, z in edge]
                 for m, rise in ((.873, 3.8), (.938, -.62), (1., 0.))],
                OLD, flip=True, wrap=True)
        filets(folio, tint=WHEAT, count=7)
        h.trim(folio, OLD, v=.052, r=1.9, n=5)
        folio.mark("shade", edge="v1", depth=.045, strength=.69)
        for j in range(14):
            u = (j+.5)/14
            stroke(folio, [(u-.029, .629), (u-.021, .437), (u, .349),
                           (u+.021, .437), (u+.029, .629)],
                   1.48, WHEAT if i==1 else TARNISH, smooth=11, rough=.42,
                   metal=.69, opacity=.64, depth=-.00021, shade=.245, taper=.006)
        for u in (.5+side*.178, .5+side*.34):
            h.pin(folio, GOLD, u, .52, 3.6)
    def fold(p, a, t):
        x, y, z = p
        f = 1.+.046*cos(9*a)
        angle = sin(a)*side
        return cutback((x*f+side*(4+16*t), y-(17*angle+11*cos(a))*(1.-t), z*f+4*t), a, t)
    plate = h.loft(ENAMEL, [(-91, 99*size, 111*size), (-81, 103*size, 115*size),
                  (-68, 101*size, 112*size), (-24, 100*size, 110*size),
                  (11, 96*size, 106*size), (45, 83*size, 94*size), (76, 61*size, 79*size),
                  (104, 31*size, 43*size), (111, 0, 0)], 32, warp=fold, free="v0", density=1.12)
    h.lining(plate, VEIL)
    edge = [h.place(plate, u, .0)[0] for u in plate.us]
    h.sheet([[(x*m, y+rise, z*m) for x, y, z in edge]
             for m, rise in ((.832, 13.), (.841, 3.6), (.929, -.81), (1., 0.))],
            GRIEF, flip=True, wrap=True)
    h.trim(plate, OLD, v=.036, r=3.66 if side<0 else 3.81, n=6)
    filets(plate, count=18, tint=TARNISH)
    # Seat each thorn separately on the narrower left plate. Their tips
    # keep the spread of the full shoulder despite the shorter circumference.
    left = (.46546, .36739, .27087, .17435, .07784)
    sockets = left if side<0 else locus(.553, .925, 5)
    lower, upper = (.3812, .598634) if side<0 else (.371, .592)
    for k, u in enumerate(sockets):
        p, _ = h.place(plate, u, lower, -13.)
        q, _ = h.place(plate, u, upper, 8.)
        if side>0 and k==0:
            q = add(q, (0., 0., 8.))
        j = 1.-abs(2-k)*.31
        tip = add(q, (side*(24+72*j), 93+51*j, 12.+29*j))
        # The foremost thorn leaves its sleeve with a backward rake.
        if k==0:
            tip = add(tip, (0., -12., 84. if side<0 else 31.))
        bend = add(mesh.lerp(q, tip, .45), (13*side, -6., 11. if k==0 else -9.))
        spike = h.pipe(BONE, [(*p, 12.), (*q, 16.), (*bend, 10.), (*tip, 0.)],
                       n=9, steps=15, guide=Z, caps="l")
        # A dark ferrule remains visible where the base of an ivory
        # blade comes through the fold at a shallow angle.
        spike.zone(GRIEF, v0=0., v1=.153)
        spike.mark("shade", edge="v0", depth=.078, strength=.79)
        for t in (.18, .66):
            stroke(spike, [(t, .17), (t-.076, .31), (t+.027, .643), (t, .888)],
                   1.61, (144, 112, 78), depth=-.00031, smooth=9, opacity=.6, taper=.026)
        socket = h.turn(mesh.lerp(p, q, .603), frame(sub(q, p)))
        band(socket, GRIEF, 0, 18, 18, 19, n=13)
        band(socket, GOLD, 9., 17.8, 17.8, 6, n=13, lip=1.5)
        if k%2!=1:
            bud(h, [(*bend, 6.), (*add(bend, (-side*4, 24, 8)), 5.),
                   (*add(bend, (-side*27, 45, 19)), 0.)], sides=6, steps=6, mat=GOLD)
        h.pin(plate, GOLD, u, .279, 5.)
        root, end = (u-.046, .144), (u+.014, .662)
        _inlay(plate, root, end, 18.)
        stroke(plate, [root, (u-.039, .124), (u-.019, .115)],
               1.92, TARNISH, depth=-.00043, smooth=7)
    for u in locus(.022, .978, 24):
        stroke(plate, [(u-.019, .125), (u, .153), (u+.019, .125)],
               1.35, WHEAT, smooth=9, depth=-.00021, shade=.246, taper=.003)
    for j in range(3):
        u = .5+side*(.09+j*.147)
        h.trim(plate, GOLD, u=u, lift=1.2, r=2.74, n=6, samples=10, interval=(.05, .812))
    p, n = h.place(plate, .5+side*.254, .291)
    boss(h, p, n, 19., n=12)


def armoured(b):
    h = b.form(2)
    _corselet(h)
    _fan(h)
    waist(b.form(1))
    mourning.bodice(b.form(1))
    mourning.veil(b)
    shoulder(b.form(4), -1)
    shoulder(b.form(7), 1)


def _cuff(h, side):
    h.loft(VEIL, [(-334, 34, 35), (-302, 41, 38), (-267, 41, 39), (-203, 43, 42),
                 (-121, 53, 48), (-82, 60, 54), (-53, 61, 57), (-6, 61, 61), (27, 56, 52),
                 (47, 42, 37), (54, 26, 25)], 18, caps="lh")
    for y, r in ((-307, 43), (-281, 42)):
        band(h, MIDNIGHT, y, r, r-2, 26, n=16, flare=1.6)
        band(h, GOLD, y-10, r+2, r, 6, n=17, lip=1.34)
    def keel(p, a, t):
        x, y, z = p
        line = max(0., cos(a-side*2.37))
        f = 1.+.037*cos(9*a)
        return x*f, y-41*line**6*(1.-t)+16*line**2*t, z*f
    guard = h.loft(ENAMEL, [(-266, 49, 47), (-259, 51, 49), (-242, 47, 45), (-206, 48, 46),
                 (-171, 51, 49), (-131, 59, 53), (-92, 67, 61), (-68, 69, 65), (-59, 72, 68)],
                 24, warp=keel, free="v0 v1", density=1.11)
    h.lining(guard, MIDNIGHT)
    h.trim(guard, OLD, v=.031, r=2.9)
    h.trim(guard, GOLD, v=.944, r=3.1)
    filets(guard, count=9, tint=TARNISH)
    filets(guard, border="v1", count=12, tint=WHEAT)
    u = .5+side*.336
    twin(guard, u, .176, .582, .084)
    for sign in (-1, 1):
        a = u+sign*.136
        h.trim(guard, GOLD, u=a, lift=1.1, r=1.8, samples=12, interval=(.083, .912))
        for t in (.19, .768):
            h.pin(guard, GRIEF, a, t, 3.8, n=7)
    # The elbow shell has enough return on the back of the joint for a
    # raised overhead swing. Its spur leaves the throat of the sleeve clear.
    origin = side*2.51
    def rim(p, a, t):
        x, y, z = p
        fan = cos(a-origin)
        return x, y+(34*t-12.)*fan**4+7*sin(3*a), z
    wing = h.loft(MIDNIGHT, [(-77, 64, 69), (-71, 73, 71), (-42, 73, 74), (-7, 76, 80),
                          (21, 72, 75), (43, 61, 65), (53, 44, 55)], 21,
                span=(origin-1.69, origin+1.69), warp=rim, free="u0 u1 v0 v1")
    h.lining(wing, ANTIQUE)
    for t in (.043, 1.):
        h.trim(wing, GOLD, v=t, r=2.9)
    filets(wing, count=9, tint=WHEAT)
    for u in (.19, .5, .81):
        h.pin(wing, BRASS, u, .314, 5.1)
    for k in range(3):
        u = .269+.231*k
        p, n = h.place(wing, u, .532, -6.)
        d = 1. if k==1 else .691
        q = along(p, n, 32.*d)
        tip = along(along(q, Y, 82.*d), n, 63.*d)
        bud(h, [(*p, 11.), (*q, 13.), (*along(mesh.lerp(q, tip, .44), n, 10.), 7.), (*tip, 0.)],
            sides=8, steps=11, mat=ENAMEL)
        socket = h.turn(along(p, n, 12.), frame(n))
        band(socket, OLD, 0, 15, 15, 14, n=11)
    p, n = h.place(wing, .685, .414)
    boss(h, p, n, 14.4, n=11)


def _finger(h, side, index):
    # A hook of padded kid around the staff. Its inner radius follows
    # the leather winding. The outer knuckles vary by finger and reach.
    y = 33.-22.*index
    size = (1., 1.034, .98, .904)[index]
    reach = (3.24, 3.32, 3.22, 3.03)[index]
    def seat(theta):
        t = theta/reach
        bend = sin(pi*t)
        rise = (1.5-index)*(.63-t*.92)-1.9*bend+1.73*t*t
        width = 10.77*size*(1.-.219*t*t)
        depth = size*(12.42+3.51*bend-4.9*t*t)
        if index < 2:
            depth -= 1.57*mesh.smooth(t, .654, .91)
        return y+rise, width, depth
    def point(theta, u=0., add=0.):
        a, w, d = seat(theta)
        r = 15.31+d+add
        return r*sin(theta), a+w*u, side*r*cos(theta)
    palm = []
    for theta in locus(-.31, reach, 17):
        _, w, d = seat(theta)
        palm.append((*point(theta), w, d))
    h.pipe(GLOVE, palm, n=9, guide=Y, caps="h", density=1.03)
    # Turned hems divide the three joint plates. The central crease is
    # black iron, while the polished tip shows a leaf cut through the gold.
    joints = [(.086, .446, ENAMEL), (.433, .707, MIDNIGHT), (.704, .966, ENAMEL)]
    for j, (first, last, mat) in enumerate(joints):
        rows = []
        for t, lift in ((0., -3.), (.09, 1.63), (.23, 2.71), (.5, 3.5), (.77, 3.23),
                        (.91, 2.37), (1., -.96)):
            row = []
            for a in locus(-1.37, 1.37, 9):
                theta = reach*(first+(last-first)*t)+(.03*t+.03)*cos(2.*a)
                _, w, d = seat(theta)
                edge = lift+1.29*max(0., cos(2.*a))**4
                point_on_shell = point(theta, 1.056*sin(a), cos(a)*(d+edge))
                row.append(point_on_shell)
            rows.append(row)
        shell = h.sheet(rows, mat, flip=side>0, free="v0 v1", density=1.81)
        h.trim(shell, GOLD if j!=2 else OLD, v=.813, r=1.17, n=5)
        for u in (.217, .783):
            nail(shell, u, .424, 1.87, GILT)
        if j==1:
            for u in (.43, .57):
                stroke(shell, [(u, .12), (u, .764)], 1.21, WHEAT, depth=.00032, metal=.84)
        if j==2:
            chase(shell, (.5, .15), (.5, .81), 9.2, TARNISH)
        if j==0:
            # One of the four bosses on each hand carries a cut jet ring.
            inscribed = index==(2 if side<0 else 1)
            h.pin(shell, OLD, .5, .53, 8.52 if inscribed else 6.83, n=10, lift=-1.24)
            h.pin(shell, JET if inscribed else GOLD, .5, .53,
                  6.7 if inscribed else 4.96, n=10, lift=2.64)
            if inscribed:
                h.pin(shell, GOLD, .5, .53, 2.22, n=8, lift=7.21)


def _hand(h, side):
    # Hand +X runs forward from the wrist. The dorsal shell is +Z on the
    # right hand and -Z on the left. The pole occupies the central hollow.
    m = h.turn(O, frame(X, Y))
    m.loft(GLOVE, [(-73, 31, 26), (-54, 39, 31), (-36, 44, 32, 0, -side*4),
                   (-24, 46, 31, 0, -side*9), (-17, 47, 21, 0, -side*19),
                   (-14, 47, 17, 0, -side*24), (-9, 47, 14, 0, -side*27),
                   (-2, 46, 13, 0, -side*28), (7, 45, 13, 0, -side*27),
                   (16, 43, 13, 0, -side*24), (23, 41, 12, 0, -side*20)],
           18, caps="lh", power=.79)
    center = 0. if side==1 else pi
    def knuckles(p, a, t):
        x, y, z = p
        valley = .5+.5*cos(.283*x)
        return x, y-5.8*t*t*valley, z+side*2.3*t*t*valley
    back = m.loft(ENAMEL, [(-72, 39, 32), (-67, 45, 36), (-48, 47, 38, 0, -side*3),
                        (-26, 49, 38, 0, -side*7), (-8, 53, 37, 0, -side*13),
                        (6, 54, 36, 0, -side*15), (16, 51, 35, 0, -side*16)],
                24, span=(center-1.42, center+1.42), power=.814, warp=knuckles,
                free="u0 u1 v0 v1", density=1.71)
    # Fold the lip around the knuckles and back into the glove. This
    # edge is visible from the palm side when she shows the hook.
    edge = [h.place(back, u, 1.)[0] for u in back.us]
    rolled = [[(x-.84*t-2.1*t*t, y*(1.-.18*t), z*(1.-.26*t))
               for x, y, z in edge] for t in (0., .338, 1.)]
    h.sheet(rolled, GRIEF, flip=True)
    m.lining(back, GRIEF)
    m.trim(back, GOLD, v=.036, r=2.2)
    m.trim(back, OLD, v=1., r=2.22)
    filets(back, count=7, tint=TARNISH)
    twin(back, .5, .161, .604, .178)
    for u in (.133, .867):
        m.pin(back, GOLD, u, .816, 3.31)
        m.trim(back, GOLD, u=u, r=1.7)
    for sign in (-1, 1):
        for i in range(3):
            start = .188+.203*i
            tip = (.681-.024*i) if sign>0 else (.319+.024*i)
            line = arc([(.5, start), (.5+sign*.061, start+.043),
                        (.5+sign*.116, start+.117), (tip, start+.217)], 11)
            h.pipe(GOLD, [(*h.place(back, u, v, .77)[0], r)
                          for (u, v), r in zip(line, (.17, .81, 1., 1.54, 2., 2.39, 2.17, 1.87, 1.28, .81, .09))],
                   n=6, guide=Z)
    for k in range(4):
        _finger(h, side, k)
    # The thumb crosses two finger plates before tucking back. Three
    # overlapping pieces follow the arc over a stitched leather gusset.
    path = [(-46, 11, -side*11, 16), (-35, 29, -side*18, 18),
            (-22, 38, -side*27, 15), (-7, 40, -side*37, 13),
            (7, 36, -side*42.3, 11), (17, 26, -side*42., 10),
            (23, 15, -side*39, 9), (24, 9, -side*36, 6)]
    h.pipe(GLOVE, [(*p[:3], p[3]*.71, p[3]) for p in path],
           n=11, guide=Z, caps="lh", steps=19)
    for i, mat in enumerate((ENAMEL, MIDNIGHT, ENAMEL)):
        pts = []
        for t, thickness in ((0., .94), (.09, 1.12), (.24, 1.14),
                             (.44, 1.17), (.74, 1.17), (.89, 1.14), (1., .91)):
            x, y, z, r = mesh.spline(path, .04+i*.286+t*.287)
            pts.append((x, y+.33, z-side*.57, r*thickness*.74, r*thickness))
        cap = h.pipe(mat, pts, n=11, guide=Z, density=1.61)
        h.trim(cap, GOLD, v=.783, r=1.48, n=5)
        for u in (.12, .42, .69, .94):
            nail(cap, u, .424, 2.48, GILT)
    for i in range(2):
        x = -51+i*27
        bud(h, [(x, 0, side*(36+i*7), 6), (x-11, 0, side*(46+i*7), 4),
               (x-29, 0, side*(48+i*7), 0)], sides=6, steps=7, mat=GOLD)


def gloves(b):
    for side, index in ((-1, 6), (1, 9)):
        _hand(b.form(index), side)


def upper(b):
    likeness.face(b)
    likeness.crown(b)
    crescent.sickle(b)
    armoured(b)
    for sign, i in ((-1, 4), (1, 7)):
        _cuff(b.form(i+1), sign)
    gloves(b)


def _graft(h, plate):
    """Sheared enamel, split over a live red seam in the left collarbone."""
    heart = dict(name="plain", colour=(243, 44, 21), rough=.27, metal=.09, vary=.183)
    flesh = dict(heart, colour=(160, 25, 16), rough=.35, metal=.135, vary=.18)
    rim = dict(heart, colour=(67, 24, 15), rough=.47, metal=.23, vary=.42)
    # Centre of fracture, height, aperture radius and lip height.
    marks = [(.479, .463, .9, 2.), (.476, .49, 3.2, 5.), (.478, .524, 6.4, 6.),
             (.47, .539, 7., 8.), (.471, .559, 9.5, 6.), (.465, .584, 13., 9.),
             (.462, .602, 11., 11.), (.458, .639, 18., 16.), (.454, .666, 21., 13.),
             (.451, .703, 23., 14.), (.444, .735, 21., 17.), (.446, .769, 19., 18.),
             (.439, .792, 16., 16.), (.436, .813, 19., 13.), (.432, .848, 14., 14.),
             (.422, .873, 9., 7.), (.42, .891, 7.9, 7.), (.416, .904, 4.4, 5.),
             (.411, .921, .6, 1.)]
    section = [(-1.83, -2.), (-1.24, 1.05), (-1., .89), (-.81, .59), (-.23, .81),
               (.15, 1.), (.34, .68), (.82, .71), (1., 1.), (1.21, 1.14), (1.9, -2.)]
    for begin, end, mat in ((0, 1, ANTIQUE), (1, 2, BONE), (2, 3, rim), (3, 4, flesh),
                            (4, 6, heart), (6, 7, flesh), (7, 8, rim), (8, 9, BONE),
                            (9, 10, ANTIQUE)):
        rows = []
        for j, (u, v, r, lift) in enumerate(marks):
            row = []
            for x, z in section[begin:end+1]:
                # Offset the meniscus without opening gaps between adjacent materials.
                wave = 0. if j==9 else .169*sin(3.19*x+1.91*j)*sin(pi*j/(len(marks)-1))
                row.append(h.place(plate, u+.001*(x+wave*.42)*r, v, max(-2., (z+wave)*lift))[0])
            rows.append(row)
        c = h.sheet(rows, mat, flip=True, density=1.93)
        if mat in (heart, flesh):
            for i in range(10):
                u = .5+.31*sin(i*8.15+begin)
                v = .089+.087*i
                colour = (248, 113, 48) if (i+begin)%4==0 else (66, 14, 11)
                stroke(c, [(u, v), (u+.12, v+.026), (u-.16, v+.083), (u-.09, v+.171)],
                       1.53, colour, smooth=9, depth=-.00043, opacity=.49, rough=.35, taper=.01)
                x, y = c.xy(.5+.32*sin(3.3*i+begin), v)
                c.mark("blot", x=x, y=y, r=.0025+.0014*sin(i*2.9+begin), run=1.41,
                       colour=colour, rough=.43, opacity=.36, metal=.09, h=.00045)
        elif mat in (ANTIQUE, BONE):
            stroke(c, [(.5+.21*sin(j*3.13+begin), t) for j, t in enumerate(lin(21))],
                   1.82, TARNISH, depth=-.00031, opacity=.65, taper=.002)
    for path in (
        [(.421, .843), (.389, .874), (.381, .91), (.364, .936)],
        [(.451, .78), (.463, .829), (.462, .897), (.478, .946)],
        [(.391, .875), (.371, .872), (.366, .841)],
        [(.469, .691), (.483, .724), (.484, .793), (.501, .817)],
        [(.441, .659), (.429, .671), (.414, .626), (.396, .631), (.39, .648)],
        [(.396, .631), (.374, .575), (.359, .491), (.338, .507)],
        [(.482, .554), (.492, .52), (.493, .467), (.511, .419)],
        [(.47, .551), (.455, .531), (.439, .479), (.444, .457), (.423, .404)]):
        stroke(plate, path, 4.4, (104, 70, 46), rough=.58, depth=-.00167)
        stroke(plate, path, 1.46, (45, 28, 17), rough=.74, depth=-.00083)
    # The glaze is stained where the liquor has seeped into the fracture.
    for i, (u, v, r, _) in enumerate(marks[1:-1]):
        for sign in (-1, 1):
            x, y = plate.xy(u+sign*.00135*r, v)
            plate.mark("blot", x=x, y=y, r=.0071+.0041*cos(3.2*i+sign),
                       run=.95+.54*sin(4.6*i-sign), colour=(83, 39, 20),
                       rough=.42, opacity=.62, metal=.067, h=.00027)
    for sign, k, shift in ((1, 10, 5), (1, 11, -7), (-1, 9, -4), (-1, 14, 6), (-1, 6, 0), (1, 5, 6)):
        u, v, r, d = marks[k]
        pos, normal = h.place(plate, u+.00123*sign*r, v, 3.1)
        tip = along(pos, normal, d+8.)
        bud(h, [(*pos, 6.), (*add(tip, (sign*2, 4, 0)), 4.),
                (*add(tip, (sign*8+shift, 18., 0)), 0.)], sides=6, steps=6, mat=BONE)
    # A gold wire holds the foot of the split. Just above, the next
    # pair have been pulled apart and curl back over the raised edges.
    for j in (4, 7):
        u, v, r, d = marks[j]
        wire = []
        for sign in (-1, 1):
            start = u+.001*sign*r*1.78
            h.pin(plate, GRIEF, start, v, 4.4)
            h.pin(plate, GOLD, start, v, 2.71, lift=2.2)
            a = h.place(plate, start, v, 3.9)[0]
            b = h.place(plate, u+.001*sign*r*1.31, v, d+3.1)[0]
            if j==4:
                wire.extend((a, b) if sign<0 else (b, a))
            else:
                c = h.place(plate, u+.001*sign*r*.96, v+.008, d+6.84)[0]
                tip = h.place(plate, u+.001*sign*r*.74, v+.026*sign, d+10.11)[0]
                h.pipe(GOLD, [a, b, c, tip], 1.53, n=7, steps=11, guide=Y, caps="h")
        if wire:
            wire.insert(2, h.place(plate, u, v+.003, d+5.4)[0])
            h.pipe(GOLD, wire, 1.48, n=7, steps=14, guide=Y)
    for i, u in enumerate((.479, .449, .434)):
        end = (.274, .52, .553)[i]
        tail = [(.478, .543), (.448, .67), (.438, .711)][i]
        path = [tail, (u+.001, end+.11), (u, end+.044), (u-.002, end+.01)]
        h.pipe(flesh, [(*h.place(plate, x, y, 4.6)[0], r)
               for (x, y), r in zip(path, (4.4, 2.67, 1.92, 3.81))], n=7, steps=13)
        p, _ = h.place(plate, u-.002, end+.003, 5.3)
        h.bead(heart, p, (4.2, 8.3, 4.1), n=9, steps=6)


def _inlay(chart, start, tip, breadth):
    """Warm gold leaf survives inside the incised edges of the bone."""
    outline, rib = leaf(chart.xy(*start), chart.xy(*tip), breadth*.001)
    chart.mark("poly", pts=outline, colour=(183, 128, 62), h=-.00027,
               opacity=.84, metal=.66, rough=.42)
    chart.mark("line", pts=outline+[outline[0]], width=.00158, colour=TARNISH,
               rough=.47, depth=-.00025)
    chart.mark("line", pts=rib, width=.00121, colour=(248, 208, 122),
               rough=.32, metal=.81, depth=.00016, taper=.007)


def _torque(h, throat):
    """Secular collar of office, worn over the blackened steel gorget."""
    def place(u, v, lift):
        return h.place(throat, u, v, lift)[0]
    for v, mat, r in ((.548, OLD, 3.78), (.615, GOLD, 2.19), (.823, OLD, 2.57)):
        arc_points = [place(u, v+.092*sin((u-.5)*8.8)**2, 2.47) for u in locus(.332, .668, 27)]
        h.pipe(mat, arc_points, n=7, r=r, guide=Y, caps="lh")
    for j in range(-5, 6):
        u = .5+.027*j
        v = .704+.092*sin((u-.5)*8.8)**2
        p, n = h.place(throat, u, v, 3.37)
        m = h.turn(p, frame(n, X))
        m.loft(GOLD, [(-3., 11., 11.), (1., 12., 12.), (4.11, 10., 10.)], 11, caps="h")
        m.bead(BONE if j%2 else JET, (0., 4.12, 0.), (8.5, 6.27, 8.5), n=10, steps=5)
    for j in range(10):
        u = .5+(j-4.5)*.027
        v = .569+.092*sin((u-.5)*8.8)**2
        h.pin(throat, GOLD, u, v, 3.36, lift=.41, n=7)
        for sign in (-1, 1):
            _inlay(throat, (u, v-.058), (u+.012*sign, v-.21), 6.4)
    for sign in (-1, 1):
        path = [(.5, .313), (.5+sign*.041, .379), (.5+sign*.079, .482),
                (.5+sign*.106, .518), (.5+sign*.153, .457)]
        points = [place(u, v, 4.1) for u, v in arc(path, 16)]
        h.pipe(BRASS, points, r=2.14, n=6, guide=Y)
    h.pin(throat, GOLD, .5, .423, 8.1, n=11)
