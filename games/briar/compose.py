"""Generate and inspect Castle Ilex with the same meshes that ship in play."""

import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from authoring import architecture, scenery
from authoring.architecture.materials import png
from household import CAST
import standards
from castle import site, mason, precinct, joinery, figures, crown, court, path, descent, graft, winter, ascent, thorn, rainheads, oratory, catwalk, windlass, wax, transom, procession, cellar

OPENING_EYE = (1.22, 1.375, 23.127)
ELEVATION = 5
LENS = 52
MOON = (.545, .394, -.74)
HOST = 9000
MOTHER = site.MOTHER
CAMERAS = {
    "stair": (OPENING_EYE, (OPENING_EYE[0], OPENING_EYE[1]+20*math.tan(math.radians(ELEVATION)),
                            OPENING_EYE[2]-20), LENS),
    "passage": ((.57, 4.07, 6.43), (-.34, 5.841, -4.275), 57),
    "shrine": ((1.38, 1.51, 18.27), (4.11, 1.493, 16.58), 44),
    "porch": ((-.46, 1.63, 18.76), (-3.76, 2.162, 16.435), 55),
    "return": ((-.6, 4.15, -.584), (.919, 3.185, 11.736), 54),
    "court": ((-.53, 5.524, -13.996), (.12, 6.796, -24.71), 62),
    "writ": ((6.746, 5.556, -16.492), (-6.283, 5.432, -21.52), 59),
    "bench": ((1.112, 5.211, -17.88), (.075,4.612,-18.747), 40),
    "scale": ((-3.464,6.26,-18.012),(-.571,6.587,-20.264),59),
    "crown": ((-2.67, 5.113, -22.72), (.37, 6.857, -26.014), 65),
    "rootward": ((.16, 5.491, -24.81), (3.611, 5.423, -13.542), 62),
    "south": ((-.51, 1.46, 18.711), (-.114, 2.611, 26.134), 58),
    "bier": ((-.38,1.916,21.007), (-2.326,1.066,22.826), 53),
    "gear": ((1.771,1.301,25.119), (.149,3.881,27.56), 57),
    "east": ((6.537,5.464,-18.454),(15.468,5.62,-18.638),58),
    "entrance": ((14.872,5.461,-17.968),(19.67,5.71,-20.873),59),
    "crush": ((19.347,5.671,-21.818),(23.829,7.498,-27.764),62),
    "sweep": ((27.883,5.237,-30.976),(22.783,5.249,-25.271),60),
    "foot": ((28.481,5.441,-23.179),(28.18,5.942,-17.884),56),
    "bridge": ((28.688,6.697,-15.599),(42.71,6.513,-15.366),57),
    "cooper": ((19.36,5.491,-29.554),(18.603,4.866,-32.413),52),
    "siphon": ((26.271,5.693,-29.761),(29.768,5.128,-31.123),45),
    "latch": ((24.886,5.201,-30.779),(23.734,5.148,-32.698),49),
    "truss": ((20.216,5.427,-23.567),(25.789,10.647,-30.727),67),
    "outpost": ((41.72,6.683,-15.599),(50.289,7.225,-15.711),59),
    "turret": ((47.437,6.948,-14.634),(50.692,7.478,-20.71),62),
    "climb": ((50.59,6.908,-17.167),(50.829,11.49,-30.212),59),
    "horizon": ((51.746,10.06,-24.266),(12.715,9.481,-15.993),57),
    "upper": ((50.739,13.418,-35.692),(21.64,13.128,-35.468),63),
    "backstep": ((44.692,13.426,-35.596),(18.661,14.796,-35.71),59),
    "cross": ((38.424,13.292,-35.47),(24.331,10.601,-26.441),60),
    "rain": ((35.127,13.21,-25.938),(31.765,13.966,-28.663),67),
    "slope": ((44.851,14.427,-25.398),(29.863,12.489,-27.175),56),
    "rose": ((26.84,13.614,-36.933),(24.387,14.749,-33.198),65),
    "spire": ((45.77,14.61,-41.761),(27.811,14.507,-44.158),57),
    "oratory": ((25.811,13.41,-35.826),(23.726,14.783,-49.867),55),
    "signet": ((23.127,13.28,-45.671),(23.46,13.42,-50.779),56),
    "bud": ((24.476,12.943,-49.215),(23.497,12.66,-50.081),48),
    "oak": ((33.764,13.314,-35.785),(32.807,13.071,-20.264),56),
    "row": ((34.237,13.564,-19.038),(23.853,12.978,-18.551),59),
    "span": ((22.794,13.578,-18.439),(33.518,13.722,-18.516),57),
    "load": ((23.011,5.396,-18.668),(22.973,14.525,-18.731),56),
    "van": ((25.816,13.268,-18.479),(22.711,12.493,-18.654),66),
    "engine": ((26.718,14.682,-20.4),(23.188,15.567,-18.679),67),
    "waiting": ((19.04,5.091,-18.628),(23.19,5.136,-18.684),57),
    "choir": ((-12.18,5.455,-18.484),(-27.727,5.977,-18.862),59),
    "sister": ((-22.491,5.645,-18.621),(-26.833,6.176,-26.886),61),
    "lament": ((-18.702,5.627,-18.683),(-33.327,7.236,-19.074),63),
    "memory": ((-28.361,5.665,-24.273),(-26.164,5.37,-27.181),51),
    "hand": ((-26.09,5.564,-25.976),(-26.281,5.454,-26.764),46),
    "biergate": ((-31.354,5.571,-18.119),(-31.241,5.624,-9.084),58),
    "manse": ((-32.964,5.431,-11.401),(-21.156,8.694,-23.567),73),
    "hollow": ((-33.12,5.51,-10.761),(-33.149,1.975,.229),59),
    "pass": ((-33.141,3.719,-3.124),(-33.064,1.53,7.53),59),
    "cistern": ((-33.085,1.64,4.145),(-35.264,1.994,14.894),63),
    "silk": ((-38.836,1.491,13.964),(-40.055,1.763,8.802),62),
    "westbud": ((-40.825,1.422,8.121),(-40.308,1.111,5.114),53),
    "drain": ((-41.331,1.215,13.314),(-40.352,.083,12.292),51),
    "silver": ((-39.286,1.583,11.311),(-38.802,1.383,10.312),53),
    "tomb": ((-41.403,1.671,16.057),(-23.63,2.127,14.417),66),
    "undertow": ((-26.421,1.582,16.219),(-17.131,1.773,16.44),54),
    "latchbolt": ((-8.786,1.618,16.662),(-4.113,1.561,16.481),54),
    "stone": ((-.279, .674, 12.06), (-.3, .219, 10.539), 51),
}


