"""Generate an editable Night Crossing project from the public empty template."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import cabin
import hardware
import sound
import stations
import valley

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1]/"auteur"

WORLD = """world.gravity 0 -9.81 0
1.body static
1.shape box 0.3 0.22 0.2
1.position 0 2.45 0
1.model cabin/trolley.gltf
10.body dynamic
10.shape box 4.6 2.8 1.8
10.position 0 -0.5 0
10.mass 500
10.model cabin/cabin.gltf
11.joint revolute 1 10
11.anchor1 0 0 0
11.anchor2 0 2.95 0
11.axis 0 0 1
11.limits -0.75 0.75
9000.view 40
9000.position 0 0 12
9000.target 0 0 0
"""
TUNING = dict(station=144, limit=4, accel=1, braking=1, wind=4.25,
              damper=2.25, leverage=3.35, danger=18, bay=2)
MEASURE = "angle tilt travel damage partner entered warned secure speed".split()


def write(path, data):
    path.write_text(json.dumps(data, indent=2)+"\n")


def tools():
    return {
        "crossing": {
            "description": "Check the cabin stays level through all five gusts with a second rider",
            "case": "duo",
            "checks": [
                {"event":"clipped","max":0},
                {"value":"partner","reduce":"max","min":1},
                {"value":"warned","reduce":"last","min":5},
                {"value":"entered","reduce":"last","min":5},
                {"value":"tilt","reduce":"max","max":9},
                {"value":"secure","reduce":"last","min":45},
                {"event":"checkpoint","min":1,"max":1},
                {"event":"sound:warning","on_increase":"warned"},
                {"event":"sound:gust","on_increase":"entered"},
                {"event":"sound:chime","min":5,"max":5},
                {"event":"sound:brake","min":1,"max":1},
                {"event":"sound:arrival","min":1,"max":1},
                {"event":"sound:distress","max":0},
                {"event":"control:lamp_loss","max":0},
                {"event":"won","min":1}
            ]
        },
        "approach": {
            "description": "Check the full-speed brake countdown and platform feedback fit",
            "case": "late",
            "checks": [
                {"event":"clipped","max":0},
                {"event":"control:braking","min":1},
                {"event":"control:brake_plan","min":120},
                {"event":"sound:brake","min":1,"max":1},
                {"event":"lost","min":1}
            ]
        },
        "recovery": {
            "description": "Check a missed gust extinguishes one lamp and the riders still arrive",
            "case": "miss",
            "checks": [
                {"event":"clipped","max":0},
                {"event":"sound:distress","on_increase":"damage"},
                {"event":"control:warning","min":180},
                {"event":"control:lamp_loss","min":1},
                {"event":"overlap:lamp_loss","max":0},
                {"event":"control:award","min":1},
                {"value":"damage","reduce":"last","min":1,"max":1},
                {"value":"tilt","reduce":"max","min":25},
                {"event":"sound:arrival","min":1,"max":1},
                {"event":"won","min":1}
            ]
        }
    }


def generate(root):
    for args in (["new",root,"--template","empty"], ["extend",root,"balance"]):
        subprocess.run([CLI,*args],check=True,stdout=subprocess.DEVNULL)
    (root/"takes/smoke.log").unlink()
    (root/"play.keys").write_text("""w drive
s brake
a left
d right
left left 2
right right 2
pad_left left 2
pad_right right 2
r retry
""")
    (root/"game.levels").write_text("""levels 1
level scene scene.world
checkpoint scene departed
exit scene reset scene
levels.complete
""")
    ext=root/"extensions/balance"
    shutil.copyfile(HERE/"balance.ts",ext/"balance.ts")
    shutil.copyfile(HERE/"main.ts",root/"rules/main.ts")
    shutil.copyfile(HERE/"PLAY.md",root/"PLAY.md")
    write(ext/"extension.json",{
        "name":"balance","api":2,"version":1,"requires":{},
        "description":"Moving weight, cable acceleration and ridge wind on a hinged cabin",
        "parameters":{"wind":{
            "label":"Ridge crosswind (metres per second squared)",
            "stage":"scene","value":"wind","options":[3.5,TUNING["wind"],4.5,5,6,7],
            "cases":["duo","miss","still"]
        }},
        "tools":tools()
    })
    cabin.build(root/"cabin")
    stations.build(root/"cabin")
    world=WORLD+hardware.build(root/"cabin",TUNING["station"])+valley.build(root/"valley")+sound.build(root)
    fields=dict.fromkeys(MEASURE+" weight force tripped reset departed cleared struck squall".split(),0)
    fields.update(TUNING)
    world+="".join(f"value.{k} {v}\n" for k,v in fields.items())
    (root/"scene.world").write_text(world+"world.complete\n")
    manifest=json.loads((root/"auteur.json").read_text())
    manifest["title"]="Night Crossing"
    manifest["groups"]={
        "swing":dict(description="Cabin roll and the passenger's counterweight",
                     members=["body:10","function:balance","value:weight","value:tilt","value:damage"]),
        "weather":dict(description="Crosswinds along the cable",
                       members=["function:gale","value:wind","sound:warning","sound:gust"]),
        "platform":dict(description="Stop the cabin inside the station",
                        members=["action:brake","value:bay","value:secure","sound:arrival"])
    }
    manifest["cases"]={}
    # A bare "./game demo" should show the complete two-player crossing.
    for path in sorted(HERE.glob("*.log"),key=lambda f:(f.stem!="duo",f.name)):
        ticks,expect=path.read_text().splitlines()[0].split()[1:]
        shutil.copyfile(path,root/"takes"/path.name)
        case=dict(inputs="takes/"+path.name,ticks=int(ticks),expect=expect,measure=MEASURE)
        if path.stem=="duo":
            case["checks"]={"balance.crossing":"Keep both riders safe and every wind cue on time."}
        if path.stem=="miss":
            case["checks"]={"balance.recovery":"A first mistake must still allow a two-lamp arrival."}
        if path.stem=="newcomer":
            case["checks"]={"balance.recovery":"Explain the missed gust to the next rider."}
            case["require"]=["outcome won 200"]
        if path.stem in ("late","beyond"):
            case["checks"]={"balance.approach":"Explain why the platform was missed."}
        if path.stem=="limit":
            case["require"]=["outcome won 200"]
        if path.stem=="retry":
            case["require"]=["exit scene reset scene"]
        manifest["cases"][path.stem]=case
    write(root/"auteur.json",manifest)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    folder=parser.parse_args().project.absolute()
    if folder.exists() or folder.is_symlink():
        parser.error("Choose a new project folder")
    folder.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as temp:
        dest=Path(temp)/"project"
        generate(dest)
        dest.rename(folder)
    print(f"Created {folder}")
