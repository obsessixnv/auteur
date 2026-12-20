"""Add a playable rescue experiment to a copy of Two Bells Home."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1]/"auteur"


def events(text, *extra):
    return "\n".join(sorted([*text.splitlines(), *extra],key=lambda s:int(s.split()[0])))+"\n"


def make(original, dest):
    # Reject an unfamiliar version before copying. The output is a sibling
    # project with its own base, leaving the original rules and takes intact.
    src = (original/"rules/freight.ts").read_text()
    hooks = {"(letGo(a)||letGo(b))":"lowerOrBrace(w,a,b,lead!==0 || other!==0)",
             ':label,{x:136':':rescueHint(w,label),{x:136'}
    for key, replacement in hooks.items():
        if src.count(key)!=1:
            raise ValueError("This example needs the original freight rule")
        src = src.replace(key,replacement)
    subprocess.run([CLI,"experiment",original,dest],check=True)
    subprocess.run([CLI,"extend",dest,"relay"],check=True)
    folder = dest/"extensions/relay"
    shutil.copy(HERE/"relay.ts",folder)
    meta = json.loads((folder/"extension.json").read_text())
    meta.update(description="Brace a walking partner after a slip",requires={"grip":1})
    (folder/"extension.json").write_text(json.dumps(meta,indent=2)+"\n")
    (dest/"rules/freight.ts").write_text(src)
    path = dest/"freight.world"
    fields = {"reaction":24,"brace_for":0,"brace_by":0,"bracing":0,"catches":0,"saved_at":0}
    block = "".join(f"value.{k} {v}\n" for k,v in fields.items())
    path.write_text(path.read_text().replace("world.complete",block+"world.complete"))
    with (dest/"play.keys").open("a") as f:
        f.write("f brace\nshift_right brace 2\n")
    with (dest/"PLAY.md").open("a") as f:
        f.write("\nIn Relay, tap F as Amber or Right Shift as Red when your walking partner slips. "
                "Keep holding your grip. Your friend must grab again before the countdown ends. "
                "Use the rescue recording to practice.\n")
    manifest = dest/"auteur.json"
    cfg=json.loads(manifest.read_text())
    cfg["title"]="Two Bells Home · Relay"
    cases=cfg["cases"]
    def add(key, log, expect="delivered"):
        path=f"takes/{key}.log"
        (dest/path).write_text(log)
        cases[key]=dict(cases["lift-00-slip"],inputs=path,expect=expect,
                        measure=["brace_for","catches","supported","walked","lower_at"])
    for route, tick, seat in [("00",720,1),("01",830,2),("19",830,2)]:
        clean = (dest/f"takes/lift-{route}-clean.log").read_text()
        # Keep the original one-tick control. Here a player lets go for 100 ms.
        gap = events(clean,f"{tick} {seat} -grab -fire",f"{tick+6} {seat} +grab +fire")
        helper=3-seat
        def brace(first,who=helper):
            return events(gap,f"{first} {who} +brace",f"{first+2} {who} -brace")
        add("miss-"+route,gap,"dropped")
        add("rescue-"+route,brace(tick+18))
        if route=="00":
            add("too-late",brace(tick+2+fields["reaction"]),"dropped")
            add("wrong-seat",brace(tick+18,seat),"dropped")
            add("never-regrip",events(gap.replace(f"{tick+6} {seat} +grab +fire\n",""),
                f"{tick+18} {helper} +brace",f"{tick+20} {helper} -brace"),"dropped")
    manifest.write_text(json.dumps(cfg,indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("original",type=Path)
    parser.add_argument("dest",type=Path)
    args=parser.parse_args()
    make(args.original,args.dest)
