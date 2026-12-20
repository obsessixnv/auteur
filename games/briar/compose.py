"""Generate and inspect Castle Ilex with the same meshes that ship in play."""

import argparse
import json
from math import degrees
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from authoring import architecture, scenery
from authoring.architecture.materials import png
from authoring.wardrobe.png import write as write_png
from household import CAST
import standards
from castle import site, mason, precinct, joinery, figures, crown, court, path, descent, graft, winter, ascent, thorn, rainheads, oratory, catwalk, windlass, wax, transom, procession, cellar, garden, rainfall

OPENING_EYE = (1.066, 1.235, 22.692)
OPENING_AXIS = (.0193, .0915, -1.)
LENS = 52
MOON = (.539, .472, -.757)
HORIZON = .8125
# Bearing, elevation and horizontal field of view, in radians.
SELENE = (0.68, 0.392, 0.189)
HOST = 9000
MOTHER = site.MOTHER
CAMERAS = {
    "stair": (OPENING_EYE, tuple(a+20*b for a,b in zip(OPENING_EYE, OPENING_AXIS)), LENS),
    "passage": ((.57, 4.07, 6.43), (-.34, 5.841, -4.275), 57),
    "shrine": ((1.976, 1.461, 17.933), figures.seat(1.246,.174), 47),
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
    "peal": ((-.923,5.417,-27.989),(.531,7.27,-37.266),63),
    "clock": ((.411,5.474,-35.675),(.126,7.137,-52.427),58),
    "husk": ((-7.73,5.452,-45.148),(.6,6.382,-42.881),73),
    "petals": ((.35,6.843,-43.264),(-.231,5.116,-41.803),69),
    "quince": ((-1.25,5.481,-48.023),(-.226,5.743,-54.171),55),
    "knot": ((-1.124,5.446,-51.778),(-.033,5.442,-53.769),59),
    "apple": ((2.467,6.911,-57.756),(.21,5.504,-42.37),58),
    "cales": ((-.81,5.491,-38.496),(.212,7.045,-32.175),57),
    "stone": ((-.279, .674, 12.06), (-.3, .219, 10.539), 51),
}


def row(data):
    return " ".join(f"{n:.10g}" for n in data)


def camera(which, index=1):
    eye, target, lens = CAMERAS[which]
    return (f"{index}.view {lens}\n{index}.position {row(eye)}\n"
            f"{index}.target {row(target)}\n")


def weather(dest, width):
    # Share a direction and the same cloud field between the panorama and
    # the small perspective image that resolves the rim of the moon.
    heading, pitch, lens = SELENE

    def render(w, h, field=0):
        args = map(str, (w, h, HORIZON, heading, pitch, field))
        sky = Path(__file__).parent/"castle"/"air.mjs"
        pixels = subprocess.check_output(["node", sky, *args])
        if len(pixels) != w*h*(4 if field else 3):
            raise ValueError("Incomplete sky")
        return pixels

    height = width//4
    (dest/"air.png").write_bytes(png(width, height, render(width, height)))
    side = 256 if width > 2048 else 128
    write_png(dest/"selene.png", side, side, 4, render(side, side, lens))


def spot(i, xyz, aim, colour, power, reach, cone, inner, size, shadow=False):
    shadow = " shadow .097" if shadow else ""
    return (f"{i}.spot {row(colour)} {power} {reach} {inner} {cone} {size}{shadow}\n"
            f"{i}.position {row(xyz)}\n{i}.target {row(aim)}\n")


