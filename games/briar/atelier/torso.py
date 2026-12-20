"""Gorgets, breastplates and the articulation below the floating ribs."""
from math import cos, sin, pi
from .cut import Y, unit, sub, cross, frame, band, hoop, pulse, smooth
from .palette import BLUE, SABLE, OLD, BRASS, HIDE, INK, WHEAT, filets, dash, stroke, score, chase
from .portrait import boss


def _flute(c, side):
    """Nested palm branches chased into the sternum."""
    def uv(x, y):
        return .5+side*x, y
    branch = [uv(x, y) for x, y in ((.009, .137), (.036, .258), (.063, .348),
                                    (.091, .487), (.108, .576), (.155, .646))]
    stroke(c, branch, 2.4, WHEAT, smooth=16, depth=-.00038, taper=.011, rough=.4)
    for a, d, w in [((.025, .219), (.065, .222), 15.), ((.042, .283), (.036, .383), 15.),
                    ((.062, .353), (.105, .351), 18.), ((.075, .407), (.071, .532), 16.),
                    ((.09, .476), (.135, .479), 19.), ((.106, .561), (.098, .671), 12.),
                    ((.116, .59), (.155, .646), 16.)]:
        chase(c, uv(*a), uv(*d), w, WHEAT)


def _breast(form):
    def flute(p, a, t):
        x, y, z = p
        front, back = max(0., cos(a)), max(0., -cos(a))
        mid = front**31
        ridge = (18*mid+9*front**6)*pulse(t, 0., .32, .64, .945)+5*mid
        # The lower point of the plackart tapers into the waist, and the
        # upper cut falls beneath the throat, leaving the shoulders free.
        return (x, y-(front**7*39+back**6*16)*(1.-smooth(t, 0., .48))
                -32*(front**4)*smooth(t, .63, 1.), z-ridge+5*back**12)
    chest = form.loft(BLUE, [(-169, 147, 110), (-164, 153, 114), (-152, 155, 115),
                             (-116, 161, 121, 0, -5), (-73, 174, 133, 0, -8),
                             (-34, 183, 142, 0, -10), (6, 185, 144, 0, -12),
                             (36, 181, 139, 0, -10), (66, 176, 127, 0, -7),
                             (97, 168, 109), (125, 162, 94), (141, 151, 84),
                             (153, 122, 76), (154, 116, 71)], 48,
                      warp=flute, density=1.17, free="v0 v1")
    filets(chest, count=24)
    form.trim(chest, OLD, v=.015, r=2.7, n=7)
    form.trim(chest, SABLE, u=.5, samples=23, r=4., lift=.4, n=7, interval=(.02, .885))
    for side in (-1, 1):
        _flute(chest, side)
        pos = .5+side*.189
        form.trim(chest, OLD, u=pos, r=2.1, interval=(.081, .84), samples=17)
        for t in (.144, .335, .565, .795):
            form.pin(chest, BRASS, pos+side*.012, t, 3.4)
        for d in (.145, .167, .183):
            stroke(chest, [(.5+side*(d-.11), .084), (.5+side*(d-.065), .195),
                           (.5+side*d, .245+d*.27)], 1.6, INK, depth=-.0004,
                   taper=.013, smooth=8)
        # Armor padded at the shoulder socket under the moving spaulder.
        socket = form.turn((177*side, 91, 0))
        socket.bead(HIDE, (0, 0, 0), (66, 81, 82), n=14, steps=7)
    score(chest, (.608, .181), (.544, .369), 2.7)
    score(chest, (.61, .203), (.572, .299), 1.1)
    score(chest, (.393, .733), (.408, .598), 1.5)
    score(chest, (.681, .71), (.613, .52), 1.2)
    return chest


