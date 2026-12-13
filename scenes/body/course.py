"""The measured flat course. Same masses and drives as the standing test."""
from pathlib import Path
from rig import figure

HERE = Path(__file__).parent
controls = dict(
    goal=10.16, steps=25, cruise=11, rock=0.11, ticks=22, prepare=20.7142351, ramp=3.7449777,
    hips=0.7530073, bounce=0.0246883, lift=0.1149893,
    lead=1.3821478, pitch=0.1362109, roll=0.0297978, phase=0.0742034,
    arms=0.4093277, early=0.7850153, brake=0.0533041, back=0.11626,
    plant=0.0690355, ease=1.3863645, finish=0.0077451, drive=0.0032706,
    push=0.3599476, brace=0.0284618, tracking=0.8957421, level=0.0602342,
    damp=0.0026627, balance=0.1671934, sway=0.0434827, lean_stop=0.1066537,
    trunk=0.1979749, trunk_rate=0.0088362, fore=0.0695776, velocity=0.0304075, stride=-0.05,
    bend=0.0385146, ankle=-0.0047472, shift=-1.5800856, lateral=0.4399418, tilt=0.0, speed=0.7610638)

def course(stance=0.167):
    text = ["# Walk +Z from the light stripe to the orange one.",
            "world.gravity 0 -9.81 0", "world.substeps 48",
            "1.body static","1.shape box 6 0.12 16","1.position 0 -0.06 5",
            "1.colour 0.21 0.47 0.51",
            figure(stance=stance)]
    for i in range(11):
        n = 100+i
        colour = ("0.99 0.38 0.14" if i==10 else "0.95 0.86 0.63")
        text += [f"{n}.body static",f"{n}.shape box 0.52 0.011 0.09",
                 f"{n}.position -1.26 0 {i}",f"{n}.colour {colour}"]
    for k,v in controls.items():
        text.append(f"value.{k} {v}")
    text.extend(["90.view 35","90.position 3.35 1.3 1.8","90.target 0 0.87 0","world.complete"])
    return "\n".join(text)+"\n"

if __name__=="__main__":
    (HERE/"walk.world").write_text(course())
