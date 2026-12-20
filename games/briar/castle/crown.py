"""Drawing the three cuttings and their leaded windows in Castle Ilex."""

from math import cos, radians, sin, tau

from authoring.architecture import Cartoon

from . import site
from .carving import leaf, pear, relief
from .mason import along, block, bond, group, line, piece, turn

LEAD = "16121b"
HONEY = "f9c978"
CLARET = "940f30"
SMOKE = "232747"
RIM = "c0985b"
OUTLINE = [(64, 0), (89, 20), (109, 46), (122, 76), (128, 113),
           (128, 390), (0, 390), (0, 113), (6, 76), (19, 46), (39, 20)]


def radial(x, y, i, count, radius, phase=0):
    a = tau*(i/count+phase)
    return (x+sin(a)*radius, y-cos(a)*radius)


def enclosed(c, points, colour, width=2):
    c.fill(colour, points)
    c.stroke(LEAD, width, [*points, points[0]], raised=True)


def circle(c, x, y, radius, colour, width=2, count=18):
    enclosed(c, [radial(x, y, i, count, radius) for i in range(count)], colour, width)


def sprig(c, x, y, radius, colour, turned=0):
    for i in range(3):
        pts = [radial(x, y, i, 3, radius*r, turned+d) for r, d in
               ((.12, 0), (.38, -.111), (.599, -.088), (.84, -.048), (1, 0),
                (.827, .043), (.612, .099), (.361, .107))]
        enclosed(c, pts, colour)
        c.stroke(RIM, 1.8, [(x, y), radial(x, y, i, 3, radius*.77, turned)])
    circle(c, x, y, radius*.149, "ffd797")


def cutting(index):
    """Three full-size drawings, from planting to bearing to cutting."""
    c = Cartoon((128, 390), (.015+.33*index, .017, .3072, .936), OUTLINE, SMOKE)
    enclosed(c, [(64, 10), (94, 40), (114, 81), (119, 111), (119, 379),
                 (9, 379), (9, 111), (14, 81), (34, 40)], CLARET, 3.2)
    for s in (-1, 1):
        for x in (13, 46):
            a = 64+x*s
            c.stroke(RIM, 1.8, [(a, 117), (a, 365)])
        for k in range(5):
            cy = 148+42*k
            x = 64+s*31
            enclosed(c, [(x, cy-28), (x+19, cy), (x, cy+28), (x-19, cy)],
                     ("491631", "381d35", "1f2648")[(index+k)%3], 2.4)
            circle(c, x, cy, 5, "a14643", 1.5, 6)
    for cy in [28, 334]:
        enclosed(c, [(64, cy-10), (73, cy+3), (64, cy+24), (55, cy+3)], HONEY)
    circle(c, 64, 94, 51, RIM)
    circle(c, 64, 94, 46, "3d1c30")
    sprig(c, 64, 94, 42, HONEY)
    c.stroke(LEAD, 8, [(32, 362), (81, 280), (47, 213), (64, 150)], raised=True)
    c.stroke("f0b467", 3, [(32, 362), (81, 280), (47, 213), (64, 150)])
    circles = ([(52, 244)], [(62, 187), (76, 294)], [(53, 185), (68, 242), (53, 303)])
    for x, y in circles[index]:
        circle(c, x, y, 29, CLARET, 3)
        circle(c, x, y, 25, "542338", 2)
        sprig(c, x, y, 23, ("a07251","cc915e","cd724e")[index], .07*index)
    for y in [57.35, 136.7, 208.3, 283.9, 357.1]:
        c.score((-2, y), (130, y), 2)
    c.score((64, -2), (64, 392), 2.8)
    return c.data