def _gorget(form):
    # The high rear edge covers the lower helmet at the nape, but stays
    # clear at the chin. A folded rim hides the dark inner padding.
    def shape(p, a, t):
        x, y, z = p
        front = max(0., cos(a))
        return x, y-front**6*(36+24*(1-t))+(1-front)*12*t, z-front**2*(7+47*(1-smooth(t, .12, .65)))
    plate = form.loft(SABLE, [(115, 145, 129), (119, 150, 131), (125, 151, 130),
                              (141, 138, 119), (153, 126, 112), (168, 116, 108),
                              (183, 111, 106), (196, 114, 110), (208, 121, 114),
                              (212, 122, 115)], 40, warp=shape, free="v0 v1", density=1.38)
    form.lining(plate, HIDE)
    form.trim(plate, BRASS, v=.01, r=2.6, lift=.35)
    form.trim(plate, OLD, v=1., r=3.35)
    filets(plate, border="v1", count=19, width=1.4)
    filets(plate, count=12)
    band(form, HIDE, 174, 100, 100, 53, n=26, lip=3.)
    for sign in (-1, 1):
        # Paired pear leaves surround a die-struck disc above the keel.
        for center in (.5, .25, .75):
            for d in (.017, .062):
                u = center+sign*d
                chase(plate, (u, .395), (u+sign*.044, .614), 17.)
                chase(plate, (u, .395), (u+sign*.038, .258), 13., WHEAT)
        stroke(plate, [(.5+sign*d, v) for d, v in ((.0, .45), (.035, .363), (.091, .416),
                                                    (.188, .48), (.25, .401), (.37, .426),
                                                    (.5, .366))], 2., WHEAT, smooth=19, depth=.00014)
        for k in range(3):
            chase(plate, (.5+sign*(.483-.041*k), .371),
                  (.5+sign*(.452-.041*k), .613), 15.5)
    p, normal = form.place(plate, .5, .432, 1.5)
    boss(form, p, normal, 16., gem=True)
    # The narrow line of lining is also visible at the back under the rim.
    rows = [[form.place(plate, u, 1.)[0] for u in plate.us]]
    rows.append([(x*.78, y-7, z*.8) for x, y, z in rows[0]])
    rows.append([(x*.76, y-27, z*.79) for x, y, z in rows[0]])
    form.sheet(rows, HIDE, wrap=True, flip=True, density=.57)


def _fauld(form):
    for i in range(3):
        y = 11+44*i
        w, d = (149, 109) if i == 0 else (148+5*i, 110+3*i)
        def hang(p, a, t):
            return p[0], p[1]-22*max(0., cos(a))**7, p[2]
        plate = form.loft(SABLE if i < 2 else BLUE,
                          [(y, w+1, d+1), (y+4, w+3, d+2), (y+16, w+2, d+1),
                           (y+44, w, d), (y+69, w, d)],
                          32, warp=hang, free="v0")
        filets(plate, count=21, tint=WHEAT, width=1.3)
        form.trim(plate, OLD, v=.054, r=1.6, n=5)
        for u in (.15, .331, .669, .85):
            form.pin(plate, BRASS, u, .436, 3.)
        score(plate, (.38+i*.017, .01), (.415+i*.016, .347), 2.1)
        score(plate, (.453+i*.025, .013), (.465+i*.024, .142), 1.2)
    lining = dict(HIDE, colour=(68, 46, 34), raw=(125, 91, 61), crease=.88,
                  wear=.43, grime=.82, rough=.61)
    hem = band(form, lining, 11, 156, 118, 52, n=32)
    dash(hem)
    for u in (.111, .224, .447, .553, .776, .889):
        form.pin(hem, OLD, u, .44, 5.8)


