#!/bin/bash
set -eu
mkdir -p target
python3 -B - <<'PY'
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import shutil, subprocess as sp, tempfile
def run(s):
    src=Path("scenes/look")/s
    def products(p):
        return {f.relative_to(p):f.read_bytes() for f in p.rglob("*") if f.suffix in [".world",".gltf",".recipe",".png",".bin"]}
    with tempfile.TemporaryDirectory(dir="target") as scratch:
        path=Path(scratch)
        for f in src.glob("*.py"):
            shutil.copyfile(f,path/f.name)
        sp.run(["python3","-B",path/("make.py" if s=="realistic" else "build.py")],check=True)
        a,b=products(src),products(path)
        assert a==b, (a.keys()^b.keys(),[p for p in a if b.get(p)!=a[p]])
        print(s,len(a),"generated files identical")
with ThreadPoolExecutor(3) as pool:
    list(pool.map(run,["stylised","semi-realistic","realistic"]))
PY
