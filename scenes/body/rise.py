"""One free character. Only the pulse comes from outside the body."""
from pathlib import Path
from rig import figure

ROOT = Path(__file__).parent
# Duration in ticks, then hip, knee, ankle, shoulder, elbow, neck goals.
# Tuck the arms, press from the floor, pull the knees under the hips,
# shift load to the toes, rock back and extend. The last row is neutral.
targets = [
    (51, 0.02, 0.08, -0.1, 0.94, -2.36, -0.35),
    (55, 0, 1.1, -0.65, -1.6, -0.85, -0.36),
    (13.5515385, -1.7306618, 2.1996304, -0.795392, -1.9726754, -1.2453996, -0.4456194),
    (28.6815903, -2.1588622, 2.4102341, -0.887768, -1.2487805, -0.1542366, -0.3609786),
    (13.8165109, -2.0573226, 2.3957272, -0.7658042, 0.261356, -0.1703782, -0.0041708),
    (31.3488975, -1.5450414, 2.0202823, -0.7520785, -0.4645427, -0.2649503, -0.3520216),
    (108, 0, 0, 0, 0, 0, 0),
]
controls = dict(down=-1, pause=72, gain=.7, rate=.12, bias=0, rock=0.18, dead=0.025)
names = ("time", "hip", "knee", "ankle", "shoulder", "elbow", "neck")
for i, target in enumerate(targets, 1):
    for key, value in zip(names, target, strict=True):
        controls[key + str(i)] = value


def build():
    lines = [
        "# Free fall and recovery. The only external input is the chest load.",
        "world.gravity 0 -9.81 0", "world.substeps 48", "1.body static",
        "1.shape box 8 0.12 14", "1.position 0 -0.06 0", "1.colour 0.21 0.47 0.51",
        figure(load=2),
    ]
    lines.extend(f"value.{k} {v}" for k, v in controls.items())
    lines.extend(["90.view 34", "90.position 3.81 1.63 2.64", "90.target 0 0.86 1.01", "world.complete"])
    (ROOT / "rise.world").write_text("\n".join(lines) + "\n")
    fixed = (ROOT / "brace.director").read_text().split("80.fixed ")[1]
    (ROOT / "rise.director").write_text(
        "# A fall must take the feet off balance. Score all joints throughout.\n80.fixed " + fixed)
    (ROOT / "hit.log").write_text(
        "# One 130 N s forward pulse on the chest.\n90 2 +force_z=520\n105 2 -force_z\n")


if __name__ == "__main__":
    build()