def _clasp(form, side):
    # Two clasps sit at slightly different heights on the collar.
    # The cape starts inside their turned bases.
    p = (106*side, 104+side*2, 147)
    normal = (.34*side, .19, .97)
    mount = form.turn(p, frame(normal))
    mount.loft(HIDE, [(-61, 8, 8), (-44, 11, 12), (-18, 29, 28), (-3, 30, 30)],
               18, caps="lh", free="v1")
    # Pierced brass plate with six overlapping lobes, peened over a
    # dished steel washer. Both shoulders show the same maker's punch.
    mount.loft(SABLE, [(-8, 33, 33), (-5, 36, 36), (-2, 37, 37),
                       (2, 34, 34), (3, 26, 26)], 26, caps="h", free="v0")
    def lobes(p, a, t):
        x, y, z = p
        d = 1.+(.085-.043*t)*cos(6*a+.32*side)
        return x*d, y+1.4*cos(6*a+.32*side), z*d
    face = mount.loft(OLD, [(0, 36, 36), (4, 36, 36), (6, 32, 32), (7, 27, 27),
                            (6, 25, 25), (9, 21, 21), (10, 15, 15)],
                      36, warp=lobes, free="v0 v1", density=1.39)
    mount.trim(face, BRASS, v=.27, r=1.62, n=5)
    for k in range(6):
        a = (k+.08)*pi/3.
        mount.bead(BRASS, (25*sin(a), 6.7, 25*cos(a)), (4, 4.7, 4),
                   n=7, steps=4, density=.58)
    hoop(mount, BRASS, (0, 10, 0), (17, 17), 2.75, normal=Y, n=20, k=6)
    mount.bead(BLUE, (0, 10, 0), (14.5, 9.5, 14.5), n=14, steps=6)
    mount.bead(OLD, (0, 18, 0), (6., 3.8, 6.), n=8, steps=4)


def _stay(h, plate):
    # The outer half of the backplate opens below the right arm. Carry
    # a short, replaceable strap between two riveted leather beds and
    # tuck the doubled end under a keeper, clear of the moving plates.
    from .belts import buckle

    def along(t, width=0., lift=0.):
        return h.place(plate, .994-.157*t+width*.00041, .138+.18*t+width*.00253, lift)

    leather = dict(HIDE, colour=(104, 66, 42), raw=(162, 119, 76),
                   wear=.63, crease=.79, grime=.66)
    section = ((-1., 1.), (-.987, 3.2), (-.861, 4.8), (-.574, 5.3), (-.136, 5.6),
               (.15, 5.6), (.478, 5.4), (.854, 4.8), (.986, 3.4), (1., 1.),
               (.79, -.43), (.16, -.57), (-.46, -.48), (-.917, -.19), (-1., 1.))
    def band(spec, mat):
        rows = [[along(t, u*width, z+height)[0] for u, z in section]
                for t, width, height in spec]
        strip = h.sheet(rows, mat, flip=True, wrap=True, free="v0 v1", caps="lh", density=1.5)
        for k in (3, 6):
            stroke(strip, [(strip.us[k], .03), (strip.us[k], .96)], 1.46, (191, 142, 93),
                   dash=.0057, proud=.00032)
        return strip

    arm = band([(.0, 7., .0), (.027, 13., .0), (.062, 17., .0), (.118, 18., .24),
                (.271, 16., .91), (.371, 16., 1.83), (.428, 15., 3.16), (.51, 15., .77),
                (.574, 15., .18), (.715, 15., .0), (.831, 17., .04), (.872, 18., .0),
                (.933, 19., .0), (.994, 11., .0)], leather)
    for t in (.073, .171, .848, .934):
        h.pin(arm, OLD, arm.us[4], t, 5.1)
    for t in (.225, .319):
        x, y = arm.xy(.5*(arm.us[4]+arm.us[5]), t)
        arm.mark("dent", x=x, y=y, r=.0038, depth=.00092, sx=1.31)
        arm.mark("blot", x=x, y=y, r=.00317, run=1.3, hard=.61,
                 colour=(19, 9, 6), opacity=.92)

    p, face = along(.533, lift=9.8)
    axis = unit(sub(along(.574)[0], along(.484)[0]))
    buckle(h.turn(p, frame(cross(face, axis), axis)), 22., 18.5, 3.15, OLD)
    tongue = band([(.438, 14., 3.8), (.464, 14., 3.8), (.539, 13., 4.6),
                   (.691, 14., 5.8), (.743, 13., 6.), (.784, 8., 5.2), (.802, 4., 4.7)], HIDE)
    h.pin(tongue, OLD, tongue.us[5], .796, 3.3, n=7)
    band([(.679, 16.3, 10.1), (.692, 17.4, 10.9),
          (.723, 17.4, 10.7), (.735, 16.2, 10.1)], leather)


def grafter(b):
    form = b.form(2)
    _stay(form, _breast(form))
    _gorget(form)
    for side in (-1, 1):
        _clasp(form, side)
    _fauld(b.form(1))
