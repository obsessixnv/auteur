"""Show the handoff on the dressed platform. Use a fresh folder under target."""
from pathlib import Path
import subprocess as sp
import sys
import retake

root=Path(sys.argv[1])
root.resolve().relative_to(Path("target").resolve())
root.mkdir(parents=True)
cues,start,clips=retake.directions(94338)
end=cues[-1][1]+retake.after.TAIL
first=cues[-2][0]-30
print(cues,"from",first,"through",end,flush=True)
retake.takes.build(root,cues=cues,clips=clips,film=True,**start)
opts=[root/"game.world","--rules",retake.takes.RULES,"--timeline",root/"show.timeline"]
sp.run([retake.takes.ENG,"run",*opts,"--ticks",str(end),"--hashes",root/"blank"],check=True)
sp.run([retake.takes.ENG,"film",*opts,"--from",str(first),"--ticks",str(end-first),
        "--hashes",root/"drawn","--size","1280x720","--render","pbr",
        "--out",root/"pictures"],check=True)
hashes=(root/"drawn").read_text().splitlines()
if len(hashes)!=end-first+1 or hashes!=(root/"blank").read_text().splitlines()[first:]:
    raise RuntimeError("The film and the headless run diverged")
print(len(hashes),"states reproduced")
