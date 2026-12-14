"""Use the glTF measurements at First Lift and prepare a bare control."""
from pathlib import Path
import shutil
from build import HERE, fit

POST = HERE.parent/"post"
OUT = HERE.parents[2]/"target/porter-platform"


def build():
    OUT.mkdir(exist_ok=True,parents=True)
    shutil.copytree(POST/"models",OUT/"models",dirs_exist_ok=True)
    for p in [*POST.glob("*.wav"),*HERE.glob("mara*.png"),HERE/"mara.gltf",HERE/"mara.recipe"]:
        shutil.copyfile(p,OUT/p.name)
    source=(POST/"game.world").read_text()
    original=source.replace("10.colour 0.96 0.32 0.11\n","")
    control="\n".join(line for line in original.splitlines() if not line.startswith("10.skin "))+"\n"
    (OUT/"game.world").write_text(fit(original))
    (OUT/"control.world").write_text(control)
    for name in ("game","control"):
        shutil.copyfile(POST/"game.director",OUT/(name+".director"))
    print(OUT.relative_to(HERE.parents[2]))


if __name__=="__main__":
    build()