def lighting():
    silver = (.892, .934, 1)
    light = f"""world.sun {row((*MOON, *silver, 2574))}
world.ambient .947 .954 1 502
world.skylight .614
world.fog .701 .761 .858 .0063
world.ground_fog .701 .761 .858 .0103 2 8
world.mist .659 .744 .839 .039 -3.1 2.419 .49 -.207
world.halos 1.37
world.clarity .9 .58
world.reflections stable
world.horizon air.png 360 {HORIZON} 0 detail selene.png {row(map(degrees, SELENE))}
"""
    # Two opposed lanterns. One edge catches the stonework overhead,
    # one grazes the traveller crossing the light between them.
    (a,b,c),(x,y,z) = joinery.LAMPS
    light += spot(8010, (a+.446,b+.233,c+.213),(-1.62,.82,c+3.351),
                  (1,.67,.358),67438,11,68,21,.26,True)
    light += spot(8011, (a-.174,b+.141,c-.02),(-3.713,3.46,c-.16),(1,.681,.332),35354,7,39,14,.228)
    light += spot(8012, (x+.013,y-.107,z-.443),(-.056,1.32,z-3.728),
                  (1,.851,.706),22512,7.24,42,17,.24)
    light += spot(8013, (x-.174,y+.141,z-.02),(-3.718,2.027,z-5.753),
                  (1,.716,.385),38810,8,73,21,.231)
    for index, at in enumerate(joinery.LAMPS):
        light += (f"{8020+index}.body static\n{8020+index}.shape ball .01\n"
                  f"{8020+index}.collision off\n{8020+index}.position {row(at)}\n"
                  f"{8020+index}.light 1 .702 .382 3361 3.91\n")
    light += spot(8001, (.76,7.105,-2.683),(-.227,2.909,1.31),(1,.791,.517),133460,14,51,24,.35,True)
    light += spot(8002, (-1.44,5.84,-5.69),(1.992,6.841,-1.724),(1,.737,.446),144600,9,43,18,.197)
    light += spot(8003, (-1.687,5.047,2.112),(.521,3.922,4.437),(1,.781,.549),74786,10,49,21,.253)
    light += spot(8004, (3.569,8.846,5.438),(-1.22,1.84,15.88),(.826,.91,1),112464,23,49,15,.48)
    light += spot(8005, (2.427,3.75,12.767),(-.176,1.456,6.43),(1,.859,.642),157743,20,22,9,.236)
    # Upper votives wash the hood. A lower pool catches the wax under the lip.
    vigil = figures.seat(.702,.726)
    light += spot(8006, vigil, figures.seat(1.145,.192), (1,.684,.359),787,1.854,74,26,.149)
    pool = figures.seat(.634,.681)
    light += spot(8007, pool, (2.597,.146,pool[2]-.154), (1,.648,.324),3025,3.396,76,26,.243)
    light += spot(8008, (20.42,30.12,-17.03),(14.41,19.34,-22.47),(.94,.951,1),171000,24.3,64,33,.751)
    light += spot(8009, (14.87,18.17,-13.11),(13.09,21.05,-22.14),(.921,.946,1),56400,17.23,24,11,.671)
    # Cold light through the parapet and a shallow amber return from
    # the threshold across the treads. Keep the reflections broken.
    light += spot(8034, (2.32,3.435,18.821),(-.284,1.032,19.01),(.874,.948,1),36460,7,24,8,.225)
    light += spot(8035, (.41,4.952,2.147),(.637,.131,13.561),(1,.768,.53),136719,26,19,6,.127)
    light += spot(8036, (.341,6.315,-.493),(-1.621,6.332,-9.211),(1,.797,.543),190770,14,49,24,.431)
    light += spot(8037, (1.24,4.07,-3.771),(-1.943,4.6,-6.121),(1,.817,.596),109000,12,62,23,.434)
    light += spot(8038, (-1.81,4.29,-4.01),(2.24,5.081,-8.694),(1,.767,.475),148211,10.77,47,17,.314)
    for i, s in enumerate((-1,1)):
        lx,ly,lz = crown.brazier(s)
        light += spot(8030+i, (lx,ly,lz+.125), (s*2.241, 4.77, .246),
                      (1, .694, .331), 12878, 4.8, 74, 22, .199)
        light += spot(8032+i, (lx-s*.071,ly+.137,lz+.166), (s*1.883, 2.669, 3.706),
                      (1, .621, .339), 24296, 7.59, 66, 21, .316)
    # Rake the flutes from the wet road. The higher courses catch the
    # open sky above the river, leaving the gate reveal to the lamps.
    light += spot(8040, (-1.144,2.058,17.076),(-3.426,1.982,14.232),
                  (1,.904,.747),61174,8.144,20,8,.223)
    light += spot(8041,(1.842,8.933,14.671),(-3.813,3.719,9.83),(.878,.921,1),189204,15.26,53,21,.58)
    light += spot(8042,(5.921,12.284,7.829),(-.49,8.761,1.077),(.781,.869,1),197990,18,42,18,.48)
    light += spot(8043, (7.022,8.382,18.647),(3.957,.971,14.981),(.815,.88,1),40425,13,38,12,.44)
    # Bounce from the wet paving onto the bases and the inside face of
    # the parapet. Spill a little light back from the first lantern.
    light += spot(8045, (-1.398,1.743,16.912),(-3.774,.461,15.099),
                  (1,.826,.571),54893,6.12,35,15,.225)
    light += spot(8046, (1.267,2.421,17.041),(4.05,.382,13.016),(1,.697,.43),95410,8.52,27,11,.312)
    # A glancing return from the arcade separates the wet joints in
    # the broken coping without lighting the drop below the bridge.
    light += spot(8243, (2.118,1.209,22.681),(3.914,.62,18.39),
                  (0.975,0.924,0.848),38400,9.786,20,12,.218)
    light += spot(8047, (-1.103,4.173,11.027),(-3.731,2.376,14.049),
                  (1,.734,.456),78732,8.16,28,12,.222)
    light += spot(8044,(18.36,15.294,7.018),(7.22,8.524,-.637),(.753,.877,1),196731,24,44,21,.47)
    # Catch the outside of a raised shield from the river and brush
    # the edge of the vault from below the near gate lantern.
    light += spot(8048,(4.26,6.771,6.052),(-1.672,3.575,1.161),
                  (.839,.919,1),116380,10.715,34,11,.389)
    light += spot(8049,(-1.973,3.786,-.587),(1.927,7.427,-4.32),
                  (1,.763,.472),108118,9.241,33,12,.271)
    light += spot(8039,(3.152,4.11,15.123),(-.443,1.831,19.474),
                  (.843,.931,1),71272,8.83,39,14,.283)
    # Let the far arcade light the air between its piers. Keep the
    # foreground tread clear so the Warden's blade has a dark edge.
    light += architecture.mist_volumes([
        dict(id=8081, at=(-.179,5.17,-7.431), colour=(1,.778,.499),
             size=(5.16,8.114,6.773), density=.117, radiance=1.168),
        dict(id=8082, at=(-.214,4.049,-3.67), colour=(1,.838,.642),
             size=(5.488,5.194,8.721), density=.057, radiance=.829),
        dict(id=8083, at=joinery.LAMPS[0], colour=(1,.714,.357),
             size=(1.87,2.471,1.874), density=.248, radiance=.713),
        dict(id=8084, at=figures.seat(.778,.551), colour=(1,.741,.438),
             size=(.458,.529,.412), density=.195, radiance=.687),
    ])
    return light


