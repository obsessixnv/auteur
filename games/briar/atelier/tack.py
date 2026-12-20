"""Travel leathers worn by the Grafter, fitted to the belt and tassets."""
from math import sin, cos, pi
from random import Random

from .belts import buckle, keeper
from .cut import (Y, sub, unit, cross, frame, band, hoop, mesh, compose, smooth,
                  arc, lerp, rx, ry, rz)
from .palette import HIDE, RUSSET, OLD, BRASS, FROST, WHEAT, INK, dash, stroke, nail

# Raw edges at the fold, wax on the body, handles nearly black from oil.
_BARK = dict(HIDE, colour=(85, 52, 33), raw=(145, 105, 73), crease=.68, wear=.58)
_TAWNY = dict(RUSSET, colour=(122, 85, 62), raw=(183, 142, 108),
              rough=.56, wear=.68, crease=.79, grime=.47)
_WAX = dict(_TAWNY, colour=(114, 80, 58), rough=.48, raw=(168, 126, 91))
_WELT = dict(_BARK, colour=(75, 43, 26), wear=.72, rough=.42)
_IRON = dict(FROST, tint=(178, 174, 150), film=.71, rough=.4)
_FLAX = (215, 173, 119)


def _scuff(chart, seed, length):
    """Polished creases fan up from the corners pulled by the flap."""
    rng = Random(seed)
    for side in (-1, 1):
        for i in range(13):
            u = side*rng.uniform(.081, .179)%1.
            v = rng.uniform(.033, .221)
            d = rng.uniform(.004, length)
            x, y = chart.xy(u, v)
            chart.mark("scrape", x0=x, y0=y, x1=x-side*d, y1=y+d*rng.uniform(.22, 1.24),
                       width=rng.uniform(.0008, .0044), colour=(179, 127, 79),
                       under=(72, 39, 19), opacity=.53)
        for i in range(18):
            r = rng.uniform(.0008, .0057)
            chart.mark("blot", x=(side*rng.uniform(.077, .206)%1.)*chart.w,
                       y=rng.random()**3*.44*chart.h, r=r, run=1.28,
                       colour=(87, 47, 28), detail=161, opacity=.33, rough=.68)


def _bellows(h):
    """Broad bottom and pinched mouth. The welt follows the gusset folds."""
    def slack(p, a, t):
        x, y, z = p
        x *= .864
        d = 2.8*sin(3*a+5.1*t)+1.4*sin(9*a-2.7*t)
        hem = 2.5*cos(4*a+2.6*t)+3.6*sin(a)
        tuck = 1.-.19*abs(sin(a))**47*(.21+.79*t)
        # Fold the hidden gusset inward to clear the left tasset.
        ease = (.5-.5*x/86.)*(1.-t)
        z += 21.*ease*max(0., -z/43.)
        return x*tuck+d*sin(a), y+hem, z-d*cos(a)
    bag = h.loft(_TAWNY, [(-73, 78, 28), (-69, 89, 36), (-59, 96, 42),
                         (-41, 96, 45), (-26, 93, 44), (-8, 94, 43),
                         (14, 92, 40), (38, 87, 36), (49, 80, 31),
                         (56, 76, 25)], 36, power=.51, warp=slack,
                 free="v0 v1", caps="lh", density=1.53)
    dash(bag, pitch=6., inset=8., width=1.27, colour=_FLAX)
    h.trim(bag, _WELT, v=.052, r=3.46)
    h.trim(bag, _BARK, v=.123, r=1.75, n=5)
    for side in (-1, 1):
        for spread in (.172, .337):
            u = .5+side*spread
            h.trim(bag, _WELT, u=u, r=2.91)
            v = u-.014
            stroke(bag, [(v, .118), (v, .91)], 1.49, _FLAX, dash=.0057)
        stroke(bag, [(.5+side*.372, .016), (.5+side*.423, .199),
                     (.5+side*.427, .244)], 2.8, INK, depth=-.00071,
               smooth=9, taper=.011)
    _scuff(bag, 187, .025)

    def pleat(p, a, t):
        x, y, z = p
        x *= .864
        d = (1.-t)*(1.5*sin(5*a+2*t)+1.1*cos(9*a-2.7*t))
        y += (17*abs(x/98)**2-14*(1-abs(x/98))+3.9*sin(4*a))*(1.-t)**1.39
        return x+d*sin(a), y, z-d*cos(a)+2.4*sin(a*7)*(1.-t)
    flap = h.loft(_WAX, [(-14, 91, 49), (-11, 96, 51), (-3, 98, 52),
                        (18, 98, 51), (39, 96, 48), (54, 91, 41),
                        (63, 88, 30), (67, 83, 18), (68, 79, 10)], 36,
                  warp=pleat, power=.46, caps="lh", free="v0", density=1.71)
    h.trim(flap, _WELT, v=.039, r=3.12)
    stroke(flap, [(0., .111), (1., .111)], 1.65, _FLAX, dash=.0063, proud=.00032)
    stroke(flap, [(0., .159), (1., .159)], 1.1, INK, depth=-.00042)
    _scuff(flap, 53, .014)
    for sign in (-1, 1):
        u = .5+sign*.383
        h.pin(flap, _IRON, u, .21, 4.7)
        nail(flap, u, .21, 7.1, (90, 51, 29))
        run = [(u-sign*.026, .174), (u-sign*.049, .243), (u-sign*.083, .397)]
        stroke(flap, run, 2.46, (81, 46, 26), smooth=7,
               opacity=.68, taper=.017, depth=-.00062)


