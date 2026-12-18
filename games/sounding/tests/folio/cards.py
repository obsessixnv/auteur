"""An empty native room for checking typesetting before world integration."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

root=Path(__file__).resolve().parents[2]
src=root/"src/folio"
sys.path.insert(0,str(src))
import build
data=json.loads((root/"src/game/text.json").read_text())
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=False)
game=out/"room"
subprocess.run([os.environ["AUTEUR"],"new",game,"--template","empty"],check=True)
build.build(game,data)
stage="""1.view 42
1.position 0 1.73 5
1.target 0 1.73 -5
2.body static
2.shape box 60 .1 40
2.position 0 -.05 0
2.colour .13 .21 .27
2.roughness .4
3.body static
3.shape box 48 30 .1
3.position 0 15 -14
3.colour .48 .59 .66
3.roughness .7
4.body static
4.shape box 8 21 3
4.position -9 10.4 -11
4.colour .12 .19 .23
5.body static
5.shape box 8 21 3
5.position 10 10.4 -12
5.colour .22 .19 .17
world.sun .6 .38 .4 1 .8 .6 6000
world.ambient .45 .62 .73 240
"""
(game/"scene.world").write_text(stage+(game/"hud.world").read_text()+"world.complete\n")
frames=[
    dict(play=1,quest=2,hp=.78,stamina=.91,harpoon=1,hint=1,zone=1),
    dict(play=1,quest=6,hp=.39,stamina=.44,harpoon=.32,lock=1,enemy=2,
         enemyhp=.55,hint=7,posture=.87,hurt=.62,boon=2,bottles=2,danger=1),
    dict(play=1,hp=.88,stamina=.83,harpoon=.97,boss=1,enemy=4,bosshp=.73,
         hint=20,posture=.65,boon=1,bottles=4,alert=17),
    dict(caption=7,cinema=1,hint=39),
    dict(pause=1),
    dict(end=2,shade=.63,hint=36),
    dict(alert=1,play=1,bottles=0,hp=.28,stamina=.12,harpoon=.3,quest=3),
    dict(hint=3,play=1,bottles=1,hp=.68,stamina=.78,harpoon=.47,quest=5),
]
defaults=build.VALUES|{"title":0}
program=["rule('cards', w => {"]
for tick,over in enumerate(frames):
    assert set(over)<=set(defaults)
    program.append(f"if(w.tick === {tick}){{")
    for key,v in (defaults|over).items():
        program.append(f"w.set('ui_{key}', {v})")
    program.append("}")
program.append("})")
(game/"rules/main.ts").write_text("\n".join(program)+"\n")
subprocess.run([game/"game","check","--case","smoke"],cwd=game,check=True)
if len(sys.argv)>2:
    size=sys.argv[2]
    command=[os.environ["AUTEUR_ENGINE"],"film","scene.world","--rules","rules",
             "--ticks",str(len(frames)),"--out",out/"pictures","--size",size,"--render","pbr"]
    subprocess.run(command,cwd=game,check=True)
