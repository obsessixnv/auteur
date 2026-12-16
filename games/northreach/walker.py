"""Build a motor-driven Watch 07 walker and a camera for the North Reach deck.

The project supplies models/yard.gltf and its recipe, levels, lights,
scenery, play.keys and world.complete. Append KEYS to the project's bindings
and use PLAY in the controls guide. The walker owns floor 1 and IDs 10–99.
"""
from math import pi
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from scenes.look.rescue import build as wardrobe

BODY = REPO/"scenes/body"
SPAWN = (0., 2.)
KEYS = """w forward
s back
a left
d right
up forward
down back
left left
right right
shift_left slow
shift_right slow
c look
pad_west slow
pad_north look
pad_axis_x stride_x
pad_axis_y stride_y
"""
PLAY = """Walk with WASD, the arrow keys or the left stick. W heads down the deck,
S heads back, and A and D cross it. The controls stay aligned with the deck.
Hold Shift or the west pad button for careful sidesteps and backing up
without turning. Toggle the overhead view with C or the north pad button.
"""

# Tune leg placement independently of the unmodified Porter rig and mass.
GAIT = dict(period=30, ready=36, preview=14, travel=.255, slow=.096, angle=.4,
            lift=.065, arm=.086029, tap=.3, track=.55, follow=.54, rate=.42,
            balance=.865, support=.045)
DECK = """1.body static
1.shape box 18 .6 34
1.position 0 -.3 -11
1.model models/yard.gltf"""


def install_rules(root, *, control=""):
    """Write a complete, editable rules/walker.ts.

    The interaction code between footwork.ts and walker.ts provides the
    approach step, arm goals and station sound. Only motor targets change.
    """
    directory = Path(root)/"rules"
    directory.mkdir(exist_ok=True, parents=True)
    footwork = (BODY/"footwork.ts").read_text()
    planner = (HERE/"walker.ts").read_text()
    if not control.strip():
        control = (HERE/"pump.ts").read_text()+(HERE/"station_audio.ts").read_text()
    (directory/"walker.ts").write_text(
        "// Balance and joint goals from scenes/body/footwork.ts.\n"
        'rule("walker", w => {\n'+footwork+"\n"+control+"\n"+planner+"\n});\n")


def describe(lines, *, reverse=True):
    """Append the floor, 13 bodies, joints, wardrobe, view and controller state."""
    x, z = SPAWN
    raw = wardrobe.dress((BODY/"porter/game.world").read_text(), first=71)
    rows = raw.split("90.view")[0].splitlines()
    for row in rows:
        if not row or row.startswith(("#", "1.", "value.p1_")):
            continue
        if row.startswith("value."):
            key, value = row.split()
            name = key[6:]
            if name != "curve":
                lines.append(f"value.gait_{name} {GAIT.get(name, value)}")
            continue
        lines.append(row)
    lines += DECK.splitlines()
    lines.append(f"12.position {x} .985 {z}")
    if reverse:
        lines.append("12.rotation 0 1 0 0")
    for j in range(11):
        lines.extend((f"value.step_x{j} {x}", f"value.step_z{j} {z}", f"value.step_a{j} {pi if reverse else 0}"))
    for name, value in dict(
        x=x, z=z, face_x=0, face_z=-1 if reverse else 1, speed=0, blocked=0, stable=1,
        queue_x=0, queue_z=0, fine=0, launch=0, cam_x=x, cam_z=z, high=0, rise=0, work=0, avoid=0,
    ).items():
        lines.append(f"value.walk_{name} {value}")
    lines.extend(("90.view 39", f"90.position {x+.68} 2.12 {z+4.45}", f"90.target {x+.16} 1.49 {z-.01}"))


def build(root, lines, *, control=""):
    """Generate models/crew and the rule, then append world fields to lines.

    Read walk_x and walk_z for the measured pelvis, walk_face_x and
    walk_face_z for the horizontal chest heading, and walk_speed for
    horizontal speed in m/s. walk_blocked reports a limited step and
    walk_stable reports an upright chest.
    """
    root = Path(root)
    wardrobe.generate(root/"models/crew")
    install_rules(root, control=control)
    describe(lines)
