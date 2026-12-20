"""Lien at the last graft. Retain the likeness and proportions of her wax
portrait. A new plane of pale hardwood rises through the cheek and brow.
"""
from math import cos, sin, pi
from random import Random

from atelier.cut import Form, Y, Z, compose, lin, mix, rx, ry, rz, smooth
from atelier.palette import stroke
from effigies.mould import Mask, bell
from effigies.tallow import LIP
from . import EYES
from .grain import AGED, AMBER, DRY, GOLD, PALE, SILK, VERDIGRIS, grow, welt

HEARTWOOD = dict(SILK, colour=(213, 195, 169), rough=.56, vary=.21, bump=.000117)
SHELL = dict(SILK, colour=(163, 122, 82), rough=.47, vary=.23, bump=.000103)
RIM = dict(AGED, colour=(105, 65, 41), rough=.64, bump=.000084)
SIGHT = dict(AMBER, colour=(224, 146, 49), rough=.16)


class Voice(Mask):
    def __init__(self, base):
        # The same almond sockets, nose length and cheekbone spacing as Lien.
        self.local = base
        self.i = 0
        self.width, self.jaw, self.nose = .984, -.032, 1.016
        self.iris, self.mouth = 31., -66.
        self.skin, self.age, self.opening = HEARTWOOD, 1.17, 18.9

    def depth(self, x, y):
        z = super().depth(x, y)
        age = .27+.73*smooth(-x, 5, 46)
        curl = x+2.7*sin(.061*y+.063*x)+1.62*sin(.14*y-.086*x)
        d = 2.56*bell(curl+35, 1.67)*bell(y+29, 39)
        d += 2.36*bell(curl+52, 1.89)*bell(y-13, 41)
        d += 1.62*bell(curl-46, 1.46)*bell(y+29, 37)
        d += 1.57*bell(curl+12, 1.53)*bell(y-35, 27)
        d -= .431*sin(x*.53+y*.117)*sin(.031*y+.067*x)
        width = self.base(y)[0]
        return z-d*age*smooth(width-abs(x), .0, 12.)

    def skin_patch(self, material, fn, steps, rows, *, inv=False, density=2.42):
        return super().skin_patch(SHELL if material is LIP else material, fn, steps, rows,
                                  inv=inv, density=density)

    def eye(self, side):
        # One eye has grown shut. A narrow amber crescent remains visible.
        front = side==1
        def edges(t):
            dx = (t-.5)*35.
            wave = sin(t*pi)**.84
            x = side*(self.iris+dx)
            centre = (.071*dx+side*1.24)-(2.12 if front else 4.93)*wave
            gap = (8.18 if front else 1.47)*wave
            return x, centre, centre+gap, wave
        def iris(t, v):
            x, lo, hi, w = edges(t)
            return x, mix(lo, hi, v), -.31+w*(7.11+.86*sin(v*pi))
        c = self.skin_patch(SIGHT if front else DRY, iris, 26, 8, inv=side<0, density=2.78)
        for radius, tint in ((10., (66, 39, 19)), (7.5, (227, 135, 44)), (4.4, (39, 29, 18))):
            a, b = c.xy(.448, .438)
            c.mark("blot", x=a, y=b, r=.001*radius, colour=tint, rough=.17, opacity=.97,
                   hard=.78, detail=9)
        a, b = c.xy(.508, .72)
        c.mark("blot", x=a, y=b, r=.00142, colour=(255, 238, 172), hard=.83, detail=7)
        for top in (True, False):
            direction = 1 if top else -1
            def eyelid(t, v):
                x, lo, hi, w = edges(t)
                edge = hi if top else lo
                extent = 2.8+(6.6 if front else 9.4)*w
                lift = (1.01+6.85*w)*(1-v)**.88+1.03*sin(pi*v)-1.23*v**3
                return x+side*(t-.5)*8.71*v, edge+direction*v*extent, lift
            lid = self.skin_patch(HEARTWOOD if top else PALE, eyelid, 25, 7,
                                  inv=side*direction<0, density=2.43)
            stroke(lid, [(0, .071), (1, .071)], 2.12, (84, 44, 21), taper=.009, depth=-.00066)
            if top:
                self.score([(side*(15+2*k), 2.6+10.2*sin(k*pi/16)+k*.144)
                            for k in range(17)], 1.26, .78)
        def brow(t, v):
            x = side*(10.3+44*t)
            f = sin(t*pi)**.56
            y = (16.9+5.6*cos(t*pi)+5.5*sin(t*pi)+side*1.22+
                 (v-.5)*f*(5.2-1.6*t))
            return x, y, -.374+f*(.67+sin(pi*v)*1.51)
        d = self.skin_patch(RIM, brow, 24, 6, inv=side<0)
        for i in range(17):
            t = i/19
            stroke(d, [(t, .019), (t+.079, .84)], 1.11, (72, 41, 20), opacity=.56, taper=.002)

    def furrows(self):
        r = Random(5564)
        head = self.head
        for sign in (-1, 1):
            for i in range(15 if sign<0 else 8):
                x = r.uniform(28, 64)
                y = r.uniform(-67, 46)
                reach = r.uniform(8, 41)
                if x<45 and -18<y+reach<11:
                    y = -29-reach
                pts = [(sign*(x+2.74*sin(t*5+x)+.64*cos(t*18+y)), y+t*reach) for t in lin(11)]
                width = r.uniform(.81, 2.77)
                self.score(pts, width+.87, .28, (135, 87, 46))
                self.score(pts, width, .66, (63, 38, 25))
            for i in range(4):
                x = (18+6*i)*sign
                phase = r.uniform(0, 6.28)
                bottom, span = r.uniform(19, 34), r.uniform(21, 51)
                pts = [(x+2.4*sin(5*t+phase)+.61*sin(17*t+phase), bottom+span*t)
                       for t in lin(9)]
                self.score(pts, 1.13, .37, (85, 54, 31))
        for _ in range(71):
            x, y = r.uniform(-53, 53), r.uniform(-81, 59)
            if abs(x)<33 and -73<y<16:
                continue
            u, v = self.xy(x, y)
            head.mark("blot", x=u, y=v, r=r.uniform(.0018, .0091), run=r.uniform(.8, 2.83),
                      opacity=r.uniform(.19, .57), colour=r.choice([(113, 87, 54), (241, 196, 131),
                      (93, 73, 53)]), rough=.71, hard=.23, detail=146)

    def tear(self):
        f = self.local
        path = []
        for j, t in enumerate(lin(36)):
            y = -5.7-75*t
            x = 33.4+1.64*sin(t*8)+.74*cos(t*17)+.19*sin(t*31)
            w = 1.36+.36*cos(7*t)+2.12*bell(t-.945, .073)
            path.append((*self.point(x, y, -.43), w))
        f.pipe(GOLD, path, n=8, density=1.98)
        f.bead(AMBER, self.point(35.3, -78., .1), (3.3, 4.7, 2.67), 11, 7)
        for i in range(4):
            path = []
            for t in lin(11):
                x = -26-6.94*i+5.1*sin(t*5+i)
                y = 52-74*t+6*i
                p = self.point(x, y, -.7)
                path.append((*p, .08+2.12*sin(t*pi)**.61))
            f.pipe(AGED if i%2 else PALE, path, n=7, density=1.39)
        # One thorn crosses the shut lid. The gilt tie is still intact.
        f.pipe(AGED, [(-71., -38, 17, 7.3), (-53, -16, 48, 4.2), (-32, -2, 75, 3.8),
                      (-28, 23, 85, 2.7), (-38, 38, 82, .61)], n=9, steps=23)
        f.pipe(GOLD, [(-62, -28, 34, 1.6), (-44, -9, 65, 1.1), (-34, 3, 78, 1.5),
                     (-32, 28, 86, 1.3), (-43, 47, 78, .31)], n=6, steps=17)

    def cast_mask(self):
        self.skull()
        self.furrows()
        for side in (-1, 1):
            self.eye(side)
            self.nostril(side)
        self.lips()
        self.tear()


