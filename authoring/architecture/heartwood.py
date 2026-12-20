"""An aged longitudinal cut, with grain flowing around branch sockets."""

from math import ceil, sin, sqrt, tau
from random import Random

from .materials import _byte, _clamp, _noise


def _sockets(size, metres, rng):
    """Make a periodic displacement field. Rows outside the knots stay empty."""
    rows = [[] for _ in range(size)]
    count = max(1, min(9, round(metres*3.1)))
    for j in range(count):
        for i in range(count):
            if rng.random() < .682:
                continue
            x = size*(i+rng.random())/count
            y = size*(j+rng.random())/count
            rx = size*rng.uniform(.011,.081)/count
            ry = rx*rng.uniform(1.11,2.17)
            cant = rng.uniform(-.44,.44)
            for k in range(ceil(y-3.1*ry), ceil(y+3.1*ry)):
                v = (k-y)/ry
                centre = x+cant*(k-y)
                rows[k%size].append((centre, rx, v))
    return rows


def _slice(arcs, n):
    line = {}
    # Visit only the horizontal area of influence, up to 3.1 radii.
    # An offset moves the annual rings. An overlapping knot owns
    # the colour and split rim only where it is the nearer one.
    for mid, extent, dy in arcs:
        for i in range(ceil(mid-3.1*extent), ceil(mid+3.1*extent)):
            dx = (i-mid)/extent
            d2 = dx*dx+dy*dy
            if d2 >= 9.61:
                continue
            d = sqrt(d2)*(1+(.085*dx-.084*dy+.083*dx*dy)*(1-d2/9.61))
            roll = (1-d2/9.61)**2
            bend = dx*extent*roll/(.83+d2)
            if i%n in line:
                old_shift, old_r = line[i%n]
                bend += old_shift
                d = min(d,old_r)
            line[i%n] = bend, d
    return line


def grains(spec, seed):
    """Produce colour, relief and finish from the same cut through the rings."""
    n = spec.resolution
    rng = Random(seed)
    wear = spec.wear
    scale = spec.span
    knots = _sockets(n, scale, rng)
    # Slow lateral drift, alternating broad and straight annual rings,
    # soft earlywood and the hard rib that remains after the rain.
    count = max(1, min(n//32, round(scale*6)))
    across = max(2, min(round(scale*94), n//4))
    macro = _noise(n, rng, 6, 3)
    broad = _noise(n, rng, 18, 4)
    streak = _noise(n, rng, 58, 7)
    rail = _noise(n, rng, 141, 16)
    flake = _noise(n, rng, 71, 63)
    thread = _noise(n, rng, 380, 28)
    fleck = _noise(n, rng, 154, 308)
    fibre = _noise(n, rng, 705, 115)
    pock = _noise(n, rng, 404, 438)
    moist = _noise(n, rng, 9, 13)
    layers = zip(macro, broad, streak, rail, flake, thread, fleck, fibre, pock, moist)
    for i, fields in enumerate(layers):
        x = i%n
        if not x:
            row = _slice(knots[i//n], n)
        drift, reach, flow, threading, chip, grain, ray, stem, pit, rain = fields
        speck = rng.random()-.5
        offset, radius = row.get(x, (0, 4))
        u = (x-1.762*offset)/n
        swell = sin(tau*(u*count+.179*drift+.048*reach))
        phase = u*across+2.7*drift+.41*reach+.28*flow+.075*threading+.097*grain+.022*pit+.02*ray
        ripple = sin(tau*(phase+2.84*swell))
        spine = (.5+.5*ripple)**4
        field = .06*drift+.13*reach+.16*flow+.22*threading+.23*grain+.091*chip
        # The tips of the dry fibres bleach and splinter lengthwise.
        salt = _clamp(3.3*(field+.185*rain+.185*chip+.164*grain+.194*pit+.16*speck-.249))
        grey = _clamp(.123+.104*rain+.255*field+.526*salt+.072*stem)
        split = _clamp(1.15-10.85*abs(sin(tau*(u*21+.367*drift+.028*flow+.007*grain))))
        split *= _clamp(.42+1.1*reach+.69*flow+.26*chip)
        fibres = .31*threading+.84*grain+.82*stem+.36*speck
        groove = _clamp(1.58*(fibres+.381*pit+.35*spine-.544))
        white = _clamp(3*(.51*ray+.24*stem+.23*pit+.21*chip-.403))
        flaw = _clamp(2.4*(.45*ray+.41*pit+.37*stem+.16*speck-.443))
        socket = _clamp((1.074-radius+.079*grain+.066*chip+.065*stem)*5.2)
        border = _clamp(1-abs(radius-1.103+.096*chip-.036*pit+.051*grain)*8.24)
        knot = socket*(.62+.38*sin(tau*(4.1*radius+.071*chip+.045*pit)))
        damage = wear*(.332*border+.411*split+.171*groove+.157*flaw+.112*knot)
        wet = spec.wet*_clamp(.42-.54*field+.4*rain+.39*flow-.19*chip)
        ash = wear*grey*(1-.74*socket)
        h = (.65+.082*drift+.065*flow+.031*threading+.024*chip+.024*stem+
             .047*spine+.016*ripple+.035*ash+.012*speck-.018*pit-damage)
        value = (1.+.135*drift+.115*reach+.091*flow+.071*grain+.35*white+
                 .121*stem+.132*speck-.089*spine-.05*ripple-.055*pit-
                 1.632*damage-.044*socket+.063*salt)
        sheen = spec.roughness+.078*grain+.039*stem-.079*spine+.146*groove+.089*ash
        yield (_byte(255*h), ash, max(.067, value)*(1-.19*wet),
               _byte(255*(sheen-.40*wet)), 0)