def row(data):
    return " ".join(f"{n:.10g}" for n in data)


def camera(which, index=1):
    eye, target, lens = CAMERAS[which]
    return (f"{index}.view {lens}\n{index}.position {row(eye)}\n"
            f"{index}.target {row(target)}\n")


def weather(dest, width):
    pixels = subprocess.check_output(["node", Path(__file__).parent/"castle"/"air.mjs", str(width)])
    if len(pixels) != 3*width*width//2:
        raise ValueError("Incomplete sky")
    (dest/"air.png").write_bytes(png(width, width//2, pixels))


def spot(i, xyz, aim, colour, power, reach, cone, inner, size, shadow=False):
    shadow = " shadow .097" if shadow else ""
    return (f"{i}.spot {row(colour)} {power} {reach} {inner} {cone} {size}{shadow}\n"
            f"{i}.position {row(xyz)}\n{i}.target {row(aim)}\n")


def lighting():
    silver = (.793, .876, 1)
    gold = (1, .717, .408)
    light = f"""world.sun {row((*MOON, *silver, 6950))}
world.ambient .948 .941 1 848
world.skylight .752
world.fog .586 .631 .714 .0103
world.mist .646 .701 .773 .044 -3.1 3.163 .44 -.186
world.halos 1.14
world.reflections stable
world.horizon air.png 360 .5 0
"""
    for index, (x, y, z) in enumerate(joinery.LAMPS):
        light += spot(8010+2*index, (x+.213, y-.141, z+.109), (-1.231, .173, z+2.706),
                      (1, .631, .286), 73940, 10.71, 66, 12, .238, index == 0)
        light += spot(8011+2*index, (x-.174, y+.141, z-.02), (-3.713, 3.02, z+.441),
                      gold, 28540, 6.19, 71, 17, .237)
        light += (f"{8020+index}.body static\n{8020+index}.shape ball .01\n"
                  f"{8020+index}.collision off\n{8020+index}.position {row((x,y,z))}\n"
                  f"{8020+index}.light 1 .702 .382 3361 3.91\n")
    light += spot(8001, (0, 7.24, -2.332), (0, 3, 2.1), gold, 125000, 12, 47, 21, .321, True)
    light += spot(8002, (-1.44, 5.84, -5.69), (1.478, 6.74, -.453), gold, 92100, 8, 61, 22, .151)
    light += spot(8003, (-.933, 5.28, 2.67), (.947, 4.1, 6.436), silver, 86200, 10, 52, 23, .228)
    light += spot(8004, (3.569, 8.846, 5.438), (-1.22, 1.84, 15.88), silver, 171800, 22, 51, 15, .55)
    light += spot(8005, (-1.311, 7.624, 17.106), (.58, 2.406, 6.882), (.989, .913, .822),
                  151900, 20, 33, 17, .448)
    vigil = figures.reliquary_light()
    light += spot(8006, vigil, (3.919, 1.816, 16.83), (1, .637, .287),
                  6408, 2.64, 57, 24, .117)
    light += spot(8007, vigil, (2.491, .126, 16.99), (1, .58, .297),
                  12538, 4.358, 66, 24, .228)
    light += spot(8008, (12.8, 24, -15.5), (15.3,17,-22), (.818,.887,1),
                  155000, 25, 66, 26, .39)
    for i, s in enumerate((-1,1)):
        light += spot(8030+i, (s*2.962, 5.013, 2.167), (s*2.241, 4.77, .246),
                      (1, .694, .331), 12878, 4.8, 74, 22, .199)
        light += spot(8032+i, (s*2.911, 5.152, 2.209), (s*1.883, 2.669, 3.706),
                      (1, .621, .339), 24296, 7.59, 66, 21, .316)
    return light


def foundation():
    return (f"{HOST}.body static\n{HOST}.position 0 0 0\n"
            f"{HOST}.shape ball .01\n{HOST}.collision off\n")


DOORS = ((21000, 9100, 1), (21600, 9101, -1))


def hinged_door(world, source, plan, report):
    partitions = {key: [] for key in [HOST, *(hinge for _,hinge,_ in DOORS)]}
    for _, hinge, side in DOORS:
        world += (f"{hinge}.body static\n{hinge}.shape ball .01\n{hinge}.collision off\n"
                  f"{hinge}.position {row(joinery.pivot(side))}\n")
    receivers = {m["id"] for m in report["models"] if m["assembly"] in plan.receivers}
    grouped = {m["id"]: plan.parents[start] for start in plan.parents
               for m in report["models"] if start <= m["id"] < start+512}
    for record in source.read_text(encoding="utf-8").splitlines(keepends=True):
        identity = int(record.split(".", 1)[0])
        root = next((hinge for start,hinge,_ in DOORS if start<=identity<start+512),HOST)
        if identity in receivers:
            # Leave floors as actual surfaces so falling pigment can reach them.
            world += record
        else:
            partitions.setdefault(grouped.get(identity,root), []).append(record)
    text = world+"world.complete\n"
    for parent, partition in partitions.items():
        text = scenery.attach(text, "".join(partition), parent=parent)
    return text


def planting():
    plants = [MOTHER.copy(),
              dict(kind="espalier", at=(4.084, .793, 13.424), scale=1.073, yaw=12, seed=136),
              dict(kind="thorn", at=(site.LEFT+.016, 1.774, 5.224), yaw=90, seed=64),
              dict(kind="thorn", at=(9.012, 2.81, -5.38), yaw=45, seed=115)]
    for i, x in enumerate((-3.082, 3.411)):
        for k in range(8):
            seed = 1200+i*40+k
            z = 10.942+2.046*k
            plants.append(dict(kind="litter",at=(x,.006,z),yaw=91 if i else -95,seed=seed))
            if k%3 == i:
                plants.append(dict(kind="grass",at=(x,.013,z),yaw=90,scale=.7,seed=seed+71))
    # Moss clings to the lip. The vines reach from under the coping.
    for z,scale,seed in [
            (10.86,.68,345),(12.391,1.08,127),(13.88,.89,168),(15.37,.81,141),
            (17.83,.51,681),(18.98,.91,635),(20.29,1,125),(21.89,.59,137),(23.73,.93,752)]:
        plants.append(dict(kind="moss",at=(3.728,.825,z),yaw=-90,seed=seed,scale=scale))
    for z,scale,seed in [(11.527,.52,674),(14.169,.83,954),(18.346,.46,131),(20.819,.618,712)]:
        plants.append(dict(kind="vine",at=(3.79,.009,z),yaw=-90,seed=seed,scale=scale))
    for z,scale,seed in [(10.883,.57,671),(14.787,.416,727),(15.21,.36,551),
                         (17.641,.53,745),(21.22,.488,728)]:
        plants.append(dict(kind="reeds",at=(3.61,.008,z),seed=seed,scale=scale,yaw=173))
    return plants


def drawing(plan):
    pairs = [("walk", site.approach()), ("guard", site.guard_wall()),
             ("west", site.arcade()), ("entrance", site.gate()),
             ("gallery", precinct.chapter()), ("towers", precinct.skyline()),
             ("porch", joinery.porch()), ("orrisshrine", figures.shrine()),
             ("glasshouse", crown.outer()), ("tympanum", crown.gateway())]
    return dict(name="ilex", version=1, seed=81531, materials=mason.masonry(), budget=4_720_000,
                assemblies=[dict(name=name, id=10000+i*512, material="bed", items=parts)
                            for i, (name, parts) in enumerate(pairs)] +
                           [dict(name=f"leaf_{i}", id=start, material="oak",
                                 at=joinery.pivot(side), items=[joinery.half(side)])
                            for i,(start,_,side) in enumerate(DOORS)]+plan.assemblies)


def build_stage(dest, *, resolution=256, jobs=3, flat=False, tree=False, cache=None):
    started = time.monotonic()
    plan = path.entrance()
    court.build(plan)
    descent.build(plan)
    graft.install(plan)
    winter.build(plan)
    ascent.build(plan)
    rainheads.build(plan)
    oratory.build(plan)
    catwalk.build(plan)
    windlass.build(plan)
    wax.build(plan)
    procession.build(plan,DOORS)
    cellar.build(plan)
    if tree:
        import mycelium
        mycelium.install(plan)
    standards.install(plan, ascent.STANDARDS)
    thorn.install(plan,[c["base"] for c in CAST if c["kind"]=="sealer"])
    report = architecture.build(drawing(plan), dest, resolution=resolution, jobs=jobs, blockout=flat,
                                cache=cache)
    print(f"{report['items']:,} parts, {len(report['models'])} batches, {report['triangles']:,} "
          f"triangles in {time.monotonic()-started:.1f} s", flush=True)
    weather(dest, 2880 if resolution >= 1024 else 2048)
    base = foundation() + lighting() + ''.join(plan.rows) + ''.join(plan.lights)
    if not flat:
        base += transom.light(dest,spot)
    (dest/'walk.json').write_text(json.dumps(plan.controls(),allow_nan=False),encoding='utf-8')
    if tree:
        base += standards.bake(dest,ascent.STANDARDS,draft=resolution < 1024)
        import effigies
        base += effigies.bake(dest,wax.PLACEMENTS,draft=resolution < 1024)
        base += mycelium.bake(dest,draft=resolution < 1024)
        import grove
        base += grove.build(dest, planting()+plan.plants, draft=resolution < 1024)
        base += grove.cliffs(dest, draft=resolution < 1024)
    base = hinged_door(base, dest/"ilex.fragment", plan, report)
    stem = base.removesuffix("world.complete\n")
    (dest/"site.fragment").write_text(stem, encoding="utf-8")
    views = "".join(camera(name, i) for i, name in enumerate(CAMERAS, 1))
    (dest/"scene.world").write_text(stem + views + "world.complete\n", encoding="utf-8")
    return stem


def survey(dest, views, engine, size="1280x720"):
    for name in views:
        if name not in CAMERAS:
            raise ValueError(f"Unknown camera {name!r}")
        where = dest/"pictures"/name
        where.parent.mkdir(exist_ok=True)
        args = [engine, "survey", dest/"scene.world", "--view", str(1+list(CAMERAS).index(name)),
                "--step", "9", "--render", "pbr", "--pictures", "0", "--out", where, "--size", size]
        subprocess.run(args, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--resolution", type=int, default=256, choices=(128, 256, 512, 1024, 2048))
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 9))
    parser.add_argument("--flat", action="store_true")
    parser.add_argument("--tree", action="store_true")
    parser.add_argument("--cache", type=Path, help="Reuse unchanged architectural assets between edits")
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--views", nargs="+", choices=CAMERAS, default=[])
    parser.add_argument("--size", default="1280x720")
    args = parser.parse_args()
    if not args.inspect:
        build_stage(args.dest, resolution=args.resolution, jobs=args.jobs, flat=args.flat,
                    tree=args.tree, cache=args.cache)
    if args.views:
        survey(args.dest, args.views, os.environ.get("AUTEUR_ENGINE", "eng"), args.size)


if __name__ == "__main__":
    main()