def flower():
    c = Cartoon((250, 250), (.02, .02, .96, .96),
                [radial(125, 125, i, 36, 124) for i in range(36)], "5f3428")
    circle(c, 125, 125, 116, HONEY, 6, 32)
    for i in range(12):
        points = [radial(125, 125, i+d, 12, r) for d, r in
                  ((0, 35), (-.438, 83), (-.32, 102), (0, 107), (.32, 102), (.438, 83))]
        enclosed(c, points, ("ffdfa0", "ddb46a")[i%2], 3.8)
    circle(c, 125, 125, 55, "774634", 3.7)
    sprig(c, 125, 125, 52, "ffda9d")
    for i in range(6):
        c.score(radial(125, 125, i, 12, 132, .5/12),
                radial(125, 125, i+6, 12, 132, .5/12), 3.1)
    return c.data


# A single leaf from the graft seal. The lead follows both sides of
# the vein, right through the amber tip at the top of the lancet.
SEPAL = [(80,2),(110,19),(136,46),(152,78),(158,112),(154,143),
         (142,173),(122,202),(80,238),(38,202),(18,173),(6,143),
         (2,112),(8,78),(24,46),(50,19)]


def sepal():
    c = Cartoon((160,240),(.03125,.03125,.9375,.9375),SEPAL,"875637")
    inset = [(80+(x-80)*.89,120+(y-120)*.914) for x,y in SEPAL]
    enclosed(c, inset, "dda860", 3.6)
    for s in (-1,1):
        for (u,y,w,l,tone) in [
            (14,52,22,54,"edc477"),(21,83,40,58,"ffdda2"),
            (22,121,42,49,"e7ba76"),(17,161,27,42,"f5c27b")]:
            x = 80+s*u
            c.fill(tone,[(x,y+l*.54),(x+s*w*.9,y),(x+s*w*.74,y-l*.46),
                         (x,y-l*.16),(x-s*6,y+l*.23)])
        c.stroke("673421",2.4,[(80+s*4,208),(80+s*13,149),(80+s*15,85),
                                (80+s*4,34)],raised=True)
        for i in range(3):
            y = 179-i*43
            c.score((80-s*14,y+16),(80+s*96,y-59),2.7,"44272a")
    c.score((80,-4),(80,244),3.6,"39232a")
    return c.data


def gallery(index):
    """Scenes in the west gallery were made from old bottle and candle glass."""
    region = cutting(index)
    tint = {
        CLARET: ("365863", "3b4756", "5a535a")[index],
        RIM: "927357", HONEY: "eddaae", "491631": "32403e",
        "381d35": "65524a", "1f2648": "112a33", "a14643":"ab8c50",
        "542338": "4e4b45", "3d1c30":"253d3c", "a07251":"c2985d",
        "cc915e": "c0a376", "cd724e": "d0aa72", "f0b467":"dbc58b",
    }
    for p in region["paths"]:
        p["colour"] = tint.get(p["colour"],p["colour"])
    return region


def stocks():
    return dict(
        gallery=dict(slot=21, kind="stained", panes={f"vine{i}": gallery(i) for i in range(3)},
                     resolution=2048, span=4.1666667, roughness=.393, depth=.004,
                     emission=[1.91, 1.871, 1.213]),
        glass=dict(slot=19, kind="stained", panes={f"vine{i}": cutting(i) for i in range(3)},
                   resolution=2048, span=4.1666667, roughness=.294, depth=.004,
                   emission=[2.5, 1.972, 1.665]),
        nectar=dict(slot=30, kind="stained", panes={"sepal": sepal()}, resolution=256,
                    span=.493, roughness=.342, depth=.0027, emission=[3.642,2.458,1.199]),
        lumen=dict(slot=20, kind="stained", panes={"flower": flower()}, resolution=512,
                   span=.693, roughness=.257, depth=.003, emission=[5.87, 4.192, 2.16]))


