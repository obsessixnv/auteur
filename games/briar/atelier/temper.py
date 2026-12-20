"""Oil black and russet. Apply the Grafter's service wear to cut pieces."""
from random import Random

from .palette import (BLUE, SABLE, FROST, OLD, BRASS, RUSSET, HIDE, SOLE, GLOVE, WIRE,
                      CINDER, WINE, MADDER, LINING)


# The raised shell, cupped articulation and applied strips were blacked
# separately. The finish burns off the former long before the latter two.
_IRON = dict(amount=.381, bloom=(127, 74, 42), deep=(51, 35, 29))
_OIL = dict(BLUE, tint=(183, 188, 193), rough=.398, wear=.69, scratch=.56,
            coat=dict(colour=(81, 85, 93), metal=.6, rough=.321, hold=-.081),
            patina=_IRON, hammer=.000145, grime=.86)
_BLUE = dict(SABLE, tint=(166, 168, 167), rough=.39, wear=.59, scratch=.49,
             coat=dict(colour=(62, 58, 55), metal=.59, rough=.338, hold=.008),
             patina=dict(_IRON, amount=.39), hammer=.000174)
# The broad outer caps and the proud ridges above each shoulder are
# rubbed down with pumice. The return still carries its old oil black.
RUBBED = dict(_OIL, tint=(191, 200, 213), wear=.715, scratch=.302, grime=.78,
              coat=dict(colour=(109, 119, 134), metal=.62, rough=.369, hold=-.191),
              patina=dict(_IRON, amount=.306))
# The exposed edges of a sliding plate lose most of the oil black.
# Retain a colder band of bluing where it runs under the next plate.
PLANISHED = dict(RUBBED, tint=(189, 195, 205), rough=.429, wear=.75,
                 coat=dict(colour=(117, 121, 132), metal=.58, rough=.421, hold=-.258),
                 patina=dict(_IRON, amount=.24), grime=.73)
# Most of the gold is old brass. Leave the filework light.
_LATTEN = dict(BRASS, tint=(197, 161, 113), film=.81, rough=.394,
               patina=dict(BRASS['patina'], amount=.45))
_BROWN = dict(OLD, tint=(181, 142, 94), film=.84, rough=.43,
              patina=dict(OLD['patina'], amount=.47))
_DYE = dict(WINE, colour=(117, 34, 35), weft=(103, 28, 29), fade=.264, relief=.49,
            mud=dict(WINE['mud'], colour=(76, 48, 34), amount=.64),
            damp=dict(WINE['damp'], amount=.53), rough=.81, wrinkle=2.3)
_SWATCHES = [
    (BLUE, _OIL), (SABLE, _BLUE), (BRASS, _LATTEN), (OLD, _BROWN),
    (FROST, dict(FROST, tint=(191, 188, 180), filmColour=(84, 76, 65))),
    (WIRE, dict(WIRE, pitch=.0108, tint=(122, 127, 134), under=(21, 17, 15), rough=.399)),
    (HIDE, dict(HIDE, colour=(89, 57, 39), raw=(153, 114, 75), crease=.83, wear=.63)),
    (RUSSET, dict(RUSSET, colour=(138, 86, 51), raw=(182, 136, 88), crease=.76, wear=.58)),
    (SOLE, dict(SOLE, colour=(57, 43, 32), raw=(101, 80, 57))),
    (GLOVE, dict(GLOVE, colour=(66, 45, 37), raw=(126, 87, 67), crease=.97, wear=.58)),
    (CINDER, dict(CINDER, colour=(70, 54, 46), thread=(130, 93, 70))),
    (WINE, _DYE),
    (MADDER, dict(_DYE, colour=(158, 66, 52), weft=(133, 53, 41), fade=.26, grime=.66)),
    (LINING, dict(LINING, colour=(83, 27, 21), weft=(66, 18, 19), rough=.89))
]


def _pits(c, rng):
    """Where the edge turns or water runs into a punched seat, a worn
    patch surrounds a few dark little pits and brightly nicked ridges."""
    if min(c.w, c.h) < .022 or c.w*c.h < .0022:
        return
    rand = rng.uniform
    n = round(53*c.w*c.h+1.6*c.w)
    for i in range(n):
        x, y = rand(.04, .96)*c.w, rand(.12, .87)*c.h
        if not i and 'v0' in c.free:
            y = rand(.008, .016)
        if i == 1 and 'v1' in c.free:
            y = c.h-rand(.008, .016)
        c.mark('blot', x=x, y=y, r=rand(.011, .026), run=rand(.66, 1.65), hard=.13,
               colour=(132, 87, 54), detail=116, rough=.6, metal=.29, opacity=.38)
        for k in range(rng.randint(9, 21)):
            u, v = rng.gauss(x, .0089), rng.gauss(y, .0105)
            r = rand(.0007, .0034)
            c.mark('blot', x=u, y=v, r=r, run=rand(.61, 1.74), colour=(65, 38, 22),
                   rough=.72, metal=.11, opacity=.81, h=-.00038)
            if k%3 == 2:
                c.mark('cut', x0=u-r, y0=v+r, x1=u+rand(.001, .008), y1=v+.0011,
                       width=.00128, depth=.00024, colour=(193, 169, 131), metal=.77, rough=.42)


def _finish(material):
    for former, worn in _SWATCHES:
        if former == material:
            return worn
    return material


def grafter(b):
    for i, atlas in enumerate(b.books):
        for j, c in enumerate(atlas.charts):
            if c.material in (BLUE, SABLE, RUBBED, PLANISHED):
                _pits(c, Random(i*10007+j))
            c.material = _finish(c.material)
            for zone in c.zones:
                zone['material'] = _finish(zone['material'])
