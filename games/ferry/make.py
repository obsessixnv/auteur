"""Generate Last Ferry in a fresh Auteur project. Run with python3 -B."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"
sys.path.insert(0,str(HERE.parent/"sunwake"))
import music

PLACES=[("pier","Pier",0,3.2),("ada","Ada",-6,1.3),("sol","Sol",-3,-2.8),
        ("dee","Dee",3,-2.8),("finn","Finn",6,1.3)]
# Low crossings flood at high tide plus this offset. The others stay dry.
ROADS=[("quay","West quay",0,1,1),("flats","Tidal flats",1,2,0),("ridge","Ridge",2,3,None),
       ("trail","Cliff walk",3,4,None),("wharf","East wharf",4,0,None),("stairs","Old steps",0,2,None)]
KEYS="pasdf"
TAKES=[
    ("west","asdfp","won"),("stairs","apsdfp","won"),
    ("east","fdsapfp","lost"),("detour","sdfpapfp","lost"),
    ("trapped","fpapfp","lost"),("pointer","apsdfp","won"),
    ("mistake","adsdfp","won"),("retry","frapsdfp","won")]


def write(path,obj):
    path.write_text(json.dumps(obj,indent=2)+"\n")


def record(root,key,path):
    lines=[]
    def press(t,action):
        lines.extend([f"{t} 1 +{action}",f"{t+1} 1 -{action}"])
    def click(t,x,y):
        lines.append(f"{t-1} 1 +pointer_inside +pointer_x={x} +pointer_y={y}")
        press(t,"pointer_click")
    t=150
    first=True
    for ch in path:
        if first:
            slot="asf".index(ch)
            if key=="pointer":
                click(t,220,264+slot*28)
            else:
                for j in range(slot):
                    press(t-48+16*j,"down")
                press(t,"ok")
            first=False
        elif ch=="r":
            press(t,"reset")
            first=True
        elif key=="pointer":
            click(t,66+120*((KEYS.index(ch)-1)%5),336)
        else:
            press(t,"go"+str(KEYS.index(ch)))
        t+=112
    (root/"takes"/(key+".log")).write_text("\n".join(lines)+"\n")
    return t+134


def generate(root,draft=False):
    import town
    def run(*args):
        subprocess.run([CLI,args[0],root,*args[1:]],check=True,stdout=subprocess.DEVNULL)
    run("new","--template","empty")
    run("extend","tides")
    (root/"takes/smoke.log").unlink()
    (root/"play.keys").write_text("up up\ndown down\nenter ok\nspace go0\na go1\ns go2\nd go3\nf go4\nr reset\n")
    (root/"game.levels").write_text("""levels 1
level bay scene.world
dialogue bay bay.dialogue
exit bay reset bay
checkpoint bay ready
levels.complete
""")
    (root/"bay.dialogue").write_text("""dialogue 1
start 18 1 call
node call keeper warning
choice quay end first 1
choice steps end first 2
choice wharf end first 4
dialogue.complete
""")
    message=("Six crossings. Go east first. Ada can wait." if draft else
             "Six crossings. Bring all four back to the pier. Ada is on low ground.")
    (root/"bay.strings").write_text(f"""keeper Harbour master
warning {message}
quay Walk west to Ada
steps Take the old steps to Sol
wharf Walk east to Finn
""")
    shutil.copy(HERE/"main.ts",root/"rules/main.ts")
    shutil.copy(HERE/"PLAY.md",root)
    roads=[dict(key=key,a=a,b=b,rise=rise) for key,_,a,b,rise in ROADS]
    rule=(HERE/"tides.ts").read_text()
    if draft:
        rule=rule.replace("if(turn===tide-1)", "if(turn===3)")
    ext=root/"extensions/tides"
    (ext/"tides.ts").write_text("const ROADS="+json.dumps(roads,indent=2)+";\n"+rule)
    world=town.build(root,[(x,z) for _,_,x,z in PLACES],[(r["a"],r["b"]) for r in roads])
    metrics=dict(turn="Crossings",safe="Aboard",stranded="Cut off",warning="Alarm turn",used_stairs="Steps used")
    state=dict(turn=0,limit=6,tide=4 if draft else 2,at=0,dest=-1,first=-1,reset=0,start=0,picked=0,
               aboard=0,safe=0,stranded=0,sailed=0,blocked=0,warning=-1,invalid=-100,silent=0,ready=0,used_stairs=0)
    state.update({f"home{i}":1 for i in range(len(PLACES))})
    state.update({key:1 for key,*_ in ROADS})
    world.extend(f"value.{k} {v}" for k,v in state.items())
    music.render(root/"sounds")
    world.extend(f"sound.{path.stem} sounds/{path.name}" for path in sorted((root/"sounds").glob("*.wav")))
    (root/"scene.world").write_text("\n".join([*world,"world.complete",""]))
    cfg=json.loads((root/"auteur.json").read_text())
    cfg.update(title="Last Ferry",cases={})
    for key,path,expect in TAKES:
        ticks=record(root,key,path)
        if draft and key=="east":
            expect="won"
        cfg["cases"][key]=dict(inputs=f"takes/{key}.log",ticks=ticks,expect=expect,
            measure=[*metrics,"silent","picked","blocked"])
    cfg["groups"]={"crossing":dict(description="Tidal roads, rescue deadlines and the last boat",
        members=["rule:ferry","function:openRoad","function:survey","function:reachable",
                 "value:tide","value:warning","value:silent","sound:gong","overlay:tides.homes"])}
    write(root/"auteur.json",cfg)
    nodes={key:dict(label=label,body=10+i,value="home"+str(i)) for i,(key,label,*_) in enumerate(PLACES)}
    links={k:{"from":PLACES[a][0],"to":PLACES[b][0],"label":label,"value":k} for k,label,a,b,_ in ROADS}
    normal=[dict(value="silent",reduce="max",max=0),dict(event="sound:gong",min=1,max=1),
            dict(event="clipped",max=0)]
    success=[dict(value="safe",reduce="last",min=4),dict(event="won",min=1)]
    write(ext/"extension.json",dict(name="tides",api=2,version=1,requires={},
        description="Check routes to every resident against the rising tide and the ferry deadline.",
        overlays={"homes":dict(title="Last Ferry · Who can get home?",stage="bay",case="east",
            nodes=nodes,links=links,metrics=metrics,states=["Cut off","Open","Following","Aboard"])},
        tools={
            "rescue":dict(description="Board everyone without a rejected move",case="west",
                checks=normal+success+[dict(value="blocked",reduce="max",max=0)]),
            "shortcut":dict(description="Bring everyone home over the old steps in six crossings",case="stairs",
                checks=normal+success+[dict(value="used_stairs",reduce="max",min=1),dict(value="turn",reduce="last",min=6,max=6)]),
            "warning":dict(description="Sound the alarm before the flats flood and keep all captions readable",
                case="east",checks=normal)},
        parameters={"high":dict(label="High tide on crossing",stage="bay",value="tide",
            options=[2,3,4,5],cases=["east","west","stairs"])}))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--draft",action="store_true",help="Reproduce the original evening and alarm")
    args=parser.parse_args()
    folder=args.project.absolute()
    if folder.exists() or folder.is_symlink():
        parser.error("Choose a new project folder")
    folder.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        dest=Path(tmp)/"project"
        generate(dest,args.draft)
        dest.rename(folder)
    print(f"Created {folder}")
