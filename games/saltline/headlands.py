"""North Reach light station and the fractured cliffs along the rescue route."""
from math import cos, sin, tau
from random import Random

import basalt
from workshop import Part, X, Y, Z, art, shift


# Anchor the whole station beyond the water a missed jump carries the truck into.
STATION_XZ = (46, -119)


# Only the Fresnel optic burns at full strength. The keeper's windows
# use a much fainter emission mask on the same material sheet.
MATERIALS = {
    # Lime wash and the red daymark on the tower.
    "lime": ("e7dfc7", 172, 2, 0), "oxide": ("c72c19", 124, 9, 0),
    "course": ("766f64", 196, 0, 0), "mortar": ("c9bdae", 185, 0, 0),
    # Rain-darkened iron, old copper, brass and the lamp.
    "iron": ("1a2526", 88, 98, 0), "copper": ("3b574f", 85, 118, 0),
    "brass": ("c39857", 79, 159, 0), "optic": ("ffd47f", 42, 4, 255),
    # Keeper's quarters and weather screens.
    "window": ("ffac54", 57, 14, 15), "lead": ("25353a", 68, 67, 0),
    "slate": ("363b3e", 111, 32, 0), "tile": ("9a3521", 107, 28, 0),
    "timber": ("5f3723", 161, 5, 0), "moss": ("93732e", 205, 0, 0),
    "paint": ("e6ddbf", 96, 7, 0), "door": ("284a47", 114, 17, 0),
}