def cloister_light():
    # Lit air beyond the battlements separates the dark piers from the
    # stone at the base of the oratory. Keep the centre of the dial clear.
    y = garden.Y
    light = architecture.mist_volumes([
        dict(id=8089, at=(13.74,y+3.492,-43.756),colour=(.619,.732,.836),
             size=(7.883,14.735,26.01),density=.279,radiance=.537),
        dict(id=8090, at=(-9.648,y+1.236,-44.681),colour=(.724,.764,.888),
             size=(6.834,3.713,22.56),density=.108,radiance=.518),
        dict(id=8091, at=(.371,y+.638,-54.942),colour=(.837,.823,.871),
             size=(19.472,2.104,9.814),density=.166,radiance=.585),
        dict(id=8092, at=(-.663,y+4.766,-58.044),colour=(1,.658,.432),
             size=(8.989,8.655,9.241),density=.132,radiance=.842),
        dict(id=8093, at=(.128,y+3.286,-32.303),colour=(.963,.82,.687),
             size=(17.416,6.123,4.997),density=.059,radiance=.561),
    ])
    # The crossing lights the silhouette of the raised blade. Warm
    # reflection from the pledge bell reveals the gold on the breast.
    light += spot(8074,(6.78,15.312,-49.694),garden.DIAL,garden.MOON,
                  191796,23.72,48,18,.491)
    light += spot(8075,(-6.688,10.741,-55.666),garden.KNOT,
                  (.861,.939,1),127061,13.881,54,23,.341)
    light += spot(8076,(.155,12.779,-33.988),garden.PLEDGE,court.GOLD,
                  62741,12.534,39,11,.479)
    light += spot(8077,(-1.267,8.643,-34.49),(.158,5.336,-42.109),
                  (1,.753,.488),75171,14.12,57,19,.711)
    light += spot(8078,(11.627,8.261,-43.711),(16.12,6.771,-40.556),
                  (.717,.786,1),106311,14.938,61,24,.672)
    light += spot(8079,(10.917,11.284,-45.128),(1.432,4.461,-39.174),
                  (.529,.714,1),173064,22.194,42,19,.489)
    light += spot(8080,(-7.321,6.313,-46.671),(-2.141,4.099,-42.781),
                  (1,.623,.441),69577,11.731,48,21,.392)
    return light


