"""The upper landing. Only the props and the two existing contact surfaces."""
from contextlib import contextmanager
import json
from math import hypot, pi, tau
from pathlib import Path
from random import Random
from shutil import copyfile
import sys

HERE = Path(__file__).resolve().parent
# The existing prop builders add their own helper folders to the import
# path. Restore the caller's path before it looks for its own build.py.
_paths = sys.path[:]
try:
    sys.path.insert(0, str(HERE.parents[2]))
    from scenes.look.refuge import build as refuge
    from coats import spruce, varnish
    from workshop import Bench, turn_x, turn_y
    import workshop
finally:
    sys.path[:] = _paths

TEAL = "387480"
INK = "284257"
SEED = 53742
LEG = .535
SEAT = (1.5, .08, .36)
SURFACES = {"landing": (1.56, 1.04), "seat": (SEAT[0], SEAT[2])}


def slats(name, size, pixels, tints, wood):
    """Put joints and fasteners in the three maps. Both tops stay flush."""
    length, span = SURFACES[name]

    def grain(u, v):
        row = v*len(tints)
        across = row % 1
        edge = min(across, 1-across)*span/len(tints)
        x = abs(u-.5)*length
        # A recessed seam, a rubbed edge and a pair of brass screw heads.
        if edge < .005:
            return (60, 33, 23), -.22, 185, 0
        if hypot(x-LEG, (.5-across)*span/len(tints)) < .011:
            return (177, 127, 68), -.058, 89, 160
        ink, height, roughness, metal = wood((u+.618*int(row)) % 1, v)
        wear = max(0, 1-edge/.018)
        ink = workshop.mul(ink, tints[int(row)]+.24*wear)
        return ink, height, max(roughness, 142), metal

    refuge.maps(name, *pixels, grain, .55)
    return workshop.board(size, name, bevel=.009)


def trestles(w, height):
    # The legs and metalwork stay entirely beneath the solid seat.
    top = height-SEAT[1]
    for side in (-1, 1):
        end = w.child((LEG*side, 0, 0), turn_y(side*pi/2))
        end.plank((0, top-.026, 0), (.338, .052, .105), "ivory", TEAL, bevel=.008)
        for s in (-1, 1):
            end.plank((s*.106, .016, 0), (.114, .032, .106), "ivory", INK)
            end.post((s*.109, .032, 0), (s*.066, top-.042, 0),
                     .063, .076, "ivory", TEAL)
            end.pin((s*.104, top-.026, .056), .014, .014, "brass")
        end.plank((0, .138, 0), (.2, .049, .064), "ivory", TEAL)
        end.pin((0, .138, .04), .019, .025, "brass")
        w.post((side*.528, .14, 0), (side*.282, top-.023, 0), .039, .046, "ivory", TEAL)
    w.plank((0, top-.027, 0), (1.01, .054, .069), "ivory", TEAL)
    w.plank((0, .138, 0), (1.01, .039, .045), "ivory", INK)


def railing(w, first=0, stop=5):
    for i in range(first, stop):
        x = (i-2)*1.51
        w.plank((x, .382, 0), (.095, .764, .095), "ivory", TEAL)
        w.plank((x, .075, 0), (.128, .15, .128), "ivory", INK)
        w.plank((x, .689, 0), (.103, .023, .103), "brass")
        w.pin((x, .11, .069), .017, .014, "brass")
    w.plank((0, .79, 0), (6.14, .06, .128), "varnish", bevel=.012)
    for h in (.28, .52):
        w.wire((-3.02, h, 0), (3.02, h, 0), .011, "steel")
    w.plank((0, .041, 0), (6.04, .082, .065), "varnish")


def baggage(w, finish, tint=None):
    """Worn case with two leather belts, handle and corner protectors."""
    for y, h in ((.157, .308), (.347, .068)):
        w.plank((0, y, 0), (.718, h, .337), finish, tint, bevel=.029)
    for s in (-1, 1):
        x = .235*s
        w.plank((x, .192, 0), (.053, .388, .345), "varnish")
        w.plank((x, .305, .178), (.069, .081, .016), "brass")
        w.plank((x, .315, .189), (.034, .032, .011), "steel")
        for y in (.04, .347):
            w.plank((.328*s, y, 0), (.072, .068, .341), "brass", bevel=.018)
        w.plank((.092*s, .41, 0), (.027, .063, .028), "steel")
    w.plank((0, .444, 0), (.206, .031, .031), "varnish", bevel=.008)


def pass_line(w):
    # Keep the railway's ice and rock strata together, pivoting the entire
    # valley around the centre of its arc to cover the side of the bench.
    layers = {"ice": (-11.9, ".85 .95 1"), "ridge": (-3.7, ".63 .84 1"),
              "spur": (-2.3, ".5 .74 .95")}
    parts, _ = refuge.parts(refuge.RAIL)
    for part in parts.values():
        name = Path(part.get("model", "")).stem
        layer = name.split("-")[0]
        if layer in layers:
            y, shade = layers[layer]
            # Continue past the edge of the wide shot behind the lift.
            for angle in ((.47, -2.2) if name in ("ice-0", "ridge-0") else (.47,)):
                arc = w.child((0, 0, 0), turn_y(angle)).child((0, y, -8))
                refuge.prop(arc, "rail", dict(part, colour=shade))
    rng = Random(SEED)
    for x, z, y, tree in [
            (-7, 4, .94, "fir"), (-7, 3.55, 2.83, "larch"), (-8, -1.2, .75, "fir"),
            (-11, -5.8, 1.19, "fir"), (-12.5, -6.3, .64, "larch"),
            (-12, -14, .93, "fir"), (-11.6, -14.6, 1.64, "larch"),
            (-.13, -9, 1.12, "fir"), (-1.6, -9, .92, "larch"),
            (5.1, -6, .48, "fir"), (6.6, -6.2, .39, "larch")]:
        h = 8.6 if tree == "fir" else 6.53
        w.body((x, y-h, z), (.48, h, .48), q=turn_y(rng.uniform(0, tau)), model="rail/"+tree)


