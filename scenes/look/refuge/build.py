"""Build the waiting room and a private copy of its local props under target/."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
from shutil import copyfile
import sys

HERE = Path(__file__).resolve().parent
RAIL = HERE.parent / "crossing"
KIT = HERE.parent / "realistic"
sys.path.insert(0, str(RAIL))
import workshop
from coats import maps, signs
from printing import Press
from workshop import Bench, bodies, world, turn_x, turn_y, turn_z

SEED = 53718
UPRIGHT = turn_x(-pi/2)


def parts(source):
    """Read placements, including the original offsets inside multipart props."""
    result = {}
    values = {}
    for line in (source/"show.world").read_text().splitlines():
        if line.startswith("value."):
            k, val = line.split()
            values[k[6:]] = float(val)
        if line and line[0].isdigit():
            key, val = line.split(" ", 1)
            owner, field = key.split(".")
            result.setdefault(int(owner), {})[field] = val
    return result, values


def stage_assets(models):
    # The importer requires each mesh and map below its owning world.
    # Preserve the original recipes, relative buffer names and texture URIs.
    sources = {"rail": RAIL/"models", "kit": KIT, "canteen": HERE.parents[1]/"enamel"}
    images = set()
    figures = {}
    for key in sorted(set(bodies) - {None}):
        if "/" in key:
            tag, name = key.split("/")
            source = sources[tag]
            dest = models/tag
            dest.mkdir(exist_ok=True)
            for ext in (".gltf", ".recipe"):
                copyfile(source/(name+ext), dest/(name+ext))
        else:
            source = RAIL/"models"
            dest = models
        data = json.loads((models/(key+".gltf")).read_text())
        faces = data["meshes"][0]["primitives"][0]["indices"]
        figures[key] = data["accessors"][faces]["count"]//3
        for item in data["buffers"] + data["images"]:
            file = item["uri"]
            if file.startswith("data:"):
                continue
            if file.endswith(".png"):
                images.add(dest/file)
            if not (dest/file).exists():
                copyfile(source/file, dest/file)
    print(f"{len(bodies)} placements, {len(figures)} meshes including "
          f"{sum('/' not in k for k in figures)} new profiles, {len(images)} external maps, "
          f"{sum(figures[k] for k in bodies if k)} triangles before culling")


def prop(w, tag, part):
    shape, *size = part["shape"].split()
    if shape != "box":
        raise ValueError(part)
    q = tuple(map(float, part.get("rotation", "0 0 0 1").split()))
    tint = tuple(float(c)*255 for c in part["colour"].split()) if "colour" in part else None
    return w.body(tuple(map(float, part["position"].split())), tuple(map(float, size)),
                  tint, q, tag+"/"+Path(part["model"]).stem)


def pass_line():
    coach, values = parts(RAIL)
    track = Bench((0, -.67, -10.4))
    # Preserve the grade, axles and near face of 07. The far side is
    # never visible through the waiting room's window.
    for i, part in coach.items():
        if "body" not in part:
            continue
        x, y, z = map(float, part["position"].split())
        if i <= values["last_car"]:
            if i == values["first_wheel"]:
                world.append(f"value.wheels {len(bodies)+1}")
            if z >= 0:
                prop(track, "rail", part)
            if i == values["last_car"]:
                world.extend([f"value.car {len(bodies)}", f"value.grade {values['grade']}",
                              f"value.tyre {values['tyre']}"])
        elif i < 1451:
            if abs(x) < 20 and z >= 0 and not part["model"].endswith("-86.gltf"):
                prop(track, "rail", part)
        elif i <= 1460 or abs(x) < 24:
            prop(Bench((0, 0, -3)), "rail", part)
    # A close, snowy ledge separates the two planes of the valley.
    w = Bench()
    w.body((0, -1.31, -3.1), (32, .94, 8), "F0F6FF")
    rng = Random(SEED)
    for side in (-1, 1):
        for _ in range(9):
            x = side*rng.uniform(3.9, 12)
            w.body((x, -.91, rng.uniform(-6.3, -3)), (.35, 3.17, .35),
                   q=turn_y(rng.uniform(0, tau)), model="rail/snowpine")


def shell(w):
    # Scarlet window apron, cream lining and blue-green shutters.
    for i in range(22):
        w.plank((0, -.054, (i-.5)*.212), (4.4, .108, .21), "spruce")
    for j in range(16):
        y = (j+.5)*.175
        if j < 5 or j >= 14:
            w.plank((0, y, -.074), (4.4, .175, .148), "cherry")
        else:
            w.plank((-1.54, y, -.074), (1.32, .175, .148), "cherry")
            w.plank((1.91, y, -.074), (.58, .175, .148), "ivory")
        for side in (-1, 1):
            w.plank((side*2.15, y, 2), (.14, .175, 4.12), "ivory",
                    "FFDBAD" if side < 0 else "488C9A")
    for x in (-2.03, -.86, 1.60, 2.03):
        w.plank((x, 1.39, .037), (.124, 2.78, .158), "varnish")
        w.plank((x, 1.39, .118), (.036, 2.78, .019), "brass")
        for y in (.22, .82, 2.53):
            w.pin((x, y, .137), .026, .02, "steel")
    for y in (.87, 2.46):
        w.plank((.37, y, .02), (2.57, .086, .291), "varnish", bevel=.013)
    w.plank((.37, 2.219, -.03), (2.45, .045, .081), "cherry")
    for x in (-.38, .12, .62, 1.12):
        w.plank((x, 2.326, -.03), (.038, .184, .067), "varnish")
    # Open skylight with transverse purlins. The key comes from (+.5, 1, +.35).
    for x in (-1.63, 1.76):
        w.plank((x, 2.77, 2), (1.16, .15, 4.42), "spruce")
    for z in (.12, .362, 1.55, 2.19, 2.92, 3.64):
        w.plank((0, 2.65, z), (4.24, .179, .138), "varnish")
    for x in (-1.04, -.44, .53, .95, 1.18):
        w.plank((x, 2.76, 2), (.112, .124, 4.22), "cherry")
    for side in (-1, 1):
        w.post((2*side, 2.08, .206), (1.49*side, 2.61, .206), .113, .106, "spruce")
        w.plank((side*2, 1.36, 2.17), (.153, 2.72, .153), "varnish")


def dial(w):
    # A porcelain roundel, with red quarter hours and a railway emblem.
    pen = Press(448, 448)
    centre = 223.5
    ink, vermilion, gold = map(workshop.RGB, ("172D35", "AB201B", "AA783A"))
    for j in range(60):
        a = j*tau/60
        def at(r):
            return centre+r*sin(a), centre-r*cos(a)
        major = j % 5 == 0
        pen.stroke(at(180 if major else 190), at(197), 7 if major else 3, ink)
        if major:
            pen.text(str(j//5 or 12), *at(152), 31, vermilion if j%15 == 0 else ink, 5)
    for radius, colour, weight in [(202, ink, 2), (175, gold, 1.5), (118, gold, 2.5)]:
        pen.circle(centre, centre, radius, weight, colour)
    pen.path([(188, 155), (202, 141), (211, 147), (224, 129), (242, 151),
              (253, 143), (263, 155)], 4, vermilion)
    coach = signs(RAIL/"carriage.strings")
    pen.text(coach["railway"], centre, 173, 13, ink, 2.6)
    pen.text(coach["year"], centre, 299, 17, ink, 2.6)

    def glaze(u, v):
        grain = workshop.N(u, v, 110, 110)
        c = pen.colour(int(u*pen.w), int(v*pen.h), (255, 242, 210))
        return workshop.mul(c, 1+.038*grain), grain*.03, 113+19*grain, 0

    maps("dial", pen.w, pen.h, glaze, .14)
    name = workshop.turned("station", "dial",
                           [(0, -.006), (.235, -.006), (.235, .006), (0, .006)], 96, True)
    w.body((0, 0, .212), (.47, .47, .012), model=name)


def timepiece(w):
    # Dial centred on a cherry case. The hand, rod and bob are driven
    # from a single pivot, with the time and angle specified by the rule.
    w.plank((0, -.13, 0), (.542, .94, .106), "varnish", bevel=.019)
    for s in (-1, 1):
        w.plank((.257*s, -.13, .058), (.051, .942, .102), "cherry", bevel=.012)
        w.plank((.252*s, -.13, .108), (.009, .942, .015), "brass")
        w.post((0, .48, .016), (s*.329, .311, .016), .076, .202, "varnish")
    w.plank((0, -.62, .019), (.634, .065, .222), "cherry", bevel=.015)
    w.plank((0, -.661, .023), (.562, .027, .182), "brass")
    w.plank((0, -.375, .055), (.422, .423, .018), "ivory", "326979")
    for r, z, depth, finish in [
            (.284, .132, .075, "varnish"), (.267, .179, .036, "brass"),
            (.245, .201, .016, "steel")]:
        w.pin((0, 0, z), r, depth, finish)
    dial(w)
    for a, reach, width, z in [(-11*pi/36, .127, .029, .226), (pi/3, .18, .018, .239)]:
        w.plank((sin(a)*reach*.5, cos(a)*reach*.5, z),
                (width, reach, .011), "steel", q=turn_z(-a))
    pivot = w.pin((0, 0, .259), .023, .044, "brass")
    hand = w.plank((0, .077, .251), (.007, .235, .006), "cherry")
    rod = w.plank((0, -.235, .089), (.018, .47, .023), "brass")
    bob = w.pin((0, -.47, .095), .087, .035, "brass")
    cap = w.pin((0, -.47, .116), .064, .028, "copper")
    world.extend([f"value.pivot {pivot}", f"value.hand {hand}", f"value.rod {rod}",
                  f"value.bob {bob}", f"value.cap {cap}"])


def desk(w):
    for x in (-.665, .665):
        for z in (-.214, .214):
            w.plank((x, -.41, z), (.093, .82, .095), "varnish")
        w.plank((x, -.661, 0), (.064, .074, .506), "cherry")
    w.plank((0, -.114, .219), (1.41, .12, .079), "cherry")
    for j in range(4):
        w.plank((0, -.031, (j-1.5)*.151), (1.55, .062, .150), "spruce", "FFDBAB")
    w.plank((0, -.033, .31), (1.56, .059, .029), "varnish")
    # A folded survey, worn compass, coffee, leather and a pencil.
    kit, _ = parts(KIT)
    marks = w.child((.09, .0003, .035), turn_y(.29))
    for i, part in kit.items():
        if i != 1 and part.get("model"):
            prop(marks, "kit", part)
    w.body((.29, .16, -.127), (.108, .32, .108), q=turn_y(-.61), model="canteen/flask")
    for i, (colour, angle) in enumerate([("B8472D", -.11), ("226068", -.24), ("E49332", .07)]):
        book = w.child((-.286, .045*i, .016), turn_y(angle))
        book.plank((0, .022, 0), (.162, .039, .213), "ivory")
        for y in (.002, .043):
            book.plank((0, y, 0), (.173, .004, .22), "ivory", colour)
        book.plank((0, .022, .108), (.173, .043, .008), "ivory", colour)
        for x in (-.068, -.06, .06, .068):
            book.plank((x, .022, .113), (.003, .041, .002), "brass", bevel=.0004)
    for j in range(9):
        x = -.57 + (j % 4)*.009
        w.plank((x, .0028+j*.0044, -.001), (.18, .004, .248), "ivory", q=turn_y(.13*sin(j)))
    w.plank((.57, .027, -.04), (.252, .054, .281), "cherry")
    for x in (.46, .68):
        w.plank((x, .148, -.04), (.023, .232, .275), "varnish")
    for j, tint in enumerate(["10787C","FDB437","BA3922","B85525","19606F","FAB247"]):
        book = w.child((.489+.032*j, .054, -.027))
        h = .217+.022*cos(3*j)
        book.plank((0, h/2, 0), (.031, h, .185), "ivory", tint)
        for y in (.019, .027, h-.026):
            book.plank((0, y, .093), (.031, .004, .005), "brass")


def bench(w):
    for x in (-.438, .438):
        for z in (-.124, .124):
            w.plank((x, .214, z), (.065, .43, .065), "varnish")
        w.plank((x, .134, 0), (.04, .06, .251), "cherry")
    for j in range(3):
        w.plank((0, .418, (j-1)*.134), (1.1, .063, .132), "varnish")
    for j in range(7):
        w.plank((0, .474+j*.048, .014), (.987, .047, .064), "ivory", "6FB4B7")
    for side in (-1, 1):
        w.plank((side*.47, .609, .051), (.054, .384, .027), "cherry")
        for y in (.502, .763):
            w.pin((side*.47, y, .069), .01, .014, "brass")


def skis(w):
    # Taper the nose as it curves away from the runner.
    runner = workshop.Mesh()
    sections = []
    for y, z, breadth in [(0, 0, .046), (.05, 0, .052), (1, 0, .047),
                          (1.7, 0, .055), (1.81, .009, .057), (1.86, .024, .053),
                          (1.91, .047, .044), (1.943, .074, .029), (1.96, .093, .009)]:
        sections.append([(x, y, z+dz) for x, dz in
                         [(-breadth, -.015), (-breadth, .015), (breadth, .015), (breadth, -.015)]])
    runner.face(sections[0][::-1])
    runner.face(sections[-1])
    for a, b in zip(sections, sections[1:]):
        for i in range(4):
            edge = (a[i-1], a[i], b[i], b[i-1])
            runner.face(edge, [(y/2, .5+2*(x+z)) for x,y,z in edge])
    name = workshop.save(runner, "runner", "cherry", "steam bent ski")
    for side in (-1, 1):
        ski = w.child((side*.127, .003, 0), turn_z(side*.034))
        ski.body((0, 0, 0), (.114, 1.96, .123), model=name)
        for y in (.11, .129, 1.53, 1.56, 1.61):
            ski.plank((0, y, .016), (.098, .017, .005), "ivory")
        for y in (.68, .971):
            ski.plank((0, y, .046), (.085, .108, .084), "steel", bevel=.012)
            ski.plank((0, y+.018, .092), (.091, .037, .017), "brass")
        ski.plank((0, 1.31, .016), (.017, .407, .004), "ivory")
    for s in (-1, 1):
        stick = w.child((.105*s, 0, .117), turn_z(-.088*s))
        stick.pin((0, .678, 0), .009, 1.351, "brass", q=UPRIGHT)
        stick.pin((0, 1.241, 0), .021, .19, "varnish", q=UPRIGHT)
        stick.pin((0, .09, 0), .064, .015, "steel", q=UPRIGHT)


def build(dest):
    if not dest.resolve().is_relative_to(Path("target").resolve()):
        raise ValueError("use a fresh folder under target")
    dest.mkdir(parents=True)
    models = dest/"models"
    models.mkdir()
    workshop.MODELS = workshop.forms.MODELS = workshop.paint.MODELS = models
    workshop.SEED = SEED
    world[0] = "# The Ten-Ten. Rebuild with scenes/look/refuge/build.py."
    pass_line()
    w = Bench()
    shell(w)
    desk(w.child((-.79, .82, .482)))
    timepiece(w.child((-1.384, 1.915, .099)))
    bench(w.child((.627, 0, .389)))
    skis(w.child((1.489, 0, .519), turn_x(-.184)))
    world.extend((HERE/"cameras.txt").read_text().splitlines())
    world.append("world.complete")
    stage_assets(models)
    for recipe in models.glob("*.recipe"):
        recipe.write_text(recipe.read_text().replace("Cima Alta,", "The Ten-Ten,"))
    (dest/"show.world").write_text("\n".join(world)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    build(parser.parse_args().dest)
