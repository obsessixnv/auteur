"""The parted mantle of the Grafter, and the remains of a longer riding coat."""
from math import sin, cos, pi, tau
from random import Random
from .cut import smooth, arc, lin, pair, spline
from .palette import MILK, WINE, MADDER, LINING, WHEAT, leaf, dash, stroke, nail


def _embroider(c):
    # The taper, branching and rhythm of the embroidery are meant to stay
    # legible even when the mantle occupies only 65 pixels across.
    silk = dict(colour=MILK, dull=(157, 113, 70), silk=(145, 83, 45),
                wear=.074, tied=.23, tarnish=.05, metal=.081, h=.00062, rough=.57)
    def cord(path, mm, tint=MILK):
        pts = [c.xy(*p) for p in arc(path, 11)]
        c.mark("stitch", pts=pts, width=mm*.001, **dict(silk, colour=tint))
    def foliage(start, tip, breadth):
        border, rib = leaf(c.xy(*start), c.xy(*tip), breadth*.001)
        c.mark("stitch", pts=border, **silk)
        c.mark("line", pts=rib, width=.0024, colour=(102, 59, 39),
               depth=-.00043, opacity=.89, taper=.011)
        for i in (3, 5, 7):
            a = rib[i]
            for j in (i+2, -i-2):
                b = border[j]
                c.mark("line", pts=[a, b], width=.0009, colour=(139, 77, 42),
                       depth=-.00018, opacity=.66, taper=.002)
    cord([(.587, .204), (.534, .284), (.429, .389), (.443, .508), (.562, .617)], 18.)
    cord([(.56, .616), (.559, .699), (.481, .798), (.529, .871), (.526, .954)], 11.5)
    cord([(.585, .202), (.582, .158), (.471, .097)], 6.)
    # One side of the tree is trained along a wire, the other still forks.
    for stem, fork, end, size in [
        ((.446, .393), (.348, .428), (.193, .434), 8.),
        ((.437, .487), (.588, .54), (.744, .564), 9.5),
        ((.558, .622), (.478, .661), (.331, .696), 8.),
        ((.546, .723), (.631, .761), (.787, .801), 7.),
        ((.491, .816), (.373, .84), (.283, .889), 6.),
        ((.525, .871), (.629, .909), (.684, .944), 5.),
        ((.573, .249), (.676, .282), (.784, .277), 7.),
        ((.574, .148), (.442, .157), (.355, .189), 5.),
    ]:
        cord([stem, fork, end], size)
    for start, tip, width in [
        ((.338, .428), (.299, .493), 31), ((.302, .434), (.13, .428), 27),
        ((.596, .545), (.715, .611), 39), ((.704, .557), (.868, .56), 34),
        ((.673, .556), (.746, .512), 30), ((.467, .665), (.46, .725), 28),
        ((.34, .693), (.183, .705), 39), ((.346, .692), (.258, .753), 39),
        ((.683, .778), (.803, .822), 35), ((.656, .77), (.829, .768), 30),
        ((.438, .828), (.307, .818), 26), ((.328, .858), (.284, .913), 36),
        ((.544, .891), (.569, .933), 22), ((.632, .91), (.741, .948), 28),
        ((.668, .281), (.766, .338), 32), ((.733, .277), (.847, .246), 28),
        ((.478, .157), (.367, .207), 24), ((.484, .157), (.322, .132), 31),
    ]:
        foliage(start, tip, width)
    for u, v in ((.296, .789), (.733, .689), (.234, .542), (.518, .41), (.68, .859), (.722, .406)):
        c.mark("stitch", pts=[c.xy(u+x, v+y) for x, y in
               ((-.014, 0), (0, .013), (.015, .002), (.007, -.009))], **silk)


