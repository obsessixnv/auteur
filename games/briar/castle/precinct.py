"""Visible depth from the approach. Bridge decks meet their towers in real space."""

from math import cos, radians, sin

from . import pont, towerwork
from .mason import along, block, bond, cap, group, line, piece, radial, turn
from .site import LANDING


def taper(at, high, width, n=8):
    # A ribbed copper cap ending in a forged thorn. Horizontal bands follow the taper.
    x, y, z = at
    radius = width/2
    collar = radius*.76
    parts = [turn("slate", (0, 0, 0),
                  [(radius*1.07, 0), (radius*1.05, high*.04),
                   (collar, high*.18), (radius*.23, high*.68), (.06, high)],
                  n, smooth=False),
             turn("copper", (0, 0, 0), [(radius*1.085, -.142), (radius*1.091, -.06),
                                        (radius*1.08, .03)], n, smooth=False),
             line("iron", (0, 0, 0),
                  [(radius*1.08, -.04, 0), (collar*1.015, high*.18, 0),
                   (radius*.236, high*.68, 0), (.061, high, 0)],
                  .048, sides=5, end_radius=.015, repeat=radial(n)),
             turn("gilt", (0, high, 0), [(.081, -.16), (.089, .031), (.14, .117), (.09, .234),
                                        (.034, .283), (.013, .924)], sides=8)]
    return group((x, y, z), parts, 180/n)


def lantern(x, z, deck, high, radius, lit=0, sides=8, *, rooftop=False,
            crown=None, landings=()):
    """Octagonal stair tower. The stair runs in the opaque lower shell."""
    if rooftop:
        return towerwork.stair_head(x, deck, z, radius)
    shaft = high - 2*radius
    dy = high-deck
    top = 2*radius
    b = radius * cos(radians(180/sides))
    base = [(1.26*radius, -32-deck), (1.091*radius, -8.356), (radius, -5.447)]
    result = [
        turn("courses", (0, 0, 0),
             base+[(radius, shaft-deck-.229), (radius*1.107, shaft-deck),
              (radius*1.07, shaft-deck+.108), (radius*.953, dy-.222), (1.056*radius, dy-.076)],
             sides, smooth=False, rotate=(0, 180/sides, 0)),
        turn("plinth", (0, -.2, 0), [(radius, -.388), (radius*1.111, -.077),
                                       (radius*1.104, .138), (radius*1.09, .191)], sides,
             rotate=(0, 180/sides, 0), smooth=False),
        turn("calcite", (0, dy, 0),
             [(radius, -.45), (1.079*radius, -.216), (1.132*radius, -.11), (1.128*radius, .044)],
             sides, smooth=False, rotate=(0, 180/sides, 0)),
        crown if crown is not None else taper((0, dy+.065, 0), radius*2.761, 2.163*radius, sides),
    ]
    for j in range(sides):
        # The lights are inset in a leaded frame on each facet.
        m = "shade" if lit == 0 or (3*j+lit)%7<2 else "sconce" if lit > 1 else "ember"
        span = .379*radius
        h = top*.468
        front = b*1.04
        s = 2*b*sin(radians(180/sides))
        # Leave the gallery abutments solid. The lower stair vents remain.
        section = [] if j in landings else [
            piece("panel", m, (0, h, front),
                  points=[(-span/2, -h), (span/2, -h), (span/2, 0),
                          (.364*span, .351*span), (0, span), (-.364*span, .351*span),
                          (-span/2, 0)], depth=.034),
            block("nosing", (0, 0, front-.035), (span+.23, .12, .238), .017),
            block("iron", (0, h*.49, front+.036), (span, .052, .065)),
            block("iron", (0, h*.57, front+.036), (.044, h*1.144, .069)),
            line("plinth", (0, 0, front+.018),
                 [(-span*.57, 0, 0), (-span*.57, h, 0), (-span*.36, h+.47*span, 0),
                  (0, h+span*1.079, 0), (span*.36, h+.47*span, 0),
                  (span*.57, h, 0), (span*.57, 0, 0)], .064, sides=6),
            turn("nosing", (s*.52, -.208, front-.098),
                 [(.1, -.21), (.084, .067), (.074, top*.717), (.122, top*.77), (.113, top*.831)],
                 sides=7, smooth=False),
        ]
        for k in range(min(4, max(1, int((shaft-deck)/2.92)))):
            y = -(k+1)*2.823
            section.append(block("shade", (0, y, b+.004), (.22, 1.17, .086)))
        result.append(group((0, shaft-deck+.328, 0), section, j*360/sides))
    return group((x, deck, z), result)


def parapet(length, bays, join=False):
    pitch = length/bays
    parts = [
        block("plinth", (0, .153, 0), (length, .31, .362), .027),
        block("nosing", (0, .907, 0), (length, .135, .37), .026),
        block("courses", (-length/2, .48, 0), (.253, .963, .338), .021,
              repeat=along(bays + (0 if join else 1), pitch)),
    ]
    if pitch>1.3:
        for i in range(bays):
            parts.append(turn("courses", (-length/2+pitch*i+pitch*.25, .261, 0),
                              [(.106, 0), (.102, .092), (.061, .139), (.057, .42),
                               (.083, .512), (.107, .571), (.102, .639)],
                              sides=7, smooth=False, repeat=along(3,pitch/4)))
    return parts


