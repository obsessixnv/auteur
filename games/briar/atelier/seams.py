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


def _links(c, side, *, span=(.34, .786), edge=1., pitch=.0091, heavy=False):
    # Foreshorten alternate rows of rings towards the body. The backs
    # stay blackened, with a steel glint on the forward part of each link.
    rng = Random(3783+side)
    low, high = span
    start, stop = low*c.h, high*c.h
    c.zone(dict(name="plain", colour=(31, 24, 21), vary=.42, rough=.83),
           v0=low, v1=high, u1=edge)
    cols = round(c.w/pitch)
    pitch = c.w/cols
    step = pitch*.61
    # The heavier rings hang open when the skirt is drawn over the leg.
    # Roll a narrow glint along their forward shoulders.
    back_wire, face_wire = (.00203, .00219) if heavy else (.00167, .00172)
    low_grey, high_grey = (147, 177) if heavy else (118, 144)
    shapes = [(sin(k*pi/6), cos(k*pi/6)) for k in range(13)]
    for j in range(round((stop-start)/step)+1):
        turn = -1 if j % 2 else 1
        for i in range(cols+1):
            t = (i+.5*(j % 2))/cols
            if t > edge-(0. if c.wrap else .5/cols):
                continue
            x = t*c.w
            y = start+step*j+.00115*sin(8*pi*t+.3*j)+.00092*cos(12*pi*t-.11*j)
            radius = .445*pitch
            angle = .29*turn+.097*cos(10*pi*t-.387*j)
            slope = 1.+.21*sin(j*.41+i*.513)
            path = [(x+radius*(a-angle*b), y+radius*.823*b) for a, b in shapes]
            back, front = (path[:7], path[6:]) if turn > 0 else (path[6:], path[:7])
            c.mark("line", pts=back, width=back_wire, depth=.00065, colour=(94, 89, 84),
                   opacity=.91, rough=.55, metal=.75, round=True)
            grey = round(rng.uniform(low_grey, high_grey)*slope)
            c.mark("line", pts=front, width=face_wire, depth=.00085,
                   colour=(grey, grey+1, grey+3),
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
        if b.regent and side>0 and z<0:
            # Taper the mail inside Avel's pressed right shoulder cap.
            z *= 1.-.594*smooth(y, -91., 16.)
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
    first = len(leg.part.verts)
    mesh = leg.loft(GLOVE, [(-907, 46, 58, 0, -19), (-884, 47, 55, 0, -10),
                            (-861, 46, 48), (-835, 43, 45), (-808, 41, 46),
                            (-760, 42, 43), (-711, 46, 48), (-661, 51, 52, 0, 5),
                            (-602, 56, 61, 0, 9), (-568, 58, 65, 0, 9), (-513, 56, 60, 0, 5),
                            (-478, 56, 55), (-461, 59, 58), (-441, 62, 61), (-418, 62, 62),
                            (-399, 62, 62), (-376, 64, 63), (-344, 67, 68),
                            (-294, 72, 75), (-229, 81, 81), (-168, 85, 89), (-110, 93, 94),
                            (-68, 95, 107), (0, 95, 115), (43, 80, 99)],
                    18, caps="lh", density=.95 if b.hero else .72)
    # The steel greave covers the lower leg. Compress the hidden
    # part of its chart, assigning the spare pixels to the hose above.
    # Preserve the continuous knee surface and all of its weights.
    knee = mesh.vs[14]
    height = 1.-.678*knee
    def raised(v):
        return (v-.678*min(knee, v))/height if b.hero else v
    if b.hero:
        mesh.h *= height
        mesh.vs = [raised(v) for v in mesh.vs]
        for j in range(first, first+mesh.rows*mesh.cols):
            p, normal, panel, u, v, weights = leg.part.verts[j]
            leg.part.verts[j] = p, normal, panel, u, raised(v), weights
    mesh.zone(CINDER, v0=raised(.55), v1=1., h=.0012)
    mesh.zone(WIRE, v0=raised(.647), v1=raised(.91), h=.002)
    if b.hero:
        _links(mesh, side, span=(raised(.647), raised(.91)), pitch=.0123, heavy=True)
        # Bind the long seam of the wool hose under the mail with a
        # strip of oiled leather sewn down both edges.
        at = .061 if side > 0 else .939
        mesh.zone(HIDE, u0=at-.021, u1=at+.021, v0=raised(.582), v1=raised(.91), h=.0013)
        for u in (at-.011, at+.011):
            stroke(mesh, [(u, raised(.584)), (u, raised(.901))], 1.75, (159, 119, 87),
                   dash=.0075, proud=.0006, rough=.71)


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
            for t in mesh.lin(19):
                u = t if side>0 else 1.-t
                a = front+(pi-front-rear)*u
                bell = length*(.026*sin(14*a+.4*length)+.009*sin(23*a+side))
                x = side*sin(a)*w*(1.+bell)
                z = -cos(a)*(d-17*smooth(y, -236., -88.))*(1.+bell)
                yoke = 73*(1.-u)**9+31*u**7+7*sin(6*a)+4.*sin(13*a+side)
                # Scallop the back of each skirt for the rising shin.
                # Pull the cut under the lames but above the knee strap.
                lift = smooth(abs(x), 15., 86.)*(1.-smooth(abs(x), 152., 247.))
                yoke += (186 if side < 0 else 116)*lift*smooth(z, -6., 122.)
                arch = smooth(abs(x), 94., 164.)*smooth(z, 23., 88.)*lift
                z -= 17*arch
                x -= side*16*arch
                take = smooth(y, 8., -102.)*(1.-smooth(y+length*yoke, -274., -341.))
                x -= side*15.3*smooth(abs(x), 158., 215.)*take
                row.append((x, y+length*yoke, z))
            rows.append(row)
        shell = skirt.sheet(rows, links, flip=True, density=1.48, free="u0 u1 v0")
        _links(shell, side, span=(.061, .97), pitch=.0116, heavy=True)
        shell.zone(HIDE, v0=0., v1=.055, h=.0011)
        stroke(shell, [(0., .028), (1., .028)], 1.35, (144, 105, 75), dash=.0063)
        skirt.sheet(rows, LINING, density=.45)

    _vent(b, links)
    _knee_fringe(b)


def _weather(chart, seed, edge=0.):
    # The points that brush against the knee bleach to buff. Broken
    # fibres and old grease collect beside the surviving line of stitching.
    rng = Random(seed)
    for k in range(34):
        u, v = rng.uniform(edge, 1.), rng.random()**2*.72
        x, y = chart.xy(u, v)
        chart.mark("scrape", x0=x, y0=y, x1=x+rng.uniform(-.003, .003),
                   y1=y+rng.uniform(.004, .028), width=rng.uniform(.0018, .0057),
                   colour=rng.choice(((192, 138, 88), (115, 76, 53), (209, 157, 111))),
                   under=(77, 42, 21), deep=.17, rough=.71, opacity=.82)
        if k%4 == 2:
            chart.mark("blot", x=x, y=y, r=.007, run=1.6, detail=127,
                       colour=(49, 28, 19), opacity=.53, rough=.75)
    for u in (edge+.091*(1-edge), .911):
        stroke(chart, [(u, .112), (u, .977)], 3.35, (55, 24, 21), depth=-.00072,
               rough=.75, opacity=.65, taper=.011)
        stroke(chart, [(u, .158), (u, .942)], 1.57, (202, 152, 100),
               dash=.0068, proud=.00032)


def _split(part, first, chart, slots):
    # Remove matching pairs of cells on the skin and its lining. Rub
    # a bright, broken edge along the exposed thickness of the hide.
    removed = set()
    for col, row in slots:
        a, b = chart.us[col:col+2]
        low, high = chart.vs[row:row+2]
        removed.add((a, low))
        for u in (a, b):
            stroke(chart, [(u, low), (u, high)], 2.45, (186, 126, 79),
                   rough=.82, depth=-.00048, opacity=.77)

    def keep(tri):
        points = [part.verts[k] for k in tri]
        return (min(p[3] for p in points), min(p[4] for p in points)) not in removed

    part.tris[first:] = [tri for tri in part.tris[first:] if keep(tri)]


def _vent(b, links):
    # Stop this first, narrow tongue above the knee joint. It should
    # hang under the purse when the red skirt blows out to the left.
    def carry(p):
        return pair(0, 72, .222*smooth(p[1], -118., -321.))

    def cut(i, t):
        u = i/9.
        k = 2*u-1.
        length = (286, 303, 309, 317, 334, 326, 350, 326, 308, 337)[i]
        y = 5-289*t-(length-289)*t*t
        tuck = smooth(y, -31., -157.)
        x = 7+27*k-(23+8*k)*tuck+(11*k-6)*smooth(y, -252., -341.)
        z = 98+46*smooth(y, -68., -210.)+33*smooth(y, -204., -306.)
        z += 7*smooth(u, .297, .444)+3*sin(7*k+3*t)+3*t*sin(5*k-t)
        return x, y, z

    coat = b.seam(0, carry)
    rows = [[cut(k, t) for k in range(10)]
            for t in (1., .967, .901, .827, .706, .56, .42, .28, .14, 0.)]
    first = len(coat.part.tris)
    rear = coat.sheet(rows, links, density=1.72, free="u0 u1 v0")
    coat.sheet(rows, LINING, flip=True, density=.44)
    _links(rear, 0, span=(.061, .97), edge=rear.us[3], pitch=.0116, heavy=True)
    rear.zone(HIDE, v0=0., v1=.041, h=.0011)
    stroke(rear, [(0., .022), (rear.us[3], .022)], 1.15, (144, 105, 75), dash=.0063)
    bark = dict(HIDE, colour=(148, 77, 50), raw=(185, 132, 85), wear=.72,
                crease=.82, rough=.62)
    rear.zone(bark, u0=rear.us[3], h=.0016)
    _weather(rear, 3113, rear.us[3])
    _split(coat.part, first, rear, ((5, 0), (7, 0), (7, 1), (4, 3)))
    for v in (.235, .446, .668, .837):
        nail(rear, rear.us[5], v, 3.42, (184, 141, 88))
    for v in (.337, .556, .745):
        x, y = rear.xy(rear.us[5], v)
        rear.mark("hole", x=x, y=y, r=.0032, sy=1.27, rim=(173, 129, 78))


def _knee_fringe(b):
    # This ragged return is stitched under the outer right lame. Only
    # its tips bend with the greave when the heel comes up behind.
    def carry(p):
        return pair(13, 14, .09*smooth(p[1], -299., -408.))

    def point(k, j):
        u = k/10.
        length = (407, 418, 390, 433, 401, 414, 438, 386, 407, 420, 392)[k]
        y, left, right, d, e = ((-length, 217, 229, 102, 79), (-368, 217, 229, 102, 79),
                                (-344, 209, 220, 92, 75), (-325, 198, 210, 85, 78),
                                (-306, 187, 197, 89, 83), (-290, 173, 189, 92, 88),
                                (-255, 158, 177, 108, 91))[j]
        x = left+(right-left)*u
        z = d+(e-d)*u + (2*sin(14*u+max(1, j)*.13)+1.4*cos(21*u))*(1.-max(1, j)/6)
        return x, y, z

    skirt = b.seam(0, carry)
    rows = [[point(k, j) for k in range(11)] for j in range(7)]
    hide = dict(HIDE, colour=(120, 83, 64), raw=(170, 114, 80), wear=.72,
                crease=.87, rough=.61)
    first = len(skirt.part.tris)
    bark = skirt.sheet(rows, hide, density=1.44, free="u0 u1 v0")
    skirt.sheet(rows, LINING, flip=True, density=.45)
    _weather(bark, 6089)
    _split(skirt.part, first, bark, ((2, 0), (5, 0), (8, 0)))


def riding_vent(b, train, panel):
    """Sew the second, torn layer along the right seam of the red train."""
    def carry(p):
        # Share the seam's exact weights. The outer edge lifts a little
        # sooner to spread the bend along the full depth of the gusset.
        (_, stay), (inside, a), (outside, c) = train.skin(p)
        turn = (stay-.15)*smooth(p[0], 5., 110.)
        return [(0, stay-turn*(1.-stay)), (inside, a*(1.+turn)), (outside, c*(1.+turn))]

    # Each row follows a point already cut in the train. Leave room
    # between the purse and the plate that passes below it at full flex.
    coat = b.seam(0, carry)
    widths = (116, 110, 117, 129, 136, 132, 127, 122, 114, 91, 63, 39, 18, 19, 17)
    flare = (68, 75, 66, 60, 55, 53, 47, 45, 49, 67, 87, 67, 73, 52, 24)

    def cut(j, k):
        u = (0., .131, .27, .39, .535, .673, .781, .908, 1.)[k]
        x, y, z = coat.place(panel, .984, panel.vs[j+4])[0]
        hem = (1.-smooth(j, 0., 5.))*(0, -8, 11, 0, 14, 6, 14, 4, 9)[k]
        x += widths[j]*u + 2*u*sin(8*u+.3*j) + 18*smooth(j, 4., 0.)*(1.-u)
        z -= 6.1+8*u
        z += 13*smooth(j, 13., 7.)*sin(11*u+.12*j)*u
        roll = smooth(j, 9., 12.)
        x += 6.4*roll
        z += flare[j]*smooth(u, .201-.30*roll, .821-.43*roll)
        y += hem + 4*u*sin(.8*j)
        return x, y, z

    rows = [[cut(j, k) for k in range(9)] for j in range(15)]
    hide = dict(HIDE, colour=(120, 78, 60), raw=(159, 119, 89), wear=.68,
                crease=.86, rough=.62)
    first = len(coat.part.tris)
    grain = coat.sheet(rows, hide, density=1.69, free="u0 u1 v0")
    coat.sheet(rows, LINING, flip=True, density=.53)
    _links(grain, 1, span=(.082, .954), edge=grain.us[4], pitch=.0116, heavy=True)
    grain.zone(hide, u0=grain.us[4], h=.0013)
    _weather(grain, 921, grain.us[4])
    tears = ((1, 0), (1, 1), (3, 0), (4, 0), (4, 1), (6, 0), (6, 1), (6, 2), (0, 3), (7, 4))
    _split(coat.part, first, grain, tears)
    for v in (.211, .424, .719):
        x, y = grain.xy(.734, v)
        grain.mark("hole", x=x, y=y, r=.0029, rim=(152, 123, 92))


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
