"""Generate an original two-location mystery through the public project commands."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


def take(root,name,answers,delay,pointer):
    lines=[]
    tick=delay
    for letter in answers:
        i=int(letter)-1
        if pointer:
            # Rows are aligned to the bottom. The last row is always the third slot.
            y=320-28*(2-i)
            lines.extend([f"{tick-1} 1 +pointer_inside +pointer_x=120 +pointer_y={y}",
                          f"{tick} 1 +pointer_click",f"{tick+1} 1 -pointer_click"])
        else:
            for j in range(i):
                t=tick-22+7*j
                lines.extend([f"{t} 1 +down",f"{t+1} 1 -down"])
            lines.extend([f"{tick} 1 +ok",f"{tick+1} 1 -ok"])
        tick+=delay
    (root/"takes"/(name+".log")).write_text("\n".join(lines)+"\n")
    return tick-delay+210


def write(path,data):
    path.write_text(json.dumps(data,indent=2)+"\n")


def generate(root):
    import records
    import station
    subprocess.run([CLI,"new",root,"--template","empty"],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([CLI,"extend",root,"dispatch"],check=True,stdout=subprocess.DEVNULL)
    (root/"takes/smoke.log").unlink()
    (root/"scene.world").unlink()
    for path in [*HERE.glob("*.dialogue"),*HERE.glob("*.strings"),HERE/"PLAY.md"]:
        shutil.copy(path,root)
    shutil.copy(HERE/"main.ts",root/"rules")
    shutil.copy(HERE/"dispatch.ts",root/"extensions/dispatch")
    (root/"play.keys").write_text("up up\ndown down\nenter ok\nw up\ns down\nspace ok\n")
    stages=["wire","points"]
    carried=["heard_horn","heard_bell","checked","checked_load","checked_map"]
    campaign=["levels 1"]+[f"level {s} {s}.world" for s in stages]
    campaign.extend(f"dialogue {s} {s}.dialogue" for s in stages)
    campaign.extend(f"carry {k}" for k in carried)
    campaign.extend(["exit wire transfer points","exit points back wire","levels.complete",""])
    (root/"game.levels").write_text("\n".join(campaign))
    station.paint(root)
    cues=records.render(root/"sounds")
    for room,stage in enumerate(stages,1):
        state={k:0 for k in carried}
        state.update(room=room,previous=-1,transfer=0,back=0,mix=0,station=0,line=0,arrived=0,bell_played=0,horn_played=0)
        world=["world.gravity 0 0 0","1.view 21.239311","1.position 0 0 24","1.target 0 0 0"]
        world.extend(f"value.{k} {v}" for k,v in state.items())
        world.extend(f"sound.{sound} sounds/{sound}.wav" for sound in cues)
        world.extend(["2.body static","2.shape box 17 9.75 0.06","2.position 0 0 -0.5",
                      f"2.model models/{stage}.gltf","10.body static","10.shape box 10.1 1.15 .06",
                      "10.position -14 1.08 0","10.model models/express.gltf","world.complete",""])
        (root/(stage+".world")).write_text("\n".join(world))
    cfg=json.loads((root/"auteur.json").read_text())
    cfg.update(title="Line Twelve",cases={})
    # Keyboard sequences are one-based reply indices. The pointer route uses physical slots.
    for name,answers,score,delay in [
        ("midnight","12211311"+"221",300,170),
        ("empty","11132"+"112",0,110),
        ("stairs","31232"+"211",100,110),
        ("quiet","223332"+"13222",250,110),
        ("return","32"+"3"+"32"+"221",300,110),
        ("pointer","32"+"222",300,120)]:
        ticks=take(root,name,answers,delay,name=="pointer")
        cfg["cases"][name]=dict(inputs=f"takes/{name}.log",ticks=ticks,expect="won" if score>=200 else "lost",
            measure=carried+["station","line","mix"],require=["exit wire transfer points",f"outcome {'won' if score>=200 else 'lost'} {score}"])
    write(root/"extensions/dispatch/extension.json",{
        "name":"dispatch","api":2,"version":1,"requires":{},
        "description":"Score the evening train and choose its musical ending",
        "tools":{"readable":{"description":"Require an ending without clipped captions","case":"midnight",
                  "checks":[{"event":"control:epilogue","min":1},{"event":"clipped","max":0}]},
                 "arrival":{"description":"Require the train to pull in even when the piano stays on board",
                    "case":"stairs","stage":"points","visit":"last",
                    "checks":[{"body":10,"delta":"x","min":14.9,"max":15.1}]},
                 "duet":{"description":"Hear both signals, check the ramp and bring the choir home",
            "case":"midnight","checks":[{"event":"sound:"+k,"min":1,"max":1} for k in ["bells","horn","chorus"]]+[
                {"value":"checked_map","reduce":"max","min":1},{"event":"won","min":1,"max":1}]}}})
    write(root/"auteur.json",cfg)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    folder=parser.parse_args().project.absolute()
    if folder.exists() or folder.is_symlink():
        parser.error("Choose a new project folder")
    folder.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as temp:
        dest=Path(temp)/"project"
        generate(dest)
        dest.rename(folder)
    print("Created",folder)
