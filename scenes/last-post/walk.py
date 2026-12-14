"""Last Post, from the station exit through the dispatch flags to the rack."""
from pathlib import Path
from random import Random
import sys

BODY = Path(__file__).resolve().parents[1] / "body"
START_X = -2
LANE = .495


def pair(start):
    # The yard already supplies the shared jacket, rig and texture. The two
    # players differ only in jacket dye, key bindings and starting position.
    paths = [str(BODY/"porter"), str(BODY/"helm")]
    original = sys.path[:]
    try:
        sys.path[:0] = paths
        from field import controls, pilot
        from porter.build import fit
    finally:
        sys.path[:] = original
    for name, value in controls().items():
        yield f"value.{name} {value}"
    for i, (x, z, dye) in enumerate(((START_X, start-3.7, "1 .80 .14"),
                                     (LANE, start, "1 .21 .16"))):
        source = "\n".join(pilot(i+1, 0, x, z))
        hip = next(r.split()[1:] for r in source.splitlines() if r.startswith("12.position "))
        for row in fit(source, "cast/mara.gltf", hip).splitlines():
            key, *data = row.split()
            owner, field = key.split(".")
            if owner == "value":
                if i == 0:
                    yield row
                continue
            offset = 100*i
            if field in ("skin", "joint"):
                data[1:] = [str(offset+int(n)) for n in data[1:]]
            if key == "10.colour":
                data = [dye]
            yield f"{offset+int(owner)}.{field} {' '.join(data)}"


def flags(cx, cz):
    ivory, cherry, pine, gold = "1 .96 .79", ".93 .095 .055", ".05 .24 .30", "1 .71 .11"
    for side, sign in enumerate((-1, 1)):
        x = cx + sign*.74
        parts = [
            (0,.051,0,.24,.102,.24,pine),
            (0,.122,0,.17,.041,.17,gold),
            (0,.585,0,.058,.90,.058,ivory),
            (0,.326,0,.061,.084,.061,cherry),
            (0,.542,0,.061,.084,.061,cherry),
            (0,.758,0,.061,.084,.061,cherry),
            (.241,1.008,0,.49,.32,.045,cherry),
            (.254,1.008,-.024,.28,.052,.012,ivory),
            (.132,1.008,-.024,.051,.16,.012,ivory),
            (.081,1.008,-.024,.051,.090,.012,ivory),
            (0,1.207,0,.08,.08,.08,gold),
        ]
        for n, (dx,y,dz,sx,sy,sz,tint) in enumerate(parts):
            number = 700 + 16*side+n
            yield f"{number}.body static"
            yield f"{number}.shape box {sx} {sy} {sz}"
            yield f"{number}.position {x+sign*dx:.5f} {y} {cz+dz:.5f}"
            yield f"{number}.colour {tint}"


def build(out: Path, start: float) -> list[str]:
    if not (out/"cast/mara.gltf").is_file():
        raise ValueError("the approach needs the yard's cast/mara.gltf")
    cx, cz = -1.235, start-1.9
    return [*pair(start), *flags(cx, cz),
            f"value.walk_flag_x {cx}", f"value.walk_flag_z {cz}", f"value.walk_z {start}",
            f"value.walk_lane {LANE}", "value.walk_gate 0", "value.walk_ready 0"]


def sequence(seed: int) -> str:
    """Steer left, slow through the markers and turn back to face the post."""
    rng = Random(17001+seed)
    t = rng.randint(65,145)
    ease = rng.randint(237,324)
    slow = rng.randint(19,47)
    left = rng.randint(3,14)
    right = rng.randint(465,477)
    curve, return_turn = rng.randint(90,92), rng.randint(90,94)
    # Walking slowly earns less travel for the same time holding forward.
    delay = round(.56*slow)
    events = [(t, "+forward"), (t+rng.randint(586,590)+delay, "-forward"),
              (t+left, "+left"), (t+left+curve, "-left"),
              (t+right+delay, "+right"), (t+right+delay+return_turn, "-right"),
              (t+ease, "+slow"), (t+ease+slow, "-slow")]
    return "".join(f"{tick} 1 {action}\n" for tick, action in sorted(events))
