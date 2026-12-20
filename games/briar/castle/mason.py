"""Drawing tools and the stone, metal and wood finishes of Castle Ilex."""

from math import degrees, atan2, hypot


def surface(slot, colour, depth, roughness, patina, span, *, kind="stone",
            wet=.28, wear=.73, res=1024, parallax=False, glow=None, deposits=None):
    spec = dict(slot=slot, kind=kind, base=colour, patina=patina, depth=depth,
                roughness=roughness, wet=wet, wear=wear, resolution=res, span=span)
    if deposits:
        spec["deposits"] = dict(colour=deposits[0], amount=deposits[1])
    if parallax:
        spec["relief"] = True
    if glow:
        spec["emission"] = list(glow)
    return spec


def masonry():
    from . import crown, shards
    return {
        **crown.stocks(),
        "lament": shards.stock(),
        "bed": surface(0, "353537", .0065, .82, "24242a", 1.77, res=512),
        "walk": surface(1, "4e4c4a", .019, .659, "242525", 3.32, kind="flagstone", wet=.965,
                        wear=.958, res=2048, parallax=True, deposits=("bfc4ca", .846)),
        "nosing": surface(2, "8c837a", .013, .651, "3b3532", 1.49, wet=.52,
                          parallax=True, deposits=("beb9ae", .806)),
        "courses": surface(3, "847c74", .024, .79, "353937", 2.45, wet=.412, res=2048,
                           parallax=True, deposits=("cac5bb", .657)),
        "calcite": surface(4, "b1a69a", .0091, .61, "554e43", 1.13, wear=.711,
                           parallax=True, deposits=("e1d6c3", .575)),
        "lapis": surface(27, "41618b", .0048, .726, "1a3157", 1.27, wet=.203, res=512),
        "beeswax": surface(28, "e8c27e", .001, .471, "b8854d", .237, kind="enamel",
                           glow=(.52, .26, .089), res=128),
        "slate": surface(5, "414b60", .0033, .46, "263036", 1.2, wet=.51),
        "basalt": surface(6, "464144", .019, .74, "24252a", 1.75, wet=.547, parallax=True),
        "chalk": surface(31, "948e89", .0184, .863, "353224", 1.574, wet=.391, wear=.93,
                         parallax=True, deposits=("d7d4cb", .959)),
        "plinth": surface(7, "66615c", .025, .86, "262724", 1.832, wet=.517, parallax=True,
                          deposits=("afa896", .872)),
        "verdigris": surface(29, "539289", .004, .496, "183438", .78,
                             kind="metal", wear=.96, wet=.68, res=512),
        "copper": surface(8, "98705a", .003, .42, "2a6967", 1.3, kind="metal", wear=.92),
        "iron": surface(9, "49454b", .0032, .42, "773b28", .85, kind="metal", wear=.87),
        "gilt": surface(10, "cea05a", .001, .389, "48331f", .568, kind="metal", res=512),
        "oak": surface(11, "563b2a", .0085, .583, "aea295", 1.55,
                       kind="heartwood", parallax=True, wear=.923, wet=.323),
        "sconce": surface(12, "ebae6c", .001, .44, "c15516", .37, kind="enamel",
                         glow=(7.1, 4.8, 2.7), res=128),
        "ember": surface(13, "ee7632", .001, .53, "b83219", .56, kind="enamel",
                         glow=(3.8, 1.88, 1.2), res=128),
        "shade": surface(14, "1c1c23", .004, .84, "0b0c11", .52, res=256),
        "frost": surface(15, "ccd1d0", .007, .73, "919fac", 1.1, res=512, wet=.18),
        "wax": surface(17, "e6c997", .002, .58, "b28854", .48, kind="enamel", res=256),
        "flame": surface(18, "ffde92", .001, .34, "f49b5b", .18, kind="enamel",
                         glow=(22.4, 14.1, 5.2), res=64),
        "sap": surface(22, "5f2916", .0008, .21, "773726", .474, kind="enamel", wet=.82,
                       wear=.35, res=512),
        "russet": surface(23, "af5e27", .004, .46, "7d1c13", .382, kind="enamel",
                          wet=.729, wear=.81, res=512),
        "rope": surface(24, "8c6b4c", .004, .755, "43332a", .327, kind="timber", res=512),
        "soaked": surface(26, "40434a", .0062, .282, "22363a", 3.27, kind="flagstone",
                          wet=.981, wear=.796, res=2048, parallax=True),
        "ridge": surface(16, "5a5860", .031, .87, "333538", 3.86, res=512),
    }


def piece(op, material, at, **args):
    return dict(op=op, material=material, at=at, **args)


def block(m, at, size, bevel=0, wear=.52, **args):
    return piece("block", m, at, size=size, bevel=bevel, wear=wear, **args)


def bond(m, at, size, rows, columns, bevel=.016, **args):
    args.setdefault("wear", .718)
    args.setdefault("bed", "bed")
    return piece("courses", m, at, size=size, rows=rows, columns=columns, bevel=bevel, **args)


def turn(m, at, profile, sides=12, **args):
    return piece("lathe", m, at, profile=profile, sides=sides, **args)


def line(m, at, path, radius, sides=8, **args):
    return piece("rail", m, at, path=path, radius=radius, sides=sides, **args)


def group(at, parts, angle=0, **args):
    return dict(at=at, items=parts, rotate=[0, angle, 0], **args)


def along(n, x=0, y=0, z=0):
    return dict(count=n, step=(x, y, z))


def radial(n):
    return dict(count=n, turn=(0, 360/n, 0))


def opening(span, spring, rise, width, thickness, depth, material="courses", stones=9):
    """Opening in a load-bearing wall. Front is +Z."""
    pier = (width-span)/2
    hx = span/2 + pier/2
    return [
        bond(material, (-hx, spring/2, 0), (pier, spring, depth),
             max(2, round(spring/.452)), max(1, round(pier/.767)),
             repeat=along(2, 2*hx)),
        piece("arch", material, (0, spring, 0), span=span, rise=rise,
              thickness=thickness, depth=depth, stones=stones, key=.028,
              joint=.012, bevel=.017, wear=.63),
        piece("haunch", material, (0, spring, 0), span=span, rise=rise,
              offset=thickness, depth=depth, width=width, stones=stones, joint=.01),
    ]


def cap(m, centre, span, rise, depth, thickness, oversail=0):
    """Two solid slopes over a gable, ridge along Z."""
    x = span*.5
    length = hypot(x, rise)
    return [
        block(m, (centre[0]+s*x/2, centre[1]+rise/2, centre[2]),
              (thickness, length+oversail, depth), .03,
              rotate=(0, 0, s*degrees(atan2(x, rise))))
        for s in (-1, 1)
    ]
