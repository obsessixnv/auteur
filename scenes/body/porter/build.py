"""Stand Mara on the same training ground with the existing steering rule."""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
HELM = HERE.parent/"helm"


def fit(text, file="mara.gltf", origin=None):
    rows = []
    parts = {10,11,12,20,21,22,23,24,30,31,32,33,34}
    joints = {40,41,50,51,52,53,54,60,61,62,63,64}
    for line in text.splitlines():
        words = line.split()
        if words and "." in words[0]:
            key,field = words[0].split(".",1)
            owner = int(key) if key.isdigit() else None
            if owner in parts:
                if field=="position":
                    if owner!=12 or origin is None:
                        continue
                    line="12.position "+" ".join(map(str,origin))
                elif field=="shape":
                    line=f"{owner}.shape bone"
                elif field=="skin":
                    line=line.replace("skin hiker ",f"skin {file} ")
            if owner in joints and field in ("anchor1","anchor2"):
                continue
        rows.append(line)
    return "\n".join(rows)+"\n"


if __name__=="__main__":
    text=(HELM/"game.world").read_text().split("90.view")[0]
    # The unadorned practice pad makes the silhouette visible at any angle.
    body=fit(text).replace("10.colour 0.96 0.32 0.11\n","")
    camera="90.view 39\n90.position -1.38 1.33 2.92\n90.target 0 .99 0\n"
    (HERE/"game.world").write_text(body+camera+"world.complete\n")
    for name in ("play.keys","game.director"):
        shutil.copyfile(HELM/name,HERE/name)