def foundation():
    return (f"{HOST}.body static\n{HOST}.position 0 0 0\n"
            f"{HOST}.shape ball .01\n{HOST}.collision off\n")


DOORS = ((21000, 9100, 1), (21600, 9101, -1))


def hinged_door(world, sources, plan, models):
    partitions = {key: [] for key in [HOST, *(hinge for _,hinge,_ in DOORS)]}
    for _, hinge, side in DOORS:
        world += (f"{hinge}.body static\n{hinge}.shape ball .01\n{hinge}.collision off\n"
                  f"{hinge}.position {row(joinery.pivot(side))}\n")
    receivers = {m["id"] for m in models if m["assembly"] in plan.receivers}
    grouped = {m["id"]: plan.parents[start] for start in plan.parents
               for m in models if start <= m["id"] < start+512}
    for record in (r for source in sources for r in source.read_text(encoding="utf-8").splitlines(keepends=True)):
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
            (17.91,.427,681),(18.693,.415,635),(20.137,.516,125),(21.724,.59,137),(23.73,.93,752)]:
        plants.append(dict(kind="moss",at=(site.RIGHT-.362,site.ledge_at(z)-.006,z),yaw=-90,seed=seed,scale=scale))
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
                assemblies=[dict(name=name, id=10000+i*512, material="bed", items=parts,
                                 **rainfall.weathering(name))
                            for i, (name, parts) in enumerate(pairs)] +
                           [dict(name=f"leaf_{i}", id=start, material="oak",
                                 at=joinery.pivot(side), items=[joinery.half(side)],
                                 **rainfall.weathering(f"leaf_{i}"))
                            for i,(start,_,side) in enumerate(DOORS)]+plan.assemblies)


def _plant(dest, plants, *, draft):
    # The upper garden uses the same material library as the main grove.
    import grove
    from grove import garth
    main = grove.build(dest, planting()+plants+grove.weather(), draft=draft)
    return main + garth.bake(dest, draft=draft)


def _cliffs(dest, flat, *, draft):
    import grove
    return grove.cliffs(dest, draft=draft) + ("" if flat else grove.haze())


