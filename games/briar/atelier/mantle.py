"""The parted mantle of the Grafter, and the remains of a longer riding coat."""
from math import sin, cos, pi, tau
from random import Random
from .cut import smooth, arc, lin, pair, spline
from .palette import WINE, MADDER, LINING, WHEAT, leaf, dash, stroke, nail


def _embroider(c):
    # The taper, branching and rhythm of the embroidery are meant to stay
    # legible even when the mantle occupies only 65 pixels across.
    ivory = (255, 237, 199)
    silk = dict(colour=ivory, dull=(157, 113, 70), silk=(145, 83, 45),
                wear=.053, tied=.16, tarnish=.043, metal=.035, h=.00084, rough=.5)
    def cord(path, mm, tint=ivory):
        pts = [c.xy(*p) for p in arc(path, 11)]
        c.mark("line", pts=pts, width=mm*.001+.0051, colour=(52, 18, 19),
               opacity=.56, rough=.79, depth=-.00043, shade=.055)
        c.mark("stitch", pts=pts, width=mm*.001, **dict(silk, colour=tint))
    def foliage(start, tip, breadth):
        border, rib = leaf(c.xy(*start), c.xy(*tip), breadth*.001)
        c.mark("line", pts=border+[border[0]], width=.0043, colour=(48, 22, 16),
               rough=.88, depth=-.00037, shade=.12, opacity=.69)
        c.mark("stitch", pts=border, **silk)
        c.mark("line", pts=rib, width=.0031, colour=(102, 59, 39),
               depth=-.00043, opacity=.89, taper=.011)
        for i in (3, 5, 7):
            a = rib[i]
            for j in (i+2, -i-2):
                b = border[j]
                c.mark("line", pts=[a, b], width=.0016, colour=(139, 77, 42),
                       depth=-.00018, opacity=.66, taper=.002)
    # The root crosses three folds. Only the knot at the base is thick.
    cord([(.515, .306), (.478, .397), (.551, .488), (.413, .601), (.498, .697)], 17.1)
    cord([(.498, .697), (.533, .762), (.446, .843), (.496, .914), (.518, .981)], 12.5)
    cord([(.511, .308), (.522, .253), (.435, .206)], 7., WHEAT)
    for stem, fork, end, size in [
        ((.473, .393), (.343, .361), (.29, .317), 6.),
        ((.547, .512), (.658, .556), (.765, .566), 8.),
        ((.427, .576), (.285, .617), (.146, .634), 9.),
        ((.427, .66), (.622, .71), (.791, .72), 9.),
        ((.521, .755), (.376, .787), (.234, .795), 8.),
        ((.453, .845), (.633, .886), (.78, .891), 7.),
        ((.491, .907), (.362, .919), (.28, .947), 5.),
        ((.497, .699), (.434, .724), (.293, .743), 5.7),
        ((.436, .604), (.572, .635), (.754, .639), 5.8),
        ((.529, .766), (.537, .782), (.574, .795), 5.2),
        ((.504, .942), (.64, .958), (.754, .966), 6.),
        ((.518, .254), (.634, .272), (.744, .265), 5.),
    ]:
        cord([stem, fork, end], size)
    for start, tip, width in [
        ((.299, .329), (.165, .331), 36), ((.302, .33), (.375, .264), 41),
        ((.685, .563), (.839, .596), 33), ((.675, .563), (.841, .544), 29),
        ((.311, .613), (.278, .674), 44), ((.246, .624), (.119, .64), 38),
        ((.283, .621), (.162, .666), 34), ((.653, .715), (.767, .765), 53),
        ((.678, .713), (.879, .736), 49), ((.677, .712), (.826, .687), 41),
        ((.364, .79), (.303, .849), 42), ((.339, .788), (.203, .789), 34),
        ((.711, .891), (.84, .865), 33), ((.647, .89), (.739, .925), 38),
        ((.337, .926), (.262, .963), 28), ((.351, .92), (.194, .916), 27),
        ((.66, .962), (.78, .969), 29), ((.624, .269), (.692, .312), 29),
        ((.625, .709), (.712, .657), 34), ((.191, .634), (.082, .599), 34),
        ((.567, .872), (.65, .899), 29), ((.538, .779), (.588, .821), 29),
    ]:
        foliage(start, tip, width)
    for u, v in ((.196, .778), (.799, .675), (.214, .479), (.539, .449), (.612, .823), (.798, .414)):
        c.mark("stitch", pts=[c.xy(u+x, v+y) for x, y in
               ((-.014, 0), (0, .013), (.015, .002), (.007, -.009))], **silk)


