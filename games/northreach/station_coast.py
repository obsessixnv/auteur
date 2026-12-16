"""Station foreshore, the light across the sound and the deep-water berth."""
import basalt
import boatyard
import headlands
import sea
from workshop import art


WATER = -3.5


def headland(lines, body, key, name, rocks):
    def shore(i, size, pos):
        # The spume already includes the original tide datum in its vertices.
        body(i, size, (rocks.x, WATER if i == key else WATER-sea.LEVEL, rocks.z))
    rocks.export(lines, shore, key, name)


def cliffs(lines, body):
    # The yard rests on this shelf. Low fragments under the walkway stop
    # short of its finished surface even where the jointed beds tip upward.
    sill = basalt.Skerry(155, -8.3, -6.5, .15)
    sill.ledge(-1, -3, 5.3, 6, 2.45, n=11)
    sill.ledge(-3, 7, 7.3, 10.1, 2.56, n=13)
    sill.ledge(-8, 3.8, 4.7, 5.4, 4.78, n=11, turf=True)
    sill.ledge(-10.2, 1, 3.8, 4.1, 3.54, turf=True)
    sill.ledge(-13, 2.1, 3, 3.3, 2.86)
    sill.ledge(-7.5, -4.7, 5.1, 4, 2.41)
    sill.scree(-7, 1, 6.3, 6.1, 18, 2.2)
    headland(lines, body, 600, "shelf", sill)

    bow = basalt.Skerry(664, 1, -28, -.18)
    bow.ledge(10, .1, 8.5, 6.3, 2.35, n=13)
    bow.ledge(12, -15.1, 4.6, 5, 3.36, turf=True)
    bow.ledge(-8, 1, 6.3, 4.5, 2.65, n=10)
    bow.ledge(-10, -5, 4.2, 4, 2.83)
    bow.scree(1, -.6, 11, 5, 17, 1.84)
    headland(lines, body, 602, "foreland", bow)

    # A broken row of nearly vertical dykes under a swept grass cap.
    for i, (name, x, z, h, dip) in enumerate((
        ("cleft", -44, -2.47, 1.68, -.17),
        ("scaur", -24, 35, 1.16, .21),
        ("horn", 40, -86, .82, -.11),
        ("spire", 58, 12, 1.71, .18),
    )):
        stack = basalt.Skerry(107+i*57, x, z, dip)
        stack.ledge(0, 0, 5.7, 7.8, 13.41*h, n=12, crown=.39, turf=True)
        stack.ledge(3.2, -.8, 6.9, 6.1, 9.23*h, n=10, crown=.32)
        stack.ledge(-5, 2.4, 3.8, 5.5, 7*h, turf=True)
        stack.ledge(-7.1, 4, 3.1, 4.1, 4.96, turf=True)
        stack.ledge(9.4, -5, 5.2, 4.8, 5.23)
        stack.ledge(13, -7, 4, 3, 3.51)
        stack.ledge(16, -9, 2, 3, 2.8)
        for k, height in enumerate((5.42, 7.84, 9.23, 8.74, 6.51)):
            stack.ledge(2.4+1.16*k, 5-.39*k, 1.14, 1.42, h*height,
                        n=6, crown=.76, surf=False)
        stack.scree(2, 0, 8.4, 7.9, 23, 2.6)
        headland(lines, body, 620+2*i, name, stack)


def light(lines, body):
    x, z, floor = 10.12, -94, 6.35
    island = basalt.Skerry(813, x, z, -.066)
    island.ledge(2, 0, 12.6, 9.7, floor, n=21, crown=.92, flat=True, turf=True)
    island.ledge(-3, 5, 7.7, 7, 4.12, n=12, turf=True)
    island.ledge(7.7, 6.4, 6, 7, 4.83, n=10, turf=True)
    island.ledge(-9, 2, 3.8, 4, 5.96, turf=True)
    island.ledge(-12, -1, 4, 6.9, 3.18)
    island.ledge(-14, 1.2, 2.8, 3.32, 1.61)
    island.ledge(14, 4, 5, 8, 5.36, turf=True)
    island.ledge(18, -2, 6.2, 6.3, 3.7)
    island.scree(1, 2.8, 16, 11, 38, 2.44)
    for i, h in enumerate((3.11, 4.91, 4.53, 5.13, 5.57, 4.44, 3.42)):
        island.ledge(-7+.67*i, 6+.64*i, .81, 1.19, h, n=6, crown=.73, surf=False)
    headland(lines, body, 610, "lanternisle", island)
    floor += WATER
    headlands.weather()
    headlands.beacon().export(lines, body, 612, "northlight", "North Reach sector light",
                              (x, floor, z), -.53)
    headlands.cottage().export(lines, body, 613, "keepers", "Keeper's quarters",
                               (x+6.6, floor, z+1.6), -.215)
    headlands.landing().export(lines, body, 614, "landing", "Stone steps to the tideline",
                               (x, floor, z), lit=False)


def berth(lines, body):
    boatyard.coatings()
    def place(key, m, name, desc, pos, yaw=0):
        m.mesh.export(name, desc, normal_map="yardrelief", finish_map="yardwear", assembly=True)
        size = tuple(max(col)-min(col) for col in zip(*m.mesh.edges))
        body(key, size, pos, art.turn(yaw))
        lines.extend([f"{key}.collision off", f"{key}.model models/{name}.gltf"])
        if m.lit:
            lines.append(f"{key}.emission 9 6 3 mask")

    x, y, z = -38.52, WATER+boatyard.DECK, -64
    place(700, boatyard.wharf(), "yardpier", "Service pier on piles", (x, y, z))
    place(701, boatyard.shed(), "yardshed", "Lifeboat repair shed", (x-2.5, y, z-5))
    place(702, boatyard.crane(), "yardcrane", "Lattice pier crane", (x+7.5, y, z+11), 1.15)
    place(703, boatyard.trawler(), "yardboat", "Pot and net boat", (x-17.48, WATER, z-4))


def build(lines, body):
    sea.surface()
    sea.swell()
    for j in range(5):
        for i in range(5):
            ident = 650+j*5+i
            body(ident, (96, .5, 96), (96*(i-2), WATER, 160-96*j))
            lines.extend([f"{ident}.collision off", f"{ident}.model models/reach.gltf",
                          f"{ident}.flow -.009 .023"])
    basalt.stone()
    basalt.spindrift()
    light(lines, body)
    berth(lines, body)
    cliffs(lines, body)
