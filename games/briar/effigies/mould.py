"""Three individual death masks. The relief is cut into a continuous head.
Lids, nostrils, lips, teeth and the tear ducts follow that same surface.
"""
from bisect import bisect_right
from math import asin, cos, exp, pi, sin, sqrt
from random import Random

from atelier.cut import compose, curve, lin, locus, mesh, mix, rx, ry, smooth
from .tallow import (AGED, CREAM, CRUST, DARK, HONEY, LIP, OCHRE, SKIN, SUNK, TALLOW, THICK, aged,
                     icicle, run, wax)


def bell(x, r):
    q = x/r
    return exp(-q*q)


def lookup(axis, uv, p):
    i = max(0, min(len(axis)-2, bisect_right(axis, p)-1))
    return mix(uv[i], uv[i+1], mesh.clamp((p-axis[i])/(axis[i+1]-axis[i])))


# Height from the line of sight, half width, anterior and posterior depth.
SECTION = (
    (-124, 0, 52, 52), (-120, 19, 71, 20), (-112, 31, 82, 6), (-104, 39, 84, -15),
    (-92, 48, 82, -41), (-76, 57, 84, -62), (-64, 62, 86, -73),
    (-49, 67, 85, -82), (-25, 74, 87, -92), (-10, 76, 86, -96),
    (1, 76, 86, -98), (17, 77, 89, -99), (34, 78, 88, -100),
    (54, 75.5, 82, -96), (77, 66, 66, -86), (95, 50, 44, -68),
    (105, 32, 24, -45), (111, 0, -8, -8),
)
BRIDGE = ((-51, 0, 5), (-46, 7, 6), (-41, 22, 9.1), (-37, 29, 10.1), (-31, 27, 9.3),
          (-18, 19, 7.9), (-1, 11, 6.4), (13, 5.2, 8.6), (26, 0, 10))