def _distress(c, seed, amount=.46, *, earth=False):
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
    if earth:
        _stains(c, rng)
    for edge in ("u0", "u1"):
        c.mark("shade", edge=edge, depth=.012, strength=.37)


def _stains(c, rng):
    # Earth caught in the nap and broken fibres weather in clusters,
    # leaving a gradient from the protected top seam to the wet cut.
    for i in range(round(37*c.w*c.h)+6):
        x, y = rng.uniform(.0, c.w), c.h*rng.random()**1.5*.85
        r = rng.uniform(.009, .042)
        stain = rng.choice(((57, 33, 24), (63, 24, 21), (158, 95, 56)))
        c.mark("blot", x=x, y=y, r=r, run=1.48,
               hard=.28, detail=92, colour=stain, rough=.71, opacity=.38)
        for k in range(13):
            c.mark("blot", x=rng.gauss(x, .014), y=rng.gauss(y, .021),
                   r=rng.uniform(.0008, .0064), run=rng.uniform(.58, 1.8),
                   colour=rng.choice((stain, (161, 98, 62), (42, 28, 21))),
                   rough=.72, opacity=.64, h=.00015)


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
            if mat is not LINING:
                _ravel(c, part, first)
        return c
    c = panel(fabric, reverse, density)
    panel(LINING, not reverse, .37)
    return c


def _ravel(c, part, first):
    # Follow the real cut edge of each tear, including holes. The pale,
    # broken threads catch much more light than the neighbouring nap.
    edges = set()
    for tri in part.tris[first:]:
        for a, b in zip(tri, (tri[1], tri[2], tri[0])):
            if (b, a) in edges:
                edges.remove((b, a))
            else:
                edges.add((a, b))
    rng = Random(863)
    for a, b in sorted(edges):
        uv = [part.verts[i][3:5] for i in (a, b)]
        if min(v for u, v in uv) > .58:
            continue
        if uv[0][0] == uv[1][0] and uv[0][0] in (0., 1.):
            continue
        stroke(c, uv, 6.1, (140, 80, 57), rough=.79, opacity=.48,
               shade=.06, depth=-.00036)
        if rng.random() < .76:
            stroke(c, uv, 2.71, (194, 129, 83), rough=.93, opacity=.67,
                   shade=.03, dash=.0057, proud=.00019)


def _fray(u, k, seed):
    # Concentrate damage in the final few centimetres so that torn yarns
    # do not change the direction of the grain higher up the garment.
    torn = .018*(.5+.5*sin(k*27.33+seed*3.1))**2
    for pos, spread, depth in ((.12, .078, .058), (.28, .036, .081), (.53, .13, .061),
                               (.66, .037, .106), (.81, .048, .068), (.93, .116, .041)):
        torn += max(0., 1.-abs(u-pos+.017*cos(21*pos+seed))/spread)*depth
    return torn


def _selvedge(c, seed, broken):
    """Woven tape with the stitches torn out at the corners."""
    rng = Random(seed)
    for edge in (-1, 1):
        def uv(x, y):
            return .5+edge*(.5-x), y
        start = broken*(1.+.27*edge)
        stroke(c, [uv(.019, start), uv(.019, .987)], 9.5, (193, 113, 76),
               rough=.84, opacity=.33, depth=.00024)
        stroke(c, [uv(.042, start-.021), uv(.042, .989)], 2.5, (58, 24, 21),
               rough=.63, opacity=.88, depth=-.00043)
        stroke(c, [uv(.028, start), uv(.028, .972)], 2.25, (193, 130, 77),
               dash=.0063, proud=.00032)
        for k in range(34):
            x, y = c.xy(*uv(rng.uniform(.012, .089), rng.random()**1.3*.94))
            c.mark("blot", x=x, y=y, r=rng.uniform(.0018, .0095),
                   run=rng.uniform(.45, 1.8), colour=(204, 129, 83),
                   rough=.92, h=.00018, opacity=rng.uniform(.19, .61))


