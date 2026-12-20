"""Weighted undergarments and boots' flexible ankle and wrist closures."""
from math import cos, sin, pi
from random import Random
from .cut import mesh, pair, pulse, smooth
from .palette import WIRE, CINDER, GLOVE, HIDE, LINING, MADDER, nail, stroke


def foundation(b):
    def core(p):
        x, y, z = p
        return pair(0, 1, smooth(y, 30, 180)) if y < 201 else pair(1, 2, smooth(y, 201, 321))
    torso = b.seam(0, core)
    torso.loft(CINDER, [(-108, 102, 82), (-79, 143, 104), (-29, 162, 119),
                       (36, 159, 110), (107, 145, 105), (164, 135, 98),
                       (211, 135, 97), (273, 144, 106), (332, 155, 110),
                       (384, 163, 115), (434, 172, 113), (479, 185, 103),
                       (506, 181, 92), (535, 151, 81), (552, 89, 73)], 24,
               power=.93, caps="lh", density=.42 if b.hero else .68)
    coif = b.seam(2, lambda p: pair(2, 3, smooth(p[1], 154, 299)))
    coif.loft(WIRE, [(85, 91, 80), (132, 85, 74), (166, 78, 70), (197, 73, 71),
                     (229, 70, 72, 0, -4), (261, 79, 81, 0, -11), (295, 76, 80, 0, -15)],
              20, density=1.2)
    for side in (-1, 1):
        sleeve(b, side)
        hose(b, side)


def _links(c, side, *, rear=False):
    # Foreshorten alternate rows of rings towards the body. The backs
    # stay blackened, with a steel glint on the forward part of each link.
    rng = Random(3783+side)
    low, high, edge = (.061, .97, c.us[8]) if rear else (.34, .786, 1.)
    start, stop = low*c.h, high*c.h
    c.zone(dict(name="plain", colour=(31, 24, 21), vary=.42, rough=.83),
           v0=low, v1=high, u1=edge)
    cols = round(c.w/.0091)
    pitch = c.w/cols
    step = pitch*.61
    shapes = [(sin(k*pi/6), cos(k*pi/6)) for k in range(13)]
    for j in range(round((stop-start)/step)+1):
        turn = -1 if j % 2 else 1
        for i in range(cols+1):
            t = (i+.5*(j % 2))/cols
            if t > edge-(.5/cols if rear else 0.):
                continue
            x = t*c.w
            y = start+step*j+.00115*sin(8*pi*t+.3*j)+.00092*cos(12*pi*t-.11*j)
            radius = .445*pitch
            angle = .29*turn+.097*cos(10*pi*t-.387*j)
            slope = 1.+.21*sin(j*.41+i*.513)
            path = [(x+radius*(a-angle*b), y+radius*.823*b) for a, b in shapes]
            back, front = (path[:7], path[6:]) if turn > 0 else (path[6:], path[:7])
            c.mark("line", pts=back, width=.00167, depth=.00065, colour=(94, 89, 84),
                   opacity=.91, rough=.55, metal=.75, round=True)
            grey = round(rng.uniform(118, 144)*slope)
            c.mark("line", pts=front, width=.00172, depth=.00085, colour=(grey, grey+1, grey+3),
                   metal=.84, rough=rng.uniform(.38, .525), round=True, taper=.0023)
            if rng.random() < .119:
                x, y = front[3]
                c.mark("blot", x=x, y=y, r=.00148, run=.86, rough=.62,
                       colour=(129, 83, 43), opacity=.68)