def lancet(at, index, scale=1, plain=False, material="glass"):
    """Leaded sections bedded in the wall behind an outer rib and two colonettes."""
    f = scale
    frame = [((x-64)*.01*f, (390-y)*.01*f) for x, y in OUTLINE]
    points = [(x,y,.046) for x,y in frame]
    parts = [piece("panel", "shade", (0, 0, -.024), points=frame[::-1], depth=.072),
             piece("glazing", material, (0, 1.95*f, .031), pane=f"vine{index%3}",
                   width=1.28*f, height=3.9*f, depth=.024, came=.009),
             line("iron", (0, 0, .021), [*points, points[0]], .042, 7),
             block("calcite", (0, -.06, 0), (1.72*f, .141, .49), .025),
             block("plinth", (0, -.181, -.032), (1.599*f, .102, .314), .02),
             block("iron", (0, .78*f, .073), (1.36*f, .035, .031), .006,
                   repeat=along(3, 0, .749*f))]
    for m, g, depth, width in [("plinth",1.08,-.013,.11), ("calcite",1.28,.031,.071)]:
        path = [(x*g, 2.77*f+(y-2.77*f)*g, .034) for x, y in frame]
        parts.append(line(m, (0, 0, depth), path[7:]+path[:6], width, 9))
    for s in (-1, 1):
        parts += [
            turn("nosing", (.733*s*f, 0, .078), [(.142, 0), (.145, .143), (.115, .193),
                  (.087, .228), (.081, 2.52*f), (.119, 2.58*f), (.156, 2.684*f),
                  (.142, 2.697*f), (.154, 2.731*f), (.155, 2.78*f)], 9),
            block("plinth", (.725*s*f, 1.38*f, -.022), (.28, 2.774*f, .145)),
        ]
    if plain:
        return group(at, parts)
    parts += [turn("plinth", (0, 4.103*f, 0),
                   [(.105, -.038), (.156, .057), (.089, .124), (.048, .322)], 7),
              relief("calcite", (0, 4.218*f, .038), .387*f, carved=False)]
    return group(at, parts)


def outer():
    wall = []
    for k in range(4):
        x = 4.344*k
        wall.extend([lancet((x+2.172, site.LANDING+.636, -.133), k),
                     turn("plinth", (x+.339, site.LANDING-.39, .741),
                          [(.157, -.686), (.141, .431), (.111, .688), (.103, 5.79),
                           (.167, 5.89), (.183, 5.918)], 10)])
    return [group((4, 0, -.68), wall, 45),
            group((site.LEFT+.009, 0, 4.882), [
                lancet((-2.534, site.LANDING+.96, 0), 2, 1.031),
                lancet((1.278, site.LANDING+1.528, 0), 1, .923),
                block("nosing", (0, 2.462, .086), (9.89, .153, .219), .025),
                block("plinth", (0, 8.361, .088), (9.99, .309, .182), .019),
            ], 90)]


def bloom(at, radius=.336):
    r = radius
    return group(at, [
        piece("glazing", "lumen", (0,0,.026), pane="flower", width=2*r, height=2*r,
              depth=.036, came=.013),
        piece("rim", "plinth", (0,0,0), orbit=r*1.07, radius=r*.143, sides=9, segments=32),
        piece("rim", "gilt", (0,0,.061), orbit=r, radius=r*.049, sides=8, segments=32),
        piece("rim", "calcite", (0,0,.047), orbit=r*1.18, radius=r*.114, sides=9, segments=32),
    ])


def seedlight():
    """Three small leaves glazed into one carved stone wheel."""
    groups = []
    width, length = .341,.487
    for angle in (0,-120,120):
        def loop(m, scale, depth, wire):
            path = [((x/160-.5)*scale*width,(.5-y/240)*scale*length,depth)
                    for x,y in SEPAL]
            return line(m,(0,.273,0),path,wire,8,closed=True)
        groups.append(dict(rotate=(0,0,angle),items=[
            piece("glazing","nectar",(0,.273,.032),pane="sepal",width=width,height=length,
                  depth=.036,came=.008),
            loop("iron",.972,.04,.016),
            loop("gilt",1.014,.053,.008),
            loop("plinth",1.097,.018,.033),
            loop("calcite",1.147,.052,.016),
        ]))
    groups += [piece("orb","gilt",(0,0,.052), radius=.077, segments=12,latitudes=7),
               piece("rim","iron",(0,0,.034), orbit=.087,radius=.022, sides=8,segments=16)]
    return group((0,2.364,.217),groups,name="seedlight")


