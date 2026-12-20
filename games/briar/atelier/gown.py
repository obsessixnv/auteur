"""The Regent's riding train, cut away over both sabatons."""
from math import cos, sin, pi, tau
from .cut import X, Y, Z, O, sub, along, frame, band, hoop, smooth, arc, lin, locus, mesh, pair
from .palette import OLD, BRASS, HIDE, GILT, WHEAT, filets, dash, stroke, nail, chase, leaf
from .crescent import BONE, GOLD, ENAMEL, TARNISH, JET
from .likeness import VEIL, DAMASK, PALL, PORCELAIN, GRIEF
from .portrait import boss, bud
from .throne import MIDNIGHT, twin
from . import legs, mantle, mourning

VELVET = dict(DAMASK, colour=(48, 41, 35), weft=(32, 29, 28), rough=.79, fade=.103)
NIGHT = dict(VEIL, colour=(34, 30, 29), weft=(39, 38, 37), rough=.77, fade=.14,
             mud=dict(level=.43, depth=.32, amount=.65, colour=(54, 39, 35)))


def _train(b, side, pivot):
    # A riding split separates both legs all the way to the belt. The
    # trailing panels have shin weights at the hem so a lunge can lift them.
    def weighting(p):
        x, y, z = p
        if y>-305:
            return pair(0, pivot, smooth(y, 19., -127.))
        shin = smooth(y, -339., -638.)*.897
        # The forward edge catches on the sabaton during deep kneeling.
        toe = smooth(y, -439., -713.)*smooth(z, -34., -161.)*.257
        heel = smooth(y, -504., -809.)*smooth(z, 29., 201.)*.432
        # She kneels on the right knee. Free the rear corner from the
        # turning heel so its welt tucks under the last hip plate.
        if side>0:
            heel *= 1.-.922*smooth(z, 157., 219.)*smooth(abs(x), 173., 98.)
        return [(pivot, 1.-shin), (pivot+1, shin-toe-heel), (pivot+2, toe+heel)]
    cloth = b.seam(pivot, weighting)
    def drape(p, a, t):
        x, y, z = p
        free = 1.-t
        under = smooth(y, -494., -356.)
        wave = (.108-.07*t)*sin(11*a+1.3*t)+.042*sin(6*a-2.8*t)+.02*cos(19*a+.76*t)
        d = (1.-.171*under)*(1.+wave*(1.-.67*under))
        hem = 94*max(0., cos(a))**2-36*max(0., -cos(a))**3
        hem += 13*sin(5*a+.1)+16*cos(3*a-.16)
        # The free corner clears the paving when she steps off the right foot.
        if side>0:
            hem += 14.25*smooth(-cos(a), .811, .982)*smooth(y, -685., -797.)
        return x*d, y+hem*free, z*d+42*free**2*(1.-.63*under)
    skirt = cloth.loft(NIGHT, [(-797, 206, 214), (-784, 207, 212), (-744, 204, 217),
                  (-682, 194, 211), (-625, 181, 207), (-583, 175, 206), (-504, 165, 201),
                  (-447, 152, 189), (-396, 146, 183), (-324, 131, 176), (-274, 126, 169),
                  (-216, 117, 166), (-149, 114, 157), (-81, 103, 145), (-23, 91, 137), (28, 61, 108)],
                  39, span=(side*1.633-2.054, side*1.633+2.054),
                  warp=drape, free="u0 u1 v0", density=.87)
    cloth.lining(skirt, DAMASK, density=.46)
    skirt.zone(VELVET, v0=.023, v1=.083, h=.00097)
    mourning.brocade(skirt, 6, 3, v0=.177, v1=.668)
    dash(skirt, side="u", inset=11., pitch=5.1, colour=(168, 103, 61))
    stroke(skirt, [(.018, .034), (.982, .034)], 2.3, WHEAT, metal=.38, rough=.63, depth=.00076)
    stroke(skirt, [(.018, .071), (.982, .071)], 2.1, WHEAT, metal=.38, rough=.62, depth=.00076)
    for u in locus(.063, .94, 18):
        nail(skirt, u, .052, 3.8, WHEAT)
    for i in range(10):
        u = (i+.52)/10.
        stroke(skirt, [(u, .076), (u-.014, .311), (u+.014, .511), (u, .888)],
               2.92, (102, 80, 57), depth=.0011, smooth=11)
        chase(skirt, (u, .091), (u+.027, .164), 22., WHEAT)
    mantle._distress(skirt, 61+side, .37)
    def petals(p, a, t):
        t = (p[1]+647.)/658.
        x, y, z = drape(p, a, t)
        fitted = 1.-.119*smooth(p[1], -512., -361.)
        x, z = x*fitted, z*fitted
        fall = 1.-t
        ripple = 32*sin(7.*a-.321)+18*cos(4*a-1.11)
        return x, y+fall*(ripple+126*max(0., cos(a))), z
    top = cloth.loft(VELVET, [(-647, 226, 249), (-618, 220, 247), (-601, 218, 242),
                 (-566, 214, 238), (-515, 207, 231), (-482, 196, 227), (-439, 188, 219),
                 (-373, 173, 207), (-311, 159, 197), (-196, 147, 189),
                 (-123, 135, 174), (-71, 122, 157), (-9, 92, 139), (11, 74, 119)],
                 31, span=(side*1.787-1.813, side*1.787+1.813), warp=petals,
                 free="u0 u1 v0", density=.91)
    cloth.lining(top, PALL, density=.48)
    mourning.brocade(top, 5, 3, v0=.1, v1=.82)
    mourning.border(top, 12, v=.055)
    dash(top, side="u", inset=9.)
    for v in (.034, .067):
        stroke(top, [(.021, v), (.979, v)], 2.44, WHEAT, metal=.46, depth=.00062)
    for i in range(6):
        u = (i+.51)/6
        line = [(u, .074), (u-.014, .18), (u+.013, .279), (u, .661)]
        stroke(top, line, 2.4, (186, 125, 72), metal=.43, depth=.00043, smooth=13)
        for t in (.112, .204, .296):
            chase(top, (u-.006, t), (u-.051, t+.057), 17., WHEAT)
            chase(top, (u-.006, t+.026), (u+.038, t+.073), 16., WHEAT)
    mantle._distress(top, 43+side, .28)