def veil(f):
    # The bark has opened round her features. Each torn edge leads back
    # to the inner grain of the trunk, like the habit in the House of Wax.
    paths = [
        [(-156, -208, -122, 41), (-144, -148, -46, 54), (-109, -117, 21, 34),
         (-79, -64, 51, 28), (-72, 11, 45, 24), (-39, 78, 43, 23), (14, 123, -26, 14), (65, 157, -96, 4)],
        [(-177, -171, -88, 51), (-156, -75, -37, 43), (-126, -2, -18, 42),
         (-67, 84, 6, 37), (18, 129, -11, 27), (121, 202, -73, 21), (147, 272, -117, .84)],
        [(-158, -254, -183, 45), (-157, -185, -91, 52), (-137, -113, -13, 36), (-99, -81, 7, 23),
         (-68, -18, 22, 17), (-53, 31, 54, 13), (-24, 71, 68, 6), (15, 88, 49, .7)],
        [(-143, -179, -119, 33), (-122, -175, -51, 44), (-42, -139, 1, 39), (33, -102, 11, 31),
         (67, -72, 23, 17), (76, -21, 16, 7), (73, 26, 9, .5)],
        [(-16, -118, -64, 49), (67, -96, -39, 33), (81, -34, -10, 28), (91, 22, 13, 22),
         (82, 71, 21, 22), (49, 106, 11, 25), (51, 143, -37, 13), (113, 207, -83, 9)],
        [(-17, 93, -75, 59), (78, 98, -35, 31), (117, 155, -58, 22), (128, 236, -109, 8),
         (176, 289, -141, .42)],
        [(-208, -136, -167, 19), (-191, -51, -53, 47), (-140, 67, -7, 31), (-52, 131, -61, 34),
         (61, 198, -121, 17), (126, 278, -189, 5)],
        [(-161, -216, -158, 36), (-115, -167, -54, 32), (-83, -131, 5, 23), (-61, -85, 45, 16),
         (-63, -38, 37, 8), (-89, -11, 6, 1)],
    ]
    for i, path in enumerate(paths):
        c = grow(f, path, 519+i, mat=(PALE, AGED, SILK, DRY, SILK, AGED, PALE, SILK)[i],
                 n=16, steps=29, twist=.63, density=.98, grain=1.55, caps="lh")
        welt(f, c, 721+i, 6, max_radius=5.1)
    # Dark pith below the jaw, tapering into a single live streak of gold.
    paths = [
        [(-108, -204, -85, 27), (-69, -166, -19, 36), (-32, -133, 7, 30), (-8, -92, 13, 32), (-2, -52, 11, 29)],
        [(-147, -256, -133, 19), (-126, -223, -46, 23), (-106, -181, 22, 19), (-42, -156, 36, 14),
         (-14, -132, 41, 7), (10, -91, 41, 1)],
    ]
    for i, p in enumerate(paths):
        grow(f, p, 691+i, n=14, steps=18, mat=AGED if i else DRY)
    f.pipe(GOLD, [(-159, -252, -113), (-118, -218, -24), (-95, -179, 36), (-46, -164, 45),
                 (-7, -132, 38), (11, -104, 33)], r=2.3, n=7, steps=22)
    # Narrow roots splay above the forehead, some half replaced by brass.
    for side in (-1, 1):
        for i in range(4):
            seq = [(side*(41+4*i), 67, 25-8*i, 1.1),
                   (side*(63+7*i), 96, 19-9*i, 3.2+i*.45),
                   (side*(93+11*i), 153+7*i, -14-7*i, 3.1),
                   (side*(146+5*i), 193+11*i, -53-8*i, 1.21),
                   (side*(173+7*i), 251+13*i, -98-i*11, .0)]
            f.pipe(GOLD if i==1 else AGED, seq, n=6, steps=17)


