"""Pick up a crate from two end supports. Deliver it to a narrow work table."""
from math import cos, sin
from trail import ROOT, GAINS, walker

# Same 70 kg, 13-part bodies and motor limits used on the hill.
COUNT = 44
LENGTH = .24
END = COUNT*LENGTH
TOP = 1.075
CENTRE = .322
HALF = .495
CARRY = {k:v for k,v in GAINS.items() if k not in (
    "clear","arm","step_lift","orient","slope","rise","duration","climb","rolloff")}
CARRY.update(ready=328, steps=COUNT, stride=LENGTH, leg=.760, lift=.079,
             plant=.100, support=.112, bank=.30, velocity=.045, place=.06,
             rate=.53, squat=.615, reach=.70, lean=.065, hold=.735,
             seat=TOP, support_z=.166,
             shoulder_gain=1., elbow_gain=1., level=.6, trim=.0)

def stage(team):
    lines = ["# Loaded walk. One freely moving box. No links between it and the carriers.",
             "world.gravity 0 -9.81 0", "world.substeps 48", "world.contacts fresh"]
    def box(i, shape, point, colour, kg=None):
        def text(ns):
            return " ".join(f"{n:.8g}" for n in ns)
        lines.extend([f"{i}.body {'static' if kg is None else 'dynamic'}",
                      f"{i}.shape box {text(shape)}",f"{i}.position {text(point)}",
                      f"{i}.colour {colour}"])
        if kg is not None:
            lines.append(f"{i}.mass {kg}")

    box(1,(6,.12,16),(0,-.06,5),"0.32 0.66 0.66")
    offset = HALF if team else 0
    kg = 20 if team else 5
    # End supports leave the entire lane clear once the load is lifted.
    for i, side in enumerate((-1,1)):
        box(2+i,(.105,TOP,.30),(side*(.56+offset),TOP/2,CENTRE),"0.31 0.21 0.36")
    box(4,(1.24+2*offset,.23,.256),(0,TOP+.115,CENTRE),"0.98 0.72 0.13",kg)
    for i,x in enumerate((-offset,offset) if team else (0,)):
        # Table top, pedestal, foot. The forearms can withdraw on either side.
        box(5+3*i,(.32,.065,.48),(x,TOP-.0325,END+.44),"0.97 0.40 0.16")
        box(6+3*i,(.16,TOP-.145,.16),(x,(TOP-.065+.08)/2,END+.46),"0.31 0.21 0.36")
        box(7+64*i,(.42,.08,.42),(x,.04,END+.46),"0.31 0.21 0.36")
        lines.extend(walker(100*i,(x,0,0)))
    # The solo carrier has no partner to keep lateral sway in check.
    # Return more of a misplaced stance foot towards the intended track.
    options = dict(CARRY, follow=.78 if team else .70, lane=offset, share=kg/(1+team))
    for k,v in options.items():
        lines.append(f"value.{k} {v}")
    # Fixed metre marks give the viewer a reference for the footfalls.
    for i in range(11):
        j=200+i
        lines.extend([f"{j}.label {i} M",f"{j}.size 0.115",f"{j}.position {offset+.49} .08 {i}"])
    radius=3.85 if team else 3.45
    lines.extend(["90.view 38",f"90.position {radius*cos(1.02):.8f} 1.53 {.16+radius*sin(1.02):.8f}",
                  "90.target 0 .91 .16","world.complete"])
    name = "tandem" if team else "parcel"
    (ROOT/f"{name}.world").write_text("\n".join(lines)+"\n")
    fixed=" ".join(line.split(".")[0] for line in lines if ".body " in line or ".joint " in line)
    (ROOT/f"{name}.director").write_text("# The hands have to support the load.\n80.fixed world.gravity world.substeps world.contacts "+fixed+"\n")

if __name__ == "__main__":
    stage(False)
    stage(True)