def _tabard(b, front):
    # Reversed espalier, with the branch descending into a seed at the hem.
    def weights(p):
        x, y, z = p
        f = smooth(y, 23, -311)
        near = .5+front*.082*mesh.clamp(x/93., -1., 1.)
        # A fold of the back panel rests on the shins when the knees
        # flex. The front embroidery is kept straight by the pendant.
        shin = .248*smooth(y, -319., -733.) if front<0 else 0.
        return [(0, 1.-f), (10, near*(f-shin)), (13, (1.-near)*(f-shin)),
                (11, near*shin), (14, (1.-near)*shin)]
    form = b.seam(0, weights)
    rows = []
    for t in lin(21):
        row = []
        for u in lin(15):
            lower = 1.-t
            x = (u-.5)*(183+66*lower)
            y = 34.-lower*(592.+(87. if front<0 else 0.)+89.*sin(pi*u)**2)
            z = -front*(127.+128.*lower+41.*sin(pi*t)+8.7*sin(4*pi*u+2.2*t))
            row.append((x, y, z))
        rows.append(row)
    outer = form.sheet(rows, NIGHT, flip=front>0, free="u0 u1 v0", density=1.19)
    form.sheet(rows, DAMASK, flip=front<0, density=.47)
    for u in (.038, .962):
        stroke(outer, [(u, .021), (u, .971)], 3.81, WHEAT, rough=.61, metal=.49, depth=.00063)
    stitch = dict(colour=(218, 174, 113), dull=(129, 97, 69), silk=(141, 86, 54),
                wear=.161, tied=.26, tarnish=.08, metal=.34, h=.00076, rough=.61)
    root = [(.5, .921), (.46, .764), (.53, .587), (.467, .401), (.52, .22), (.5, .097)]
    outer.mark("stitch", pts=[outer.xy(*pt) for pt in arc(root, 23)], width=.009, **stitch)
    for j in range(5):
        h = .721-.131*j
        for sign in (-1, 1):
            x = .5+.277*sign
            path = [(.49, h+.012), (.5+.124*sign, h-.036), (x, h-.088)]
            outer.mark("stitch", pts=[outer.xy(*pt) for pt in arc(path, 7)], width=.0056, **stitch)
            border, rib = leaf(outer.xy(.5+.133*sign, h-.044), outer.xy(x, h-.097), .021)
            outer.mark("stitch", pts=border, **stitch)
            outer.mark("line", pts=rib, width=.0016, colour=TARNISH, depth=-.00043)
    oval = [outer.xy(.5+.089*sin(a), .103+.042*cos(a)) for a in locus(0, tau, 22)]
    outer.mark("stitch", pts=oval, **stitch)
    mantle._distress(outer, 53+front, .27)
    # The centre stone and its chain are sewn to the tabard. They use
    # precisely the same weights across the riding split.
    if front>0:
        for sign in (-1, 1):
            form.pipe(GOLD, [(sign*36, -39, -154, 6), (sign*41, -66, -171, 5),
                             (sign*24, -93, -185, 5), (0, -117, -198, 6)], steps=13, n=7)
        form.loft(JET, [(-179, 0, 0, 0, -229), (-165, 13, 11, 0, -227), (-151, 21, 17, 0, -221),
                             (-138, 15, 12, 0, -211), (-122, 7, 5, 0, -203), (-114, 3, 3, 0, -198)],
                  14, caps="h")
        hoop(form, OLD, (0, -119, -198), (6, 9), 2.42, n=11, k=6)


