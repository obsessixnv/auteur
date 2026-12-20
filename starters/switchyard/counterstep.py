"""Generate a separate two-player recovery experiment from Switchyard."""
import argparse
import json
from pathlib import Path
import subprocess

from make import CLI, patch


def make(source, root):
    subprocess.run([CLI, "experiment", source, root], check=True)
    patch(root/"freight.world", ("world.complete",
          "value.backstep 0\nvalue.retreated 0\nworld.complete"))
    patch(root/"extensions/relay/relay.ts",
          ('const caught=helper.pressed("brace") || w.value("bracing");',
           '''const attempt=helper.pressed("back")?2:helper.pressed("brace")?1:0;
    const caught=attempt||w.value("bracing");'''),
          ('w.set("catches",w.value("catches")+1);',
           '''if(caught===2 && !w.value("backstep"))w.set("backstep",2);
      w.set("catches",w.value("catches")+1);'''),
          ('if(helper.pressed("brace")) w.set("bracing",1);',
           'if(attempt)w.set("bracing",attempt);'),
          ('return (seat===1?"AMBER   F":"RED   SHIFT")+"   BRACE   "+left;',
           'return (seat===1?"AMBER  F OR S":"RED  SHIFT OR DOWN")+"  "+left;'),
          ('  if(w.value("catches")', '''  if(w.value("backstep"))return "STEP BACK   KEEP HOLDING";
  if(w.value("catches")'''))
    patch(root/"rules/freight.ts",
          ('const take=!stop && lead===other?lead:0;', '''let take=!stop && lead===other?lead:0;
    // The helper books one reverse footprint, then brings the trailing foot in.
    // A normal release always cancels the remaining request.
    const queued=val("backstep");
    if(queued) {
      take=!stop && queued===2?-1:0;
      w.set("backstep",stop?0:queued-1);
      if(take)w.set("retreated",val("retreated")+1);
    }'''),
          ('SWITCHYARD  20 KG  R RETRY','COUNTERSTEP  20 KG  R RETRY'))
    cfg=json.loads((root/"auteur.json").read_text())
    cfg["title"]="Two Bells Home · Counterstep"
    cases=cfg["cases"]
    # Reuse the same input gap. The later docking inputs allow three extra
    # beats to reverse, gather and regain the original position.
    miss=(root/cases["miss"]["inputs"]).read_text().splitlines()
    beat=int(next(line.split()[1] for line in (root/"freight.world").read_text().splitlines()
                  if line.startswith("value.period ")))
    def trial(name, tick, *, saved=False, helper=2, regrip=True, release=False, swap=False, overlap=False):
        rows=[]
        for line in miss:
            number,player,keys=line.split(" ",2)
            n=int(number)
            if not regrip and n==726:
                continue
            if swap and n in (720,726):
                player="2"
            if n>900:
                n+=3*beat
            rows.append((n,int(player),keys))
        rows.extend([(tick,helper,"+back"),(tick+2,helper,"-back")])
        if overlap:
            rows.extend([(724,2,"-grab -fire"),(730,2,"+grab +fire")])
        if release:
            rows.append((750,2,"-grab -fire"))
            rows.append((750,1,"-grab -fire"))
        path=f"takes/{name}.log"
        (root/path).write_text("".join(f"{n} {p} {s}\n" for n,p,s in sorted(rows)))
        cases[name]=dict(cases["miss"],inputs=path,ticks=cases["miss"]["ticks"]+3*beat,
                         expect="delivered" if saved else "dropped",
                         measure=[*cases["miss"]["measure"],"retreated"])
    trial("counter",738,saved=True)
    trial("counter-early",723,saved=True)
    trial("counter-amber",738,saved=True,swap=True,helper=1)
    trial("counter-late",746)
    trial("counter-wrong",738,helper=1)
    trial("counter-open",738,regrip=False)
    trial("counter-release",738,release=True)
    trial("counter-overlap",723,overlap=True)
    trial("counter-limit",745,saved=True)
    # Begin the same five-step sidestep late. All movement and grip inputs
    # match through the incident. Docking controls account for lost ground.
    for turn, tick in [("near",740),("blocked",828)]:
        for response in ("catch","counter"):
            spec=cases[response]
            rows=[]
            for event in (root/spec["inputs"]).read_text().splitlines():
                n,changes=event.split(" ",1)
                delay=tick-548 if "left" in changes else 0
                rows.append((int(n)+delay,changes))
            key=f"{turn}-{response}"
            path=f"takes/{key}.log"
            (root/path).write_text("".join(f"{n} {s}\n" for n,s in sorted(rows)))
            result="delivered" if key=="near-counter" else "dropped"
            cases[key]=dict(spec,inputs=path,expect=result)
    (root/"auteur.json").write_text(json.dumps(cfg,indent=2)+"\n")
    with (root/"PLAY.md").open("a") as f:
        f.write("\n## Counterstep\n\nDuring a partner slip, keep your grip and tap S as Amber or Down as Red for a backward step instead of a brace. Your partner must grab again. Hold forward through the two recovery steps and follow the counter to the dock.\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("switchyard",type=Path)
    parser.add_argument("dest",type=Path)
    args=parser.parse_args()
    make(args.switchyard,args.dest)
