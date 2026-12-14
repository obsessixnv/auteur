"""Switch one style file over twenty differently seeded collections."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import csv
import shutil
import subprocess as sp
import sys

from recipes import DEPOT, SCRATCH
from check import digest, same

JOBS=3


def trial(seed):
    rng=Random(seed)
    with TemporaryDirectory(dir=SCRATCH) as scratch:
        root=Path(scratch)
        kit=shutil.copytree(DEPOT,root/"depot",ignore=shutil.ignore_patterns("set"))
        (root/"semi-realistic").mkdir()
        shutil.copyfile(DEPOT.parent/"semi-realistic/forms.py",root/"semi-realistic/forms.py")
        for path in sorted((kit/"recipes").glob("*.recipe")):
            lines=path.read_text().splitlines()
            offset=next(i for i,s in enumerate(lines) if s.startswith("seed "))
            lines[offset]=f"seed {rng.getrandbits(59)}"
            path.write_text("\n".join(lines)+"\n")
        stages=[]
        files=["style.txt","alternative.txt"]
        rng.shuffle(files)
        for i,name in enumerate(files):
            shutil.copyfile(DEPOT/name,kit/"style.txt")
            folder=root/str(i)
            sp.run([sys.executable,"-B",kit/"build.py","--out",folder,"--jobs",str(JOBS)],
                   check=True,stdout=sp.DEVNULL,timeout=140)
            stages.append(folder)
            atlas="01.png" if name=="style.txt" else "02.png"
            same(digest(folder/"models/station.png"),digest(DEPOT/"sources"/atlas),"source bytes")
        a,b=stages
        same(digest(a/"manifest.tsv"),digest(b/"manifest.tsv"),"manifest")
        with (a/"manifest.tsv").open() as stream:
            rows=list(csv.DictReader(stream,delimiter="\t"))
        models=sorted((a/"models").glob("*.bin"))
        same(len(models),36,"asset count")
        for path in models:
            same(digest(path),digest(b/"models"/path.name),"coordinates")
            if digest(path)==digest(DEPOT/"set/models"/path.name):
                raise ValueError(f"{path.stem} ignored its new seed")
        maps=sorted((a/"models").glob("*.png"))
        same(len(maps),6,"map count")
        if any(digest(path)==digest(b/"models"/path.name) for path in maps):
            raise ValueError("unreplaced surface")
        return seed,files[0],digest(a/"manifest.tsv"),sum(int(r["triangles"]) for r in rows)


if __name__=="__main__":
    SCRATCH.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=[]
        for row in pool.map(trial,range(116701,116721)):
            results.append(row)
            print(*row,flush=True)
    same(len({r[2] for r in results}),20,"distinct manifests")
    same(len({r[1] for r in results}),2,"both switch directions")
    print("20/20 distinct collections. 720 pairs of identical buffers, all new.")
    print("120/120 maps changed, including the enamelware.")
