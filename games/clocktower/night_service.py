"""Insert an intact Night Crossing route between the gallery and the tower.

Inputs are read-only generated projects. Every asset, extension, rule body and
recorded control comes from one of the source games. Only the seams live here.
"""
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"crossing"))
import cabin


def passengers(folder):
    # Reuse the stock passenger geometry and the stock atlas. The two
    # workers wear their role colours, in the same left/right positions
    # as the gallery. Their knitted hats and sleeves share one swatch.
    prop=cabin.Cabin()
    cabin.shell(prop)
    cabin.crest(prop)
    for side,colour in ((-1,"gold"),(1,"red")):
        start=len(prop.coats)
        cabin.passenger(prop,side)
        end=len(prop.coats)
        for i in range(start,end):
            if prop.coats[i]=="teal" or (side==1 and prop.coats[i]=="copper"):
                prop.coats[i]=colour
        # Work helmet lip across the ivory band on the two rider hats.
        prop.box(colour,(1.35*side,.535,.72),(.57,.049,.169),.016)
    cabin.hanger(prop)
    triangles=cabin.save(folder,prop,"cabin")
    (folder/"cabin.recipe").write_text("provider fixture\nprompt Amber and Red riding in the Sonnenpass car\n"
                                        f"seed 735\nscale 1\ntriangles {triangles}\ncost 0\n")


def dusk(folder,patch):
    # Look back across the tram's own valley between the bells. Keep this
    # print behind the car's shadows and just in front of the distant peaks.
    from valley import art
    previous=art.MODELS
    art.MODELS=folder/"valley"
    try:
        sky=art.Mesh("sunset")
        sky.face([(-23.04,12.96,-24.7),(-23.04,-12.96,-24.7),
                  (23.04,-12.96,-24.7),(23.04,12.96,-24.7)],
                 normals=[art.unit((.45,.88,.62))]*4,
                 uv=[(.4,.046),(.4,.64),(.994,.64),(.994,.046)])
        sky.export("belfry","The last glow over Sonnenpass from the bell tower")
    finally:
        art.MODELS=previous
    # Cool the lake, banks and firs without tinting bell enamel or passing car.
    shade="118.colour .72 .31 .64\n"
    shade+="".join(f"{i}.colour .83 .47 .73\n" for i in range(119,241))
    patch(folder/"tower.world",("117.model tower/shoulder.gltf","117.model valley/belfry.gltf"),
          ("world.complete",shade+"world.complete"))


def lanterns(folder,patch):
    # Three sockets under the left cornice. Reuse the carriage's enamel,
    # brass and warm headlamp glass, with the origin at the hanging pin.
    lamp=cabin.Cabin()
    lamp.disc("brass",(0,0,0),.043,.18,axis="z",n=12)
    lamp.disc("black",(0,-.093,0),.021,.19,n=8)
    lamp.lathe("red",(0,0,0),[(-.232,.129),(-.203,.123),(-.148,.048),(-.13,.027)],n=12)
    lamp.disc("brass",(0,-.238,0),.133,.026,n=12)
    lamp.lathe("lamp",(0,0,0),[(-.457,.074),(-.402,.104),(-.268,.104),(-.231,.087)],n=12)
    lamp.disc("brass",(0,-.457,0),.111,.036,n=12)
    lamp.disc("gold",(0,-.405,0),.109,.02,n=12)
    lamp.disc("brass",(0,-.282,0),.109,.015,n=12)
    lamp.lathe("rail",(0,0,0),[(-.521,.047),(-.485,.104),(-.468,.108)],n=12)
    lamp.ball("gold",(0,-.534,0),(.032,.042,.032),n=10)
    triangles=cabin.save(folder/"cabin",lamp,"lantern")
    (folder/"cabin/lantern.recipe").write_text("provider fixture\nprompt A hanging Sonnenpass lamp\n"
                                             f"seed 735\nscale 1\ntriangles {triangles}\ncost 0\n")
    first=249
    fields=f"value.first_lamp {first}\n"
    for i in range(first,first+3):
        fields+=f"{i}.body static\n{i}.shape box .27 .62 .27\n{i}.position 0 -9 0\n{i}.model cabin/lantern.gltf\n"
    patch(folder/"tower.world",("world.complete",fields+"world.complete"))


def levels(folder,crossing,patch):
    for path in folder.glob("*.world"):
        patch(path,("world.complete","value.lamps 0\nworld.complete"))
    for name in ("valley","cabin"):
        shutil.copytree(crossing/name,folder/name)
    passengers(folder/"cabin")
    dusk(folder,patch)
    lanterns(folder,patch)
    for clip in (crossing/"audio").glob("*.wav"):
        target=folder/"audio"/clip.name
        if target.exists():
            raise ValueError(f"Different cues share the sound file {clip.name}")
        shutil.copyfile(clip,target)
    shutil.copyfile(crossing/"scene.world",folder/"crossing.world")
    patch(folder/"crossing.world",("sound.air ","sound.car_air "),("world.complete","""value.stage 5
value.order 0
value.posted 0
value.solo 0
value.guided 0
value.lamps 0
value.berthed 0
value.unloaded 0
world.complete"""))
    patch(folder/"game.levels",("level gallery gallery.world","level gallery gallery.world\nlevel crossing crossing.world"),
          ("carry guided","carry guided\ncarry lamps"),("exit gallery latched tower","""exit gallery latched crossing
checkpoint crossing departed
checkpoint crossing berthed
exit crossing reset crossing
exit crossing unloaded tower"""))


