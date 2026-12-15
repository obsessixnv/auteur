"""Painted granite headlands and the lighthouse keeper's village."""

from math import cos, sin, tau
from random import Random


IRON = "182c40"
COPPER = "297379"
LIME = "fff0ce"
GOLD = "ffb525"
GLASS = "fff997"
RED = "e23027"


def band(mesh, low, high, paint):
    """Stitch two contours, allowing collapsed tips and gaps between railings."""
    for i, a in enumerate(low):
        color = paint(i) if callable(paint) else paint
        if color:
            j = (i+1) % len(low)
            loop = [a, low[j], high[j], high[i]]
            mesh.face(list(dict.fromkeys(loop)), color)


def beacon(art):
    mesh = art.Mesh()
    # Narrow iron mullions at every third seam, wider panes in between.
    angles = [(i + gap)*tau/12 for i in range(12) for gap in (0, .13, .57)]

    def ring(y, r):
        return [(r*sin(t), y, r*cos(t)) for t in angles]

    def windows(base, placement, pane):
        return lambda i: pane if (i-placement) % 9 in (1, 2) else base

    def lens(color):
        return lambda i: IRON if i % 3 == 0 else color

    edge = ring(-.04, 0)
    for y, r, color in [
        (-.04, .69, IRON), (.085, .69, "354554"), (.14, .63, "758084"),
        (.14, .55, "b6ad91"), (.23, .54, windows(LIME, -3, IRON)),
        (.5, .51, windows(LIME, -3, COPPER)), (.54, .505, windows(LIME, -3, IRON)),
        (.68, .49, LIME), (.75, .48, RED), (.9, .465, windows(RED, 0, IRON)),
        (.94, .46, windows(RED, 0, GLASS)), (1.14, .44, RED),
        (1.28, .425, LIME), (1.46, .405, windows(LIME, -3, IRON)),
        (1.5, .4, windows(LIME, -3, GOLD)), (1.63, .39, LIME),
        (1.81, .37, RED), (1.97, .35, windows(RED, 0, IRON)),
        (2.01, .345, windows(RED, 0, GLASS)), (2.15, .33, RED),
        (2.18, .4, IRON), (2.29, .5, LIME), (2.32, .59, IRON),
        (2.37, .59, IRON), (2.37, .33, COPPER), (2.54, .33, RED),
        (2.57, .365, IRON), (2.61, .365, GOLD), (2.64, .35, IRON),
        (2.73, .35, lens("ff9423")), (2.8, .35, lens(GOLD)),
        (2.81, .35, lens("d27314")), (2.95, .35, lens(GLASS)),
        (2.96, .35, lens("d27314")), (3.03, .35, lens(GOLD)),
        (3.12, .35, lens("ff9423")), (3.15, .465, IRON), (3.19, .465, IRON),
        (3.22, .45, COPPER), (3.43, .22, lens(COPPER)), (3.48, .1, COPPER),
        (3.53, .1, IRON), (3.53, .035, GOLD), (3.62, .035, IRON),
        (3.66, .067, GOLD), (3.71, .044, GOLD), (3.77, 0, IRON)
    ]:
        next_edge = ring(y, r)
        band(mesh, edge, next_edge, color)
        edge = next_edge

    edge = ring(2.37, .59)
    for y, r, solid in [(2.47, .59, False), (2.49, .59, True),
                         (2.605, .59, False), (2.635, .59, True), (2.635, .56, True)]:
        next_edge = ring(y, r)
        bars = lambda i: IRON if solid or i % 3 == 0 else None
        band(mesh, edge, next_edge, bars)
        band(mesh, next_edge, edge, bars)
        edge = next_edge
    mesh.export("beacon", "Striped light with iron gallery, Fresnel lens and copper cupola")


