"""Draw an author's submitted win and check its exact recorded state."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
from studio import HERE, ROOT, ENG


def draw(batch,n):
    name=f"{int(n):02}"
    home=HERE/batch/name
    game=home/"game"
    result=json.loads((home/"score.json").read_text())["observed"]["won"]
    ticks=result["ticks"]
    out=ROOT/"target/night4/author-films"/batch/name
    out.mkdir(exist_ok=True,parents=True)
    hashes=out/"trace.txt"
    cmd=[Path(os.getenv("ENG",ENG)).resolve(),"film","game.world","--rules","rules",
         "--inputs","win.log","--out",out,"--hashes",hashes,"--ticks",str(ticks+30)]
    with (out/"output.txt").open("w") as log:
        proc=sp.run(cmd,cwd=game,stdout=log,stderr=sp.STDOUT,timeout=420)
    if proc.returncode:
        raise RuntimeError((out/"output.txt").read_text()[-500:])
    trace=dict(line.split() for line in hashes.read_text().splitlines())
    assert trace[str(ticks)]==result["state"], f"Different state at {ticks}"
    images=[out/f"tick_{i:06}.png" for i in range(ticks+31)]
    unique=len({hashlib.sha256(image.read_bytes()).digest() for image in images})
    if unique<2:
        raise RuntimeError(f"No visible change in {home}")
    shutil.copyfile(out/"film.mp4",home/"win.mp4")
    shutil.copyfile(images[max(1,ticks//3)],home/"view.png")
    print(batch,name,len(images),"frames,",unique,"distinct, state matched at",ticks,flush=True)


if __name__=="__main__":
    for n in sys.argv[2:] or range(1,11):
        draw(sys.argv[1],n)