def rules(folder,crossing,patch):
    patch(folder/"rules/gallery.ts",
          ("TAP G TO ADD HOIST AFTER THE DOCK","G   ADD HOIST AND NIGHT CROSSING"),
          ("KEEP E AND ENTER DOWN UNTIL TOWER","KEEP E AND ENTER DOWN UNTIL TRAM"))
    path=folder/"rules/crossing.ts"
    shutil.copyfile(crossing/"rules/main.ts",path)
    # Map the incoming control actions onto the existing physical keys.
    # This avoids making a W key drive two actions everywhere in the game.
    patch(path,('w.ambience("air",','w.ambience("car_air",'),('rule("crossing",w=>{','rule("crossing",w=>{\n  if(w.value("stage")!==5)return;'),
          ('let cue="HOLD W   DRIVE TO SONNENPASS";',
           'let cue=boarding?"HOLD W   KEEP ALL THREE LAMPS":"HOLD W   DRIVE TO SONNENPASS";'),
          ('driver.held("drive")','driver.held("forward")'),
          ('driver.held("brake")','driver.held("back")'),
          ('driver.pressed("brake")','driver.pressed("back")'),
          ('  if(w.outcome){','''  const berthed=w.value("berthed");
  if(w.outcome||berthed){'''),
          ('w.outcome.result==="won"?"SONNENPASS   "+w.outcome.score+" / 300 PTS"',
           'berthed?"SONNENPASS   NEXT   SIX CALLS"'),
          ('    if(w.outcome.result==="won"){\n      const lamps=3-w.value("damage");','''    if(berthed){
      const lamps=w.value("lamps");
      if(w.tick+1-berthed>=90)w.set("unloaded",1);'''),
          ('if(w.outcome.result==="lost"&&','if(!berthed&&'),
          ('    w.report("won",300-100*damage);','''    w.set("lamps",3-damage);
    w.set("berthed",w.tick+1);'''),
          ('  const struck=w.value("struck"),who=w.value("squall");','''  // Forecast the next gust while W stays down. Account
  // for the part of the trip spent accelerating before reaching full speed.
  const forecast=run && gap.number>0 && !boarding && next>0 && w.value("accel")>0;
  if(forecast){
    const now=band || gap.distance<next/60;
    const remaining=now?gap.untilClear:gap.distance;
    const accel=w.value("accel");
    const top=Math.min(limit,Math.sqrt(next*next+2*accel*remaining));
    const seconds=(remaining+(top-next)**2/(2*accel))/top;
    const side=gap.direction>0?"LEFT":"RIGHT";
    const solo=gap.direction>0?"A":"D";
    if(now && seconds<1/60)cue="HOLD W ONLY   RELEASE LEAN";
    else {
      const time=(Math.ceil(Math.round(seconds*60)/6)/10).toFixed(1)+" S";
      const plan="GUST "+gap.number+(now?"   RELEASE LEAN IN ":"   RED LEAN "+side+" IN ")+time;
      cue=now?"AMBER W   RED HOLD "+side+" NOW   SOLO "+solo:"AMBER HOLD W   RED WAIT";
      // The final gust overlaps the braking countdown. Keep it visible.
      if(countdown)cue=now?"W   "+side+" OR "+solo+" FOR "+time:"W   "+side+" OR "+solo+" IN "+time;
      else w.button("gust_plan",plan,{x:86,y:282,width:468,height:24});
    }
  }
  const struck=w.value("struck"),who=w.value("squall");'''),
          ('y:countdown||braking?','y:countdown||braking||forecast?'),
          ('  const driver=w.player(1);','''  const boarding=w.tick<120;
  if(boarding)w.button("riders","AMBER   DRIVE      RED   LEAN",{x:119,y:281,width:402,height:24});
  const driver=w.player(1);'''))
    # The direct route carries zero. It retains its original 160-point cap.
    patch(folder/"rules/tower.ts",
          ('  refrain(w);','''  refrain(w);
  const lamps=w.value("lamps");
  // The saved lamps settle on arrival and swing gently with each strike.
  const age=w.tick-Math.max(0,w.value("west_last"),w.value("east_last"));
  for(let i=0;i<lamps;i++){
    const lamp=w.body(w.value("first_lamp")+i)!;
    const half=.052*Math.exp(-age/29)*Math.sin((.174+.007*i)*age);
    lamp.place(-3.69+.364*i,1.86,-4.31);
    lamp.turn(0,0,Math.sin(half),Math.cos(half));
  }
  if(lamps)w.button("lamps",lamps+(lamps===1?" LAMP":" LAMPS")+"   +"+100*lamps+" PTS",
                    {x:188,y:68,width:264,height:24});'''),
          ('ringScore(w.value("errors"),w.outcome.score)','ringScore(w.value("errors"),w.outcome.score,lamps?460:160)'),
          ('.total-w.value("errors")','.total+100*lamps-w.value("errors")'))
    patch(folder/"rules/guidance.ts",
          ("function ringScore(misses:number,score?:number)","function ringScore(misses:number,score?:number,maximum=160)"),
          ('score+"/160   "','score+"/"+maximum+"   "'),
          (':"PERFECT");',':score===maximum?"PERFECT":"CLEAN CALLS");'))