def _hanger(h, side):
    # The pair cross the mouth and return behind the bridle.
    x = side*53
    turn = 10. if side<0 else 9.
    end = 117 if side<0 else 104
    strip = h.loft(_BARK, [(43, 12, 4, x, 47), (54, 14, 6, x, 41),
                           (68, 14, 5, x, 23), (79, 14, 5, x, 3),
                           (95, 14, 5, x, -12-.47*turn), (121, 13, 5, x, -17-turn),
                           (128, 13, 5, x, -24-turn), (129, 13, 5, x, -35-turn),
                           (121, 13, 5, x, -42-turn), (end, 13, 5, x, -42-turn)],
                   12, caps="lh", power=.54, free="v0", density=1.28)
    for v in (.084, .561):
        h.pin(strip, OLD, 0., v, r=4.2)
    for u in (.112, .888):
        stroke(strip, [(u, .081), (u, .907)], 1.36, WHEAT, dash=.0056)


def _tab(h):
    # The strap bows away from the hide to pass through the iron keeper.
    strap = h.loft(_BARK, [(-71, 5, 3, 5, 39), (-63, 12, 5, 4, 45),
                           (-45, 13, 5, 2, 53), (-32, 13, 5, 1, 58),
                           (-5, 13, 5, 0, 62), (29, 14, 6, -2, 57),
                           (48, 14, 5, -3, 52), (61, 14, 5, -4, 38),
                           (65, 14, 4, -4, 30)], 14, power=.47,
                   free="v0", caps="lh", density=1.51)
    for u in (.119, .881):
        stroke(strap, [(u, .068), (u, .902)], 1.47, _FLAX, dash=.0064)
    for v in (.096, .778):
        h.pin(strap, OLD, 0., v, r=4.3)
    for u in (0., 1.):
        for v in (.397, .512, .628):
            x, y = strap.xy(u, v)
            strap.mark("hole", x=x, y=y, r=.0038, rim=(172, 115, 66))
    h.loft(_WELT, [(-53, 14, 7, 3, 47), (-49, 16, 8, 3, 50),
                   (-42, 16, 8, 2, 52)], 10, power=.51)
    buckle(h.turn((1, -21, 64), rz(-pi/2+.033)), 16., 18., r=3.43, mat=_IRON)
    h.pipe(BRASS, [(-16, -37, 65), (17, -37, 65)], 3.9, n=7, caps="lh", guide=Y)


def _chain(h, path):
    # Space the links by arc length. Two successive links cross at right
    # angles, with one wire thickness of overlap at the inside of each eye.
    rail = arc(path, 92)
    dist = [0.]
    for p, q in zip(rail, rail[1:]):
        dist.append(dist[-1]+mesh.length(sub(q, p)))
    links = 13
    def point(t):
        d = dist[-1]*t
        j = next((i for i in range(1, len(dist)) if dist[i]>=d), len(dist)-1)
        return lerp(rail[j-1], rail[j], (d-dist[j-1])/(dist[j]-dist[j-1]))
    for i in range(links):
        a, b = point(i/links), point((i+1)/links)
        centre = lerp(a, b, .5)
        axis = sub(b, a)
        radial, _, side = frame(axis, (centre[0], 0., centre[2]))
        normal = radial if i%2 else side
        hoop(h, _IRON if i%4 else OLD, centre, (mesh.length(axis)*.5+2.8, 6.7),
             2.1, normal=normal, guide=axis, n=10, k=5, density=.77)


