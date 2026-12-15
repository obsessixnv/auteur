"""Generate Firefly Junction from Auteur's public empty template."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import tempfile
import art, sound

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"
KEYS="""a left
d right
up forward 2
down back 2
enter grab 2
r retry
"""
LEVELS="""levels 1
level box scene.world
exit box restart box
levels.complete
"""
BOARD="""world.gravity 0 0 0
world.substeps 8
1.view 37
1.position 0 11.6 6.9
1.target 0 0 .30
10.body dynamic
10.shape ball .135
10.position 0 .289 1.2
10.mass 1
10.model toys/puff.gltf
11.body static
11.shape box .12 1.28 .12
11.position 0 .64 -2.05
11.colour .91 .53 .12
12.body dynamic
12.shape box .30 .10 1.30
12.position 0 1.34 -2.43
12.model toys/arm.gltf
12.mass 3
13.joint revolute 11 12
13.axis 0 1 0
13.anchor1 0 .7 0
13.anchor2 0 0 .38
13.limits -1.15 1.15
13.motor 5 25 7.5 0 0"""
FIELDS=dict(lights=0,sun=0,moon=0,served=0,turns=0,rail=0,speed=0,side=0,pointer=0,ready=0,choice=0,
            throw_angle=1,limit=2.5,decel=5,radius=1.15,crossbar=3.1,stem=2.4,fault=0,restart=0)

def world(root):
    art.build(root/"toys",FIELDS['radius'],FIELDS['crossbar'],FIELDS['stem'])
    fields=[BOARD]
    for i,name in enumerate(('table','rails','sun','moon','walnut'),100):
        fields.extend([f"{i}.body static",f"{i}.shape box .01 .01 .01",f"{i}.position 0 0 0",f"{i}.model toys/{name}.gltf"])
    fields.extend(["40.body static","40.shape ball .04","40.position -2.75 1.86 1.02","40.model toys/glow.gltf"])
    for i in (20,21,22,30,31,32):
        fields.extend([f"{i}.body static",f"{i}.shape ball .1",f"{i}.position 0 -2 0",f"{i}.model toys/spark.gltf"])
    fields.extend(f"value.{k} {v}" for k,v in FIELDS.items())
    fields.extend(["value.stripe .84","value.height .289"])
    fields.extend(sound.build(root/"soundbox"))
    fields.append("world.complete")
    (root/"scene.world").write_text("\n".join(fields)+"\n")

def routes():
    good=[]
    t=80
    for direction,duration in zip(("left","right","right","left","right","left"),(248,437,437,438,437,438)):
        good.extend([(t-60,1,'+'+direction),(t-54,1,'-'+direction),(t,2,'+forward'),(t+duration,2,'-forward'),
                     (t+duration+48,2,'+grab'),(t+duration+54,2,'-grab')])
        t+=duration+124
    wrong=[(when,p,action.replace('left','right')) for when,p,action in good[:6]]
    yield "light",good,t+60,"won",60
    # An unassisted keyboard run. Keep both the wrong turn and the late stop.
    visitor=[(int(t),int(player),actions) for line in (HERE/"visitor.log").read_text().splitlines()
             for t,player,actions in [line.split(" ",2)]]
    yield "visitor",visitor,4565,"won",60
    yield "wrong",wrong,610,"lost",0
    yield "retry",wrong+[(424,1,"+retry"),(428,1,"-retry")]+[(when+425,p,a) for when,p,a in good],t+520,"won",60
    # Pick the wrong lane, stop before the pad and reverse all the way
    # to the stem. The other player can throw the switch during the retreat.
    retreat=[(12,1,"+right"),(18,1,"-right"),(80,2,"+forward"),(254,2,"-forward"),
             (294,2,"+back"),(660,2,"-back")]
    yield "reverse",retreat+[(when+622,p,a) for when,p,a in good],t+720,"won",60
    # The first driver overruns the target, backs up for 80 ticks, then
    # follows the same schedule with a delay.
    over=good[:3]+[(368,2,"-forward"),(408,2,"+back"),(488,2,"-back")]
    yield "overshoot",over+[(when+160,p,a) for when,p,a in good[4:]],t+260,"won",60
    yield "late",[(0,2,"+forward"),(174,1,"+left"),(182,1,"-left"),(445,2,"-forward")],560,"unfinished",None
    # Tapping a route once never selects all six, even with a perfect driver.
    yield "first",[(when,p,a) for when,p,a in good if p==2 or when<30],t,"unfinished",None
    yield "keeper",[(when,p,a) for when,p,a in good if p==1],t,"unfinished",None
    yield "driver",[(when,p,a) for when,p,a in good if p==2],t,"unfinished",None

def extension():
    tools={
        "board":dict(case="light",stage="box",description="Keep the two instructions clear of the miniature and switch.",
           checks=[{"event":"clipped","max":0},{"event":"contact:10","max":0},{"event":"overlap","max":0},
                   {"covered":10,"max":0},{"covered":12,"max":0}]),
        "lit":dict(case="light",stage="box",visit="last",description="Reach three lights on both branches with matching cues.",
           checks=[{"value":v,"reduce":"last","min":3,"max":3} for v in ("sun","moon")]+
                  [{"event":"sound:"+v,"on_increase":v} for v in ("sun","moon")]+
                  [{"event":"sound:roll","on_increase":"turns"},{"event":"sound:finale","min":1,"max":1}]),
        "blocked":dict(case="driver",stage="box",description="An unset switch must stop the car at the fork.",
           checks=[{"value":"turns","reduce":"max","max":0},{"value":"rail","reduce":"max","min":2.399,"max":2.401}]),
        "mismatch":dict(case="wrong",stage="box",description="An incorrectly deposited light earns no points.",
           checks=[{"event":"sound:oops","min":1,"max":1},{"value":"lights","reduce":"max","max":0}])
    }
    return dict(name="turnout",version=1,api=2,requires={},tools=tools,
                description="Drive a tabletop carriage on two loops through a spring-driven switch.")


def build(root):
    for args in (["new",root,"--template","empty"],["extend",root,"turnout"]):
        subprocess.run([CLI,*args],check=True,stdout=subprocess.DEVNULL,timeout=60)
    (root/"play.keys").write_text(KEYS)
    (root/"game.levels").write_text(LEVELS)
    shutil.copyfile(HERE/"main.ts",root/"rules/main.ts")
    ext=root/"extensions/turnout"
    shutil.copyfile(HERE/"turnout.ts",ext/"turnout.ts")
    (ext/"extension.json").write_text(json.dumps(extension(),indent=2)+"\n")
    world(root)
    config=json.loads((root/"auteur.json").read_text())
    config.update(title="Firefly Junction",extensions={"turnout":1},cases={})
    (root/"takes/smoke.log").unlink()
    for name,rows,ticks,result,score in routes():
        filename="takes/"+name+".log"
        (root/filename).write_text("".join(f"{when} {player} {actions}\n" for when,player,actions in sorted(rows)))
        checks=[] if score is None else [f"outcome {result} {score}"]
        if name=="retry":checks+=["exit box restart box"]
        proofs={"turnout.board":"Both roles must see the miniature and lever."}
        if score==60:proofs["turnout.lit"]="Deliver all six lights to the right stations."
        if name=="driver":proofs["turnout.blocked"]="The car needs its partner."
        if name=="wrong":proofs["turnout.mismatch"]="The station must reject a misplaced light."
        config["cases"][name]=dict(checks=proofs,inputs=filename,ticks=ticks,expect=result,require=checks,measure=["lights","sun","moon","turns","ready"])
    (root/"auteur.json").write_text(json.dumps(config,indent=2)+"\n")
    shutil.copyfile(HERE/"PLAY.md",root/"PLAY.md")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    target=p.parse_args().project.absolute()
    if target.exists() or target.is_symlink():
        p.error("Choose a new project folder")
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        game=Path(scratch)/"game"
        build(game)
        game.rename(target)
    print(f"Created {target}")