def _girdle(h):
    def fit(p, a, t):
        x, y, z = p
        return x, y-29*cos(a)**6-11*cos(3*a), z
    h.loft(VEIL, [(-113, 176, 145), (-83, 184, 147), (-43, 185, 148), (-17, 186, 141),
                 (3, 181, 139), (38, 176, 133), (69, 165, 126)], 32, caps="lh")
    hoop_c = h.loft(MIDNIGHT, [(-47, 196, 159), (-42, 203, 162), (-24, 198, 154),
                  (11, 193, 148), (38, 184, 146), (55, 178, 143), (61, 177, 142)],
                  41, warp=fit, free="v0 v1")
    h.lining(hoop_c, VEIL)
    for v in (.03, .913):
        h.trim(hoop_c, GOLD, v=v, r=3.68, n=7)
    for i in range(12):
        u = i/12
        p, n = h.place(hoop_c, u, .476, 1.)
        if i%3==0:
            boss(h, p, n, 23., n=15)
        else:
            h.pin(hoop_c, OLD, u, .487, 12.7, n=11)
            h.pin(hoop_c, ENAMEL, u, .487, 9.1, n=10, lift=6.)
        for t in (.202, .728):
            nail(hoop_c, u+.031, t, 2.81, WHEAT)
            nail(hoop_c, u+.052, t, 2.81, WHEAT)
    h.trim(hoop_c, GRIEF, v=.261, r=1.94, lift=.9)
    h.trim(hoop_c, GOLD, v=.728, r=1.94, lift=.9)