def mantle(b):
    def weight(p):
        x, y, z = p
        y += 958
        if y >= 1110:
            t = smooth(y, 1400, 1110 + 136*smooth(x, -53, -193))
            return [(2, 1-t), (1, .14*t), (70, .86*t)]
        # Two long folds part at the torn edge. Follow the line of the
        # warp from the pinned shoulder down to the two loose corners.
        t = smooth(y, 1110, 603)
        spread = .047+.906*smooth(x-.309*(y-650), -478, -239)
        return [(1, .14*(1-t)), (70, .86*(1-t)), (71, (1.-spread)*t), (73, spread*t)]
    coat = b.seam(0, weight)
    rail = [(-5, 1510, 149, 142), (-18, 1397, 167, 162), (-51, 1272, 162, 183),
            (-93, 1146, 151, 212), (-145, 1024, 139, 255), (-182, 911, 136, 302),
            (-236, 803, 156, 354), (-281, 706, 183, 393), (-324, 617, 193, 415)]
    def cut(k, u, v):
        loss = _fray(u, k, 3)
        t = 1.-v-loss*(1-v)**8
        center, y, width, z = spline(rail, t)
        s = 2*u-1.
        lean = smooth(t, .21, .71)
        fall = smooth(t, .12, .28)
        a = sin(t*tau*.83+u*1.8)
        fold = (.68*sin(tau*(u*2.83+.28*t)+a*.92)
                +.3*sin(tau*(u*5.45-.33*t)+a*.71)+.11*sin(tau*(u*9.47+.61*t)))
        edge = abs(s)**8*lean
        x = center+width*s + 6*sin(14*t+u*6)*fall
        x += 16*edge*sin(16*t+4*u) - 14*lean*t
        # The mouth of the tool case pushes the cloak out and across.
        # Release the roll below the purse to show the longer red lining.
        catch = smooth(t, .21, .53)*(1.-smooth(t, .65, .89))
        x -= (56+6*u+29*u*u)*catch+44*lean*t
        z += 53*catch*u
        # A soft bias produces a rolled left corner and a heavier
        # descending centre. The grain then fans towards the torn edge.
        y += lean*(32*cos(pi*(s+.14))-41*s+28)*t + 13*edge*sin(11*t+3*u)
        z += 13*(1-s*s) + (13+25*t)*fold + t*31*sin(u*tau*1.41+t*8)
        z += 26*edge*cos(21*t-s) - (22-12*t)*s*s
        # Compress two folds where the weight is carried. The upper seam
        # and both pin seats are rigid on the chest above skin y=1400.
        gather = (1.-s*s)*(1.-smooth(t, .03, .17))
        y -= gather*(17+6*sin(4*s+19*t))+(1.-fall)*5*s
        z += gather*(9*sin(151*t+2.7*s)+5*sin(83*t+2*s))
        for side in (-1, 1):
            d = ((x-128*side)**2+(y-1453-2*side)**2)**.5
            z += (137-.326*(x-128*side)*side-.18*(y-1453)-z)*(1.-smooth(d, 24, 68))
        return x, y-958, z
    heights = [0., .013, .027, .045, .066, .089, .115]
    heights += [.148+.69*x for x in lin(21)]
    heights += [.873, .9, .92, .936, .949, .962, .974, .987, 1.]
    rows = [[cut(k, u, v) for k, u in enumerate(lin(53))] for v in heights]
    panel = _cloth(coat, rows, WINE, density=1.56, holes=(
        (.199, .071, .052, .017), (.223, .092, .019, .024), (.343, .026, .016, .023),
        (.734, .057, .025, .022), (.068, .135, .016, .014), (.591, .084, .017, .011),
        (.817, .158, .019, .019), (.896, .226, .016, .012), (.128, .289, .014, .012),
        (.948, .395, .021, .016), (.978, .299, .015, .034), (.99, .545, .018, .013),
        (.179, .0, .027, .044), (.609, .018, .018, .019), (.947, .038, .022, .028),
        (.357, .001, .121, .051), (.253, .048, .052, .017), (.446, .035, .044, .014),
        (.058, .0, .036, .038), (.672, .0, .065, .017), (.814, .001, .055, .029),
        (.87, .081, .012, .015), (.799, .031, .024, .023), (.999, .153, .026, .039),
        (.996, .239, .021, .023), (.897, .41, .011, .013), (.931, .443, .029, .011),
        (.025, .311, .031, .014), (.872, .47, .015, .01),
        (.323, .112, .046, .022), (.338, .126, .027, .028), (.361, .159, .021, .015),
        (.229, .18, .017, .014), (.726, .192, .032, .027), (.684, .161, .019, .011),
        (.827, .313, .031, .016), (.846, .34, .028, .021), (.801, .355, .009, .016),
        (.14, .405, .018, .013), (.664, .048, .017, .019)))
    _selvedge(panel, 453, .219)
    _embroider(panel)
    _distress(panel, 83, .67, earth=True)
    _roll(b.form(2), panel)
    # A few broken yarns below the cut read in profile against the light.
    # Anchor every yarn to an intact triangle above the notch.
    corners = (coat.part.verts[i] for tri in coat.part.tris for i in tri)
    used = {point for point, _, chart, *_ in corners if chart is panel}
    for k in (3, 5, 14, 17, 26, 34, 39, 43, 46, 49):
        j = next(j for j in range(panel.rows) if panel.points[j*panel.cols+k] in used)
        x, y, z = rows[j][k]
        length = 17.+16*sin(1.34*k)**2
        coat.pipe(WINE, [(x, y+1, z, 2.), (x-4, y-11, z+3, 1.45),
                         (x-length*.79, y-length, z+6, 0.)], n=4, density=.45)


