"""The four porters share Mara's bind pose and carry their own A1 footprints."""
from pathlib import Path
from random import Random
import shutil
import subprocess
import sys

BODY = Path(__file__).resolve().parents[2] / "body"
PORTER = BODY / "porter"
LANES = (-3, -1, 1, 3)
START = -2.6
# One skinned atlas per look. The dye is an sRGB multiplier applied only
# to the cloth marked in the red channel of the finish map.
DYES = {
    "stylised": ((1, .80, .14), (1, .21, .16), (.07, .90, .68), (.51, .50, 1)),
    "semi-realistic": ((1, .73, .19), (.96, .24, .20), (.08, .79, .64), (.46, .52, .97)),
    "realistic": ((.92, .66, .22), (.81, .25, .20), (.13, .66, .55), (.39, .48, .82)),
}


def actors(out: Path, style: str) -> list[str]:
    """Build the four rigs, shared clothing and controls beside the scene."""
    if style not in DYES:
        raise ValueError(style)
    # The original porter and helm scripts use bare imports such as 'loom'
    # and 'rig'. Keep their module names and path changes local to this build.
    run = subprocess.run([sys.executable, "-B", __file__, out, style], check=True,
                         stdout=subprocess.PIPE, text=True)
    return run.stdout.splitlines()


def cloth(out, style):
    import pigment
    from tailor import ATLAS, SIZE, PAD

    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PORTER / "mara.gltf", out / "mara.gltf")
    recipe = (PORTER / "mara.recipe").read_text().replace(
        "a honey-coloured ski shell and pompom hat",
        f"a {style} team shell with matching knitted hat and pack trim")
    (out / "mara.recipe").write_text(recipe)

    # Reuse the panel drawings, including the original quilt seams, twill,
    # mountain badges and knit highlights. Leave the lens and skin alone.
    original = pigment.shade
    weather = {"stylised": 0, "semi-realistic": .15, "realistic": .36}[style]

    def shade(panel, u, y):
        rgb, height, roughness, mask = original(panel, u, y)
        if panel == "hat" and rgb[0] > 1.8 * rgb[1]:
            mask = 255
        if panel in ("bag", "web") and rgb in (pigment.CORAL, pigment.TOMATO):
            mask = 255
        if weather and roughness > 139 and panel != "face":
            # Worn canvas and duller bindings catch less light than new kit.
            grey = sum(rgb) / 3
            if not mask:
                rgb = pigment.mix(rgb, (grey, grey, grey), weather)
            roughness = round(roughness + weather * (232 - roughness))
            height *= 1 + .6 * weather
        return rgb, height, roughness, mask

    pigment.shade = shade
    pigment.paint(out, ATLAS, SIZE, PAD)


def build(out, style):
    sys.path[:0] = [str(PORTER), str(BODY / "helm")]
    from field import controls, pilot
    from porter.build import fit

    cloth(out / "cast", style)
    shutil.copyfile(PORTER / "play.keys", out / "play.keys")
    settings = controls()
    for name, value in settings.items():
        print(f"value.{name}", value)
    for player, x in enumerate(LANES, 1):
        # Half-step spacing across a full left-right cycle. All four keep
        # the same cadence and torque limits as the free A1 walker.
        phase = (0, 2, 1, 3)[player - 1]
        print(f"value.p{player}_delay", phase * settings["period"] // 2)
        source = "\n".join(pilot(player, 0, x, START))
        hip = next(row.split()[1:] for row in source.splitlines() if row.startswith("12.position "))
        for row in fit(source, "cast/mara.gltf", hip).splitlines():
            key, *data = row.split()
            owner, field = key.split(".")
            if owner == "value":
                print(row)
                continue
            offset = 100 * (player - 1)
            if field in ("skin", "joint"):
                data[1:] = [str(offset + int(part)) for part in data[1:]]
            if key == "10.colour":
                data = DYES[style][player - 1]
            print(f"{offset + int(owner)}.{field}", *data)


def performance(seed: int, ticks: int = 600) -> str:
    """A take of live controls. Each porter eases off and steers a shallow S."""
    rng = Random(seed)
    events = []
    for player, start in enumerate((21, 60, 41, 81), 1):
        begin = start + rng.randint(-7, 7)
        release = (492, 479, 466, 505)[player - 1] + rng.randint(-5, 5)
        turn = rng.choice((-1, 1)) * rng.randint(525, 775)
        corner = begin + rng.randint(60, 109)
        span = rng.randint(61, 76)
        ease = (140, 370, 253, 175)[player - 1] + rng.randint(-25, 25)
        cruise = ease + rng.randint(32, 45)
        if player <= 2:
            walk, slower, resume, stop = "+forward", "+slow", "-slow", "-forward"
        else:
            walk = resume = "+throttle=-1000"
            slower, stop = f"+throttle=-{rng.randint(645, 845)}", "-throttle"
        for t, keys in (
            (begin, walk),
            (corner, f"+steer={turn}"),
            (corner + span, f"+steer={-turn}"),
            (corner + 3 * span, f"+steer={turn}"),
            (corner + 4 * span, "-steer"),
            (ease, slower),
            (cruise, resume),
            (release, stop),
        ):
            if t < ticks:
                events.append((t, player, keys))
    return "".join(f"{t} {p} {keys}\n" for t, p, keys in sorted(events))


if __name__ == "__main__":
    build(Path(sys.argv[1]), sys.argv[2])
