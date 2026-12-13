"""The flat steering course, with no route and no load or world drive."""
from pathlib import Path
import sys

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from trail import GAINS, walker
from practice import decoration


def pilot(number, base, x, z, face=0):
    fields = walker(base, (x, 0, z))
    p = f"value.p{number}_"
    for i in range(11):
        fields += [f"{p}x{i} {x}", f"{p}z{i} {z}", f"{p}a{i} {face}"]
    fields += [f"{p}move 0", f"{p}turn 0", f"{p}pace 0", f"{p}drive 0", f"{p}yaw 0"]
    return fields


def controls():
    return dict(GAINS, period=34, ready=60, leg=.760, lift=.065, plant=.104, support=.084,
                bank=.30, velocity=.045, place=.06, rate=.53, follow=.70,
                preview=14, travel=.23, slow=.102, angle=.265, curve=.18, tap=.3)


def build():
    lines = ["# A free 70 kg walker. Only body 1 is fixed to the world.",
             "world.gravity 0 -9.81 0", "world.substeps 48", "world.contacts fresh",
             "1.body static", "1.shape box 320 0.12 320", "1.position 0 -0.06 0",
             "1.colour 0.45 0.705 0.7", *pilot(1, 0, 0, 0)]
    for name, value in controls().items():
        lines.append(f"value.{name} {value}")
    lines.extend([*decoration(), "world.complete"])
    fixed = " ".join(line.split(".")[0] for line in lines if ".body " in line or ".joint " in line)
    (HERE/"game.director").write_text("# A1. No links to the ground.\n80.fixed world.gravity world.substeps world.contacts "+fixed+"\n")
    (HERE/"game.world").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    build()