def _distress(c, seed, amount=.46):
    rng = Random(seed)
    for i in range(84):
        x, y = rng.uniform(0., c.w), rng.random()**3*c.h*.85
        r = rng.uniform(.002, .018)
        c.mark("blot", x=x, y=y, r=r, run=rng.uniform(.3, 1.63),
               colour=rng.choice(((32, 25, 20), (105, 66, 45), (67, 45, 28))),
               rough=.77, h=-.00021, opacity=amount)
    for i in range(19):
        x, y = rng.uniform(0., c.w), .42*c.h*(rng.random()**2)
        c.mark("scrape", x0=x, y0=y, x1=x+rng.uniform(-.011, .013),
               y1=y+rng.uniform(.011, .061), width=rng.uniform(.0015, .006),
               colour=(160, 101, 69), under=(51, 24, 23), opacity=amount)
    for edge in ("u0", "u1"):
        c.mark("shade", edge=edge, depth=.012, strength=.37)


def _cloth(form, rows, fabric, *, reverse=False, holes=(), density=1.):
    """Front and reverse have distinct finishes and share the same tears."""
    part = form.part
    def panel(mat, flip, density):
        first = len(part.tris)
        c = form.sheet(rows, mat, flip=flip, density=density, free="u0 u1 v0")
        # Holes are cuts in the mesh. Keep both faces and the shadow open.
        if holes:
            def keep(tri):
                i, j, k = (part.verts[n] for n in tri)
                u = (i[3]+j[3]+k[3])/3.
                v = (i[4]+j[4]+k[4])/3.
                return all(((u-x)/w)**2+((v-y)/h)**2 > 1. for x, y, w, h in holes)
            part.tris[first:] = [t for t in part.tris[first:] if keep(t)]
        return c
    c = panel(fabric, reverse, density)
    panel(LINING, not reverse, .37)
    return c


def _fray(u, k, seed):
    # Hand-cut notches in the hem with a different scale of damage at the
    # left and right sides. The rest of the panel hangs on straight grain.
    rip = 0.
    for i, (pos, spread, depth) in enumerate(((.04, .078, .099), (.18, .093, .092), (.415, .032, .135),
                                               (.47, .114, .069), (.78, .083, .086), (.89, .051, .157))):
        shift = .064*sin(seed+2.071*i)
        rip += max(0., 1.-abs(u-pos+shift)/spread)*depth
    return rip + .034*(.5+.5*sin(k*27.33+seed*3.1))**2


def mantle(b):
    def weight(p):
        x, y, z = p
        y += 958
        if y >= 1110:
            t = smooth(y, 1400, 1110)
            return [(2, 1-t), (1, .14*t), (70, .86*t)]
        t = smooth(y, 1110, 650)
        return [(1, .14*(1-t)), (70, .86*(1-t)), (71, t)]
    coat = b.seam(0, weight)
    rail = [(-8, 1482, 141, 113), (-18, 1374, 171, 171), (-72, 1241, 164, 194),
            (-123, 1127, 147, 222), (-185, 990, 132, 260), (-236, 869, 130, 305),
            (-294, 751, 134, 336), (-366, 636, 146, 391), (-436, 527, 161, 432)]
    def cut(k, u, v):
        loss = _fray(u, k, 3)
        t = (1-v)*(1.-loss*(1-v)**3)
        center, y, width, z = spline(rail, t)
        s = 2*u-1.
        a = sin(t*tau*.83+u*1.8)
        fold = (.68*sin(tau*(u*3.17+.28*t)+a*.92)
                +.3*sin(tau*(u*6.45-.33*t)+a*.71)+.11*sin(tau*(u*10.47+.61*t)))
        edge = (abs(s)**8)*smooth(t, .25, .71)
        x = center+width*s + 6*sin(14*t+u*6)*smooth(t, .05, .33)
        x += 13*edge*sin(16*t+4*u)
        roll = (16+24*t)*fold + t*31*sin(u*tau*1.41+t*8)
        # Compressed gathering towards both brooches at the neckline.
        drape = sin(u*pi)*(-18*cos(15*t)+4*sin(33*t))*(1-smooth(t, .026, .29))
        y += 14*(1-s*s)*(1.-t)+drape-16*s*(1-t)+12*sin(u*tau*.9+t*6)*t
        z += 15*(1-s*s) + roll - (29-21*t)*s*s + 18*edge*cos(21*t-s)
        return x, y-958, z
    rows = [[cut(k, u, v) for k, u in enumerate(lin(53))] for v in lin(29)]
    panel = _cloth(coat, rows, WINE, density=1.44, holes=(
        (.225, .123, .027, .026), (.307, .054, .023, .017),
        (.647, .102, .022, .022), (.189, .278, .024, .012),
        (.879, .352, .019, .025), (.049, .151, .023, .014)))
    dash(panel, side="u", pitch=6.4, inset=6., width=1.34, colour=(199, 110, 63))
    stroke(panel, [(.039, .29), (.039, .957)], 2.2, (91, 28, 22), depth=.00071)
    stroke(panel, [(.96, .18), (.96, .932)], 2.2, (91, 28, 22), depth=.00071)
    _embroider(panel)
    _distress(panel, 83, .67)
    # A few broken yarns below the cut read in profile against the light.
    for k in (3, 5, 14, 17, 26, 34, 39, 43, 46, 49):
        x, y, z = rows[0][k]
        length = 17.+16*sin(1.34*k)**2
        coat.pipe(WINE, [(x, y+1, z, 2.), (x-4, y-11, z+3, 1.45),
                         (x-length*.79, y-length, z+6, 0.)], n=4, density=.45)


