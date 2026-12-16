"""Build North Reach, a physical rescue mission, from the empty Auteur project."""
import json
from math import sin, cos, pi
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/"scenes"),str(HERE),str(HERE.parent/"saltline"),str(ROOT)]
from workshop import Part, art, paints
import station
import walker
import equipment
import station_sound


def vec(seq):
    return " ".join(f"{n:.9g}" for n in seq)


def pump(lines,body):
    body(100,(1.52,1.12,.72),(0,.56,-4))
    # Separate spindle and grip. The spindle carries the actual offset
    # mass. Attaching a long anchor to the light grip alone chatters.
    distance, angle = .54, -.44
    for key, extent, radius, mass in [(101,(1.18,.081,.081),distance,.62),
                                      (103,(.264,.072,distance),distance*.5,1.28)]:
        body(key,extent,(0,1.04-sin(angle)*radius,-3.965+cos(angle)*radius),
             (sin(angle*.5),0,0,cos(angle*.5)),mass)
    lines += ["102.joint revolute 100 103", "102.anchor1 0 .48 .035",
              "102.anchor2 0 0 -.27", "102.axis 1 0 0", "102.limits -.455 .078",
              "102.motor 14 90 9 -.45 0",
              "104.joint revolute 103 101", "104.axis 1 0 0",
              "104.anchor1 0 0 .27", "104.anchor2 0 0 0", "104.limits -.1 .1"]
    equipment.primer(lines)
    lines.extend(f"value.{key} 0" for key in
                 ("working pose priming pressure pumping bottom contact_left contact_right "
                  "strokes powered boarding returning bar_ready bar_contact docked lamp1 lamp2").split())
    lines.extend(("value.bar_y 1.27","value.dial 2.35"))


def yard(root):
    lines=[]
    def body(key, size, pos, rotation=None, mass=None):
        lines.extend([f"{key}.body "+("dynamic" if mass else "static"),f"{key}.shape box "+vec(size),
                      f"{key}.position "+vec(pos)])
        if mass:
            lines.append(f"{key}.mass {mass}")
        if rotation:
            lines.append(f"{key}.rotation "+vec(rotation))

    art.MODELS=root/"models"
    art.MODELS.mkdir(exist_ok=True)
    art.SEED=702
    paints()
    station.lighting(lines)
    station.build(lines,body)
    walker.build(root,lines,control=(HERE/"pump.ts").read_text()+(HERE/"station_audio.ts").read_text())
    pump(lines,body)
    station_sound.build(root,lines)
    (root/"scene.world").write_text("\n".join(lines)+"\nworld.complete\n")


def build(root):
    subprocess.run([ROOT/"auteur","new",root,"--template","empty"],check=True)
    (root/"play.keys").write_text(walker.KEYS+"e pump\npad_south pump\n")
    (root/"game.levels").write_text("levels 1\nlevel reach scene.world\nlevels.complete\n")
    (root/"rules/main.ts").write_text("// North Reach · on the pier\n")
    (root/"PLAY.md").write_text("# North Reach · station study\n\n"+walker.PLAY+
        "\nHold W to approach the pressure pump. Hold E or the south pad button "
        "near its centre until all three blue lamps light. You can release "
        "between strokes. Listen for the radio, then explore the station. "
        "This study has no final score.\n")
    yard(root)
    config=json.loads((root/"auteur.json").read_text())
    config.update(title="North Reach",cases={})
    (root/"takes/smoke.log").unlink()
    for take in sorted(HERE.glob("*.log")):
        ticks,result=take.read_text().splitlines()[0].split()[1:]
        shutil.copy(take,root/"takes")
        config["cases"][take.stem]=dict(inputs="takes/"+take.name,ticks=int(ticks),expect=result,
                                       measure=["strokes","contact_left","contact_right","pressure"])
    (root/"auteur.json").write_text(json.dumps(config,indent=2)+"\n")


if __name__=="__main__":
    build(Path(sys.argv[1]).absolute())