def _petals(h, side):
    # Three blades of ivory overlap on each hip. Beneath the points
    # the outer skirt can open around the weight-bearing knee.
    for i in (0, 1, 2):
        center = side*(1.412+.062*i)
        half = 1.284-.057*i
        level = -341+93*i
        w = 171-16*i
        d = 207-14*i
        def scallop(p, a, t):
            x, y, z = p
            t = (y-level)/158.
            v = cos((a-center)*pi/half)
            rise = 28*sin(a*7+1.71*i)
            f = 1.+.038*cos(a*7+.61*i)
            return x*f, y-46.*v*(1-t)**2+rise*(1.-t), z*f
        plate = h.loft(ENAMEL if i!=1 else MIDNIGHT,
                    [(level, w-3, d-3), (level+6, w+2, d+3), (level+16, w, d),
                     (level+52, w-7, d-7), (level+92, w-21, d-21),
                     (level+158, w-42, d-43)], 27, span=(center-half, center+half),
                    warp=scallop, free="u0 u1 v0", density=.99)
        h.lining(plate, VEIL)
        h.trim(plate, OLD, v=.038, r=2.7, n=6)
        filets(plate, count=11, tint=WHEAT)
        for u in (.051, .949):
            h.pin(plate, GOLD, u, .316, 5.21)
        for k in range(5):
            u = (k+.5)/5.
            chase(plate, (u, .141), (u+.026, .519), 18., WHEAT if i==1 else TARNISH)
            h.pin(plate, GRIEF if i!=1 else GOLD, u, .179, 4.7)
            if i==0:
                p, n = h.place(plate, u, .255, -7.)
                q = along(along(p, n, 26.), Y, -21.)
                mid = along(along(q, Y, -42.), n, 13.)
                tip = along(along(q, Y, -117.+abs(2.-k)*21.), n, 9.7)
                bud(h, [(*p, 10.), (*q, 10.6), (*mid, 7.3), (*tip, 0.)],
                    sides=8, steps=13, mat=BONE)
                ring = h.turn(mesh.lerp(p, q, .57), frame(sub(q, p)))
                band(ring, OLD, 0., 15., 15., 11., n=12)
        if i==2:
            # The necklace is draped over the hip plate, with both ends
            # pinned to that plate so it follows the lifted knee.
            path = []
            for t in lin(23):
                p, n = h.place(plate, .071+.858*t, .63-.412*sin(pi*t), 6.2)
                path.append(p)
            h.pipe(GRIEF, path, r=3.09, n=7, guide=Y)
            for k in range(1, 22, 2):
                h.bead(GOLD if k%4==1 else PORCELAIN, path[k], (7.7, 7.7, 7.7), n=8, steps=4)
            for u in (.071, .929):
                h.pin(plate, GOLD, u, .63, 9.3)
        for u in (.137, .388, .648, .881):
            h.trim(plate, GOLD, u=u, lift=1.1, r=1.83, samples=9, interval=(.05, .843))
    for y, r in ((-327, 89), (-221, 95)):
        band(h, MIDNIGHT, y, r, r+3, 28, n=16)


def _greave(h, side):
    def raised(p, a, t):
        x, y, z = p
        front = max(0., cos(a))
        return x, y+51*front**6*t**2-31*(1.-t)*front**4, z-11*front**12
    h.loft(VEIL, [(-415, 43, 51), (-368, 49, 54), (-283, 53, 56), (-153, 59, 64, 0, 9),
                 (-91, 63, 69, 0, 9), (-57, 67, 65), (-23, 66, 65), (25, 65, 58)], 19, caps="lh")
    c = h.loft(ENAMEL, [(-351, 53, 52), (-343, 55, 56), (-314, 51, 54),
                     (-266, 54, 61), (-221, 61, 66), (-178, 66, 73, 0, 5), (-136, 68, 76, 0, 10),
                     (-103, 69, 76, 0, 10), (-81, 72, 78, 0, 8), (-71, 74, 77, 0, 8)],
             26, warp=raised, free="v0 v1")
    filets(c, count=8, tint=TARNISH)
    h.trim(c, OLD, v=.036, r=2.41)
    h.trim(c, GOLD, v=.975, r=2.93)
    h.trim(c, GOLD, u=.5, r=2.94, lift=1.61, samples=15, interval=(.036, .97))
    twin(c, .5, .09, .729, .126)
    for i in range(3):
        y = -352-i*22
        band(h, MIDNIGHT, y, 56, 59, 27, n=18,
             warp=lambda p, a, t:(p[0], p[1]-14*cos(a), p[2]))
        band(h, GRIEF, y-9, 58, 60, 6, n=16, lip=1.,
             warp=lambda p, a, t:(p[0], p[1]-14*cos(a), p[2]))
    knuckle = h.loft(MIDNIGHT, [(-91, 71, 74), (-72, 78, 79), (-49, 77, 81), (-9, 81, 84),
                 (17, 76, 84), (37, 66, 72), (50, 56, 61)], 23, span=(-1.984, 1.984),
                  warp=lambda p, a, t:(p[0], p[1]+31*cos(a)**8*t, p[2]-14*cos(a)**6),
                  free="u0 u1 v0 v1")
    h.lining(knuckle, VEIL)
    h.trim(knuckle, OLD, v=.03, r=3.)
    h.trim(knuckle, OLD, v=1., r=3.)
    filets(knuckle, count=9, tint=WHEAT)
    p, n = h.place(knuckle, .5, .637)
    boss(h, p, n, 22., n=14)
    for u in (.134, .866):
        h.pin(knuckle, GOLD, u, .517, 6.)
    # A turned brass stay keeps the lower edge out of the ankle.
    for y, r in ((-263, 59), (-166, 71)):
        band(h, GRIEF, y, r, r+8, 15, n=19, shift=(0, 5))
        hoop(h, BRASS, (r*side, y, 4), (12, 11), 2.35, normal=X, guide=Z, n=11, k=6)


