"""Install the optional high-line lantern relay after the Night Service tram."""
from collections import defaultdict
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent


def world():
    """Use the crossing's own sky, pylons and trolley. Units here are metres."""
    rows = ["# Lantern Run", "world.gravity 0 0 0", "9000.view 40",
            "9000.position 0 0 12", "9000.target 0 0 0"]
    ink, brass = ".07 .16 .24", "1 .71 .18"
    def prop(key, shape, x, y, z, colour=None, model=None):
        rows.extend([f"{key}.body static",f"{key}.shape {shape}",
                     f"{key}.position {x:g} {y:g} {z:g}"])
        if colour:
            rows.append(f"{key}.colour {colour}")
        if model:
            rows.append(f"{key}.model {model}.gltf")
    def asset(key, x, y, z, name):
        prop(key, "box .1 .1 .1", x, y, z, model=name)

    prop(1, "box 18 .11 .1", 0, 2.67, -.09, ink)
    prop(2, "box 18 .04 .08", 0, 2.83, -.09, brass)
    asset(3, -6, 2.44, 0, "cabin/trolley")
    asset(4, -6, -.03, .25, "cabin/lantern")
    asset(5, -6, 2.44, .36, "platform/sheave")
    for i in range(16):
        prop(10+i, "box .04 .305 .05", -6, .12+.30*i if i<8 else 8, .25, ink)

    # The first picture precedes the first rule update. Seed the gates and
    # basket at the opening heights, then use the editable TypeScript route.
    for k,gap in enumerate((-1.4,1.05)):
        x=4*k-2
        asset(60+k,x,2.67,-.23,"platform/sheave")
        prop(62+k,"box .82 .26 .18",x,2.67,-.49,".64 .19 .10")
        for i,side in enumerate((-1,1)):
            # One moving section has sixteen pieces. Its brass lip is the
            # reference for the whole truss when the winch moves it.
            base=100+20*(2*k+i)
            cap=gap+side*.88
            prop(base,"box .8 .16 .38",x,cap,-.14,brass)
            for j,sign in enumerate((-1,1)):
                prop(base+1+j,"box .085 6 .14",x+sign*.25,cap+3*side,-.41,ink)
                prop(base+3+j,"ball .052",x+sign*.25,cap,.05,"1 .91 .67")
            for j in range(11):
                prop(base+5+j,"box .72 .066 .095",x,cap+side*(.29+.50*j),-.39,".28 .47 .49")
                turn=.38268343 if j%2 else -.38268343
                rows.append(f"{base+5+j}.rotation 0 0 {turn} .92387953")

    prop(40,"box 1.34 .16 .78",6,-1.32,.11,brass)
    for i,sign in enumerate((-1,1)):
        prop(41+i,"box .14 .98 .54",6+.58*sign,-.81,-.12,".79 .19 .09")
        prop(43+i,"ball .13",6+.58*sign,-.31,-.12,"1 .94 .77")
        asset(50+i,sign*8.15,-.5,-3.2,"cabin/trestle")
        prop(52+i,"box .17 7 .1",sign*6.86,-.4,-.42,ink)
    for i,name in enumerate(("sunset","blackwood","pines")):
        asset(45+i,0,8,0,"cabin/lantern")
        asset(2000+i,0,0,-14+3*i,"valley/"+name)
    for snd in ("waltz","valley","stamp","chime","miss","arrival"):
        rows.append(f"sound.{snd} audio/{snd}.wav")
    start=dict(stage=6,order=1,posted=1,solo=0,guided=0,lamps=3,passes=0,snags=0,
               blocked=0,gate=0,hold=0,first_drop=0,second_drop=0,returned=0,cart=-600,hook=-30)
    rows.extend(f"value.{key} {v}" for key,v in start.items())
    return "\n".join(rows)+"\nworld.complete\n"


