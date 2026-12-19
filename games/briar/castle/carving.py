"""The pear capital is cut from a single drum, with the old crown still in relief."""

from math import cos, radians, sin

from .mason import along, block, group, line, piece, radial, turn


def pear(at, m, size, angle=(0, 0, 0), sides=12, **extra):
    return turn(m, at, [(r*size, h*size) for r,h in
                         ((.054, 0), (.194, .04), (.299, .127), (.342, .254),
                          (.34, .381), (.286, .523), (.163, .698), (.121, .825),
                          (.073, .872), (.038, .911), (.026, 1))],
                sides=sides, rotate=angle, **extra)


def leaf(m, at, size, azimuth, bend=0, **extra):
    table = ((.009, 0), (.05, .115), (.13, .333), (.159, .415),
             (.164, .518), (.149, .632), (.087, .817), (.01, 1))
    return piece("blade", m, at, profile=[(r*size, y*size) for r,y in table],
                 keel=.081*size, curl=bend*size, rotate=(5, 0, azimuth), **extra)


def relief(m, at, height=.54, carved=True):
    """Three-leaf sprig. The cut in the centre stem always points up."""
    h = height
    parts = [line(m, (0,0,0), [(0,0,0), (-.043*h,.24*h,.012*h), (0,.454*h,0),
                                (0,.631*h,.026*h)], .026*h, 7, cubic=6, end_radius=.01*h),
             leaf(m, (0,.43*h,.014*h), .57*h, 0, .068)]
    for sign in (-1, 1):
        parts.extend([line(m, (0,0,0), [(0,.147*h,0), (sign*.095*h,.234*h,0),
                                        (sign*.123*h,.273*h,0)], .016*h, 7, end_radius=.01*h),
                      leaf(m, (sign*.063*h,.218*h,0), .457*h, -sign*51, .16)])
    if carved:
        parts.append(pear((0,.027*h,.052*h), m, .251*h))
    return group(at, parts)


def capital(diameter=.629, carved=True):
    """Local y=0 rests on the abacus below a cluster of three pears."""
    f = diameter/.629
    result = []
    for m, stations in [
        ("plinth", ((.162, -.855), (.178,-.832), (.178,-.799), (.184,-.746),
                    (.221,-.543), (.253,-.369), (.276,-.288), (.282,-.254))),
        ("calcite", ((.187,-.858), (.19,-.84), (.186,-.822), (.17,-.79))),
        ("calcite", ((.27,-.286),(.284,-.278),(.297,-.241),(.278,-.216),(.301,-.196),
                     (.324,-.171),(.33,-.143),(.304,-.128),(.341,-.093),(.361,-.065))),
    ]:
        result.append(turn(m, (0, 0, 0), [(r*f,h*f) for r,h in stations], sides=18))
    result += [block("nosing", (0, -.046*f, 0), (.673*f, .096*f, .673*f), .018*f)]
    if not carved:
        return result
    for j in range(7):
        a = 360*j/7
        parts = [
            pear((0,-.741*f,.233*f), "calcite", .333*f, (-4,0,9 if j%2 else -9)),
            line("calcite", (0,0,.224*f), [(-.019*f,-.427*f,0),(-.057*f,-.366*f,.025*f),
                                           (-.021*f,-.297*f,.049*f)], .019*f),
            leaf("calcite", (-.016*f,-.285*f,.254*f), .279*f, 138, .154),
            leaf("nosing", (.016*f,-.32*f,.24*f), .223*f, -138, .31),
            leaf("nosing", (0,-.828*f,.189*f), .205*f, -16, .21)
        ]
        result.append(group((0,0,0), parts, a))
    return result


def archivolt(span, rise, stones=12, elaborate=True):
    parts = [
        piece("arch", "nosing", (0,0,0), span=span, rise=rise, depth=.233,
              thickness=.18, stones=stones, bevel=.01, joint=.005, wear=.719),
        piece("arch_rail","calcite",(0,0,.127), span=span, rise=rise, offset=.039, radius=.047),
        piece("arch_rail","plinth",(0,0,.106), span=span, rise=rise, offset=.151, radius=.072),
        piece("arch_rail","nosing",(0,0,.063), span=span, rise=rise, offset=.281, radius=.066),
    ]
    if elaborate:
        parts.append(piece("orb", "calcite", (0, 0, .15), radius=.033, segments=7, latitudes=4,
                           repeat=dict(count=stones*6, arch=dict(span=span, rise=rise, offset=.231))))
    return parts


def droplight():
    # A blown glass core sits above a scalloped copper drip tray. Fine ribs
    # keep the outline elliptical in reference views from above and below.
    basket = [
        turn("iron", (0,0,0), [(.027,-.116),(.053,-.082),(.036,-.018),(.064,0),
                              (.143,.012),(.166,.031),(.164,.066),(.147,.081)], sides=18),
        turn("sconce", (0,0,0), [(.111,.081),(.15,.127),(.162,.221),(.144,.29),
                                 (.062,.423),(.023,.46)], sides=18),
        turn("gilt", (0,0,0), [(.124,.032),(.179,.052),(.176,.081),(.148,.089)], sides=18),
        turn("iron", (0,0,0), [(.109,.475),(.131,.502),(.129,.535),(.075,.57),
                               (.068,.619),(.073,.641),(.013,.707)], sides=14),
        line("iron", (0,0,0), [(.122,0,0),(.171,.068,0),(.25,.113,0),(.223,.243,0),
                               (.19,.397,0),(.125,.367,0),(.084,.545,0)], .012, sides=6,
             cubic=6, repeat=radial(12)),
        piece("rim", "iron", (0,.193,0), orbit=.225, radius=.012, sides=6, segments=24, rotate=(90,0,0)),
        piece("rim", "gilt", (0,.524,0), orbit=.132, radius=.01, sides=6, segments=18, rotate=(90,0,0)),
        piece("rim", "iron", (0,.727,0), orbit=.062, radius=.013, sides=6, segments=14)
    ]
    return basket


def arm():
    wrought = [group((0,0,1.363), droplight()),
               block("iron", (0, .747, .031), (.182,.839,.091), .023),
               block("copper", (0,1.132,.037), (.265,.198,.136), .028,rotate=(0,0,45)),
               line("iron",(0,0,0),[(0,1.015,.037),(0,1.266,.295),(0,1.165,.687),(0,1.051,1.292),
                                      (0,1.122,1.697),(0,1.39,1.478),(0,1.229,1.365)],.027, cubic=7, end_radius=.015),
               line("iron",(0,0,0),[(0,.573,.018),(0,.634,.508),(0,.975,.281),(0,.996,.672),
                                      (0,1.003,.957),(0,1.12,1.093),(0,1.064,1.33)],.026,cubic=9),
               line("iron",(0,0,0),[(0,1.084,1.363),(0,.969,1.363),(0,.762,1.363)],.018),
               piece("rim","iron",(0,.87,.239),orbit=.18,radius=.022,rotate=(0,90,0),segments=19),
               piece("rim","iron",(0,.938,.487),orbit=.091,radius=.013,rotate=(0,90,0),segments=14),
               piece("rim","gilt",(0,.868,1.363),orbit=.096,radius=.013,rotate=(0,90,0),segments=15)]
    for k in (-1,1):
        wrought.append(piece("orb","gilt",(0,.747+k*.301,.089),radius=.036,segments=8,latitudes=4))
        wrought.append(leaf("iron",(0,.538,0),.221,k*23,.27))
    return wrought
