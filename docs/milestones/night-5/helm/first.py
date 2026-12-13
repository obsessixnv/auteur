"""Replay the first failed steering trial using only a copy of the scene."""
from pathlib import Path
import hashlib
import json
import re
import subprocess as sp
import streams

HERE = Path(__file__).parent
ROOT = Path("target/helm-first")
SEED = 50103
ROOT.mkdir(exist_ok=True, parents=True)
# The current free walker has a different input integrator. Replay the
# recorded failure from the reviewed source plus the original patch.
for name in ["footwork.ts", "helm"]:
    path = Path("scenes/body")/name
    for original in sp.check_output(["git","ls-tree","-r","--name-only","3f0f77b",path],text=True).splitlines():
        target = ROOT/Path(original).relative_to("scenes/body")
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(sp.check_output(["git","show","3f0f77b:"+original]))
sp.run(["git","apply","--no-index","--unidiff-zero",f"--directory={ROOT}", HERE/"attempt-1.diff"],check=True)
for line in (HERE/"attempt-1.sha").read_text().splitlines():
    sha,name = line.split()
    if name.startswith("scenes/body/"):
        path = ROOT/Path(name).relative_to("scenes/body")
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ValueError(f"{path} changed, use 51074b5 for the scene")
streams.BODY = ROOT/"helm"
streams.ROOT = ROOT/"run"
result = streams.replay(SEED,18000,False)
print(result)
expected = "50103 hash b5cabe10b44cdb06 trace 2aa670c883094e1e"
if not result.startswith(expected+" "):
    raise ValueError("the missed stop no longer reproduces, check out 51074b5")
p = ROOT/"run"/str(SEED)
s = sp.run([streams.ENG,"live",*streams.common(p)],input="step 7670\nbody 10\nquit\n",
           capture_output=True,text=True,check=True)
vx,_,vz = json.loads(re.search(r"^velocity (.*)$",s.stdout,re.M)[1])
speed = (vx**2+vz**2)**.5
print("old chest at tick 7670",speed,"m/s")
if speed < .15:
    raise ValueError("the old release did not break the limit")
