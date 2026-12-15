"""Start with the public empty template. Build editable, offline Sunwake sources."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import harbor
import music

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1]/"auteur"
COURSES = {
    "key": ((-6.3,0),(6.3,0),(0,0),[(-3,3.8),(2,-3.55),(5,3.63)]),
    "narrows": ((6.3,1.8),(-6.3,-1.8),(0,-1.8),[(-1,1.9),(-4.3,2),(1,3.25)]),
    "crosswind": ((-6.3,-1.8),(6.3,-1.8),(0,1.8),[(0,-1.8),(-6,3.55),(6.5,3.55)])
}


def write(path, data):
    path.write_text(json.dumps(data,indent=2)+"\n")


def generate(root):
    subprocess.run([CLI,"new",root,"--template","empty"],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([CLI,"extend",root,"tow"],check=True,stdout=subprocess.DEVNULL)
    (root/"scene.world").unlink()
    (root/"takes/smoke.log").unlink()
    (root/"play.keys").write_text("""w up
a left
s down
d right
space horn
r retry
b crew
c camera
up up 2
left left 2
down down 2
right right 2
enter horn 2
pad_up up 2
pad_down down 2
pad_left left 2
pad_right right 2
pad_south horn 2
""")
    (root/"game.levels").write_text("""levels 1
level key key.world
level narrows narrows.world
level crosswind crosswind.world
carry score
carry solo
carry close
exit key passed narrows
exit narrows passed crosswind
exit key reset key
exit narrows reset narrows
exit crosswind reset crosswind
checkpoint key lit
checkpoint narrows lit
checkpoint crosswind lit
levels.complete
""")
    shutil.copyfile(HERE/"main.ts",root/"rules/main.ts")
    shutil.copyfile(HERE/"tow.ts",root/"extensions/tow/tow.ts")
    shutil.copyfile(HERE/"PLAY.md",root/"PLAY.md")
    harbor.models(root)
    music.render(root/"sounds")
    for stage,(level,course) in enumerate(COURSES.items(),1):
        harbor.Harbor(root/(level+".world"),stage,course)
    manifest=json.loads((root/"auteur.json").read_text())
    manifest["title"]="Sunwake"
    manifest["groups"]={"sun":dict(description="Shared floating sun and both lines",
        members=["body:3","function:tow","value:linked","value:breaks","sound:snap"]),
        "harbor":dict(description="Light a gate and deliver the sunrise",
        members=["rule:crossing","value:lit","value:passed","sound:chime","action:horn"])}
    manifest["cases"]={}
    for path in sorted(HERE.glob("*.log")):
        ticks,expect=path.read_text().splitlines()[0].split()[1:]
        shutil.copyfile(path,root/"takes"/path.name)
        manifest["cases"][path.stem]=dict(inputs=f"takes/{path.name}",ticks=int(ticks),expect=expect,
            measure=["lit","linked","breaks","moored","score","joined"])
    for key in ("crossing","duo","rescue","retry","newcomer"):
        manifest["cases"][key]["require"]=["checkpoint lit", "exit key passed narrows",
                                            "exit narrows passed crosswind", "sunrise"]
    manifest["cases"]["rescue"]["require"].append("snap at")
    manifest["cases"]["retry"]["require"].append("exit key reset key")
    # The same steering from the deck camera makes the two views comparable.
    deck = dict(manifest["cases"]["crossing"],inputs="takes/deck.log")
    course = (root/manifest["cases"]["crossing"]["inputs"]).read_text().splitlines()
    assert int(course[1].split()[0])>189
    course[1:1] = ["188 1 +camera","189 1 -camera"]
    (root/deck["inputs"]).write_text("\n".join(course)+"\n")
    deck["measure"] = deck["measure"] + ["close","focus"]
    manifest["cases"]["deck"] = deck
    write(root/"extensions/tow/extension.json",{
        "name":"tow","api":2,"version":1,"requires":{},
        "description":"Two elastic towlines with independent drag and steering",
        "tools":{"crossing":{
            "description":"Check a clean two-player crossing of all three harbors",
            "case":"duo",
            "checks":[
                {"event":"checkpoint","min":3,"max":3},
                {"event":"sound:snap","max":0},
                {"value":"joined","reduce":"max","min":1},
                {"value":"score","reduce":"last","min":300},
                {"event":"won","min":1}
            ]
        }}
    })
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