def singer(k):
    basis = compose(ry(.329), compose(rx(.207), rz(.134)))
    mask = k.form("lien", 2, 1)
    local = Form(mask.part, EYES, basis, scale=1.56)
    face = Voice(local)
    face.cast_mask()
    crown(face)
    growth = k.form("cowl", 2, 1)
    veil(Form(growth.part, EYES, basis, scale=1.56))


def crown(mask):
    f = mask.local
    locks = [
        [(-97, -62, 21, 5), (-92, -13, 28, 12), (-81, 23, 36, 13), (-47, 57, 59, 12),
         (-18, 74, 66, 8), (2, 90, 54, 5), (21, 102, 19, 1)],
        [(-74, 6, 33, 7), (-53, 38, 61, 8), (-34, 69, 67, 10), (4, 84, 59, 9),
         (31, 108, 23, 7), (46, 116, -8, 3)],
        [(81, -21, 23, 4), (73, 24, 36, 11), (56, 48, 57, 13), (43, 69, 59, 11),
         (8, 86, 51, 9), (-42, 105, 24, 10), (-81, 96, -18, 4)],
        [(66, -46, 35, 3), (76, -5, 29, 7), (66, 28, 54, 10), (47, 53, 71, 9),
         (21, 72, 61, 6), (-21, 92, 42, 1)],
        [(48, 35, 68, .4), (24, 68, 67, 5), (18, 87, 51, 8), (27, 108, 22, 10),
         (76, 165, -73, 5)],
    ]
    for i, path in enumerate(locks):
        grow(f, path, 5134+i, n=11, steps=18, mat=SILK if i%2 else AGED,
             grain=1.35, crag=.69, density=1.19, caps="lh")
    # Laid across the grain, a band of sewing holes and a single broken wire.
    for side in (-1, 1):
        wire = []
        for j, t in enumerate(lin(25)):
            x = side*mix(7, 74, t)
            y = 55+6*sin(5*t)-19*t*t+side*2
            distance = 1.8-12*smooth(t, .69, .97)
            p = mask.point(x, y, distance)
            wire.append((*p, 1.44+.27*cos(j*pi)))
            if j%4==0 and 0<j<21:
                f.bead(VERDIGRIS, p, (2.3, 2.1, 2.), n=7, steps=4)
        f.pipe(GOLD, wire, n=6, guide=Y, density=1.09)
    p = mask.point(0, 55, .99)
    g = f.turn(p, rx(-.16))
    g.pipe(GOLD, [(-8, 1, 1), (-6, 7, 1), (0, 14, 1), (6, 7, 1), (8, 1, 1), (0, -11, 1)],
           r=1.38, n=6, guide=Z, loop=True)
    g.bead(AMBER, (0, 1, 1), (4.5, 6.9, 3.8), n=10, steps=6)