def extension(folder,meta,crossing):
    shutil.copytree(crossing/"extensions/balance",folder/"extensions/balance")
    meta["extensions"]["balance"]=1
    # Keep every physical and sound check scoped to its own stage.
    # A crossing victory is now a checkpoint, not a terminal game result.
    path=folder/"extensions/balance/extension.json"
    ext=json.loads(path.read_text())
    wind=ext["parameters"]["wind"]
    wind.update(stage="crossing",cases=["hoist","pass-miss","pass-still"])
    for tool in ext["tools"].values():
        tool.update(stage="crossing",visit="last",case={
            "duo":"hoist","late":"pass-late","miss":"pass-miss"}[tool["case"]])
        for check in tool["checks"]:
            if check.get("event")=="won":
                check.update(event="value:lamps",min=1,max=1)
            if check.get("event")=="checkpoint":
                check.update(min=2,max=2)
    for name,lamps in [("crossing",3),("recovery",2)]:
        ext["tools"][name]["checks"].append(dict(value="lamps",reduce="last",min=lamps,max=lamps))
    for lamps in [2,3]:
        suffix="perfect" if lamps==3 else "saved"
        ext["tools"][suffix]=dict(stage="tower",case="hoist" if lamps==3 else "pass-miss",
            description="Check the earned lamp bonus and the final six calls after the ride",checks=[
                dict(value="lamps",reduce="last",min=lamps,max=lamps),
                dict(value="played",reduce="last",min=6,max=6),
                dict(event="control:lamps",min=1),dict(event="control:award",min=1),
                dict(event="clipped",max=0),dict(event="won",min=1)])
    path.write_text(json.dumps(ext,indent=2)+"\n")


def cases(folder,meta,crossing):
    trip=json.loads((crossing/"auteur.json").read_text())["cases"]
    recorded=meta["cases"]
    def rows(path):
        return [(int(t),actions) for line in path.read_text().splitlines() if line and not line.startswith("#")
                for t,actions in [line.split(" ",1)]]
    approaches={name:(recorded[name],rows(folder/recorded[name]["inputs"])) for name in ("hoist","hoist-retry")}
    for name,base,ride,bonus in [
        ("hoist","hoist","duo",300),("pass-miss","hoist","miss",200),
        ("pass-still","hoist","still",0),("pass-late","hoist","late",0),
        ("hoist-retry","hoist-retry","duo",300)]:
        original,home=approaches[base]
        incoming=trip[ride]
        board=next(int(s.split()[-1]) for s in original["require"] if "latched tower" in s)
        passage=rows(crossing/incoming["inputs"])
        # Release both grips on entry exactly as recorded, then rebind drive
        # and brake once. Lift either control at the platform before ringing.
        inputs=[(t,a) for t,a in home if t<=board]
        inputs+=[(t+board,a.replace("drive","forward").replace("brake","back")) for t,a in passage]
        checks=dict(original["checks"])
        checks.update(incoming.get("checks",{}))
        duration=incoming["ticks"]
        expect="won" if bonus else "lost"
        require=[s for s in original["require"] if s.startswith(("exit freight","checkpoint raised","exit gallery retry"))]
        require+=[f"exit gallery latched crossing tick {board}",f"checkpoint departed tick {board+145}"]
        if bonus:
            if duration!=2620:
                raise ValueError(f'Expected the 2,620-tick crossing take for {ride}')
            inputs.append((board+2531,"1 -back"))
            inputs+=[(t+duration,a) for t,a in home if t>board]
            require.extend([f"checkpoint berthed tick {board+2530}",f"exit crossing unloaded tower tick {board+duration}",
                            f"won tick {board+duration+527}",f"outcome won {160+bonus}"])
            checks["balance."+("perfect" if bonus==300 else "saved")]="The final score must account for both the lamps and the calls."
        path=f"takes/{name}.log"
        (folder/path).write_text("".join(f"{t} {a}\n" for t,a in inputs))
        spec=dict(inputs=path,ticks=(original["ticks"] if bonus else board)+duration,expect=expect,
                  measure=["lamps","damage","partner","played","posted","errors"],checks=checks,require=require)
        recorded[name]=spec


def install(folder,meta,crossing,patch):
    meta["title"]="Two Bells Home · The Night Service"
    levels(folder,crossing,patch)
    rules(folder,crossing,patch)
    extension(folder,meta,crossing)
    cases(folder,meta,crossing)
    # The first recording is also the default demo. Show the full campaign.
    meta["cases"]={"hoist":meta["cases"]["hoist"],**meta["cases"]}
    shutil.copyfile(Path(__file__).with_name("NIGHT.md"),folder/"PLAY.md")