def _roll(h, panel):
    # The upper edge rolls back under the standing collar. Carry this
    # compact fold on the same rigid chest seam as both of the pins.
    def fold(u, v, dy, dz):
        x, y, z = h.place(panel, u, v)[0]
        return x, y+dy+1.5*sin(26*u), z+dz
    band = [(.987, 0, -4), (.988, 0, 3), (.992, 1, 5),
            (1., 1, 6), (1., 4, 3), (1., 6, -5)]
    rows = [[fold(u, v, y, z) for u in panel.us] for v, y, z in band]
    for depth, dip in ((10., 3), (17., -10), (28., -26)):
        rows.append([(x*(1.-depth*.004), y+dip, min(z-depth, 132.-.16*abs(x)))
                     for x, y, z in rows[5]])
    seam = h.sheet(rows, WINE, density=1.09)
    stroke(seam, [(0., .114), (1., .114)], 1.65, (196, 124, 81),
           rough=.83, dash=.0057, proud=.00032)
    for u in (0., 1.):
        h.trim(seam, LINING, u=u, r=3., n=5)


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
        x, y, _ = p
        free = smooth(y, -117, -493)
        fan = .076+.848*smooth(x-.401*(y+488), -330, -124)
        return [(0, 1.-free), (72, free*fan), (74, free*(1.-fan))]
    train = b.seam(0, weight)
    def cut(u, v, k):
        t = 1.-v-.87*_fray(u, k, 1)*(1-v)**5
        width = 95+58*t
        x = -37-147*t*t-68*t+(2*u-1)*width+17*t*t*sin(9*t+u*2)
        y = -1-584*t + 31*t*u - 23*t*t*sin(9*u+t)
        z = 125+85*t+89*smooth(t, .21, .53)+35*sin(tau*(u*2.53-t*.24))*t + 8*cos(u*23.+t*4.)
        slide = smooth(t, .22, .31)*(1.-smooth(t, .47, .68))*(1.-u)**2
        x += 17*slide
        z += 22*slide
        # A pressed fold under the keeper turns over the left lames
        # before the short riding slit opens into two torn points.
        neck = 1. - smooth(y, -146., -223.)
        x += (84. + 31.*smooth(y, -83., -162.))*neck*(1. - u)**1.48
        x -= 27.*smooth(u, .48, .954)*(1. - smooth(y, -255., -401.))
        rise = smooth(y, -41., -112.)
        heel = smooth(y, -137., -201.)
        roll = smooth(x, -55., -103.)
        z += rise*(1. - smooth(y, -202., -342.))*(11. + 9.*roll + heel*(22. + 17.*roll))
        z += 16.*smooth(y, -175., -241.)*(1. - smooth(y, -294., -346.))
        return x, y, z
    rows = [[cut(u, v, k) for k, u in enumerate(lin(40))] for v in lin(23)]
    panel = _cloth(train, rows, MADDER, density=1.16,
                   holes=((.68, .083, .045, .062), (.612, .191, .026, .029),
                          (.44, .078, .033, .078), (.315, .366, .042, .046),
                          (.162, .064, .039, .074), (.212, .134, .028, .031),
                          (.586, .276, .062, .046), (.882, .284, .032, .027),
                          (.924, .367, .012, .026), (.624, .352, .034, .032),
                          (.425, .276, .018, .013), (.023, .34, .05, .025),
                          (.24, .0, .126, .065), (.541, .0, .064, .028),
                          (.836, .009, .056, .073), (.386, .207, .024, .017),
                          (.879, .113, .026, .025), (.601, .17, .013, .023),
                          (.026, .162, .033, .027), (.988, .323, .021, .044),
                          (.988, .243, .053, .043), (.614, .265, .041, .093),
                          (.642, .334, .024, .053), (.715, .228, .015, .029),
                          (.183, .248, .036, .029), (.846, .429, .032, .026),
                          (.88, .53, .014, .012), (.235, .436, .036, .02)))
    _selvedge(panel, 825, .243)
    _distress(panel, 61, earth=True)
    dash(panel, side="u", inset=8., pitch=7.)
    for v in (.383, .464, .559, .642, .718):
        nail(panel, .917, v, 4.65, WHEAT)
    # The hidden lining has weathered to walnut on the right, under
    # the tassets. Its weight follows the planted or lifted right thigh.
    def bias(p):
        return pair(13, 14, .089*smooth(p[1], -260., -469.))
    skirt = b.seam(0, bias)
    def lining(u, v, k):
        t = 1.-v-1.6*_fray(u, k, 9)*(1-v)**3
        # Spiral the vent towards the outside of the knee to release
        # the heel at full flexion. The top is sewn under the plate.
        y = 11-489*t + t*(41*sin(5*u+.38)+31*u)
        fan = smooth(y, -126., -289.)
        tip = smooth(y, -241., -373.)
        a = (.017+.481*(u+.563*fan*(1.-u)))*pi
        x = 102+(67+20*fan)*sin(a)+tip*(65. - 8.*u - 3.8*sin(14*u-.48*t))
        z = (83+26*fan+43*tip)*cos(a)+2*t*sin(16*u-t)+9-8*t*u
        return x, y, z
    rows = [[lining(u, v, k) for k, u in enumerate(lin(21))] for v in lin(13)]
    walnut = dict(MADDER, colour=(149, 91, 65), weft=(121, 76, 57), fade=.32)
    flap = _cloth(skirt, rows, walnut, density=1.14,
                  holes=((.307, .125, .039, .187), (.686, .113, .043, .193),
                         (.138, .154, .068, .069), (.854, .141, .041, .067),
                         (.076, .324, .051, .02), (.51, .237, .068, .049),
                         (.031, .461, .058, .026), (.939, .36, .053, .033)))
    _distress(flap, 378, .72, earth=True)
    dash(flap, side="u", pitch=6., inset=5.1)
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
        _distress(c, 907+sign, earth=True)
        dash(c, side="u", inset=5., pitch=7.)
        for t in (.366, .472, .578, .684, .791):
            nail(c, .5+sign*.41, t, 3.2)


def grafter(b):
    scarf(b)
    mantle(b)
    tails(b)