def wax_case(h):
    # A stoppered tin of grafting wax in a fitted leather cup. The keeper
    # crosses its rolled lip and turns back onto the left tasset.
    case = h.turn((-144.2, -68, -9.9), compose(ry(-1.68), rz(.157)))
    case.scale *= .80
    cup = case.loft(_WAX, [(-42, 17, 15), (-38, 23, 18), (-29, 26, 19),
                           (4, 25, 19), (14, 24, 18), (18, 23, 17)],
                    16, caps="lh", power=.86, free="v0 v1")
    dash(cup, pitch=4.8, width=1.28)
    case.trim(cup, _WELT, v=.05, r=2.)
    case.loft(_IRON, [(13, 21, 17), (22, 23, 17), (31, 22, 16),
                      (35, 18, 15), (38, 14, 12)], 14, caps="h")
    band(case, OLD, 25, 24, 18, 7., n=16, lip=1.3)
    case.loft(_BARK, [(34, 12, 9), (45, 14, 11), (46, 13, 10)], 12, caps="h")
    keeper(case, (0, 29, -19), (0, -45, -24), size=.72, mat=_WELT, tip=False)
    strap = band(case, _WELT, 6, 28, 21, 16, n=16)
    case.pin(strap, OLD, .013, .5, r=4.86)
    for i in (.171, .832):
        stroke(cup, [(i, .122), (i, .894)], 1.36, WHEAT, dash=.0052)


def _bridle(h):
    # An upper strap lies across the old belt, rising towards the right side.
    def bias(p, a, t):
        x, y, z = p
        return x, y+16*sin(a-.55)+5*sin(2*a), z
    over = band(h, _WELT, 77, 173, 135, 23, n=42, flare=-2., warp=bias)
    dash(over, pitch=6., inset=4., width=1.31)
    for u in (.026, .159, .218, .403, .579, .638, .809, .956):
        h.pin(over, _IRON, u, .5, r=4.52)
    keeper(h, (40, 100, 129), (43, 62, 142), size=.62, mat=_WAX, tip=False)
    keeper(h, (95, 105, 112), (98, 69, 128), size=.56, mat=_WAX, tip=False)
    buckle(h.turn((-67, 64, 130), ry(-.39)), 21., 14., r=3., mat=_IRON)
    for u in (.959, .934, .909, .884, .863):
        x, y = over.xy(u, .52)
        over.mark('hole', x=x, y=y, r=.0033, rim=WHEAT)

    # Clip seats at the back and the right hip. Each loop has a dark
    # return and a broad face riveted over it to hold the link.
    for position, angle in (((144, 89, 100), .89), ((183, 53, -15), 1.66)):
        mount = h.turn(position, ry(angle))
        hoop(mount, BRASS, (0, 0, 4), (17., 19.), 4.86, n=21, k=7)
        rolled = mount.loft(_BARK, [(9, 10, 4, 0, 12), (21, 11, 4, 0, 10),
                                   (27, 11, 4, 0, 4), (28, 11, 4, 0, -6),
                                   (23, 12, 4, 0, -12), (0, 13, 4, 0, -13),
                                   (-18, 12, 4, 0, -13)], 12, power=.51, caps="lh")
        mount.pin(rolled, _IRON, 0., .127, r=4.48)

    # The lower bridle passes under the bar, through the frame, then
    # back over the belt into a stitched keeper on the sword side.
    latch = h.turn((65, 37, 141), ry(.33))
    fold = latch.turn((0, 0, 0), rz(-pi/2))
    tab = fold.loft(_WAX, [(-52, 11., 3., 4, -15), (-39, 16., 3., 3, -9.),
                           (-26, 17., 3., 1, -6.5), (-18, 17., 3., 0, -4.1),
                           (-8, 17., 3.1, 0, -1.7), (0, 16., 3., 0, -1.2),
                           (21, 12., 3., -5., -2.), (32, 10.5, 3.5, -10., -3.2),
                           (40, 10., 3.8, -11., -4.3), (46, 9.5, 3.4, -12., -5.8),
                           (50, 7., 3., -12., -7.), (53, 5., 2.6, -13., -8.)],
                    14, power=.51, density=1.5, caps="lh", free="v0 v1")
    for u in (.143, .859):
        stroke(tab, [(u, .028), (u, .932)], 1.52, _FLAX, dash=.0057)
    for u in (.0, 1.):
        for v in (.271, .456, .635):
            x, y = tab.xy(u, v)
            tab.mark("hole", x=x, y=y, r=.0038, rim=(170, 120, 73))
    fold.pin(tab, _IRON, .0, .895, 4.1)
    buckle(latch, 22., 22., r=4.11, mat=_IRON)
    keeper(latch, (34, 24, .45), (31, -2, .2), size=.37, tip=False, mat=_BARK)