def sleeve(b, side):
    top = 4 if side < 0 else 7
    end = top+2
    shaft = 17 if side < 0 else 16
    def weight(p):
        x, y, z = p
        if y > -160:
            return pair(top, 2, smooth(y, -62, 67)*(.22+.46*smooth(x*side, 8, -49)))
        if y < -572:
            return pair(top+1, end, .3*smooth(y, -589, -667))
        return pair(top, top+1, smooth(y, -267, -374))
    arm = b.seam(top, weight)
    shape = [(-654, 30, 28), (-617, 34, 32), (-579, 34, 34), (-547, 36, 35),
             (-505, 40, 35), (-464, 45, 37), (-421, 51, 43), (-388, 52, 48),
             (-354, 53, 47), (-341, 53, 50), (-327, 50, 49), (-315, 51, 51),
             (-292, 52, 50), (-271, 57, 54), (-242, 59, 59), (-208, 64, 63),
             (-165, 66, 66), (-111, 63, 66), (-51, 67, 68), (-15, 74, 73),
             (18, 68, 65), (45, 59, 58, -16*side, 0), (59, 27, 38, -21*side, 0)]
    def fold(p, a, t):
        x, y, z = p
        k = (.007+.023*pulse(t, .36, .44, .62, .79))*sin(7*a+4*t)
        return x*(1+k), y+5*sin(2*a+t*7), z*(1+k)
    sleeve_mat = WIRE if not b.cutter else CINDER
    if b.hero:
        shape[:2] = [(-616, 21, 21), (-602, 27, 26)]
    if b.kind == "warden" and side > 0:
        # The Gate Warden's mail stops inside a shortened leather cuff.
        shape[:2] = [(-596, 31, 31), (-586, 34, 33)]
    sleeve = arm.loft(sleeve_mat, shape, 18, warp=fold, caps="lh", density=1.09)
    if b.hero:
        sleeve.density = 1.32
        _links(sleeve, side)
        sleeve.zone(HIDE, v0=0., v1=.123, h=.0011)
    if b.hero and side > 0:
        # A replaceable friction wrap moves with the shaft in the
        # hollow of the right glove. The braid stands proud of it.
        grip = b.seam(shaft)
        grip.loft(GLOVE, [(-42, 15, 15), (-39, 15.9, 15.9), (-12, 15.3, 15.3),
                          (13, 15.3, 15.3), (37, 15.8, 15.8), (41, 15., 15.)],
                  18, free="v0 v1")
        return
    # The middle of the gripping palm and the shaft turn around the same
    # axis. Keep the glove's friction pad in slight contact when the thumb
    # rolls under a turn of the wrist.
    def pad(p):
        x, y, z = p
        return pair(end, shaft, .16*smooth(x, -32, 3))
    glove = b.seam(end, pad)
    glove.loft(GLOVE, [(-39, 21, 20, -14), (-28, 27, 26, -16), (0, 29, 30, -17),
                       (29, 26, 28, -15), (43, 20, 22, -13)], 12, caps="lh", density=.63)


def hose(b, side):
    top = 10 if side < 0 else 13
    def weight(p):
        x, y, z = p
        if y > -240:
            return pair(top, 0, smooth(y, -112, 62)*.79)
        if y < -669:
            return pair(top+1, top+2, smooth(y, -789, -915))
        return pair(top, top+1, smooth(y, -384, -492))
    leg = b.seam(top, weight)
    # Full sections over the hinges prevent a slit appearing in the mail
    # when a knee bends or the ankle turns above a planted boot.
    mesh = leg.loft(GLOVE, [(-907, 46, 58, 0, -19), (-884, 47, 55, 0, -10),
                            (-861, 46, 48), (-835, 43, 45), (-808, 41, 46),
                            (-760, 42, 43), (-711, 46, 48), (-661, 51, 52, 0, 5),
                            (-602, 56, 61, 0, 9), (-568, 58, 65, 0, 9), (-513, 56, 60, 0, 5),
                            (-478, 56, 55), (-461, 59, 58), (-441, 62, 61), (-418, 62, 62),
                            (-399, 62, 62), (-376, 64, 63), (-344, 67, 68),
                            (-294, 72, 75), (-229, 81, 81), (-168, 85, 89), (-110, 93, 94),
                            (-68, 95, 107), (0, 95, 115), (43, 80, 99)],
                    18, caps="lh", density=.56 if b.hero else .72)
    mesh.zone(CINDER, v0=.55, v1=1., h=.0012)
    mesh.zone(WIRE, v0=.647, v1=.91, h=.002)