def weather():
    rng = Random(501)
    tile = 96
    maps = [], [], []
    for row in range(4):
        for j in range(tile):
            colour, relief, finish = bytearray(), bytearray(), bytearray()
            for mat in list(MATERIALS)[4*row:4*row+4]:
                pigment, rough, metal, glow = MATERIALS[mat]
                pigment = bytes.fromhex(pigment)
                for i in range(tile):
                    grit = rng.gauss(0, 1)
                    plume = sin(i*.14+.3*cos(j*.22))+cos(.048*i+.11*j)+.42*cos(.63*i+.058*j)
                    streak = max(0, sin(.46*i+.19*plume)+.5*sin(1.38*i)-.48)
                    value, dx, dy = 6*grit, 2*grit, 3*grit
                    if mat in ("lime", "oxide", "mortar", "course"):
                        value += 6*plume-20*streak*(.7+cos(.071*j))
                        value -= max(0, j-74)*(.7+.9*streak)
                        dx, dy = 14*grit, 9*plume
                        step = 12 if mat == "course" else 24
                        if j % step == 0 or (i+step*((j//step) % 2)) % (2*step) == 0:
                            value -= 21 if mat == "course" else 8
                            dy -= 18
                    elif mat in ("slate", "tile"):
                        joint = (i+8*(j//8 % 2)) % 16
                        value += 8*plume-23*(j % 8 == 0 or joint == 0)
                        dy = 46 if j % 8 == 0 else -8
                    elif mat == "optic":
                        value = 35-130*abs(.5-j/tile)+8*cos(1.3*j)
                        dy = 52*sin(1.3*j)
                    elif mat == "moss":
                        value += 32*plume-58*streak
                    else:
                        value += 8*plume-14*streak
                    colour.extend(basalt.byte(c+value) for c in pigment)
                    relief.extend((basalt.byte(128+dx), basalt.byte(128+dy), 245))
                    finish.extend((glow, basalt.byte(rough+3*grit), metal))
            for layer, scan in zip(maps, (colour, relief, finish)):
                layer.append(scan)
    for name, pixels in zip(("whitewash", "stucco", "patina"), maps):
        art.png(name, tile*4, tile*4, pixels)


class Station(Part):
    def __init__(self):
        self.mesh = art.Mesh("whitewash")

    def face(self, points, mat, flip=False, normals=None, uvs=None):
        row, col = divmod(list(MATERIALS).index(mat), 4)
        uv = uvs or [(0, 1), (1, 1), (1, 0), (0, 0)]
        self.mesh.face(points, normals=normals,
                       uv=[((col+.06+.88*u)/4, (row+.06+.88*v)/4) for u, v in uv])

    def turn(self, profile):
        # A continuous profile keeps the ornament around the gallery and the
        # lantern drum circular. Each paint band wraps in quarter turns.
        rings = []
        n = 32
        for y, radius, mat in profile:
            ring = [radial(i*tau/n, y, radius) for i in range(n)]
            if rings:
                py, pr, prev = rings[-1]
                for i in range(n):
                    j = (i+1) % n
                    normal = [art.unit(radial(k*tau/n, pr-radius, y-py)) for k in (i, j, j, i)]
                    a = (i % 8)/8
                    self.face([prev[i], prev[j], ring[j], ring[i]], mat, normals=normal,
                              uvs=[(a, 1), (a+.125, 1), (a+.125, 0), (a, 0)])
            rings.append((y, radius, ring))

    def export(self, lines, body, key, name, desc, pos, yaw=0, lit=True):
        self.mesh.export(name, desc, normal_map="stucco", finish_map="patina", assembly=True)
        dims = tuple(max(axis)-min(axis) for axis in zip(*self.mesh.edges))
        body(key, dims, pos, art.turn(yaw))
        lines.extend([f"{key}.collision off", f"{key}.model models/{name}.gltf"])
        if lit:
            lines.append(f"{key}.emission 24 16 6 mask")


def radial(angle, y, r):
    return r*sin(angle), y, r*cos(angle)


def sash(m, centre, angle, width, height, door=False):
    right, out = art.yaw(angle, X), art.yaw(angle, Z)
    def moulding(x, y, z, w, h, depth, mat):
        m.box(shift(centre, (right, x), (Y, y), (out, z)), (w, h, depth), mat, (right, Y, out))
    moulding(0, 0, 0, width+.24, height+.23, .3, "mortar")
    moulding(0, 0, .144, width+.08, height+.12, .09, "iron")
    moulding(0, 0, .197, width, height, .042, "door" if door else "window")
    for s in (-1, 1):
        moulding(0, s*(height+.15)/2, .15, width+.38, .14, .3, "paint")
    if door:
        for i in (-1, 1):
            moulding(0, .54*i, .224, width-.24, height*.33, .05, "lead")
        moulding(.34, 0, .27, .107, .22, .08, "brass")
    else:
        moulding(0, 0, .221, .054, height, .055, "lead")
        moulding(0, .105, .229, width, .061, .041, "lead")


def beacon():
    m = Station()
    m.turn([(-1.48, 3.04, None), (.23, 3.02, "course"), (.32, 2.85, "mortar"),
            (.32, 2.67, "course"), (.83, 2.58, "course"), (1., 2.43, "paint"),
            (3.4, 2.24, "lime"), (6.09, 2.01, "oxide"), (8.53, 1.84, "lime"),
            (8.57, 1.97, "oxide"), (8.75, 1.96, "oxide"), (8.94, 2.21, "oxide"),
            (9.13, 2.53, "iron"), (9.24, 2.61, "iron"), (9.42, 2.61, "oxide"),
            (9.42, 1.55, "lead"), (9.56, 1.55, "iron"), (9.61, 1.47, "brass"),
            (10.13, 1.47, "oxide"), (10.23, 1.55, "iron"), (10.34, 1.55, "iron"),
            (10.34, 1.04, "brass"), (10.59, 1.11, "optic"), (11.76, 1.11, "optic"),
            (12.07, .96, "optic"), (12.07, 1.72, "iron"), (12.19, 1.73, "iron"),
            (12.23, 1.61, "brass"), (12.42, 1.62, "iron"), (12.57, 1.36, "copper"),
            (12.92, 1.02, "copper"), (13.19, .45, "copper"), (13.24, .33, "lead"),
            (13.61, .32, "iron"), (13.73, .45, "brass"), (13.84, .04, "iron")])
    m.pipe((0, 13.77, 0), (0, 15.26, 0), .052, "lead", 8, tip=.019)
    m.pipe((0, 14.03, 0), (0, 14.26, 0), .145, "brass", 10, tip=.11)
    for i in range(16):
        a, b = i*tau/16, (i+1)*tau/16
        m.pipe(radial(a, 9.35, 2.5), radial(a, 10.51, 2.5), .043, "iron", 6)
        m.span(radial(a, 8.49, 1.79), radial(a, 9.15, 2.48), .15, .16, "lead")
        for y in (9.92, 10.48):
            m.pipe(radial(a, y, 2.5), radial(b, y, 2.5), .047, "iron", 6)
    # Bronze astragals and diamond panes around the lens.
    for i in range(10):
        a, b = i*tau/10, (i+1)*tau/10
        m.pipe(radial(a, 10.28, 1.47), radial(a, 12.09, 1.47), .06, "iron", 6)
        for side in (-1, 1):
            m.span(radial(a, 11.19+.89*side, 1.47), radial(b, 11.19-.89*side, 1.47),
                   .026, .027, "lead")
    for a in (-2.09, -.52, 1.05, 2.62):
        sash(m, radial(a, 4.62, 2.14), a, .49, .99)
    for a in (-1.48, .09, 1.66, 3.23):
        sash(m, radial(a, 7.25, 1.9), a, .5, 1.02)
    sash(m, radial(0, 1.54, 2.41), 0, 1.13, 2.04, True)
    for j in range(3):
        m.box((0, .33-j*.17, 3.07+.396*j), (1.91, .25, .48), "course")
    return m


def cottage():
    m = Station()
    m.box((0, -.33, 0), (6.51, 1.3, 4.6), "course")
    m.box((0, 1.43, 0), (6.32, 2.62, 4.4), "lime")
    for s in (-1, 1):
        m.face([(3.16*s, 2.71, 2.2*s), (3.16*s, 2.71, -2.2*s), (3.16*s, 4.21, 0)], "lime")
        m.span((-3.44, 2.65, 2.4*s), (3.44, 2.65, 2.4*s), .16, .21, "paint")
        eave = art.unit((0, .676, -s))
        m.box((0, 3.51, 1.23*s), (6.86, .174, 3.04), "tile",
              (X, art.cross(eave, X) if s == -1 else art.cross(X, eave), art.mul(eave, -s)))
        for end in (-1, 1):
            m.pipe((3.11*end, .16, 2.32*s), (3.11*end, 2.64, 2.32*s), .059, "lead", 6)
            m.span((3.36*end, 4.38, 0), (3.36*end, 2.66, 2.49*s), .15, .21, "slate")
        sash(m, (1.9*s, 1.56, 2.2), 0, 1.13, 1.23)
        sash(m, (-3.16, 1.6, 1.09*s), -tau/4, .87, 1.13)
    sash(m, (0, 1.18, 2.2), 0, 1., 1.94, True)
    m.pipe((-3.48, 4.37, 0), (3.48, 4.37, 0), .134, "slate", 10)
    m.box((1.87, 4.21, .71), (.81, 2.09, .76), "mortar")
    m.box((1.87, 5.29, .71), (.96, .18, .9), "slate")
    for x in (1.67, 2.07):
        m.pipe((x, 5.32, .71), (x, 5.76, .71), .143, "oxide", 10)
        m.pipe((x, 5.73, .71), (x, 5.86, .71), .17, "course", 10)
    return m


def landing():
    """A low shelter wall and the stair to a boat landing at high water."""
    m = Station()
    rng = Random(751)
    for wall in (((-6, -2), (-5.83, 2.67), (-3.26, 4.18)),
                 ((-.87, 5.19), (4.11, 6.32), (9.24, 5.63), (11.26, 4.31))):
        for (x, z), (u, v) in zip(wall, wall[1:]):
            m.span((x, .06, z), (u, .06, v), .42, .94, "course")
            m.span((x, .56, z), (u, .56, v), .51, .11, "mortar")
        for x, z in wall:
            m.box((x, .17, z), (.56, 1.33, .57), "mortar")
            m.box((x, .86, z), (.67, .13, .71), "slate")
    # The steps cut diagonally across the fractured rock.
    run = art.unit((-.83, 0, .56))
    across = art.cross(Y, run)
    top = (-1.75, .18, 8.73)
    def step(i, side=0, up=0):
        return shift(top, (run, .34*i), (Y, up-.17*i), (across, side*.735))
    m.box((-1.73, -.76, 8.02), (2.31, 1.84, 1.91), "course")
    m.span(step(-1, up=-1.62), step(20, up=-1.62), 1.7, 2.56, "course")
    for i in range(21):
        m.box(step(i, up=-.19), (1.66, .38, .34), "course", (across, Y, run))
        m.box(step(i), (1.81, .115, .367), "course", (across, Y, run))
        if i % 4 == 0:
            for side in (-1, 1):
                m.pipe(step(i, side), step(i, side, .86), .042, "iron", 6)
    for side in (-1, 1):
        m.pipe(step(0, side, .85), step(20, side, .85), .057, "iron", 7)
    m.box(step(23, up=-1.36), (2.51, 3.46, 2.74), "course", (across, Y, run))
    m.box(step(23, up=.33), (2.65, .195, 2.92), "mortar", (across, Y, run))
    # Two mooring bitts and a galvanised ladder down the sea face.
    for side in (-1, 1):
        m.pipe(step(26, side, .74), step(26, side, 1.28), .096, "iron", 8)
        m.pipe(step(26, side, 1.23), step(26, side, 1.34), .142, "iron", 8)
        m.tube([step(26, side*.47, .77), step(26, side*.47, 1.56),
                step(27.84, side*.47, 1.84), step(27.84, side*.47, -1.72)], .046, "lead", 6)
    for i in range(9):
        y = 1.08-.32*i
        m.pipe(step(27.84, -.47, y), step(27.84, .47, y), .037, "lead", 6)
    # Wind flattens the grass along the exposed rim of the yard.
    for x, z in [(-5.65, 3.77), (-5.88, 2.14), (-4.88, 4.05), (-1.16, 5.8),
                 (.23, 6.21), (3.18, 7.21), (5.82, 6.88), (9.65, 4.78)]:
        for _ in range(9):
            u, v = x+rng.uniform(-.62, .62), z+rng.uniform(-.31, .31)
            for _ in range(8):
                a = rng.uniform(-1.3, .82)
                spread = radial(a, 0, .156)
                p = (u, -.21, v)
                q = art.add(p, (rng.uniform(.083, .46), rng.uniform(.42, .85), rng.uniform(.04, .2)))
                pts = [art.sub(p, spread), art.add(p, spread), q]
                m.face(pts, "moss")
                m.face(pts[::-1], "moss")
    return m


def build(lines, body):
    basalt.stone()
    basalt.spindrift()
    # Tide pools at the departure abutment and a broken chimney in the
    # reverse shot. Leave the low winter sun a passage across the water.
    start = basalt.Skerry(499, -2, 32, -.18)
    start.ledge(2, 2, 13, 12, 3.34, n=17, turf=True, crown=.89)
    start.ledge(-6, 3, 5, 6, 4.5, n=12, turf=True)
    start.ledge(-12, 4, 4, 7, 6.32, turf=True)
    start.ledge(-15, -1, 2, 3, 4.23)
    start.scree(0, 3, 13, 10, 11, 2.8)
    start.export(lines, body, 600, "abutment")
    west = basalt.Skerry(121, -38, 13, .154)
    west.ledge(0, 0, 5.3, 6.7, 12.65, n=12, crown=.37, turf=True)
    west.ledge(1, -3, 3.4, 5.5, 7.5, crown=.34)
    west.ledge(-3, 4, 3.6, 4.2, 9.2, crown=.46)
    west.ledge(2.6, 3, 2.6, 3.1, 8.6)
    west.ledge(1.7, 10, 2.9, 3.1, 4, turf=True)
    west.ledge(-7, -3, 3, 2.7, 2.61)
    west.scree(0, 0, 6.5, 8, 23, 3.2)
    for i, h in enumerate((5.1, 7.7, 9.83, 8.19, 5.42, 4.1)):
        west.ledge(4.41-i*.15, -3.2+i*1.12, .91, .92, h, n=6, crown=.64, surf=False)
    west.export(lines, body, 602, "chimney")
    ridge = basalt.Skerry(880, -46, -79, -.18)
    ridge.ledge(0, 0, 5.1, 6.9, 18.3, n=12, crown=.34, turf=True)
    ridge.ledge(3, -1, 4, 5, 15.6, crown=.37)
    ridge.ledge(-2, 5, 3.5, 3, 14.8)
    ridge.ledge(4.5, 4, 3.3, 4., 7.1, turf=True)
    ridge.ledge(9, -5, 3.5, 5.6, 8.4)
    ridge.ledge(12, -6.3, 4.3, 4.2, 4.8)
    ridge.ledge(17, -8, 2.5, 4.8, 2.15)
    ridge.scree(2, -2, 10, 9, 21, 3.15)
    for i, h in enumerate((6.3, 10.74, 13.65, 11., 7.66, 6.13)):
        ridge.ledge(-1.3+1.23*i, 6.44-i*.34, 1.21, 1.38, h, n=6, crown=.61, surf=False)
    ridge.export(lines, body, 604, "sker")
    shoal = basalt.Skerry(248, -18, -38, .32)
    shoal.ledge(-3, 0, 4.1, 5, 3.9, turf=True)
    shoal.ledge(0, 1, 3.1, 4.3, 2.3)
    shoal.ledge(1, -7, 2.5, 4.4, 1.6)
    shoal.scree(-1, -2, 6, 8, 12, 2)
    shoal.export(lines, body, 606, "lowtide")
    # Stair-step beds to the leeward side of the light.
    island = basalt.Skerry(131, *STATION_XZ, -.07)
    floor = 5.15
    island.ledge(3, 0, 12.8, 9.6, floor, n=24, crown=.91, flat=True, turf=True)
    island.ledge(-4, 0, 5.4, 8.7, 4.31, n=14, turf=True)
    island.ledge(3, 7, 9.2, 6, 3.31, n=14, turf=True)
    island.ledge(-5, 7, 6.1, 4.1, 2.75, n=11)
    island.ledge(-11, -5, 3.6, 4.3, 4.9, n=9, turf=True)
    island.ledge(-13, -2, 2.3, 3.8, 3.45)
    island.ledge(-15, 2.8, 1.7, 3, 1.56)
    island.ledge(11, 4, 6, 9, 4.2, turf=True)
    island.ledge(14, 0, 7, 5, 2.9)
    island.ledge(18, -2, 5.5, 4.3, 2)
    island.scree(2, 1, 15, 11, 42, 2.66)
    for i, h in enumerate((3.41, 4.18, 3.94, 4.86, 4.33, 3.93)):
        island.ledge(-7.3+.74*i, 4.6+.64*i, .83, 1.04, h, turf=True, n=6, crown=.76, surf=False)
    island.export(lines, body, 610, "headland")
    weather()
    beacon().export(lines, body, 612, "northlight", "North Reach sector light with iron gallery and brass lens",
                    (island.x, floor, island.z), -.53)
    cottage().export(lines, body, 613, "keepers", "Limewashed keeper's quarters below a tiled ridge",
                     (island.x+6.6, floor, island.z+1.6), -.215)
    landing().export(lines, body, 622, "landing", "Stone steps from the walled light station to the tideline",
                     (island.x, floor, island.z), lit=False)
    # Needles below the broken span, then the low shore of the sound.
    tooth = basalt.Skerry(912, 29, -157, .21)
    tooth.ledge(0, 0, 4.5, 6, 11.93, n=11, crown=.28)
    tooth.ledge(-4, -1, 4, 3, 5.76, turf=True)
    tooth.ledge(1, 3, 3, 5.2, 9.13, crown=.42)
    tooth.ledge(-8, -4.5, 3.9, 4.2, 5.7)
    tooth.ledge(-13, -6, 2.1, 3, 2.55)
    tooth.scree(-2, -1, 9, 7, 16, 2.74)
    tooth.export(lines, body, 614, "needles")
    bar = basalt.Skerry(2701, -24, -152, -.11)
    bar.ledge(0, 0, 4.5, 5.5, 3.8, turf=True)
    bar.ledge(-3, -5, 5.5, 6, 2.6)
    bar.ledge(3, 2, 3, 2, 1.6)
    bar.scree(0, 0, 6, 6, 10, 2.03)
    bar.export(lines, body, 616, "bar")
    spit = basalt.Skerry(73, -32, -250, .12)
    spit.ledge(-6, -1, 10, 9, 8.7, turf=True)
    spit.ledge(2.5, 1, 6.8, 4.3, 5.9, turf=True)
    spit.ledge(-6, -7, 5.2, 7.6, 10.1, turf=True)
    spit.ledge(6.6, 3, 5, 5, 3.1)
    spit.ledge(13, 7, 3, 3, 2.4)
    spit.scree(0, 0, 12, 8, 20, 2.4)
    spit.export(lines, body, 618, "spit")
    far = basalt.Skerry(881, 129, -219, -.25)
    far.ledge(3, 5, 11, 7, 9.53, n=17, turf=True)
    far.ledge(7, 7, 8, 6, 13.45, crown=.42, turf=True)
    far.ledge(-3, -4, 8.5, 6, 8.4, turf=True)
    far.ledge(-6, -6, 7, 5, 6.3, turf=True)
    far.ledge(-13, -9, 4.6, 7, 4.3)
    far.ledge(-15, -16, 4, 4, 2.9)
    far.ledge(6, -12, 3.8, 3.4, 7.1)
    far.scree(-4, -4, 13, 12, 21, 3.81)
    far.ledge(-21, -19, 6, 4.6, 2.7)
    far.ledge(-12, 17, 7, 6, 5.6)
    far.ledge(-17, 18, 4, 4, 2.7)
    far.ledge(-8, 26, 6.4, 6.6, 1.9)
    far.export(lines, body, 620, "outer")