def underspring(s):
    """Two ribs rise to the stalk. Light passes through the scrolls between."""
    def curve(m, side, lift, depth, width):
        return line(m,(0,0,depth),[(s*(1.965+side),.093,0),
                    (s*(1.967+side),1.061,0),(s*.748,1.357+lift,0),
                    (0,2.052+lift,0)],width,10,cubic=17)
    leaves = [
        curve("plinth",0,0,.075,.087),
        curve("calcite",.021,.026,.148,.037),
        curve("iron",-.052,-.049,.135,.022),
        curve("gilt",-.062,-.058,.151,.009),
        line("iron",(0,0,.082),[(s*1.944,.267,0),(s*1.811,.793,0),
             (s*.854,1.747,0),(s*.326,2.051,0)],.024,cubic=14),
        line("nosing",(0,0,.123),[(s*1.751,.811,0),(s*1.407,1.476,0),
             (s*1.219,1.628,0),(s*.984,1.689,0),(s*.753,1.737,0),
             (s*.778,1.472,0),(s*1.024,1.541,0)],.038,cubic=7,end_radius=.023),
        line("nosing",(0,0,.119),[(s*1.179,1.592,0),(s*.917,1.785,0),
             (s*.665,2.111,0),(s*.464,1.959,0),(s*.346,1.889,0),
             (s*.472,1.748,0),(s*.544,1.859,0)],.039,cubic=7,end_radius=.027),
        line("iron",(0,0,.064),[(s*1.851,.533,0),(s*1.622,1.095,0),
             (s*1.463,1.227,0),(s*1.342,1.214,0),(s*1.164,1.197,0),
             (s*1.233,1.361,0),(s*1.315,1.311,0)],.024,cubic=7,end_radius=.015),
    ]
    for x,y,z in [(1.025,1.54,.122),(.545,1.859,.119),(1.315,1.314,.064)]:
        leaves.append(piece("orb","gilt",(s*x,y,z),radius=.036,segments=8,latitudes=5))
    return leaves


def triple():
    """A trefoil of three glowing leaves, seen from either end of the vault."""
    h = site.PORTAL_HEIGHT
    # The outer mouldings should still show above the trefoil from the walk.
    rise, w = 2.133, 3.96
    groups = [
        piece("arch", "plinth", (0,0,.018), span=w, rise=rise, thickness=.139, depth=.226,
              joint=.007),
        piece("arch_rail","nosing", (0,0,.161), span=w, rise=rise, offset=.01, radius=.053),
        piece("arch_rail","calcite", (0,0,.11), span=w, rise=rise, offset=.127, radius=.062),
        piece("arch_rail","iron", (0,0,.127), span=w, rise=rise, offset=.2, radius=.035),
        piece("arch","plinth", (0,0,.034), span=4.334, rise=2.908, depth=.29,
              thickness=.087, bevel=.01, joint=.005, wear=.719),
        piece("arch_rail","calcite",(0,0,.147), span=4.311, rise=2.941, offset=.039, radius=.043),
    ]
    for s in (-1, 1):
        cx = s*1.992
        groups.extend([
            *underspring(s),
            turn("nosing", (cx,-h,0), [(.213,0),(.225,.244),(.183,.333),(.148,.449),(.15,.487),
                 (.097,.553),(.098,h-.453),(.137,h-.348),(.164,h-.139),(.214,h-.103),(.208,h)],
                 14),
        ])
    groups.extend([seedlight(), group((0,0,.034),[seedlight()],180,name="return_face"),
                   line("iron",(0,2.364,0),[(0,0,-.224),(0,0,.253)],.063,10),
                   line("copper",(0,2.121,0),[(0,0,-.23),(0,0,.25)],.042,8),
                   pear((0,1.788,.225), "gilt", .367, (172,0,0))])
    # Suspend the gilt pear from the inner rib. The ring leans out
    # towards the stalk, with both ends captive in turned sockets.
    groups += [
        turn("copper",(0,2.031,.163),[(.039,-.068),(.068,-.047),
             (.089,-.025),(.111,.029),(.083,.108)],10),
        piece("rim","iron",(0,1.923,.198),orbit=.084,radius=.023,
              sides=7,segments=16,rotate=(-14,0,0)),
        turn("gilt",(0,1.795,.222),[(.082,-.034),(.079,-.014),
             (.052,.031),(.038,.067)],9),
    ]
    return group((0, site.LANDING+h, .279), groups)


