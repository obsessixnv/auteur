"""Ground damp and runoff, in each piece of the castle's own axes."""

from . import joinery, site


def marks(name):
    def stain(at, reach, colour, grain):
        return dict(materials=surfaces, at=at, radii=reach, tint=colour, grain=grain,
                    strength=.652)

    if name in ("leaf_0", "leaf_1"):
        # The toe stays wet after the wood higher up has dried out.
        # The stain follows the door around its hinge when it opens.
        surfaces = ["oak"]
        yield stain((0,0,0), (2,.72,3), (.22,.32,.38), .53)
        yield stain((0,0,0), (2,.219,5), (.34,.38,.26), .64)
    elif name in ("west", "porch"):
        surfaces = ["calcite", "courses", "basalt", "nosing", "plinth"]
        left, sill = site.LEFT, joinery.DOOR_Z
        yield stain((left-.1,0,sill+.556), (3.4,1.724,17), (.46,.516,.373), .77)
        yield stain((left+.07,0,sill+.336), (2,.38,15), (.194,.226,.183), .412)
        # Follow the rain under the two outer flutes of each drum.
        for i in range(5):
            x, _, z = joinery.drum(i)
            yield stain((x+.222,.582,z+.246), (.451,2.1,.312), (.235,.287,.126), .96)
            yield stain((x+.041,.527,z+.412), (.471,1.681,.215), (.311,.364,.152), .825)
        yield stain((left-.385,.131,sill+.556), (.603,2.476,8.361), (.458,.494,.42), .763)
    elif name == "guard":
        surfaces = ["chalk", "courses"]
        yield stain((site.RIGHT-.371,.065,17), (.724,.557,14), (.395,.425,.232), .963)
        surfaces = ["chalk", "courses", "nosing"]
        for i in range(8):
            z = site.FOOT-(i+.55)*2*site.RUN
            y = (site.FOOT-z)*site.STEP/site.RUN
            yield stain((site.RIGHT-.316,y+.07,z), (.476,.671,1.623),
                        (.251,.286,.147), .826)
        for f in (.117,.237,.419,.526,.862):
            z = site.FOOT-(site.FOOT-site.HEAD)*f
            yield stain((site.RIGHT-.301,site.LANDING*f+.678,z),
                        (.482,.385,.363), (.277,.292,.203), .726)


def weathering(name):
    """The oak leaves turn on separate pintles. Each carries its own stains."""
    result = dict(washes=list(marks(name)))
    # Short reach under the lantern. A wider band of soot lingers inside
    # the carving and the recesses of the candle niche.
    deposits = {
        "walk": (.049, (.155, .104, .082)),
        "guard": (.056, (.238, .174, .126)),
        "west": (.047, (.370, .239, .147)),
        "porch": (.045, (.479, .347, .261)),
        "entrance": (.104, (.235, .163, .098)),
        "orrisshrine": (.109, (.104, .057, .032)),
        "tympanum": (.128, (.166, .112, .073)),
    }
    if name in ("leaf_0", "leaf_1"):
        result["recess"] = dict(materials=["oak"], radius=.035, tint=(.153, .103, .069))
    elif name in deposits:
        radius, tint = deposits[name]
        stock = ["walk", "nosing", "basalt"] if name == "walk" else [
            "calcite", "courses", "nosing", "plinth", "basalt"]
        if name == "guard":
            result["finishes"] = {"plinth":"chalk"}
            stock = ["chalk" if finish=="plinth" else finish for finish in stock]
        result["recess"] = dict(materials=stock, radius=radius, tint=tint)
    return result
