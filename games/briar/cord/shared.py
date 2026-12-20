"""Drawing coordinates for the last living graft."""

from dataclasses import dataclass
from math import radians

from grove.carve import Surface


def garden(p):
    """Open out the shoulders of the tree and lift its two hands.

    The cradle is drawn in a tight knot of interlaced fibres. Grow it
    below the wrist, leaving the feet on the paving and the crown intact.
    All the moving sockets use the same coordinates as the bark.
    """
    x,y,z=p
    t=max(0,min(1,(y-.104)/1.44))
    return 1.17*x,1.024*y+1.58*t*t*(3-2*t),.762*(z+2.982)-3.9


@dataclass(frozen=True)
class Pivot:
    body: int
    axis: tuple
    cut: float
    crown: float


WEST = Pivot(34002,(-.856,1.774,-2.959),radians(36),radians(-13))
EAST = Pivot(34003,(.881,1.696,-3.012),radians(-33),radians(14))
HEART = Pivot(34004,(0,2.994,-2.982),-.517,.603)
LAMP = Pivot(34005,(.046,2.883,-1.842),HEART.cut,HEART.crown)

RESIN = Surface('resin',3.56,emission=(8.1,6.6,5.6))
SAP = Surface('resin',.576,emission=(6.8,5.7,3.2))
COAL = Surface('bark',.48,(.184,.138,.115))
CORK = Surface('bark',2.24,(.26,.235,.21),relief=.006)
UMBRA = Surface('bark',1.68,(.38,.331,.321),relief=.005)
SHELL = Surface('bark',2.42,(.667,.589,.493),relief=.004)
BLOODWOOD = Surface('bark',.742,(.59,.31,.23))
IVORY = Surface('bark',.82,(1,.91,.76),relief=.004)
THORN = Surface('bark',1.31,(.53,.39,.33))
THREAD = Surface('gilt',.244,(.91,.826,.707))
