"""Generate Moonwell with the public empty project and extension commands."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


def write(path,data):
    path.write_text(json.dumps(data,indent=2)+"\n")


def recording(root, name, sequence, period=54, first=48, pointer=False):
    lines=[]
    for i,letter in enumerate(sequence):
        tick=first+i*period
        if letter=="r":
            action="reset"
        elif pointer:
            x=320+("asd".index(letter)-1)*200
            action="pointer_click"
            lines.append(f"{tick-1} 1 +pointer_x={x} +pointer_y=180")
        else:
            action="slot"+str("asd".index(letter))
        lines.extend([f"{tick} 1 +{action}",f"{tick+1} 1 -{action}"])
    (root/"takes"/(name+".log")).write_text("\n".join(lines)+"\n")
    return first+period*len(sequence)+55


def generate(root):
    subprocess.run([sys.executable,"-B",CLI,"new",root,"--template","empty"],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,"-B",CLI,"extend",root,"deck"],check=True,stdout=subprocess.DEVNULL)
    (root/"takes/smoke.log").unlink()
    (root/"game.levels").write_text("levels 1\nlevel garden scene.world\nexit garden reset garden\nlevels.complete\n")
    (root/"play.keys").write_text("a slot0\ns slot1\nd slot2\nr reset\n")
    shutil.copy(HERE/"main.ts",root/"rules/main.ts")
    shutil.copy(HERE/"deck.ts",root/"extensions/deck/deck.ts")
    shutil.copy(HERE/"PLAY.md",root)
    state=dict(target=3,limit=11,cost=4,turn=0,dew=0,sun=0,blooms=0,draft=0,decision=0,
               changed=-50,choice=0,played=0,slot=0,size=6,spacing=5,row=-.1,reset=0)
    state.update({f"card{i}":v for i,v in enumerate([0,1,2,2,1,0,0,0])})
    state.update({f"yield{i}":v for i,v in enumerate([2,2,1,4,4,2])})
    world=["world.gravity 0 0 0","1.view 21.239311","1.position 0 0 24","1.target 0 0 0"]
    world.extend(f"value.{k} {v}" for k,v in state.items())
    for i in range(18):
        n=10+i
        visible=i%6==i//6
        world.extend([f"{n}.body static",f"{n}.shape box 3.55 4.65 0.06",
                      f"{n}.position {(i//6-1)*state['spacing']} {state['row']} {0 if visible else -5}"])
    for name in ("glass","rain","gold","leaf","bloom","draft","morning","night"):
        world.append(f"sound.{name} sounds/{name}.wav")
    import printshop
    printshop.render(root,world)
    import score
    score.render(root/"sounds")
    (root/"scene.world").write_text("\n".join(world+["world.complete",""]))
    cfg=json.loads((root/"auteur.json").read_text())
    cfg["title"]="Moonwell"
    cfg["cases"]={}
    win="asdadadadsdad"
    for name,sequence,expect,options in [
        ("orchid",win,"won",{}),("wilt","aaaaaaaaaaaaa","lost",{}),
        ("flood","asdadadadadad","lost",{}),
        ("slow",win,"won",dict(period=102)),("mouse",win,"won",dict(pointer=True)),
        ("retry","asr"+win,"won",{})]:
        ticks=recording(root,name,sequence,**options)
        cfg["cases"][name]=dict(inputs=f"takes/{name}.log",ticks=ticks,expect=expect,
            measure=["turn","decision","size","blooms","sun","dew"])
    cfg["groups"]={"garden":dict(description="Build the deck and grow three flowers before dawn",
        members=["rule:garden","function:draw","function:choose","value:decision","value:blooms","sound:bloom"])}
    write(root/"extensions/deck/extension.json",{
        "name":"deck","api":2,"version":1,"requires":{},
        "description":"Play a hand, cycle the draw pile and add draft rewards",
        "parameters":{
            "flare":{"label":"Flare · sun per play","stage":"garden","value":"yield4",
                     "options":[1,2,3,4,5,6],"cases":["orchid","flood","wilt"]},
            "cost":{"label":"Dew and sun per bloom","stage":"garden","value":"cost",
                    "options":[3,4,5,6],"cases":["orchid","flood","wilt"]}
        },
        "tools":{
            "readable":{"description":"Require visible help and no clipped control captions",
                        "case":"orchid","checks":[{"event":"control:hint","min":1},
                        {"event":"clipped","max":0}]},
            "garden":{"description":"Grow three flowers with two successful drafts",
                      "case":"orchid","checks":[{"value":"blooms","reduce":"last","min":3,"max":3},
                      {"value":"size","reduce":"last","min":8,"max":8},
                      {"event":"sound:draft","min":2,"max":2},{"event":"won","min":1}]}
        }})
    write(root/"auteur.json",cfg)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    folder=parser.parse_args().project.absolute()
    if folder.exists() or folder.is_symlink():
        parser.error("Choose a new project folder")
    folder.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        dest=Path(tmp)/"project"
        generate(dest)
        dest.rename(folder)
    print(f"Created {folder}")