def viaduct(start, end, deck, count, rise, width=3.62, join=False, exposed=None, rails=True):
    pitch = (end-start)/count
    gap = pitch*.827
    support = pitch-gap
    foot = deck - rise - 1.51
    result = []
    for i in range(count):
        middle = start + pitch*(.5+i)
        result += [
            piece("arch", "courses", (middle, foot, 0), span=gap, rise=rise,
                  thickness=.706, depth=width, stones=12, bevel=.041, joint=.024, key=.087),
            piece("haunch", "plinth", (middle, foot, 0), span=gap, rise=rise,
                  offset=.706, depth=width-.24, width=pitch, stones=12),
            piece("arch_rail", "nosing", (middle, foot, width/2), span=gap, rise=rise,
                  offset=.555, radius=.106, sides=7),
        ]
    for i in range(count + (0 if join else 1)):
        cx = start + i*pitch
        result += [
            block("plinth", (cx, foot-10, 0), (support, 20, width), .043),
            block("courses", (cx, foot-.22, 0), (support+.392, .39, width+.563), .033),
            turn("basalt", (cx, foot, width/2), [(.56, -19), (.42, 0), (.298, rise+.513),
                                                 (.303, rise+1.123)], sides=8, smooth=False),
            taper((cx, deck+1.011, width/2), 1.388, .733)
        ]
    start = exposed if exposed is not None else start
    span = end-start
    mid = start+span/2
    if rails:
        for side in (-1,1):
            result.append(group((mid, deck, side*width*.475), parapet(span, round(span/2), join)))
    result.append(block("nosing", (mid, deck-.532, 0), (span, .673, width+.081), .029))
    return result


def chapter():
    # The long gallery closes the near edge of the inner garden.
    result = []
    for start, count, z in ((0, 4, -.78), (-21.24, 4, -2.691)):
        side = []
        width = count*4.344
        x = start+width/2
        y = LANDING
        side += [
            block("plinth", (x, y-11, z-1.6), (width+.06, 22.03, 4.491), .08),
            bond("courses", (x, y+2.768, z), (width, 5.57, 1.269), 12, 4*count),
            block("calcite", (x, y+5.681, z+.116), (width, .29, 1.601), .041),
            block("copper", (x, y+5.876, z+.119), (width, .133, 1.356), .021),
        ]
        # Roof above the winter passage, ridge east-west.
        high = 3.713 if start==0 else 2.873
        slopes = cap("slate", (0, 0, 0), 6.792, high, width+.29, .181)
        if start == 0:
            # At the skew junction the rear eave lands on the gate vault.
            # Cut back only that end of the slope, preserving the ridge.
            rear = slopes.pop()
            thick, run, depth = rear["size"]
            end, cut = 3.269, .251
            slopes.extend([
                dict(rear, name="north_flank", size=(thick, run, depth-end), at=(1.698, high/2, end/2)),
                dict(rear, name="vault_eave", size=(thick, run*(1-cut), end),
                     at=(1.698*(1-cut), high*(1+cut)/2, (end-depth)/2)),
            ])
        side.append(group((x, y+5.849, z-2.235), slopes, 90, name="roof"))
        for k in range(count):
            mid = start+k*4.344
            side += [
                bond("basalt", (mid, y-.761, z+.497), (.781, 12.62, 1.377), 17, 1, .031),
                block("nosing", (mid, y+5.521, z+.597), (1.012, .249, 1.577), .036),
                taper((mid, y+5.639, z+1.019), 1.689, .955, 4),
            ]
        if start==0:
            side.append(group((x, y+5.849, z-2.235), towerwork.cap_tiles(width+.29, 3.396, high)))
            side.append(group((0, y+5.849, z-2.235), [pont.end_wall(width,high,3.396)]))
        result.append(group((4, 0, -.68), side, 45) if start==0 else group((0,0,0),side))
    return result


def skyline():
    from . import aerie, ascent, winter
    long_span = winter.LAST - winter.E
    low = towerwork.river_piers()
    for side in (-1, 1):
        low.append(group((winter.E+long_span/2, winter.DECK, side*winter.PITCH*.475),
                         pont.coping(long_span, side)))
    # The roofed landing carries the spring at the end of the high viaduct.
    upper = viaduct(ascent.RIVER, ascent.WEST, ascent.HIGH, 3, 5.49, ascent.SIDE,
                    join=True, rails=False)
    east, west = (4.699, -10.49), (-3.92, -7.919)
    return [lantern(*east, 5.83, 14.173, 1.96, 2, landings=(6,7),
                    crown=aerie.crossing(east, west, 14.173-5.83)),
            lantern(*west, 6.12, 16.672, 1.491, 0, landings=(2,3)),
            towerwork.bridge_lamp(24.068, winter.DECK, -14.324, 1.496),
            lantern(-8.67, -29.8, 8.63, 23.01, 2.763, 0),
            group((0, 0, winter.BRIDGE), low),
            group((0, 0, ascent.TOP), upper),
            block("courses", (4.11, .958, -24.07), (34.96, 5.175, 21.67), .043),
            towerwork.vestry(),
            towerwork.valance(),
            group((0, 0, 0), towerwork.braces()),
            group((0, 0, 0), pont.raking_parapet())]