def _sabatons(h, side):
    legs.last(h, side, armored=False)
    m = h.turn(O, frame(Z, X))
    # A pointed toe turns up in front of the sole. The full tread of the
    # boot is preserved under the plate, in the same frame as the contact.
    toe = m.loft(GOLD, [(-202, 0, 0, -9*side, -51), (-194, 9, 7, -9*side, -47),
                   (-181, 16, 12, -10*side, -40), (-163, 24, 17, -11*side, -33),
                   (-134, 33, 23, -11*side, -37), (-112, 46, 26, -9*side, -38)],
               14, caps="h")
    filets(toe, border="v1", tint=TARNISH)
    for i, (z, w, d, height) in enumerate(((-155, 32, 28, 40), (-124, 51, 36, 39),
                                      (-96, 56, 42, 42), (-66, 58, 48, 42),
                                      (-37, 57, 51, 46), (-11, 54, 54, 55), (9, 52, 61, 66))):
        def dorsal(p, a, t):
            x, y, z = p
            arch = max(0., cos(a))
            return x, y-16*arch**6, z-8*arch**7
        c = m.loft(ENAMEL if i%3!=1 else MIDNIGHT,
               [(z, w, d, 0, -height), (z+6, w+3, d+4, 0, -height),
                (z+19, w+4, d+6, 0, -height), (z+43, w+5, d+12, 0, -height)],
               14, span=(-1.81, 1.81), power=.83, warp=dorsal, free="u0 u1 v0")
        m.lining(c, HIDE)
        m.trim(c, OLD, v=.021, r=1.79, n=5)
        filets(c, count=3, tint=TARNISH if i%3!=1 else GILT)
        for u in (.094, .906):
            m.pin(c, GRIEF, u, .413, 3., n=7)
    heel = h.loft(MIDNIGHT, [(33, 49, 54, 0, 66), (42, 52, 56, 0, 64), (73, 54, 57, 0, 63),
              (110, 54, 59, 0, 53), (142, 53, 62, 0, 42)],
             16, span=(1.03, tau-1.03), free="v0 v1")
    h.lining(heel, HIDE)
    h.trim(heel, GOLD, v=1., r=2.65)
    filets(heel, count=7, tint=WHEAT)
    bud(h, [(0, 71, 109, 9), (0, 78, 134, 11), (0, 97, 153, 6),
           (0, 119, 153, 0)], sides=9, steps=12, mat=GOLD)


def lower(b):
    for sign, pivot in ((-1, 10), (1, 13)):
        _train(b, sign, pivot)
        _petals(b.form(pivot), sign)
        _greave(b.form(pivot+1), sign)
        _sabatons(b.form(pivot+2), sign)
    for front in (-1, 1):
        _tabard(b, front)
    _girdle(b.form(0))
