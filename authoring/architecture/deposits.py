"""Mineral crust and tide lines left as water evaporates on porous stone."""

from random import Random

from .materials import _byte, _clamp, _colour, _noise
from .space import seed_for


def settle(spec, seed, height, colour, finish):
    """Alter the common height before deriving slope, occlusion and relief.

    A stain can show under standing water. Keep the water surface smooth
    there. Out of the water a drier, brighter ridge follows the retreating
    edge, with loose grains and occasional isolated patches in the pits.
    """
    n = spec.resolution
    rng = Random(seed_for(seed, "deposits"))
    amount = spec.deposits["amount"]
    tint = _colour(spec.deposits["colour"])
    bed = bytes(height)
    # Keep the weather at the same scale on an ashlar and a paving atlas.
    def field(period, stretch=1):
        across = min(n, max(2, round(spec.span/period)))
        return _noise(n, rng, across, max(2, round(across/stretch)))
    fields = zip(field(.273, 1.41), field(.076), field(.023, 1.3),
                 field(.0082), field(.0038))
    # A probe must never read from the stone in the neighbouring atlas
    # cell. On a continuous wall texture it wraps across both joins.
    from .paving import GRID
    grid = GRID if spec.kind == "flagstone" else 1
    pitch = n//grid
    step = min(pitch//3, max(1, round(.018*n/spec.span)))

    def offset(x, d):
        if grid == 1:
            return (x+d) % n
        lo = x//pitch*pitch
        return min(lo+pitch-1, max(lo, x+d))

    adjacent = [(offset(x,-step),offset(x,step)) for x in range(n)]
    for i, (patch, flow, core, chip, grit) in enumerate(fields):
        y, x = divmod(i,n)
        a,b = adjacent[x]
        c,d = adjacent[y]
        h = bed[i]
        hollow = _clamp((bed[y*n+a]+bed[y*n+b]+bed[c*n+x]+bed[d*n+x]-4*h)/109)
        grain = rng.random()-.5
        level = (.54*patch+.46*flow+.35*core+.295*chip+.211*grit+.18*grain+
                 .384*hollow+.358*amount-.61)
        # Discolour the damp line just outside a white edge, leaving clear
        # regions between outcrops. Taper amount continuously to zero.
        if level <= -.27:
            continue
        j = i*3
        dry = _clamp((finish[j+1]-46)/64) if grid>1 else 1.
        salt = _clamp(.24+level*4.77)
        edge = _clamp(1.-abs(level-.034)*11.3)
        damp = _clamp((level+.27)*6.23)*(1.-salt)
        powder = _clamp(.71+.34*chip+.29*grit+.24*grain)
        deposit = amount*salt*powder
        crust = amount*dry*(salt*(.51+.32*grit+.22*chip+.32*grain)+.47*edge)
        depth = max(0., .127*crust+.057*amount*dry*hollow*salt)
        shade = 1.-amount*damp*(.31+.12*grit)
        mix = _clamp(.62*deposit+.42*crust)
        height[i] = _byte(h+min(255-h, depth*255))
        finish[j+1] = _byte(finish[j+1]+max(0,239-finish[j+1])*min(1.,crust))
        bright = .85+.16*flow+.23*grit+.27*grain+.16*edge-.25*hollow
        for k in range(3):
            colour[j+k] = _byte(colour[j+k]*shade*(1.-mix)+tint[k]*bright*mix)
