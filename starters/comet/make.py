"""Generate Comet Cafe with the public empty template and Python's standard library."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import paint
import sound

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1] / "auteur"

# With this lens, a metre spans 40 logical pixels on the tray plane.
DISTANCE = 12.364
SCENE = f"""world.gravity 0 0 0
1.view 40
1.position 0 0 {DISTANCE}
1.target 0 0 0

2.body static
2.shape box 18.8 10.6 0.02
2.position 0 0 -2
2.model art/rooftop.gltf
3.body static
3.shape box 7.35 1.5 0.02
3.position 0 2.45 0
3.model art/marquee.gltf

10.body static
10.shape box 2.0 0.12 0.04
10.position 0 -1.25 0
10.model art/chef.gltf
11.body static
11.shape box 2.2 0.22 0.04
11.position 0 10 0.06
11.model art/lid.gltf

20.body static
20.shape ball 0.54
20.position -2.45 0.68 0.10
20.model art/star.gltf
21.body static
21.shape ball 0.54
21.position 2.45 0.68 0.10
21.model art/pepper.gltf
"""
KEYS = """a left
d right
left left
right right
enter open
space lid
r reset
"""
LEVELS = """levels 1
level scene scene.world
checkpoint scene opened
exit scene again scene
levels.complete
"""
LEAD = 44
FIELDS = dict(clock=-1, lane=0, spacing=2.45, repeat=0, stars=0, burns=0, blocks=0,
              need=6, limit=2, message=0, ttl=0, opened=0, again=0, lead=LEAD)


# on_increase needs a positive sample. When a route avoids an ingredient,
# prove both the absence of the cue and the zero counter instead.
ROUTES = {
    "perfect": ("stars", "blocks"),
    "burn": ("stars", "burns"),
    "shut": ("blocks",),
    "sidestep": ("stars",),
    "limit": ("stars", "blocks", "burns"),
}
LIKE = {"late": "burn", "retry": "limit"}


def timing(case, active):
    checks = [{"event": "clipped", "max": 0}, {"event": "control:result", "min": 1}]
    for counter, cue in (("stars", "star"), ("blocks", "shield"), ("burns", "burn")):
        if counter in active:
            checks.append({"event": "sound:"+cue, "on_increase": counter})
        else:
            checks.append({"event": "sound:"+cue, "max": 0})
            checks.append({"value": counter, "reduce": "max", "max": 0})
    return dict(case=case, checks=checks,
                description=f"Check tray cues and counters for a {case} shift.")


def kitchen():
    tools = {case: timing(case, active) for case, active in ROUTES.items()}
    tools["screen"] = {
        "case": "perfect", "stage": "scene",
        "description": "Check that the counters stay separate and leave the star center visible.",
        "checks": [{"event": "overlap", "max": 0}, {"covered": 20, "max": 0}],
    }
    return {
        "name": "kitchen", "api": 2, "version": 2, "requires": {},
        "description": "Move the tray and deliver ingredients to its lip.",
        "parameters": {
            "lead": {
                "label": "Ticks between a pepper and its star",
                "stage": "scene", "value": "lead", "options": [42, 43, LEAD, 45, 46],
                "cases": ["perfect", "limit", "late", "sidestep"],
            }
        },
        "tools": tools,
    }


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")


def generate(root):
    for args in (["new", root, "--template", "empty"], ["extend", root, "kitchen"]):
        subprocess.run([CLI, *args], check=True, stdout=subprocess.DEVNULL)
    ext = root/"extensions/kitchen"
    shutil.copyfile(HERE/"kitchen.ts", ext/"kitchen.ts")
    extension = kitchen()
    write_json(ext/"extension.json", extension)
    shutil.copyfile(HERE/"main.ts", root/"rules/main.ts")
    shutil.copyfile(HERE/"PLAY.md", root/"PLAY.md")
    (root/"play.keys").write_text(KEYS)
    (root/"game.levels").write_text(LEVELS)
    paint.build(root/"art", DISTANCE)
    values = "".join(f"value.{k} {v}\n" for k,v in FIELDS.items())
    (root/"scene.world").write_text(SCENE+values+sound.build(root/"audio")+"world.complete\n")

    data = json.loads((root/"auteur.json").read_text())
    data["extensions"]["kitchen"] = extension["version"]
    data["title"] = "Comet Cafe"
    (root/"takes/smoke.log").unlink()
    data["cases"] = {}
    for name in ("perfect", "burn", "shut", "sidestep", "limit", "late", "retry"):
        path = HERE/(name+".log")
        _, ticks, result, score = path.read_text().splitlines()[0].split()
        shutil.copyfile(path, root/"takes"/path.name)
        required = [f"outcome {result} {score}"]
        if name == "retry":
            required.append("exit scene again scene")
        data["cases"][name] = {
            "inputs": "takes/"+path.name, "ticks": int(ticks), "expect": result,
            "require": required, "measure": ["stars", "blocks", "burns"],
            "checks": {
                "kitchen."+LIKE.get(name, name): "The cue must explain the tray decision on the same picture.",
                "kitchen.screen": "Keep the counters separate and the star clear, even when the kitchen closes early.",
            },
        }
    write_json(root/"auteur.json", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    folder = parser.parse_args().project.absolute()
    if folder.exists() or folder.is_symlink():
        parser.error("Choose a new project folder")
    folder.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as temp:
        dest = Path(temp)/"project"
        generate(dest)
        dest.rename(folder)
    print(f"Created {folder}")