def brazier(side):
    # Centre of the flame. Both the casting and the two light beams
    # use this anchor on the 1.45 m face of the gate pier.
    return (3.151*side, site.LANDING+2.996, 1.928)


def shoe(side):
    """The brazier sits on two scrolled cheeks, well above the fight."""
    from .carving import droplight
    x,y,z = brazier(side)
    plate = 1.456-z
    parts = [
        group((0,0,0),droplight()),
        block("iron",(0,-.071,plate/2+.021),(.193,.082,.578),.019),
        block("iron",(0,-.097,plate),(.281,.607,.073),.017),
        block("copper",(0,-.361,plate+.039),(.181,.166,.021),.009,rotate=(0,0,45)),
        turn("iron",(0,0,0),[(.04,-.14),(.064,-.127),(.077,-.077),
             (.072,-.062),(.078,-.042),(.135,.004)],12),
    ]
    for s in (-1,1):
        for h in (-.28,.116):
            parts.append(turn("verdigris",(.091*s,h,plate+.036),
                         [(.028,0),(.025,.01),(.016,.022)],6,rotate=(90,0,0)))
        parts.extend([
            line("iron",(.066*s,0,0),[(0,-.333,plate),(0,-.309,-.212),
                 (0,-.111,-.27),(0,-.101,.022)],.021,7,cubic=9),
            line("copper",(.067*s,0,0),[(0,-.111,-.263),(0,-.233,-.299),
                 (0,-.206,-.385),(0,-.118,-.406)],.013,6,cubic=8,end_radius=.016),
        ])
    return group((x,y-site.LANDING-.222,z),parts)


def gateway():
    """Deep reveal and clerestory. Vertical members rise out of the landing."""
    from .carving import capital, archivolt, droplight
    from . import vestry
    y, h = site.LANDING, site.PORTAL_HEIGHT
    span, rise = site.PASSAGE, site.PORTAL_RISE
    records = [triple(), group((0, y+h, 1.062), archivolt(span, rise, elaborate=True)),
               group((0,y,0),vestry.surround())]
    for s in (-1,1):
        parts = [
            group((s*2.451, h, 1.092), capital(.487)),
            turn("nosing", (s*2.451,0,1.092),
                 [(.278,0),(.282,.11),(.273,.31),(.213,.363),(.156,.397),(.139,.509),
                  (.149,h-.596),(.194,h-.55)], 12),
            turn("calcite", (s*2.718,0,.987),
                 [(.169,0),(.172,.201),(.129,.423),(.081,.494),(.081,h-.27),(.153,h)], 10),
            block("nosing", (s*2.574, h-.091, 1.078), (.896,.227,.793), .034),
            shoe(s),
        ]
        for z in (-.99, -4.133, -7.344):
            parts.extend([
                turn("calcite", (s*2.118,0,z), [(.233,0),(.251,.22),(.191,.313),(.178,.409),
                     (.131,.45),(.129,h-.413),(.197,h-.341),(.225,h-.182),(.224,h)], 12),
                group((s*2.124,h,z),capital(.421, carved=False))])
        records.append(group((0,y,0),parts))
    for k in range(3):
        z = -1.019-3.151*k
        records.append(group((0,y+h,z),archivolt(4.181, 2.771, 9, False)))
        if k != 1:
            at = ((-1.339 if k == 0 else 1.339),y+4.121,z)
            records += [line("iron",at,[(0,.014,0), (0,1.255,0)],.017,6),
                        group(at,droplight())]
    return records
