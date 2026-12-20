"""Generate Fogline from the empty template and original drawings and sounds."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1] / "auteur"

# The drawing primitives live in starters.comet.paint.
sys.path.insert(0, str(HERE.parents[1]))
from starters.fogline import art, tones

KEYS = """a port
d starboard
enter start
space repeat
v notes
"""
LEVELS = """levels 1
level scene scene.world
levels.complete
"""
DISTANCE, FOV = 12.364, 40
CAMERA = f"""world.gravity 0 0 0
1.view {FOV}
1.position 0 0 {DISTANCE}
1.target 0 0 0
"""
FIELDS = dict(leg=0, wrong=0, since=0, chart=-1, notes=0, sent=0, code=0, feedback=0)

# Keep the recorded replies independent of the call table in main.ts.
CASES = {
    # route      ticks   result   points
    "harbor":    (830,   "won",   300),
    "mist":      (838,   "won",   300),
    "dusk":      (846,   "won",   300),
    "dawn":      (854,   "won",   300),
    "captions":  (830,   "won",   300),
    "again":     (1022,  "won",   300),
    "rescue":    (1034,  "won",   250),
    "adrift":    (794,   "lost",  0),
}


def generate(root):
    subprocess.run([CLI, "new", root, "--template", "empty"], check=True, stdout=subprocess.DEVNULL)
    shutil.copyfile(HERE/"main.ts", root/"rules/main.ts")
    shutil.copyfile(HERE/"PLAY.md", root/"PLAY.md")
    (root/"play.keys").write_text(KEYS)
    (root/"game.levels").write_text(LEVELS)
    bodies = art.build(root/"art", DISTANCE, FOV)
    values = "".join(f"value.{k} {v}\n" for k, v in FIELDS.items())
    sounds = tones.make(root/"audio")
    (root/"scene.world").write_text(CAMERA+bodies+values+sounds+"world.complete\n")

    (root/"takes/smoke.log").unlink()
    data = json.loads((root/"auteur.json").read_text())
    data.update(title="Fogline", cases={})
    for name, (ticks, result, score) in CASES.items():
        path = f"takes/{name}.log"
        shutil.copyfile(HERE/f"{name}.log", root/path)
        data["cases"][name] = {
            "inputs": path, "ticks": ticks, "expect": result,
            "require": [f"outcome {result} {score}"], "measure": ["leg", "wrong", "notes"],
        }
    (root/"auteur.json").write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")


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
