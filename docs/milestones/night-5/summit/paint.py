"""Show that paint alone leaves the complete motion unaltered."""
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile
from courses import DECKS, ROOT, SEEDS, demand, repeat, stage


def layer(world, name):
    lines = []
    for line in world.read_text().splitlines():
        key = line.split()[0] if line.strip() else ""
        if key.endswith(".colour") and int(key.split(".")[0])<=DECKS[name]:
            i = int(key.split(".")[0])
            lines.extend([f"{i}.colour 1 1 1", f"{i}.model models/board{i}.gltf"])
        else:
            lines.append(line)
    return "\n".join(lines)+"\n"


def paint(trial):
    world = trial.path/"game.world"
    world.write_text(layer(world,trial.name))
    folder = Path("target/piste")/trial.name
    shutil.copytree(folder/"models",trial.path/"models")


def compare(name):
    folder = Path("target/piste")/name
    demand((folder/"game.world").read_text()==layer(ROOT/name/"game.world", name),
           f"{name} paint or controls are stale")
    for item in ["game.director","play.keys","play.log"]:
        demand((folder/item).read_bytes()==(ROOT/name/item).read_bytes(), "changed "+item)
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        trials = [stage(name,i,Path(tmp)) for i in SEEDS]
        plain = repeat(trials,4)
        hashes = [(t.path/"hashes.txt").read_bytes() for t in trials]
        for t in trials:
            paint(t)
        printed = repeat(trials,4)
        total = 0
        for t,before in zip(trials,hashes,strict=True):
            demand((t.path/"hashes.txt").read_bytes()==before, t.seed)
            demand(plain[t.seed]==printed[t.seed], t.seed)
            total += t.ticks+1
            print(name, t.seed, "identical", t.ticks+1, *plain[t.seed])
        print(name,len(trials),"runs",total,"states held after painting")


if __name__=="__main__":
    for course in ["ascent","gap"]:
        # Regenerate the scene and all maps, then check every seeded run.
        subprocess.run([sys.executable,"-B",ROOT/"piste.py",course],check=True)
        compare(course)
    subprocess.run([sys.executable,"-B",ROOT/"sprint/track.py"],check=True)
    compare("sprint")