def _seat(h, chart, u, v, lift=0.):
    point, normal = h.place(chart, u, v, lift)
    across = unit(cross(Y, normal))
    return h.turn(point, (across, cross(normal, across), normal))


def tether(h, upper):
    # The chain joins two studs in the upper row of tassets. When the
    # right thigh leads a cut the whole assembly moves with the plate.
    stops = []
    for i, u, v in ((5, .393, .657), (2, .687, .629)):
        eye = _seat(h, upper[i], u, v)
        eye.loft(_BARK, [(-6, 9, 6), (0, 11, 6), (19, 12, 6)],
                 9, caps="lh", power=.54)
        eye.bead(_IRON, (0, 9, 8), (7, 7, 8), n=9, steps=4)
        hoop(eye, OLD, (0, -4, 13.7), (10., 12.8), 2.8, n=14, k=6)
        stops.append(sub(eye.at((0, -12.4, 13.7)), h.center))
    _chain(h, [stops[0], (85, -70, 127), (110, -91, 116),
               (126, -98, 91), (138, -86, 62), (137, -69, 37), stops[1]])


def strap(h):
    # A canted bridle crosses both rows at the back. Its bevel turns
    # round the projecting hip, then hangs free over the overlap below.
    buff = dict(HIDE, colour=(119, 72, 42), raw=(184, 141, 98),
                rough=.537, wear=.61, crease=.79)
    sections = [(-263, 7, 3, 119, 151), (-255, 17, 5, 116, 151),
                (-241, 19, 5, 110, 150), (-218, 19, 5, 101, 148),
                (-187, 19, 5, 88, 144), (-161, 19, 5, 78, 144),
                (-122, 19, 5, 67, 146), (-89, 19, 6, 59, 150),
                (-78, 19, 6, 55, 150), (-64, 18, 5, 49, 145),
                (-59, 12, 4, 47, 144)]

    def cant(p, a, t):
        x, y, z = p
        w = .288+.358*smooth(-y, 63., 149.)-.191*smooth(-y, 178., 239.)
        _, _, _, cx, cz = sections[round(t*(len(sections)-1))]
        dx, dz = x-cx, z-cz
        return cx+dx*cos(w)+dz*sin(w), y, cz+dz*cos(w)-dx*sin(w)
    tuck = h.loft(buff, sections, 14, power=.46, free="v0 v1", caps="lh",
                  density=1.49, warp=cant)
    for u in (.137, .863):
        stroke(tuck, [(u, .071), (u, .937)], 1.73, WHEAT, dash=.0057)
        stroke(tuck, [(u, .071), (u, .699)], 1.32, (84, 55, 33), depth=-.00043)
    for v in (.219, .335, .451, .567, .683):
        for u in (0., 1.):
            x, y = tuck.xy(u, v)
            tuck.mark("hole", x=x, y=y, r=.00441, rim=(189, 142, 84))
    buckle(_seat(h, tuck, 0., .792, 2.), 21., 14., r=3.56, mat=OLD)
    cap = _seat(h, tuck, 0., .103, -2.4)
    plate = cap.loft(OLD, [(-21, 4, 4), (-14, 14, 6), (0, 18, 7), (13, 19, 7)],
                     14, power=.51, caps="l", free="v1")
    cap.trim(plate, _IRON, v=.933, r=1.55, n=5)
    cap.pin(plate, BRASS, 0., .62, r=5.44, lift=.94)
    h.pin(tuck, OLD, 0., .935, r=5.24)
    # Attach the turned head under the pin, and slip the loose end
    # through an iron staple fastened into the rear seat plate.
    top = _seat(h, tuck, 0., .935)
    top.pipe(_BARK, [(0., 0., -19.), (0., 0., -5.)], r=6., n=8, guide=Y)
    seat = _seat(h, tuck, 0., .588)
    loop = seat.turn((0., 0., 0.), rz(.329))
    loop.pipe(_IRON, [(-24., 0., -24.), (-24., 0., 1.), (-19., 0., 4.),
                      (0., 0., 5.), (19., 0., 4.), (24., 0., 1.), (24., 0., -26.)],
              r=2.58, n=6, guide=Y)
    for x in (-24., 24.):
        loop.bead(OLD, (x, 0., -8.), (4.8, 6., 6.), n=7, steps=4)


def fit(h):
    _bridle(h)
    bag = h.turn((-17, -55, 220), compose(ry(-.234), compose(rx(-.276), rz(.118))))
    _bellows(bag)
    for side in (-1, 1):
        _hanger(bag, side)
    _tab(bag)