class Mask:
    def __init__(self, cast):
        self.cast, self.i = cast, cast.index
        self.local = cast.wax.turn(cast.guest.eyes, cast.guest.basis)
        self.width = (.984, 1.008, 1.031)[self.i]
        self.jaw = (-.032, .134, .035)[self.i]
        self.nose = (1.016, .89, 1.081)[self.i]
        self.age = (.98, .36, 1.22)[self.i]
        self.skin = (SKIN, CREAM, TALLOW)[self.i]
        self.mouth = (-66, -64, -68)[self.i]
        self.iris = (31, 29, 33)[self.i]
        self.opening = (13.7, 1.8, 4.77)[self.i]

    def base(self, y):
        w, f, b = curve(SECTION, y)
        jaw = smooth(y, -38, -93)
        return w*self.width*(1+self.jaw*jaw), f, b

    def depth(self, x, y):
        """Front plane for a given section, including the cuts of the malar
        bone, the nasal spine and the shallow channels beside the mouth.
        """
        w, f, b = self.base(y)
        if w < .01:
            return f
        q = mesh.clamp(abs(x)/w)
        front = sqrt(max(0, 1-q**2.31))
        z = (f+b)*.5+(f-b)*front*.5
        a, sign = abs(x), 1 if x >= 0 else -1
        e = a-self.iris
        crease = y-sign*1.6
        # The eye sits beneath the brow, behind its bony rim.
        z -= (10.4+3.1*self.age)*bell(e, 18)*bell(crease, 12.6)
        z -= 3.8*bell(e+8, 10)*bell(crease+3, 10)
        z += 5.3*bell(e, 22.7)*bell(crease-16+e*.07, 7.7)
        z += 3.8*bell(a, 8)*bell(y-13, 9)
        z -= self.age*1.8*bell(a-4.9-y*.085, 1.86)*bell(y-18, 13)
        z += (3.4+2.6*self.age)*bell(e-9, 15)*bell(y+21-e*.22, 12)
        z -= (3.3+4*self.age)*bell(a-47, 17)*bell(y+51-e*.26, 19)
        z -= 3.1*bell(a-65, 12)*bell(y-12, 27)
        # Nose tip and alar folds, slightly off centre.
        height, radius = curve(BRIDGE, y)
        axis = x-(.6+self.i*.31)*sin(.049*y)
        z += self.nose*height*bell(axis, radius)
        z += 12.2*bell(abs(axis)-10.7, 5.1)*bell(y+39.7, 6.18)
        z -= 2.8*bell(abs(axis)-15.3, 2.1)*bell(y+42.2, 5.7)
        z -= 3.1*bell(abs(axis)-8.81, 3)*bell(y+43.5, 1.78)
        # Nasolabial ridge, philtrum and contracted chin.
        seam = 16.8-(y+43)*.38
        z -= (1.4+self.age*2.7)*bell(a-seam, 2.64)*bell(y+57, 18)
        z += (1.62+self.age)*bell(a-seam-5.3, 4)*bell(y+56, 16)
        z += 2.5*bell(a-4.1, 3.1)*bell(y+54, 9)
        z += 4.1*bell(a, 22)*bell(y+65, 22)
        z -= (4+self.age)*bell(a-24, 4.9)*bell(y-self.mouth-1, 7)
        z -= 3*bell(a, 14)*bell(y-self.mouth+17.1, 5)
        z += 3.5*bell(a, 15)*bell(y+102, 9)
        z += .9*sign*bell(a-23, 12)*bell(y+2, 34)
        z += .51*sin(.119*x+.06*y)*sin(.108*y+.026*x)*self.age
        return mix((f+b)*.5, z, 1-smooth(q, .934, 1))

    def point(self, x, y, d=0):
        return x, y, self.depth(x, y)+d

    def skull(self):
        positive = locus(0, .76, 27)+locus(.76, 1.51, 11)[1:]+locus(1.51, pi, 12)[1:]
        self.arcs = [-a for a in positive[1:][::-1]]+positive
        self.levels = (locus(-124, -91, 10)+locus(-91, -49, 19)[1:]+locus(-49, -30, 14)[1:]+
                       locus(-30, 27, 25)[1:]+locus(27, 71, 11)[1:]+locus(71, 111, 10)[1:])
        rows = []
        for y in self.levels:
            w, f, b = self.base(y)
            p = []
            for a in self.arcs:
                x = w*sin(a)
                z = self.depth(x, y) if cos(a) > 0 else .5*(f+b+(f-b)*cos(a))
                p.append((x, y, z))
            rows.append(p)
        head = self.local.sheet(rows, self.skin, wrap=True, density=3.12)
        self.head = aged(head, 244+self.i, density=2.1, strength=.78)
        # Hand-tinted masses warm the sockets and the underside of the nose.
        for side in (-1, 1):
            for x, y, r, tint, fall, opacity in [
                (31, 3, 25, (85, 43, 21), .78, .45),
                (26, -11, 12, (118, 66, 25), .84, .26),
                (54, -3, 14, (161, 98, 49), 1.56, .28),
                (45, -41, 18, (173, 101, 46), 1.22, .21),
                (21, -69, 13, (125, 62, 34), .86, .32),
                (14, -41, 7, (103, 53, 26), .81, .47),
                (7, -47, 13, (82, 44, 21), .39, .46),
            ]:
                u, v = self.xy(side*x, y)
                head.mark("blot", x=u, y=v, r=r*.001, colour=tint, hard=.12,
                          detail=61, run=fall, opacity=opacity)
        # Lines at the nostrils, dry lower lip and temples form a fine network
        # in the normal map instead of superimposed tubes.
        r = Random(37844+self.i)
        for side in (-1, 1):
            for k in range(5):
                self.score([(side*(45+3*q), (q*.98+1.6)*(k-2)-.075*q*q) for q in range(6)],
                           .58, .36*self.age)
            self.score([(side*(15+4*sin(q*.51)+1.85*q), -38-4.12*q) for q in range(10)],
                       1.16, .37*self.age)
            for k in range(3 if self.i!=1 else 1):
                self.score([(side*(11+3.27*q), -8-k*2.7-(8.4+.98*k)*sin(pi*q/13)+r.uniform(-.45, .45))
                            for q in range(k, 12-k)], .61, self.age*(.39-.09*k))
                self.score([(side*(5+q*.5+k*3), 9+q*3+sin(q)) for q in range(8)],
                           .81, .39*self.age)
        for k in range(3):
            self.score([(x, 25+9*k+1.7*cos(.13*x-.48*k)+r.uniform(-.45, .45))
                        for x in range(-39+4*k, 44-3*k, 3)], .78, .34*self.age)
        for _ in range(83):
            x, y = r.uniform(-49, 49), r.uniform(-58, 44)
            u, v = self.xy(x, y)
            head.mark("dent", x=u, y=v, r=r.uniform(.00061, .00174), depth=r.uniform(.00011, .00037))

    def xy(self, x, y):
        w, _, _ = self.base(y)
        a = asin(max(-1, min(1, x/w)))
        return self.head.xy(lookup(self.arcs, self.head.us, a), lookup(self.levels, self.head.vs, y))

    def score(self, points, width, opacity, colour=(103, 56, 24)):
        run(self.head, [self.xy(x, y) for x, y in points], width*.001, colour, opacity=opacity,
            shade=opacity*.64, depth=-.00061*opacity, rough=.54, taper=.006)

    def skin_patch(self, material, fn, steps, rows, *, inv=False, density=2.42):
        return self.local.sheet([[self.point(*fn(u, v)) for u in locus(.0015, .9985, steps)] for v in lin(rows)],
                                material, flip=inv, density=density)

    def lid(self, side):
        local = self.local
        opened = (1, .075, .43)[self.i]
        blink = opened*(.9 if side==1 else 1.09)
        def aperture(t):
            dx = (t-.5)*33.6
            wave = sin(t*pi)**.77
            x = side*(self.iris+dx)
            lower = -1.6+side*1.55+.079*dx-(3.2*blink+1.08)*wave
            gap = wave*(8.54*blink+.52)
            return x, lower, lower+gap, wave
        def eye(t, v):
            x, lo, hi, a = aperture(t)
            return x, mix(lo, hi, v), 1.3+a*5.7+.51*a*sin(v*pi)
        inner = self.skin_patch(wax((132, 87, 47), .24) if self.i!=1 else SUNK,
                                eye, 21, 7, inv=side<0)
        if self.i!=1:
            # Broken amber bead set well back between the wax lids.
            for radius, colour in [(5.9, (75, 43, 21)), (5.0, (118, 65, 18)), (2.84, (28, 16, 9))]:
                u, v = inner.xy(.47, .64)
                inner.mark("blot", x=u, y=v, r=radius*.001, detail=8, hard=.81,
                           colour=colour, rough=.17, opacity=.97)
            u, v = inner.xy(.409 if side>0 else .531, .76)
            inner.mark("blot", x=u, y=v, r=.0011, colour=(255, 230, 160), hard=.71, detail=9)
        for top in [False, True]:
            sign = 1 if top else -1
            def lid_point(t, v):
                x, lo, hi, b = aperture(t)
                edge = hi if top else lo
                extent = (2.46+7.16*b) if top else (2.27+6.3*b)
                lift = (2.2+5.22*b)*(1-v)**.88+1.2*sin(pi*v)-1.31*v**3
                return x+side*(t-.5)*9*v, edge+v*sign*extent, lift
            lid = self.skin_patch(self.skin if top else AGED, lid_point, 19, 6, inv=side*sign<0)
            run(lid, [lid.xy(t, .11) for t in (0, 1)], .00135, (105, 51, 25), opacity=.73, taper=.004)
            if top:
                self.score([(side*(13+2.31*k), 3+9*sin(k*pi/17)+k*.13) for k in range(17)],
                           1.1, .79)
        def brow(t, v):
            x = side*(10.3+46*t)
            f = sin(t*pi)**.48
            y = (15.8+(4.5-2*self.i)*cos(t*pi)+5.5*sin(t*pi)+side*1.27+
                 (v-.5)*f*(5.2-1.6*t))
            return x, y, .41+f*sin(pi*v)*1.33
        patch = self.skin_patch(AGED, brow, 22, 5, inv=side<0)
        for i in range(14):
            run(patch, [patch.xy(i/16, .02), patch.xy((i+2)/16, .88)], .00072, (104, 65, 30),
                depth=-.0001, opacity=.45, taper=.0015)

    def nostril(self, side):
        def rim(t, v):
            x = side*(4.81+t*9.15)
            y = -44.86+1.95*t+sin(t*pi)*(v*3.02-1.09)
            return x, y, .59+sin(t*pi)*.47
        self.skin_patch(CRUST, rim, 13, 5, inv=side<0)
        self.score([(side*(12+4.4*sin(t*3.24)), -45.4+t*10.6) for t in lin(12)], .92, .76)

    def lips(self):
        width = (23.3, 25.8, 22.6)[self.i]
        def mouth(t):
            q = t*2-1
            weight = sin(t*pi)**.75
            x = q*width
            y = self.mouth+q*(1.37-self.i*.31)-(3.1+self.age)*q*q
            low = y-self.opening*weight*.54
            high = y+self.opening*weight*.46+.63*weight*sin(q*9)
            return x, low, high, weight
        def opening(t, v):
            x, lo, hi, a = mouth(t)
            return x, mix(lo, hi, v), .75+1.85*a
        self.skin_patch(SUNK, opening, 23, 6)
        if self.i == 0:
            # The faint upper arc keeps her mouth on a sustained vowel.
            def teeth(t, v):
                x, lo, hi, a = mouth(.26+.48*t)
                return x, hi-(1-v)*2.46*a, 1.22+2.29*a
            edge = self.skin_patch(DARK, teeth, 17, 3)
            for t in [.14, .31, .49, .69, .85]:
                run(edge, [edge.xy(t, 0), edge.xy(t, 1)], .00065, (80, 44, 24), depth=-.0004)
        for upper in [False, True]:
            d = 1 if upper else -1
            def border(t, v):
                x, lo, hi, a = mouth(t)
                extent = (5.7+2.68*bell(abs(x)-6, 4.2)) if upper else (8.5+1.6*bell(x, 8.5))
                y = (hi if upper else lo)+d*v*(a*extent+.6)
                lift = (.93+3.45*a)*(1-v)+a*4.5*sin(pi*v)-.67*v**4
                return x+(t-.5)*2*v, y, lift
            lip = self.skin_patch(LIP, border, 24, 7, inv=not upper)
            run(lip, [lip.xy(0, 0), lip.xy(1, 0)], .00156, (103, 46, 25), opacity=.7)
            for t in range(1, 12):
                run(lip, [lip.xy(t/12, 0), lip.xy(t/12-.025, .78)], .00061, (95, 51, 22),
                    opacity=.18, depth=-.000093, taper=.003)

    def ear(self, side):
        f = self.local.turn((side*73, -13, -2), compose(ry(side*1.22), rx(-.09)))
        if self.i == 1:
            # A gouge left by the wire. Hits the front silhouette on both sides.
            f.bead(AGED, (0, 0, -1), (12, 29, 6), 13, 9)
            f.bead(OCHRE, (0, 0, .8), (9.1, 26, 4.85), 11, 8)
            for i in range(4):
                f.pipe(THICK, [(-7, 14-i*9, 3, 1), (2, 18-i*9, 5.6, 2.5),
                               (8, 20-i*9, 3, .6)], n=6)
            icicle(f, (-2, -14, 3.8), 38, 4, lean=(1, 3), mat=HONEY)
        else:
            f.bead(AGED, (0, 0, 0), (12, 30, 8), 13, 8)
            f.pipe(TALLOW, [(5, -24, 2, 2), (10, -10, 5, 4), (11, 14, 5, 4), (4, 25, 5, 4),
                            (-7, 21, 5, 3), (-9, 6, 6, 2)], n=6, steps=14)
            f.bead(CRUST, (0, -3, 6.3), (6.1, 9.3, 2.1), 8, 6)

    def cast_mask(self):
        self.skull()
        for side in [-1, 1]:
            self.lid(side)
            self.nostril(side)
            self.ear(side)
        self.lips()
        side = -self.cast.guest.side
        points = []
        for i, t in enumerate(lin(12)):
            y = mix(-61, -4, t)
            x = side*(36+1.21*sin(7*t))
            w = (0, 2.2, 2.6, 1.7, 1.23, 1.08, 1.06, 1.76, 1.44, 1.54, 2.42, 3.25)[i]
            points.append((*self.point(x, y, -.47), w))
        self.local.pipe(HONEY, points, n=7, density=1.59)
        jaw = self.point(side*16, -115, -2)
        icicle(self.local, jaw, (34, 22, 47)[self.i], 4.2, mat=SKIN)
        if self.i==2:
            icicle(self.local, self.point(6, -118, -3), 26, 5.6, mat=SKIN)


def face(cast):
    Mask(cast).cast_mask()
