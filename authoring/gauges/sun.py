"""A seven-spoke wheel in a worn brass mount. All dimensions in screen units."""

from math import cos, sin, tau
from random import Random

from .plate import Plate, SAMPLES, mix, ramp


INK = (11, 12, 17, 255)
SILVER = (255, 242, 207, 255)
PLUM = (44, 27, 24, 255)
WELL = (33, 24, 28, 255)
LIFE = (35, 13, 5.5)
BREATH = (35, 22, 3.5)
BOSS = (23, 8, 3.5)
HUB = (19, 20)


def enamel(length, height, colour):
    """The native fill clips this plate, leaving the grain and reflection fixed."""
    plate = Plate(length, height)
    rng = Random(458)
    glaze = ramp(mix(colour, PLUM, .36), mix(colour, SILVER, .55), mix(colour, SILVER, .12),
                 colour, colour, mix(colour, INK, .28), mix(colour, PLUM, .52),
                 mix(colour, PLUM, .57), colour)
    for j, row in enumerate(plate.rows):
        tint = glaze((j+.5)/(height*SAMPLES))
        for i in range(len(row)):
            grain = rng.uniform(-.11, .11)+.04*sin(.024*i+.12*j)
            row[i] = mix(tint, SILVER if grain > 0 else INK, abs(grain))
    return plate


class Brass:
    def __init__(self, base):
        self.dark = mix(base, PLUM, .62)
        self.rim = mix(base, SILVER, .52)
        self.base = base
        self.edge = ramp(self.rim, base, self.dark, self.rim, base, self.dark, self.rim)

    def pin(self, p, x, y, size):
        p.disc(INK, x, y, size+.34)
        p.disc(self.dark, x, y, size)
        p.disc(self.base, x-.08*size, y-.15*size, .77*size)
        p.disc(SILVER, x-.33*size, y-.4*size, .35*size)

    def rail(self, p, start, y, length, height, mirror=False):
        """Fold the bevel round a dark recess. Register marks stay above the fill."""
        stop = start+length
        mid = y+height*.5
        for sign, end in [(1, stop), (-1, start)]:
            if sign < 0 and not mirror:
                continue
            def tip(colour, inset):
                top = y-1.6+inset
                bottom = y+height+1.6-inset
                x = end+sign*(3-inset)
                p.fill(colour, (end, top), (x, top), (x+sign*5, mid), (x, bottom), (end, bottom))
            tip(INK, -.55)
            tip(lambda v: self.edge((v-y+2)/(height+4)), 0)
            tip(INK, .65)
            p.fill(self.base, (end+sign, mid), (end+sign*2.6, mid-1.5),
                   (end+sign*5.2, mid), (end+sign*2.6, mid+1.5))
            self.pin(p, end+sign*2.7, mid, .66)
            p.fill(self.rim, (end+sign*8, mid-.35), (end+sign*13, mid), (end+sign*8, mid+.35))
        left = start if mirror else start-10
        for ink, depth in ((INK, 2.15), (self.base, 1.6), (self.dark, 1.14), (INK, .75), (WELL, 0)):
            p.fill(ink, (left, y-depth), (stop, y-depth), (stop, y+height+depth), (left, y+height+depth))
        top = y-1.33
        rng = Random(931)
        for _ in range(length//2):
            x = start+rng.random()*(length-3)
            ink = self.dark if rng.random() < .72 else self.rim
            v = top if rng.random() < .5 else y+height+1.32
            p.line(ink, .32, (x, v), (x+rng.random()*3, v-.06))
        if height > 4 or mirror:
            for i in range(1, 4):
                x = start+length*i/4
                p.fill(self.rim, (x-1.55, top-.3), (x, top-1.2), (x+1.55, top-.3), (x, top+.55))

    def wheel(self, p, x, y):
        """Seven leaves with a folded edge, salt crystals and a copper centre."""
        sky = ramp((57, 72, 81, 255), (26, 35, 44, 255), INK)
        for r, ink in ((15.7, INK), (15.1, self.dark), (14.8, self.rim), (14.35, INK),
                       (13.7, lambda y_: self.edge((y_-y+14)/28)), (12.5, self.dark),
                       (12.1, lambda y_: sky((y_-y+12)/24))):
            p.disc(ink, x, y, r)
        for k in range(7):
            angle = tau*k/7
            def pos(a, b):
                return x+a*cos(angle)+b*sin(angle), y+a*sin(angle)-b*cos(angle)
            def leaf(ink, *points):
                p.fill(ink, *(pos(*q) for q in points))
            leaf(self.dark, (-.8, 2), (-2.4, 5.7), (.1, 11.6), (2.3, 5.8), (1.1, 2))
            leaf(self.rim if k in (0, 5, 6) else self.base,
                 (-1, 2.8), (-2.3, 6), (.1, 11.4), (.72, 6), (.5, 2.8))
            leaf(self.base, (0, 4.3), (.1, 11.4), (2.15, 5.95))
            leaf(PLUM, (0, 4), (.1, 9.7), (.69, 6.1))
            leaf(self.rim, (3.15, 6.55), (3.07, 8.18), (4.38, 9.4), (4.3, 7.72))
            self.pin(p, *pos(0, 14.1), .78)
            for i in range(1, 5):
                a = tau*i/35
                p.disc(self.dark, *pos(13.18*sin(a), 13.18*cos(a)), .32)
        p.disc(INK, x, y, 4.45)
        p.disc(self.base, x, y, 3.8)
        p.disc(PLUM, x, y, 3.15)
        p.disc((181, 75, 28, 255), x, y, 2.65)
        p.disc((255, 176, 77, 255), x-.3, y-.4, 2)
        p.disc(SILVER, x-.78, y-.93, .95)

    def player(self, health, stamina):
        p = Plate(max(health, stamina)+53, 40)
        p.shade(25, 20, 25, 20)
        for (x, y, height), length in ((LIFE, health), (BREATH, stamina)):
            self.rail(p, x, y, length, height)
        self.wheel(p, *HUB)
        return p

    def guard(self):
        p = Plate(36, 36)
        for r, colour, width in ((15.8, INK, 1.6), (15.8, SILVER, .85)):
            edge = [(18+r*cos(tau*i/96), 18+r*sin(tau*i/96)) for i in range(97)]
            p.line(colour, width, *edge)
        for scale, colour in ((1.14, INK), (1, SILVER), (.84, self.base), (.74, (28, 52, 64, 255))):
            p.fill(colour, *((18+x*scale, 18+y*scale) for x, y in (
                (0, -9), (8, -6.75), (7.5, .8), (6.2, 4.55), (3.6, 7.2), (0, 9.7),
                (-3.6, 7.2), (-6.2, 4.55), (-7.5, .8), (-8, -6.75))))
        gilt = ramp(SILVER, self.rim, self.base, self.dark, self.rim)
        p.fill(lambda y: gilt((y-12.5)/11.5), (18, 12.5), (22.8, 14), (22.5, 18),
               (21.5, 21), (18, 24))
        p.line(SILVER, .44, (18, 12.5), (18, 24))
        return p

    def strip(self, length):
        p = Plate(length+2*BOSS[0], 20)
        x, y, h = BOSS
        self.rail(p, x, y, length, h, mirror=True)
        for side, anchor in ((-1, x), (1, x+length)):
            u, v = anchor+side*14, y+h*.5
            for r, ink in ((4.8, INK), (4, self.base), (3.2, INK)):
                p.fill(ink, (u-r*1.35, v), (u, v-r), (u+r*1.35, v), (u, v+r))
            self.pin(p, u, v, 1.6)
        return p
