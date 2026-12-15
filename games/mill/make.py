"""Generate Willow Mill from an empty Auteur project and Firefly's toy workshop."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import tempfile
import sys
HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"
sys.path.insert(0,str(HERE.parent/"signal"))
import sound,scenery,brook

# The board and the visible stopping estimate use one set of axle parameters.
SIDE, MASS, LIMIT = 2.7, 5.015432, 2.05
TORQUE, DAMPING = 36, 48
BOARD=f"""world.gravity 0 -9.81 0
world.substeps 8
1.view 32.5
1.position 1.6 3.4 11.5
1.target 0 2.27 0
10.body static
10.shape ball .12
10.position 0 2.06 -1
12.body dynamic
12.position 0 2.06 0
12.shape box {SIDE} {SIDE} .72
12.mass {MASS}
13.joint revolute 10 12
13.axis 0 0 1
13.anchor1 0 0 1
13.anchor2 0 0 0
13.limits {-LIMIT} {LIMIT}
13.motor {TORQUE} 0 {DAMPING} 0 0"""
FIELDS=dict(inertia=MASS*SIDE**2/6,max_turn=LIMIT,torque=TORQUE,damping=DAMPING,
            mill=1,night=2700,width=.245,still=.065,dwell=22,drive=1.12,lights=0,lock=0,
            speed=0,angle=0,jet=0,gap=0,brake=0,restart=0)
KEYS="""a left
d right
enter grab 2
r retry
"""
LEVELS="""levels 1
level mill scene.world
exit mill restart mill
levels.complete
"""
def world(root):
    scenery.build(root/"toys")
    fields=[BOARD,"12.model toys/rotor.gltf"]
    for i,name in enumerate(("sky","river","lodge","boat","grove"),100):
        fields.extend([f"{i}.body static",f"{i}.shape ball .01",f"{i}.position 0 0 0",f"{i}.model toys/{name}.gltf"])
    for i,(x,y) in enumerate(((-2.32,2.68),(2.32,2.68),(0,4.46)),40):
        fields.extend([f"{i}.body static",f"{i}.shape ball .01",f"{i}.position {x} {y} .48",f"{i}.model toys/port.gltf"])
    for i,model,x in ((50,"sun",-4.016),(51,"moon",4.016)):
        fields.extend([f"{i}.body static",f"{i}.shape ball .02",f"{i}.position {x} .455 1.116",f"{i}.model toys/{model}.gltf"])
    for ident in (20,21,22,23,24,25,26,30,31,32):
        pos="0 2.06 .74" if ident==20 else "0 -8 0"
        fields.extend([f"{ident}.body static",f"{ident}.shape ball .02",f"{ident}.position {pos}"])
        model={20:"guide",21:"brake",22:"sparkle",23:"foam",24:"jet",25:"ghost",26:"aligned"}.get(ident,"lit")
        fields.append(f"{ident}.model toys/{model}.gltf")
    fields.extend(f"value.{k} {v}" for k,v in FIELDS.items())
    fields.extend(sound.build(root/"soundbox"))
    brook.build(root/"soundbox/water.wav")
    fields.append("sound.water soundbox/water.wav")
    fields.append("world.complete")
    (root/"scene.world").write_text("\n".join(fields)+"\n")

def routes():
    good=[]
    for start,key,travel in ((12,"left",74),(160,"right",160),(400,"left",74)):
        good.extend([(start,1,"+"+key),(start+5,1,"-"+key),
                     (start+travel,2,"+grab"),(start+travel+60,2,"-grab")])
    yield "light",good,565,"won",30
    late=good[:-2]+[(540,2,"+grab"),(610,2,"-grab")]
    yield "late",late,2740,"lost",20
    yield "recover",late+[(635,1,"+right"),(640,1,"-right"),(695,2,"+grab"),(763,2,"-grab")],810,"won",30
    yield "pilot",[r for r in good if r[1]==1],565,"unfinished",None
    yield "keeper",[r for r in good if r[1]==2],565,"unfinished",None
    # One tick before the dwell finishes the only catch is still incomplete.
    yield "slip",good[:3]+[(129,2,"-grab")],180,"unfinished",None
    yield "short",good[:3]+[(130,2,"-grab")],180,"unfinished",None
    yield "reset",[(5,1,"+right"),(18,1,"-right"),(87,1,"+retry"),(91,1,"-retry")]+[
        (t+88,p,a) for t,p,a in good],660,"won",30

def extension():
    tools={
        "board":dict(case="light",stage="mill",description="Keep both prompts and the rotor legible and free from stray contacts.",
            checks=[{"event":"clipped","max":0},{"event":"overlap","max":0},
                    {"covered":12,"max":0},{"event":"contact:12","max":0}]),
        "lit":dict(case="light",stage="mill",visit="last",description="Light west, east and crown once apiece.",
            checks=[{"value":"lights","reduce":"last","min":3,"max":3}]+
                   [{"event":"sound:"+cue,"min":1,"max":1} for cue in ("sun","moon","finale")]),
        "miss":dict(case="late",stage="mill",description="Two lights survive an overrun. The crown stays dark at dawn.",
            checks=[{"value":"lights","reduce":"last","min":2,"max":2},
                    {"event":"sound:oops","min":1,"max":1},{"event":"sound:finale","max":0}]),
        "blocked":dict(case="pilot",stage="mill",description="Neither seat can light a lamp alone.",
            checks=[{"value":"lights","reduce":"max","max":0}]),
        "almost":dict(case="slip",stage="mill",description="Release with one more still frame needed. No light.",
            checks=[{"value":"lock","reduce":"max","min":21,"max":21},
                    {"value":"lights","reduce":"max","max":0}]),
        "first":dict(case="short",stage="mill",description="One additional braked frame completes the catch.",
            checks=[{"value":"lights","reduce":"last","min":1,"max":1},
                    {"event":"sound:sun","min":1,"max":1}]),
    }
    return dict(name="sluice",version=1,api=2,requires={},tools=tools,
                description="Power a revolute waterwheel from two short sluice pulses and a hand brake.")


def build(root):
    for args in (["new",root,"--template","empty"],["extend",root,"sluice"]):
        subprocess.run([CLI,*args],check=True,stdout=subprocess.DEVNULL,timeout=60)
    (root/"play.keys").write_text(KEYS)
    (root/"game.levels").write_text(LEVELS)
    shutil.copyfile(HERE/"main.ts",root/"rules/main.ts")
    ext=root/"extensions/sluice"
    shutil.copyfile(HERE/"axle.ts",ext/"sluice.ts")
    (ext/"extension.json").write_text(json.dumps(extension(),indent=2)+"\n")
    world(root)
    config=json.loads((root/"auteur.json").read_text())
    config.update(title="Firefly Junction - Willow Mill",extensions={"sluice":1},cases={})
    (root/"takes/smoke.log").unlink()
    for name,rows,ticks,result,score in routes():
        filename="takes/"+name+".log"
        (root/filename).write_text("".join(f"{when} {player} {actions}\n" for when,player,actions in sorted(rows)))
        checks=[] if score is None else [f"outcome {result} {score}"]
        if name=="reset":checks.append("exit mill restart mill tick 88")
        proofs={"sluice.board":"Keep the wheel and prompts clear."}
        tool="lit" if score==30 else {"late":"miss","slip":"almost","short":"first"}.get(name,"blocked")
        proofs["sluice."+tool]=extension()["tools"][tool]["description"]
        config["cases"][name]=dict(checks=proofs,inputs=filename,ticks=ticks,expect=result,require=checks,
                                   measure=["lights","angle","speed","lock"])
    shutil.copyfile(HERE/"PLAY.md",root/"PLAY.md")
    (root/"auteur.json").write_text(json.dumps(config,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    target=p.parse_args().project.absolute()
    if target.exists() or target.is_symlink():p.error("Choose a new project folder")
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        game=Path(scratch)/"game"
        build(game)
        game.rename(target)
    print(f"Created {target}")
