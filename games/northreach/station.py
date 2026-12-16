"""North Reach lifeboat station. The caller owns the level deck and all mission equipment."""
from math import pi
from pathlib import Path
import shutil

import sea
from workshop import art
import station_coast
import station_stores
import station_fuel
import station_deck
import station_boathouse
import station_works


def lighting(lines):
    shutil.copy(Path(sea.__file__).with_name("dawn.png"), art.MODELS)
    lines += ["world.horizon models/dawn.png 180 .783 0", "world.sun -.27 .23 -1 1 .705 .39 6250",
              "world.skylight .73", "world.ambient .65 .79 1 1010", "world.fog .156 .20 .245 .009",
              "world.reflections on", "world.particles soft"]


def railing(length, count):
    """Origin at the centre of the physical rail, facing into the yard."""
    rail = station_works.Works()
    run = length/2
    for y, r, mat in ((.461, .042, "yellow"), (-.04, .028, "zinc")):
        rail.pipe((-run, y, 0), (run, y, 0), r, mat, 12)
    rail.box((0, -.429, 0), (length, .13, .065), "frame")
    for j in range(count+1):
        x = (run-.105)*(2*j/count-1)
        rail.box((x, -.489, 0), (.207, .042, .24), "zinc")
        rail.box((x, -.016, 0), (.086, .958, .086), "frame")
        rail.box((x, -.292, 0), (.103, .32, .103), "zinc")
        rail.pipe((x-.071, .461, 0), (x+.071, .461, 0), .049, "alum", 10)
        rail.box((x, .307, .046), (.064, .147, .017), "stripe")
        for d in (-1, 1):
            rail.pipe((x+.07*d, -.47, .08), (x+.07*d, -.451, .08), .019, "edge", 6)
    return rail


def piers():
    """Exposed pile bents and diagonal braces around the sea faces."""
    m = station_works.Works()
    for x, z, run, dx, dz in ((-9, -28, 18, 1, 0), (-9, -28, 13, 0, 1),
                               (-18, -25, 9, 1, 0), (-18, -15, 9, 1, 0),
                               (-18, -25, 10, 0, 1), (-9, -15, 31, 0, 1),
                               (-9, 16, 33, 1, 0), (9, -37.5, 21, 1, 0),
                               (9, -37.5, 9.5, 0, 1)):
        def at(d, y):
            return x+dx*d, y, z+dz*d
        count = round(run/3)
        bay = run/count
        m.span(at(0, -.72), at(run, -.72), .41, .35, "concrete")
        for j in range(count):
            u = (j+.5)*bay
            m.box(at(u, -2.52), (.54, 3.94, .54), "concrete")
            m.box(at(u, -1.06), (.68, .47, .68), "frame")
            m.box(at(u, -2.85), (.59, .23, .59), "rust")
            if j:
                m.span(at(u-bay, -.84), at(u, -3.1), .247, .23, "zinc")
    return m


def build(lines, body):
    """Generate yard.gltf for the 18 × .6 × 34 m box centred at (0, -.3, -11)."""
    station_works.coatings()
    station_deck.build(lines, body)
    # Only the four perimeter guards have contact shapes. All four inside
    # faces coincide exactly with the edges of the rectangular floor.
    for i, length, count, pos, yaw in (
        (400, 34, 17, (-9.12, .51, -11), pi/2), (401, 34, 17, (9.12, .51, -11), -pi/2),
        (402, 18.48, 9, (0, .51, -28.12), 0), (403, 18.48, 9, (0, .51, 6.12), pi)
    ):
        name = "sideguard" if i < 402 else "endguard"
        if i % 2 == 0:
            railing(length, count).export(name, "Galvanised posts under a yellow handrail")
        body(i, (length, 1.02, .24), pos, art.turn(yaw))
        lines.append(f"{i}.model models/{name}.gltf")

    dimensions = {}
    def place(key, m, name, desc, pos, yaw=0):
        if name not in dimensions:
            m.export(name, desc)
            dimensions[name] = tuple(max(col)-min(col) for col in zip(*m.mesh.edges))
        body(key, dimensions[name], pos, art.turn(yaw))
        lines.extend([f"{key}.collision off", f"{key}.model models/{name}.gltf"])
        if m.lit:
            lines.append(f"{key}.emission 6 4 2 mask")

    place(406, piers(), "pilebents", "Braced reinforced concrete piers at the cliff edge", (0, 0, 0))
    station_coast.build(lines, body)
    station_boathouse.build(lines, place)
    station_fuel.build(lines, place)
    station_stores.build(lines, place)