def _riding_mail(b):
    # A divided skirt. Each half turns with its own thigh from the return
    # beneath the girdle. The shorter right inner edge clears the tool
    # case when the leg sweeps back, and the longer left opens behind it.
    links = dict(WIRE, pitch=.0112, tint=(157, 159, 161), under=(34, 30, 27),
                 rough=.51, patina=dict(WIRE['patina'], amount=.16))
    for side, bone in ((-1, 10), (1, 13)):
        def weight(p):
            return pair(0, bone, smooth(p[1], 23., -77.))
        skirt = b.seam(0, weight)
        rows = []
        for y, w, d in ((-354, 217, 153), (-349, 218, 154), (-320, 217, 151),
                        (-279, 214, 148), (-224, 209, 146), (-164, 204, 142),
                        (-109, 191, 139), (-48, 181, 135), (24, 158, 111)):
            length = (24-y)/378.
            front = .063+(.655 if side>0 else .412)*smooth(y, 4., -96.)*(1.-smooth(y, -200., -346.))
            rear = .026+.587*smooth(y, -23., -155.) if side>0 else .022
            row = []
            for t in mesh.lin(27):
                u = t if side>0 else 1.-t
                a = front+(pi-front-rear)*u
                bell = length*(.026*sin(14*a+.4*length)+.009*sin(23*a+side))
                x = side*sin(a)*w*(1.+bell)
                z = -cos(a)*(d-17*smooth(y, -236., -88.))*(1.+bell)
                yoke = 73*(1.-u)**9+31*u**7+7*sin(6*a)+4.*sin(13*a+side)
                row.append((x, y+length*yoke, z))
            rows.append(row)
        shell = skirt.sheet(rows, links, flip=True, density=1.48, free="u0 u1 v0")
        shell.zone(HIDE, v0=0., v1=.055, h=.0011)
        stroke(shell, [(0., .028), (1., .028)], 1.35, (144, 105, 75), dash=.0063)
        skirt.sheet(rows, LINING, density=.45)

    # The turned edge of the back panel hangs independently from the
    # lames, closing the split when one knee lifts for a strike.
    def swish(p):
        return pair(0, 72, .24*smooth(p[1], -127., -317.))
    fall = b.seam(0, swish)
    def edge(u, t):
        k = 2*u-1.
        x = 28+(74+23*t)*k
        y = 8-t*(319-36*k*k+7*sin(7*k))
        z = 119+14*t-23*k*k+4*sin(11*k+3*t)+6*t*sin(5*k-t)
        # The walnut edging unravels below the rings. Let two surviving
        # tongues fall on either side of the torn centre.
        tab = smooth(u, .679, .818)*smooth(t, .5, 1.)
        y -= tab*(63+27*sin(79*u)+21*sin(39*u+.3))
        z += 8.*tab
        lap = smooth(x, 30., 108.)*smooth(y, 14., -61.)
        return x-25.*lap, y, z+6.*lap
    across = (0., .095, .188, .286, .396, .509, .597, .676, .74,
              .779, .825, .862, .901, .937, .971, 1.)
    rows = [[edge(u, t) for u in across] for t in (1., .939, .83, .67, .5, .34, .17, 0.)]
    rear = fall.sheet(rows, links, density=1.59, free="u0 u1 v0")
    _links(rear, 0, rear=True)
    rear.zone(HIDE, v0=0., v1=.041, h=.0011)
    stroke(rear, [(0., .022), (1., .022)], 1.15, (144, 105, 75), dash=.0063)
    binding = dict(MADDER, colour=(141, 91, 67), weft=(117, 75, 58), fade=.36)
    rear.zone(binding, u0=rear.us[8], h=.0016)
    for u, v in ((.847, .073), (.815, .109), (.904, .021), (.947, .178), (.778, .067)):
        x, y = rear.xy(u, v)
        rear.mark("scrape", x0=x, y0=y, x1=x-.002, y1=y+.011, width=.0043,
                  colour=(89, 49, 30), under=(48, 29, 21), opacity=.76)
    stroke(rear, [(rear.us[9], .036), (rear.us[9], .972)], 1.37, (172, 117, 77), dash=.0063)
    stroke(rear, [(.953, .062), (.953, .944)], 1.39, (98, 57, 34), depth=-.00043)
    for v in (.18, .324, .475, .627, .776):
        nail(rear, rear.us[10], v, 3.2, (165, 121, 76))
    fall.sheet(rows, LINING, flip=True, density=.44)


def hanging_mail(b, short=False):
    """Fit the split riding skirt or a shorter closed one."""
    if b.hero:
        return _riding_mail(b)
    def weight(p):
        x, y, z = p
        thigh = 10 if x < 0 else 13
        t = smooth(y, 0, -321)*(.74+.26*smooth(abs(x), 0, 48))
        return [(0, 1-t), (thigh, t)]
    skirt = b.seam(0, weight)
    def drape(p, a, t):
        x, y, z = p
        d = ((32.-y)/(383.-extra))**.93
        wave = d*(.029*sin(12*a+t*.9)+.012*sin(18*a-.47)+.008*cos(29*a+1.325))
        vent = abs(cos(a))**22
        return x*(1+wave), y+d*(123*vent+13*cos(3*a)+5*sin(13*a)), z*(1+wave)
    extra = 67 if short else 0
    skirt_rows = [(-351+extra, 220, 159), (-345+extra, 219, 158), (-315+extra, 217, 155),
                  (-276+extra, 214, 150), (-220+extra, 209, 146), (-162+extra, 204, 144),
                  (-105+extra, 191, 142), (-18, 182, 138), (32, 158, 118)]
    outer = skirt.loft(WIRE, skirt_rows, 52, warp=drape, density=1.17, free="v0")
    outer.zone(HIDE, v0=0., v1=.061, h=.0011)
    stroke(outer, [(0., .028), (1., .028)], 1.35, (144, 105, 75), dash=.0063)
    # The inner and outer faces meet on the turned hem.
    rows = [[tuple(t*1000 for t in p) for p in outer.points[j*outer.cols:(j+1)*outer.cols]]
            for j in range(outer.rows)]
    skirt.sheet([[tuple(p[i]-skirt.center[i] for i in range(3)) for p in row] for row in rows],
                LINING, wrap=True, density=.45)
