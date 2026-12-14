"""Show the handoff on the dressed platform. Use a fresh folder under target."""
from pathlib import Path
import subprocess as sp
import sys
import standing

root=Path(sys.argv[1])
root.resolve().relative_to(Path("target").resolve())
root.mkdir(parents=True)
start,begin=standing.starting(98450)
cues=standing.build.DEFAULT+[(begin,begin+160,"wave")]
end=cues[-1][1]+standing.after.TAIL
first=755
print(cues,"from",first,"through",end,flush=True)
standing.takes.build(root,cues=cues,film=True,**start)
opts=[root/"game.world","--rules",standing.takes.RULES,"--timeline",root/"show.timeline"]
sp.run([standing.takes.ENG,"run",*opts,"--ticks",str(end),"--hashes",root/"blank"],check=True)
sp.run([standing.takes.ENG,"film",*opts,"--from",str(first),"--ticks",str(end-first),
        "--hashes",root/"drawn","--size","1280x720","--render","pbr",
        "--out",root/"pictures"],check=True)
hashes=(root/"drawn").read_text().splitlines()
if len(hashes)!=end-first+1 or hashes!=(root/"blank").read_text().splitlines()[first:]:
    raise RuntimeError("The film and the headless run diverged")
print(len(hashes),"states reproduced")