def furnish(dest, plants, *, jobs, draft, flat):
    """Build disjoint asset sets concurrently, retaining their declaration order."""
    from concurrent.futures import ProcessPoolExecutor
    from functools import partial
    import cord, effigies, knot, mycelium

    work = [
        partial(standards.bake, dest, ascent.STANDARDS, draft=draft),
        partial(effigies.bake, dest, wax.PLACEMENTS, draft=draft),
        partial(mycelium.bake, dest, draft=draft),
        partial(_plant, dest, plants, draft=draft),
        partial(_cliffs, dest, flat, draft=draft),
        partial(knot.bake, dest, garden.KNOT, draft=draft),
        partial(cord.bake, dest, garden.KNOT, draft=draft),
    ]
    if jobs == 1:
        fragments = [bake() for bake in work]
    else:
        with ProcessPoolExecutor(max_workers=min(jobs, len(work))) as pool:
            tasks = [pool.submit(bake) for bake in work]
            fragments = [task.result() for task in tasks]
    return "".join(fragments)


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
    castle = drawing(plan)
    if not flat:
        castle["attachments"] = [dict(name="arch_fruit", assemblies=["entrance","tympanum"],
                                      tolerance=.00015)]
    report = architecture.build(castle, dest, resolution=resolution, jobs=jobs, blockout=flat,
                                cache=cache)
    print(f"{report['items']:,} parts, {len(report['models'])} batches, {report['triangles']:,} "
          f"triangles in {time.monotonic()-started:.1f} s", flush=True)
    # Keep the new cloister on its own drawing. Each district fits the
    # importer's limits, sharing the same terrain and world coordinates.
    first = len(plan.assemblies)
    garden.build(plan)
    if tree:
        import knot, cord
        knot.install(plan,garden.KNOT)
        cord.install(plan,garden.KNOT)
        plan.light(garden.KNOT,(1,.447,.174),6114,3.124,"budlight")
    north = dict(version=1,name="garth",seed=6513,materials=garden.dressing(),budget=1_270_000,
                 assemblies=plan.assemblies[first:])
    if not flat:
        north["attachments"] = [dict(name="seedlight", tolerance=.00015,
                                     assemblies=["wildarch0","wildcrown0","wildcrown1"])]
    side = dest/"garden"
    dial = architecture.build(north,side,resolution=resolution,jobs=jobs,blockout=flat,cache=cache)
    (side/"garth").rename(dest/"garth")
    print(f"Crown Garden, {dial['items']:,} parts, {len(dial['models'])} batches, "
          f"{dial['triangles']:,} triangles",flush=True)
    weather(dest, 4096 if resolution >= 1024 else 2048)
    base = foundation() + lighting() + ''.join(plan.rows) + ''.join(plan.lights)
    if not flat:
        base += transom.light(dest,spot)
        base += cloister_light()
    (dest/'walk.json').write_text(json.dumps(plan.controls(),allow_nan=False),encoding='utf-8')
    if tree:
        base += furnish(dest, plan.plants, jobs=jobs, draft=resolution < 1024, flat=flat)
    base = hinged_door(base,[dest/"ilex.fragment",side/"garth.fragment"],plan,
                       report["models"]+dial["models"])
    stem = base.removesuffix("world.complete\n")
    for model in report["models"]:
        if model["assembly"] in ("reach_1", "reach_2") and model["material"] == "iron":
            owner = plan.named[model["assembly"]]["body"]
            stem += f"{owner}.stains mount {model['id']}\n"
    (dest/"site.fragment").write_text(stem, encoding="utf-8")
    views = "".join(camera(name, i) for i, name in enumerate(CAMERAS, 1))
    (dest/"scene.world").write_text(stem + views + "world.complete\n", encoding="utf-8")
    return stem


def survey(dest, views, engine, size="1280x720"):
    for name in views:
        if name not in CAMERAS:
            raise ValueError(f"Unknown camera {name!r}")
    if views:
        cameras = {1+list(CAMERAS).index(name): name for name in views}
        architecture.survey_views(dest/"scene.world", dest/"pictures", cameras,
                                  size=size, step=9, engine=engine)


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