def scarf(b):
    h = b.form(2)
    for i in range(3):
        def fold(p, a, t):
            x, y, z = p
            k = 1.+.026*cos(13*a+.9*i)+.018*sin(19*a+.38*i)
            return x*k, y+6*sin(4*a+i)-12*sin(a), z*k
        y = 93+i*18
        r = 158-10*i
        roll = h.loft(WINE, [(y, r-16, 111), (y+5, r-4, 124), (y+13, r, 132),
                             (y+26, r-7, 129), (y+34, r-13, 118)],
                      37, span=(pi-1.82, pi+1.82), warp=fold, free="v1")
        h.lining(roll, LINING)
        stroke(roll, [(0., .73), (1., .73)], 1.66, (166, 72, 43), dash=.0058)


def tails(b):
    def weight(p):
        return pair(0, 72, smooth(p[1], -67, -448))
    train = b.seam(0, weight)
    def cut(u, v, k):
        t = (1-v)*(1.-.94*_fray(u, k, 1)*(1-v)**2)
        width = 129+35*t
        x = -24-194*t*t+(2*u-1)*width
        y = -1-572*t + 66*t*u
        z = 143+166*t-12*sin(pi*t)+26*sin(tau*(u*3.78-t*.17))*t + 7*cos(u*34.+t*4.)
        return x, y, z
    rows = [[cut(u, v, k) for k, u in enumerate(lin(40))] for v in lin(17)]
    panel = _cloth(train, rows, MADDER, density=.88,
                   holes=((.68, .083, .045, .062), (.612, .191, .026, .029),
                          (.44, .078, .033, .078), (.33, .356, .019, .042)))
    _distress(panel, 61)
    dash(panel, side="u", inset=8., pitch=7.)
    for v in (.383, .464, .559, .642, .718):
        nail(panel, .923, v, 3.8, WHEAT)
    for sign, bone in ((-1, 10), (1, 13)):
        def bound(p):
            return pair(0, bone, .85*smooth(p[1], -22., -248))
        apron = b.seam(0, bound)
        def flap(u, v, k):
            t = (1-v)*(1.-1.45*_fray(u, k, 8)*(1-v)**2)
            x = sign*(59+39*t)+(u-.5)*(125+46*t)
            y = 23-(417+sign*45)*t
            z = -116-55*smooth(t, 0., .154)-24*t+.018*x*sign
            z += 13*t*sin(11*u+1.73*t)+8*t*sin(18*u+t*4.)
            return x, y, z
        rows = [[flap(u, v, k) for k, u in enumerate(lin(21))] for v in lin(13)]
        c = _cloth(apron, rows, MADDER if sign == -1 else WINE,
                   reverse=True, holes=((.75, .152, .057, .044), (.366, .097, .043, .039)))
        _distress(c, 907+sign)
        dash(c, side="u", inset=5., pitch=7.)
        for t in (.366, .472, .578, .684, .791):
            nail(c, .5+sign*.41, t, 3.2)


def grafter(b):
    scarf(b)
    mantle(b)
    tails(b)