def route(folder, cases, key, base, points, *, late=False, skip=False):
    """Reuse the original approach and bell calls. Insert only player actions."""
    src=cases[base]
    start=next(int(s.split()[-1]) for s in src["require"] if "unloaded tower" in s)
    rows=defaultdict(list)
    def hold(t,seat,action,duration):
        for k in ([action,"fire"] if action=="grab" else [action]):
            rows[t,seat].append("+"+k)
            rows[t+duration,seat].append("-"+k)

    hold(start-168,1,"hoist",180)
    clock=start
    if skip:
        hold(clock+82,1,"partner",8)
        clock+=83
    else:
        # Red sets the height three times on each leg. A late first
        # correction leaves Amber driving through a recoverable snag.
        for i,steps in enumerate([(-36,81,-55),(-12,69,-85),(83,-82,77)]):
            lag=74 if late and i==0 else 0
            clock+=20
            hold(clock,1,"left" if i==1 else "right",600+lag)
            for move,t in zip(steps,(210 if lag else 50,248+lag,446+lag)):
                hold(clock+t,2,"forward" if move>0 else "back",abs(move))
            clock+=618+lag
            hold(clock,1,"grab",44)
            hold(clock+7,2,"grab",36)
            clock+=31
        clock+=14  # Last release opens the tower, one picture after Amber lets go.
    duration=clock-start
    for line in (folder/src["inputs"]).read_text().splitlines():
        t,p,*args=line.split()
        t=int(t)
        rows[t if t<start else t+duration,int(p)].extend(args)
    name=f"takes/{key}.log"
    (folder/name).write_text("".join(f"{t} {seat} {' '.join(actions)}\n"
                                      for (t,seat),actions in sorted(rows.items())))
    checks={k:v for k,v in src["checks"].items() if k not in ("balance.perfect","balance.saved")}
    required=[f"exit crossing dispatch lantern tick {start}"]
    if skip:
        checks["balance.perfect"]="Leave by choice without losing a lamp or collecting the bonus."
    else:
        required+=["checkpoint first_drop","checkpoint second_drop"]
        checks["winch.deliver"]="Hand over all three loads, cue both gates on each pass and release both keys."
        if late:
            checks["winch.snag"]="One snag must stop the trolley and sound once before the same pair finishes."
        else:
            checks["winch.clean"]="A clean relay must cross without a snag."
    required+=["exit lantern returned tower",f"outcome won {points}"]
    cases[key]=dict(inputs=name,ticks=src["ticks"]+duration,expect="won",
                    measure=["passes","snags","lamps","played","posted","errors"],checks=checks,require=required)


def install(folder, meta, patch):
    shutil.copytree(HERE/"winch",folder/"extensions/winch")
    meta["extensions"]["winch"]=1
    shutil.copyfile(HERE/"lantern.ts",folder/"rules/lantern.ts")
    (folder/"lantern.world").write_text(world())
    exits="""checkpoint lantern first_drop
checkpoint lantern second_drop
exit lantern returned tower
levels.complete"""
    patch(folder/"game.levels",("level crossing crossing.world","level crossing crossing.world\nlevel lantern lantern.world"),
          ("levels.complete","exit crossing dispatch lantern\n"+exits))
    (folder/"lantern.levels").write_text("""levels 1
level lantern lantern.world
level tower tower.world
carry order
carry posted
carry solo
carry guided
carry lamps
"""+exits+"\n")
    patch(folder/"crossing.world",("world.complete","value.dispatch 0\nworld.complete"))
    patch(folder/"rules/crossing.ts",
          ('if(w.tick+1-berthed>=90)w.set("unloaded",1);','''const extra=w.player(1).held("hoist");
      if(w.tick+1-berthed>=90)w.set(extra?"dispatch":"unloaded",1);
      w.button("detour",extra?"G HELD   LANTERN RUN   +1 LAMP":"HOLD G FOR LANTERN RUN   +1 LAMP",
        {x:104,y:272,width:432,height:26});'''),
          ('"SONNENPASS   NEXT   SIX CALLS"','"SIX CALLS IF G IS UP"'),
          ('w.button("result",result,','w.button("result",berthed && w.player(1).held("hoist")?"KEEP G DOWN UNTIL NEXT SCENE":result,'),
          ('  const tilt=Math.floor(Math.abs(roll));','''  if(!wind && dock<15 && (brake || inBay)){
    w.button("detour",driver.held("hoist")?"G HELD   LANTERN RUN":"HOLD G FOR LANTERN RUN",
       {x:321,y:38,width:307,height:22});
  }
  const tilt=Math.floor(Math.abs(roll));'''))
    patch(folder/"tower.world",("world.complete","""252.body static
252.shape box .27 .62 .27
252.position 0 -9 0
252.model cabin/lantern.gltf
world.complete"""))
    patch(folder/"rules/tower.ts",("lamps?460:160","lamps>3?560:lamps?460:160"),
          ("lamp.place(-3.69+.364*i,","lamp.place(i===3?3.69:-3.69+.364*i,"))
    # Separate the input from the judgment at the end of the bar.
    patch(folder/"rules/guidance.ts",("/6   GOOD   WAIT","/6   COUNTED   WAIT"))
    patch(folder/"PLAY.md",("## Ring the bells",(HERE/"LANTERN.md").read_text()+"\n## Ring the bells"))
    cases=meta["cases"]
    route(folder,cases,"lantern","hoist",560)
    route(folder,cases,"lantern-snag","pass-miss",460,late=True)
    route(folder,cases,"lantern-skip","hoist",460,skip=True)
    (folder/"takes/lantern-alone.log").write_text("20 1 +right\n620 1 -right\n")
    cases["lantern-alone"]=dict(stage="lantern",inputs="takes/lantern-alone.log",ticks=750,expect="unfinished",
        measure=["snags","blocked","cart","passes"],checks={
            "winch.snag":"A single drive input rings the obstruction cue once.",
            "winch.alone":"Without Red the trolley cannot pass the first gate."})
