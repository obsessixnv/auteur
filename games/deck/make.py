"""Make a fresh, editable Slipstream project with the standard empty template."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"
PHOTO="addfaddfdf"
TAKES=[
    ("photo",PHOTO,"won"),
    ("cool","addfsfsass","won"),
    ("record","addfafdfdd","won"),
    ("boil","asadafffdd","lost"),
    ("tie","dffdsfsfaf","lost"),
    ("pointer",PHOTO,"won"),
    ("retry","asr"+PHOTO,"won"),
    ("rush",PHOTO,"won")]


def write(path,obj):
    path.write_text(json.dumps(obj,indent=2)+"\n")


def record(root,key,path):
    lines=[]
    tick=84
    for i,letter in enumerate(path):
        action="retry"
        if letter!="r":
            slot="asdf".index(letter)
            action="slot"+str(slot)
            if key=="pointer":
                x=95+150*(slot+(i==4))
                y=335 if i%2 else 264
                lines.append(f"{tick-1} 1 +pointer_inside +pointer_x={x} +pointer_y={y}")
                action="pointer_click"
        lines.extend([f"{tick} 1 +{action}",f"{tick+1} 1 -{action}"])
        tick+=23 if key=="rush" else 80
    (root/"takes"/(key+".log")).write_text("\n".join(lines)+"\n")
    return tick+96


def generate(root):
    import poster
    import sound
    def run(*args):
        subprocess.run([CLI,args[0],root,*args[1:]],check=True,stdout=subprocess.DEVNULL)
    run("new","--template","empty")
    run("extend","motor")
    (root/"takes/smoke.log").unlink()
    (root/"game.levels").write_text("""levels 1
level pass scene.world
exit pass reset pass
checkpoint pass ready
levels.complete
""")
    (root/"play.keys").write_text("a slot0\ns slot1\nd slot2\nf slot3\nr retry\n")
    shutil.copy(HERE/"main.ts",root/"rules/main.ts")
    shutil.copy(HERE/"PLAY.md",root)
    ext=root/"extensions/motor"
    shutil.copy(HERE/"race.ts",ext/"motor.ts")
    world=["world.gravity 0 0 0","1.view 21.239311","1.position 0 0 24","1.target 0 0 0"]
    state=dict(speed=4,pace=0,leg=1,sector=0,lead=0,previous=0,heat=0,hot=0,stalls=0,
               drafted=0,tows=0,bends=0,passes=0,played=-1,lane=-1,pit=0,decision=0,
               ready=0,reset=0,flag=0,fitted=0,uses=0,changed=-64,distance=0)
    state.update({f"card{i}":k for i,k in enumerate([0,1,2,3,1,2,0])})
    world.extend(f"value.{k} {v}" for k,v in state.items())
    poster.render(root,world)
    sound.render(root/"sounds")
    for clip in sorted((root/"sounds").glob("*.wav")):
        world.append(f"sound.{clip.stem} sounds/{clip.name}")
    (root/"scene.world").write_text("\n".join(world+["world.complete",""]))
    cfg=json.loads((root/"auteur.json").read_text())
    cfg.update(title="Slipstream",cases={})
    for key,path,expect in TAKES:
        cfg["cases"][key]=dict(inputs=f"takes/{key}.log",ticks=record(root,key,path),expect=expect,
            measure=["sector","decision","passes","bends","tows","stalls","heat","fitted","uses","lead"])
    cfg["groups"]={"pursuit":dict(description="Draft blue and pass on the Alpine Cup",
        members=["rule:race","function:race","function:draft","function:forecast","value:lead",
                 "value:heat","value:stalls","sound:whoosh","sound:passby"])}
    write(root/"auteur.json",cfg)
    finish=[dict(value="sector",reduce="last",min=9,max=9),dict(event="clipped",max=0)]
    sounds=[dict(event="sound:whoosh",on_increase="tows"),dict(event="sound:passby",on_increase="passes")]
    write(ext/"extension.json",dict(name="motor",api=2,version=1,requires={},
        description="Read racing card effects, drafts, overtakes and engine heat.",
        tools={
            "sounds":dict(description="Hear the wind on every Tow bonus and a chime on each pass",
                case="photo",checks=sounds),
            "photo":dict(description="Pass blue three times and win by one without overheating",case="photo",
                checks=finish+sounds+[dict(value="lead",reduce="last",min=1,max=1),
                    dict(value="stalls",reduce="max",max=0),dict(event="sound:passby",min=3),
                    dict(value="tows",reduce="max",min=1),dict(event="won",min=1)]),
            "readable":dict(description="Play the whole race without clipped cards or radio",case="photo",
                checks=finish+[dict(event="control:radio",min=1),dict(event="control:road",min=1)]),
            "heat":dict(description="Lose a race with exactly two costly stalls",case="boil",
                checks=finish+[dict(event="sound:boil",min=2,max=2),dict(event="lost",min=1)])}))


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