def cottage(art, name, wall, roof, trim, height):
    mesh = art.Mesh()
    # The long wall faces the water. Board shutters flank two gilt windows.
    xs = [-.52, -.42, -.36, -.29, -.27, -.2, -.14, -.1,
          .1, .14, .2, .27, .29, .36, .42, .52]
    zs = [-.32, -.1, .1, .32]

    def perimeter(y):
        return ([(x, y, .32) for x in xs[:-1]] + [(.52, y, z) for z in zs[:0:-1]]
                + [(x, y, -.32) for x in xs[:0:-1]] + [(-.52, y, z) for z in zs[:-1]])

    edge = perimeter(-.08)
    for h, shade in [(.06, "74655d"), (.19, wall), (.28, GOLD), (.305, IRON),
                     (.4, GLASS), (.455, wall), (.5, wall)]:
        def color(i):
            j = i % (len(edge)//2)
            if h <= .06:
                return shade
            if j == 7 and h <= .455:
                return IRON if h == .455 else trim
            if .28 <= h <= .4:
                if j in (1, 5, 9, 13):
                    return trim
                if j in (3, 11):
                    return IRON
                if j in (2, 4, 10, 12, 16):
                    return shade
            return wall

        next_edge = perimeter(2*height*h)
        band(mesh, edge, next_edge, color)
        edge = next_edge

    for side in (-1, 1):
        a, b = .32*side, -.32*side
        x = .52*side
        mesh.face([(x, height, a), (x, height, b), (x, height+.34, 0)], wall)
        # Each overlapping course casts a narrow shadow on the row below.
        for j in range(5):
            z = side*(.4-j*.08)
            y = height+(j-1)*.085
            eave = [(u*side, y, z) for u in (-.6, -.52, .52, .6)]
            raised = [(u, y+.038, z) for u, _, z in eave]
            ridge = [(u, y+.085, z-side*.08) for u, _, z in eave]
            for i in range(3):
                mesh.face([eave[i], eave[i+1], raised[i+1], raised[i]], "86362b")
                mesh.face([raised[i], raised[i+1], ridge[i+1], ridge[i]], roof)
            mesh.face([eave[0], raised[0], ridge[0]], trim)
            mesh.face([eave[-1], ridge[-1], raised[-1]], trim)

    # Square chimney starts at the end of the ridge.
    edge = None
    for dy, r, color in [(.27, .07, wall), (.34, .07, wall), (.52, .07, wall),
                         (.52, .09, IRON), (.59, .09, "b7452a"), (.59, 0, IRON)]:
        corners = [(.45+i*r, height+dy, .07+j*r) for i, j in [(-1, 1), (1, 1), (1, -1), (-1, -1)]]
        if edge:
            band(mesh, edge, corners, color)
        edge = corners
    mesh.export(name, "Gabled fishing cottage with chimney, painted shutters and tiled roof")


def cliff(art, reef):
    mesh = art.Mesh()
    rng = Random(art.SEED + (3 if reef else 5))
    # Keep one rock fault through several strata. Taller outcrops break the
    # silhouette while the top has a flat centre for the village foundations.
    count = 27 if reef else 38
    faults = [(i*tau/count, rng.uniform(.86, 1.09), rng.uniform(-1, 1)) for i in range(count)]
    slate = ["283f59", "395772", "485e74", "566f80", "6e8283"]
    grass = ["789d3c", "99b844", "b2c854", "a6bf45"]
    if reef:
        profile = [
            (0, -.38, 0, IRON), (1.18, -.215, 0, "67dbd7"), (1.04, -.195, .009, "ddfff1"),
            (.93, -.17, .01, "80dacc"), (.85, -.08, .055, slate[:2]),
            (.71, .18, .14, slate), (.6, .24, .12, slate[2:]),
            (.49, .255, .09, "e6ad65"), (.35, .43, .14, slate),
            (.23, .47, .12, slate[2:]), (0, .49, 0, "d7c299")
        ]
    else:
        profile = [
            (0, -.38, 0, IRON), (2.04, -.21, 0, "67dbd7"), (1.96, -.2, .009, "ddfff1"),
            (1.82, -.165, .02, slate[:2]), (1.76, .12, .095, slate),
            (1.58, .34, .08, slate[2:]), (1.54, .4, .065, "c99855"),
            (1.48, .485, .055, grass[:2]), (1.33, .515, .025, grass),
            (.93, .53, 0, grass), (0, .53, 0, grass[1:])
        ]
    edge = None
    for radius, y, lift, paint in profile:
        contour = [(radius*r*sin(a), y+h*lift, radius*r*cos(a)) for a, r, h in faults]
        if edge:
            for i in range(count):
                a, b, c, d = edge[i-1], edge[i], contour[i], contour[i-1]
                for tri in ((a, b, c), (c, d, a)):
                    if len(set(tri)) == 3:
                        mesh.face(tri, rng.choice(paint) if isinstance(paint, list) else paint)
        edge = contour
    mesh.export("reef" if reef else "isle", "Split granite shelf with tide fringe")


def spruce(art, name, height, wide):
    mesh = art.Mesh()
    # A bent trunk and uneven, scalloped skirts keep the firs windblown.
    profile = [(-.08, .066, "634535"), (.3, .054, "73442b")]
    for h, r in [(.28, .31), (.44, .265), (.59, .215), (.74, .146)]:
        profile.extend([(h, r, "133940"), (h+.09, r*.85, "195042"),
                        (h+.26, r*.08, "318059" if h > .5 else "206a51")])
    edge = None
    for y, radius, color in profile:
        contour = []
        for i in range(10):
            a = i*tau/10
            r = radius*wide*(.8 if i % 2 else 1)
            contour.append((r*sin(a)+.11*y*y, y*height-.13*r*(i % 2), r*cos(a)))
        if edge:
            band(mesh, edge, contour, color)
        edge = contour
    band(mesh, edge, [(.11, height+.035, 0)]*len(edge), "318059")
    mesh.export(name, "Atlantic fir bent by the wind")


def steps(art):
    """A flight of stone steps, turning from the light down to the dock."""
    mesh = art.Mesh()
    previous = None
    for i, (x, y, z, dx, dz) in enumerate([
        (-.4, .642, .47, .12, .09), (-.54, .615, .67, .115, .11),
        (-.72, .58, .77, .05, .155), (-.96, .58, .81, .02, .16),
        (-1.16, .58, .88, .08, .15), (-1.32, .58, 1.03, .15, .06),
        (-1.35, .55, 1.16, .16, 0), (-1.35, .45, 1.28, .16, 0),
        (-1.35, .35, 1.40, .16, 0), (-1.35, .25, 1.52, .16, 0),
        (-1.35, .15, 1.64, .16, 0), (-1.35, .07, 1.76, .16, 0)
    ]):
        left, right = (x-dx, y, z-dz), (x+dx, y, z+dz)
        floor = [(x-dx, -.26, z-dz), (x+dx, -.26, z+dz)]
        if previous:
            a, b = previous
            c, d = (left[0], a[1], left[2]), (right[0], b[1], right[2])
            mesh.face([a, c, d, b], "e4bb84" if i % 2 else "efcc99")
            mesh.face([a, base[0], floor[0], c], "79534a")
            mesh.face([b, d, floor[1], base[1]], "906f5d")
            if a[1] > y:
                mesh.face([c, left, right, d], "9c6443")
        previous = left, right
        base = floor
    mesh.face([left, *base, right], "79534a")
    mesh.export("steps", "Granite stairs from the keeper's front door to the quay")


def gorse(art):
    mesh = art.Mesh()
    rng = Random(art.SEED+4)
    # Each tuft grows from the same root. Yellow buds fleck the canopy.
    for k in range(6):
        a = tau*k/6
        height = rng.uniform(.12, .25)
        edge = [(0, -.055, 0)]*6
        for lift, radius, color in [(.37, .1, "537637"), (.78, .09, "81ac31"),
                                    (.95, .055, "a9c639"), (1, 0, GOLD)]:
            contour = [(.15*sin(a)+radius*sin(j*tau/6), height*lift,
                        .1*cos(a)+radius*cos(j*tau/6)) for j in range(6)]
            band(mesh, edge, contour, color)
            edge = contour
    mesh.export("gorse", "Flowering gorse on the cliff path")


def quay(art):
    mesh = art.Mesh()
    edge = None
    for j in range(10):
        z = -.625+j*1.25/9
        next_edge = [(-.29, -.36, z), (.29, -.36, z), (.29, .065, z), (-.29, .065, z)]
        if edge:
            for i, color in enumerate([IRON, "664230", ["cb874f", "b77648", "dda35b"][j % 3], "664230"]):
                k = (i+1) % 4
                mesh.face([edge[i], edge[k], next_edge[k], next_edge[i]], color)
        else:
            mesh.face(next_edge[::-1], "664230")
        edge = next_edge
    mesh.face(edge, "664230")
    mesh.export("quay", "Sun bleached oak wharf")

    mesh = art.Mesh()
    edge = None
    for y, r, color in [(-.48, .125, IRON), (.04, .125, "623a2a"), (.06, .14, IRON),
                        (.11, .14, "e4ab63"), (.16, .125, "623a2a"), (.2, .125, IRON),
                        (.21, .11, "d9955d"), (.21, 0, "a76843")]:
        contour = [(r*sin(i*tau/8), y, r*cos(i*tau/8)) for i in range(8)]
        if edge:
            band(mesh, edge, contour, color)
        edge = contour
    mesh.export("post", "Oak mooring post with rope and iron bands")


def models(art):
    beacon(art)
    cottage(art, "keeper", LIME, RED, COPPER, .55)
    cottage(art, "inn", "ffc977", "c53626", "285377", .72)
    cottage(art, "shed", "ed7147", "324361", LIME, .47)
    cliff(art, True)
    cliff(art, False)
    spruce(art, "spruce", 1.68, 1.09)
    spruce(art, "fir", 1.04, .87)
    quay(art)
    steps(art)
    gorse(art)


def populate(harbor, sign, end):
    rng = harbor.rng
    for x, z in [(10.5*sign, end[1]), (-10.8*sign, -2.6), (-6.3, -7.2), (-2.2, -7.9),
                 (3.3, -7.1), (7.4, -7.8), (-9.8, 5.6), (10.1, 5.6), (-4.8, 7.44), (5.5, 7.7)]:
        harbor.add((x, 0, z), "ball 1.57", model="isle", yaw=rng.uniform(0, tau))
        if x*sign == 10.5:
            turn = 0 if sign > 0 else tau/2
            harbor.add((x, .51, z), "box .4 .4 .4", model="beacon", yaw=turn-.32)
            harbor.add((x, 0, z), "ball .09", model="steps", yaw=turn)
            harbor.add((x+.93*sign, .5, z+.35*sign), "box .4 .4 .4", model="keeper", yaw=turn-.48)
            for dx, dz in [(-1, .37), (-.48, 1.02), (-.1, 1.12), (.55, .91), (1, .84)]:
                harbor.add((x+dx*sign, .5, z+dz*sign), "ball .08", model="gorse", yaw=dx)
            grove = [(dx*sign, dz*sign) for dx, dz in
                     [(-.91, -.58), (-.97, -.08), (.8, -.8), (.45, -.99)]]
        else:
            for dx, name in zip((-.59, .59), rng.sample(["keeper", "inn", "shed"], 2)):
                harbor.add((x+dx, .51, z+rng.uniform(-.24, .23)), "box .4 .4 .4",
                           model=name, yaw=rng.uniform(-.26, .26))
            for dx, dz in [(-.92, .53), (-.2, .72), (.09, .66)]:
                harbor.add((x+dx, .51, z+dz), "ball .08", model="gorse", yaw=dz)
            grove = [(-.84, -.83), (-.4, -.93), (.42, -.89), (.88, -.67), (1.04, .65)]
        for i, (dx, dz) in enumerate(grove):
            harbor.add((x+dx, .49, z+dz), "ball .09", model="fir" if i % 2 else "spruce",
                       yaw=rng.uniform(-1, 1))
    for side in (-1, 1):
        for i in range(8):
            x = side*9.15
            z = -4.5+i*1.25
            harbor.add((x, 0, z), "box .54 .18 1.17", model="quay")
            # Keep the landing clear where the keeper's steps meet the wharf.
            post = z+.51
            if side != sign or not .72 < (post-end[1])*sign < 1.94:
                harbor.add((x, .16, post), "box .22 .44 .2", model="post")
