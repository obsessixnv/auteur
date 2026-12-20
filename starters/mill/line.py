"""Join Firefly Junction and Willow Mill in a fresh editable Lantern Line campaign.

From the checkout, run python3 -B starters/mill/line.py projects/lantern-line.
In that project use ./game demo to watch both chapters or ./game batch --jobs 1
to check every recording. Try ./game visits --case reset --stage mill --values
rail_score,lights,dawn to see what the wheel carries across a retry.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
TRANSFER=120
GRACE=180
LEVELS="""levels 1
level box junction.world
level mill mill.world
carry rail_score
exit box restart box
checkpoint box depart_at
exit box depart mill
exit mill restart mill
levels.complete
"""


def write(path,data):
    path.write_text(json.dumps(data,indent=2)+"\n")


def patch(path,*changes):
    text=path.read_text()
    for before,after in changes:
        if text.count(before)!=1:
            raise ValueError(f"{path.name} changed. Expected one occurrence of {before!r}")
        text=text.replace(before,after)
    path.write_text(text)


def worlds(root,mill):
    # The two toy sets share filenames but use different geometry.
    (root/"scene.world").rename(root/"junction.world")
    patch(root/"junction.world",("world.complete","""value.mill 0
value.rail_score 0
value.depart_at 0
value.depart 0
world.complete"""))
    shutil.copytree(mill/"toys",root/"wheel")
    (root/"mill.world").write_text((mill/"scene.world").read_text().replace(".model toys/",".model wheel/"))
    patch(root/"mill.world",("world.complete","value.rail_score 0\nvalue.dawn 0\nworld.complete"))
    for sound in (mill/"soundbox").iterdir():
        target=root/"soundbox"/sound.name
        if not target.exists():
            shutil.copyfile(sound,target)
        elif sound.read_bytes()!=target.read_bytes():
            raise ValueError(f"Different cues share {sound.name}")
    if not set((mill/"play.keys").read_text().splitlines())<=set((root/"play.keys").read_text().splitlines()):
        raise ValueError("The wheel needs different controls")
    (root/"game.levels").write_text(LEVELS)


def rules(root,mill):
    rail=root/"rules/junction.ts"
    (root/"rules/main.ts").rename(rail)
    patch(rail,
          ('rule("main",w=>{','''rule("junction",w=>{
  if(w.value("mill"))return;
  if(w.value("rail_score")){
    w.button("fare","SIX LIGHTS   "+w.value("rail_score")+" POINTS SAVED",{x:100,y:8,width:440,height:25});
    const remaining=Math.ceil((w.value("depart_at")-w.tick)/60);
    w.button("next","WILLOW MILL STARTS IN "+remaining+" S",{x:115,y:284,width:410,height:25});
    w.button("turn","1  TAP A OR D TO TURN",{x:7,y:319,width:289,height:29});
    w.button("brake","2  HOLD ENTER TO BRAKE",{x:302,y:319,width:331,height:29},2);
    if(w.tick>=w.value("depart_at"))w.set("depart",1);
    return;
  }'''),
          ('w.report("won",done*10);','w.set("rail_score",done*10);\n      w.set("depart_at",w.tick+'+str(TRANSFER)+');'))
    wheel=root/"rules/mill.ts"
    shutil.copyfile(mill/"rules/main.ts",wheel)
    # A reported outcome is final. Offer a short retry before committing a loss.
    patch(wheel,
          ('"WILLOW MILL  "+n+"/3  R RESET"','"MILL "+n+"/3   "+(w.value("rail_score")+10*n)+" PTS  R RESET"'),
          ('paddle(w,brake || !!w.outcome)','paddle(w,brake || !!w.outcome || !!w.value("dawn"))'),
          ('  if(w.outcome){','''  if(w.outcome || w.value("dawn")){
    const score=w.value("rail_score")+10*n;
    const retry=w.outcome?"":"   R RETRY MILL";
    if(!w.outcome && w.tick>=w.value("dawn"))w.report("lost",score);'''),
          ('if(w.tick && w.player(1).pressed("retry"))','if(!w.outcome && w.tick && w.player(1).pressed("retry"))'),
          ('n===3?"WILLOW MILL   ALL LANTERNS LIT":"DAWN   "+n+"/3 LIT   R RETRY"',
           'n===3?"ALL NINE LIT   "+score+" POINTS":"DAWN   "+score+" POINTS"+retry'),
          ('w.report("won",30);','w.report("won",w.value("rail_score")+10*n);'),
          ('w.report("lost",10*n);','w.set("dawn",w.tick+'+str(GRACE)+');'))


def extensions(root,mill):
    shutil.copytree(mill/"extensions/sluice",root/"extensions/sluice")
    for key,keep in (("turnout",("board","lit")),("sluice",("board","lit","miss"))):
        path=root/"extensions"/key/"extension.json"
        config=json.loads(path.read_text())
        tools={name:dict(config["tools"][name],case="late" if name=="miss" else "win90") for name in keep}
        if key=="sluice":
            tools["miss"]["visit"]=1
            tools["fare"]=dict(case="reset",stage="mill",
                description="Keep the six train deliveries on every mill visit.",
                checks=[dict(value="rail_score",reduce=op,min=60,max=60) for op in ("min","max")])
        config["tools"]=tools
        write(path,config)


def recordings(root,junction,mill):
    train=(junction/"takes/light.log").read_text()
    final=max(int(row.split()[0]) for row in train.splitlines() if row.split()[1:]==["2","+grab"])
    entry=final+1+TRANSFER
    def wheel(key,offset):
        for row in (mill/f"takes/{key}.log").read_text().splitlines():
            tick,actions=row.split(" ",1)
            yield f"{offset+int(tick)} {actions}\n"

    config=json.loads((root/"auteur.json").read_text())
    config.update(title="Firefly Junction - Lantern Line",cases={},extensions={"turnout":1,"sluice":1})
    source=json.loads((mill/"auteur.json").read_text())["cases"]
    for key in ("win90","late","reset"):
        late=key=="late"
        prefix=train
        start=entry
        required=[f"checkpoint depart_at tick {final+1}",f"exit box depart mill tick {entry}"]
        checks={"turnout.board":"Both roles see the cart and switch.",
                "turnout.lit":"Deliver three lights to each station before departure.",
                "sluice.board":"Keep both prompts and the wheel clear.",
                "sluice.fare":"Every wheel attempt starts with all six deliveries."}
        if key=="reset":
            # Wait through two catches and the dawn bell. Retry during the grace period.
            retry=entry+source["late"]["ticks"]
            prefix+="".join(wheel("late",entry))+f"{retry} 1 +retry\n{retry+4} 1 -retry\n"
            start=retry+1
            required.append(f"exit mill restart mill tick {start}")
            checks["sluice.miss"]="Reach dawn with two lanterns lit before restarting."
        take="late" if late else "light"
        filename="takes/"+key+".log"
        (root/filename).write_text(prefix+"".join(wheel(take,start)))
        verdict="lost" if late else "won"
        required.append(f"outcome {verdict} {80 if late else 90}")
        if late:checks["sluice.miss"]="Only two lanterns light before dawn."
        else:checks["sluice.lit"]="The final attempt lights all three lanterns."
        ticks=start+source[take]["ticks"]+(GRACE if late else 0)
        config["cases"][key]=dict(inputs=filename,ticks=ticks,expect=verdict,
                                  require=required,checks=checks,measure=["rail_score","sun","moon","lock"])
    write(root/"auteur.json",config)


def build(target):
    if target.exists() or target.is_symlink():
        raise ValueError("Choose a new project folder")
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        junction,mill,root=(Path(tmp)/name for name in ("junction","mill","line"))
        for game,dest in ((HERE.parent/"signal",junction),(HERE,mill)):
            subprocess.run([sys.executable,"-B",game/"make.py",dest],check=True,
                           stdout=subprocess.DEVNULL,timeout=120)
        shutil.copytree(junction,root,ignore=shutil.ignore_patterns("takes"))
        (root/"takes").mkdir()
        worlds(root,mill)
        rules(root,mill)
        extensions(root,mill)
        recordings(root,junction,mill)
        shutil.copyfile(HERE/"LINE.md",root/"PLAY.md")
        root.rename(target)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    target=parser.parse_args().project.absolute()
    try:
        build(target)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Created {target}")