def lift(w):
    # First Lift's enamel car, with the hanger and wheels on the upper cable.
    w.body((0, 0, 0), (3.26, 2.55, 2.22), model="post/car")
    w.plank((0, -1.29, 0), (2.645, .136, 1.77), "steel")
    w.plank((0, 1.36, 0), (1.79, .117, .9), "steel")
    for s in (-1, 1):
        w.post((s*.46, 1.39, 0), (s*.19, 2.43, 0), .126, .165, "steel")
    w.plank((0, 2.48, 0), (1.77, .164, .42), "steel")
    for x in (-.6, -.2, .2, .6):
        w.plank((x, 2.69, -.13), (.102, .392, .15), "steel")
        w.body((x, 2.753, 0), (.34, .34, .11), model="post/sheave")
    mast = 21
    for h in (2.567, 2.94):
        w.wire((-19, h, 0), (mast, h, 0), .022, "steel")
    # Anchor the cable in the notch between the car and the far ridge.
    w.plank((mast, 2.72, 0), (.42, .65, .56), "steel")
    w.plank((mast, 3.08, 0), (.63, .15, 1.8), "cherry")
    for s in (-1, 1):
        w.post((mast, -11, 1.4*s), (mast, 3, .18*s), .19, .23, "steel")


def assets(models, placements):
    """Copy the sources and their local dependencies beside the new models."""
    sources = {"rail": refuge.RAIL/"models", "post": HERE.parent/"post"/"models"}
    maps = set()
    for key in sorted(set(placements) - {None}):
        tag, _, name = key.rpartition("/")
        dest = models/tag
        dest.mkdir(exist_ok=True)
        source = sources.get(tag, sources["rail"])
        if tag:
            for ext in (".gltf", ".recipe"):
                copyfile(source/(name+ext), dest/(name+ext))
        else:
            recipe = dest/(name+".recipe")
            recipe.write_text(recipe.read_text().replace("Cima Alta,", "Upper landing,"))
        if name.split("-")[0] in SURFACES:
            continue
        doc = json.loads((dest/(name+".gltf")).read_text())
        for data in doc["images"] + doc["buffers"]:
            file = data["uri"]
            if file.startswith("data:") or (not tag and file.endswith(".bin")):
                continue
            if dest/file not in maps:
                copyfile(source/file, dest/file)
                maps.add(dest/file)


@contextmanager
def studio(models):
    # The crossing's prop tools write to a shared workshop. Keep a second
    # call independent and leave any in-progress assembly unchanged.
    forms, paint = workshop.forms, workshop.paint
    original = (workshop.MODELS, forms.MODELS, paint.MODELS, workshop.parts,
                forms.bodies, forms.world, workshop.EXTENT)
    try:
        workshop.MODELS = forms.MODELS = paint.MODELS = models
        workshop.parts, forms.bodies, forms.world = {}, [], []
        workshop.EXTENT = {**workshop.EXTENT, **SURFACES}
        yield forms
    finally:
        (workshop.MODELS, forms.MODELS, paint.MODELS, workshop.parts,
         forms.bodies, forms.world, workshop.EXTENT) = original


def dress(out: Path, bench: tuple[float, float, float], origin: tuple[float, float, float]) -> str:
    """Return additional world fields. Bodies 1 (ground) and 2 (seat) already exist."""
    models = out/"models"
    models.mkdir(exist_ok=True, parents=True)
    with studio(models) as stage:
        floor = slats("landing", (6.24, .12, 6.24), (288, 200),
                      (.93, 1.04, .98, 1.07, 1), spruce)
        seat = slats("seat", SEAT, (384, 96), (1.19, 1.1, 1.16), varnish)
        lines = [f"1.model models/{floor}.gltf", f"2.model models/{seat}.gltf"]
        x, height, z = bench
        trestles(Bench((x, 0, z)), height)
        w = Bench((origin[0], 0, origin[2]))
        railing(w.child((0, 0, -3.02)))
        railing(w.child((-3.02, 0, 0), turn_y(pi/2)), stop=4)
        railing(w.child((3.02, 0, 0), turn_y(-pi/2)), first=1)
        baggage(w.child((-2.2, 0, 1.66), turn_y(1.02)), "cherry")
        baggage(w.child((-2.1, 0, 2.24), turn_y(2)), "ivory", TEAL)
        refuge.skis(w.child((-2.76, 0, 1.13), turn_y(1.11)).child((0, 0, 0), turn_x(-.25)))
        pass_line(w)
        lift(w.child((8.4, 1.08, -8.7), turn_y(1.17)))
        assets(models, [floor, seat, *stage.bodies])
        for line in stage.world:
            if line:
                key, field = line.split(".", 1)
                lines.append(f"{9999+int(key)}.{field}")
        return "\n".join(lines)+"\n"
