"""Short runs only. Alter the authored decimal coordinates before parsing."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess as sp
import tempfile


BODY=Path("scenes/body")
CASES=("normal","centre","depth","left","right")


def world(name, fresh=False):
    data=(BODY/"walk.world").read_text()
    if name=="centre":
        data=data.replace("1.position 0 -0.06 5\n","1.position 0 -0.06 5.001\n")
    elif name=="depth":
        data=data.replace("1.shape box 6 0.12 16\n","1.shape box 6 0.12 16.01\n")
    elif name in ("left","right"):
        change=Decimal(".001")*(1 if name=="right" else -1)
        def move(m):
            return m[1]+str(Decimal(m[2])+change)
        data,count=re.subn(r"^((?:1[012]|[23][0-4])\.position )(\S+)",move,data,flags=re.M)
        assert count==13
    else:
        assert name=="normal"
    if fresh:
        data=data.replace("world.substeps 48","world.substeps 48\nworld.contacts fresh")
    return data


def run(case):
    name,fresh=case
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        path=Path(tmp)/"trial.world"
        path.write_text(world(name,fresh))
        path.with_suffix(".director").write_bytes((BODY/"walk.director").read_bytes())
        proc=sp.run(["target/debug/eng","live",path,"--rules",BODY/"stride"],
                    input="step 60\nbody 12\n"*7+"quit\n",text=True,
                    capture_output=True,check=True,timeout=60)
    pos=[json.loads(line) for line in re.findall("^position (.*)$",proc.stdout,re.M)]
    hashes=re.findall("^ok tick ([0-9]+) hash ([a-f0-9]+)$",proc.stdout,re.M)
    assert len(pos)==7 and [int(t) for t,_ in hashes]==[60*(1+i//2) for i in range(14)]
    return ("fresh" if fresh else "cached",name,
            " ".join(f"{r[1]:.3f}" for r in pos),*(f"{n:.4f}" for n in pos[-1]),hashes[-1][1])


def main():
    print("contact case pelvis_heights_each_second x420 y420 z420 hash420")
    with ThreadPoolExecutor(max_workers=2) as pool:
        for record in pool.map(run,((name,fresh) for fresh in (False,True) for name in CASES)):
            print(*record,flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
