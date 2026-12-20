"""Give the Relay crew a two-axis load and a real obstacle on the freight platform."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import post

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


def patch(path,*changes):
    source=path.read_text()
    for before,after in changes:
        if source.count(before)!=1:
            raise ValueError(f"Expected Relay source in {path} at {before}")
        source=source.replace(before,after)
    path.write_text(source)


def generate(original,root):
    subprocess.run([CLI,"experiment",original,root],check=True)
    subprocess.run([CLI,"extend",root,"bypass"],check=True)
    ext=root/"extensions/bypass"
    shutil.copy(HERE/"bypass.ts",ext)
    spec=json.loads((ext/"extension.json").read_text())
    spec.update(description="Walk a loaded team past a physical platform obstruction",requires={"relay":1,"porters":1},
        tools={"clear":{"description":"Reach the destination with no parcel contact on the post","case":"swerve",
                       "checks":[{"value":"bump","reduce":"max","max":0},
                                 {"value":"drift","reduce":"max","min":.22,"max":.55},
                                 {"value":"delivered","reduce":"max","min":1},
                                 {"value":"supported","reduce":"max","min":1000},
                                 {"value":"walked","reduce":"max","min":750},
                                 {"event":"clipped","max":0}]}})
    (ext/"extension.json").write_text(json.dumps(spec,indent=2)+"\n")
    patch(root/"rules/freight.ts",
        ("if(newest>=0&&(time+ahead)%period===0) {",'''const book=newest>=0&&(time+ahead)%period===0;
  const across=sidePrints(w,a,b,book,!!stop);
  if(book) {'''),
        ("newest,past);","newest,past,across);"),
        ('  const action=(p:Player)=>', '  const guide=routeHint(w,start,stop,label);\n  const action=(p:Player)=>'),
        ('"OPEN":signed(p)>0?', '"OPEN":sidestep(p)<0?"LEFT":sidestep(p)>0?"RIGHT":signed(p)>0?'),
        ("rescueHint(w,label)","rescueHint(w,guide)"),
        ("THE BELL   20 KG   R RETRY","SWITCHYARD  20 KG  R RETRY"),
        ("const angle=.57+.65*f-.84*walk;","const angle=.57-.46*f+.27*walk;"),
        ("1.69+.66*f+.55*walk","1.69+1.68*f-.47*walk"))
    patch(root/"extensions/porters/porters.ts",
          ("past:number[])","past:number[],across:number[])"),
          ("path.push([x,0","path.push([x+across[index],0"))
    post.paint(root/"marker")
    fields=dict(lane_offset=0,sidestep=.055,bump=0,drift=0)
    fields.update({f"side{i}":0 for i in range(11)})
    body="8181.body static\n8181.shape fit\n8181.position 1.07 .9 1.05\n8181.model marker/marker.gltf\n"
    patch(root/"freight.world",("world.complete",body+"".join(f"value.{k} {v}\n" for k,v in fields.items())+"world.complete"))
    cfg=json.loads((root/"auteur.json").read_text())
    previous=cfg["cases"]
    cfg.update(title="Two Bells Home · Switchyard",cases={})
    def add(key,source,expect,windows=(),offset=0,seats=(1,2)):
        before=previous[source]
        lines=(root/before["inputs"]).read_text().splitlines()
        for start,end,control in windows:
            for player in seats:
                lines+= [f"{start+offset} {player} +{control}",f"{end+offset} {player} -{control}"]
        path=f"takes/yard-{key}.log"
        (root/path).write_text("\n".join(sorted(lines,key=lambda s:int(s.split()[0])))+"\n")
        cfg["cases"][key]=dict(before,inputs=path,expect=expect,
            measure=["bump","drift","steps","walked","supported","delivered","dropped","catches"])
    clear=[(548,768,"left"),(944,1164,"right")]
    straight="lift-00-clean"
    add("swerve",straight,"delivered",clear)
    add("scrape",straight,"delivered",[(636,812,"left"),(900,1076,"right")])
    add("directions",straight,"delivered",[(390,614,"left"),(1014,1230,"right")])
    add("straight",straight,"dropped")
    add("disagree",straight,"dropped",clear,seats=(1,))
    add("wrong-way",straight,"dropped",[(548,768,"right"),(944,1164,"left")])
    add("lift-00-slip","lift-00-slip","delivered",clear)
    add("catch","rescue-00","delivered",clear)
    add("miss","miss-00","dropped",clear)
    add("duo","duo","won",clear,1444)
    add("solo","solo","won",clear,2015,(1,))
    (root/"auteur.json").write_text(json.dumps(cfg,indent=2)+"\n")
    with (root/"PLAY.md").open("a") as f:
        f.write("\n## Switchyard\n\nIn freight, steer together. Keep walking forward. Add A and Left together until the counter reaches zero. Walk straight until the parcel clears the striped post. Then add D and Right to return to the center. In solo mode just use WASD. A bump can turn the parcel or knock it out of your hands. R restarts the lift.\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("relay",type=Path)
    parser.add_argument("dest",type=Path)
    args=parser.parse_args()
    generate(args.relay,args.dest)
