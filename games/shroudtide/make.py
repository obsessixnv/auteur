"""Build Shroudtide with the local Auteur CLI, starting from the empty template."""
from argparse import ArgumentParser
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess

from shoal import chapters
from sitecraft import Site, VITALITY, campaign, initial, residents


HERE=Path(__file__).resolve().parent
AUTEUR=HERE.parents[1]/"auteur"


def encoded(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False)


def code(data, modules):
    fields=list(initial(data[0],0))
    tags=list(residents(data[0])[0])
    rows=[f"const maps:Port[]={encoded(data)}",
          f"const names={encoded(fields)}",
          f"const tags={encoded(tags)}",
          f"const health={encoded(VITALITY)}"]
    files=["logbook","channel","fencing","watch","voyage","lens"]
    files.extend(modules)
    if "show" not in modules:
        rows.append("function display(g:Deck){}")
    files.append("helm")
    rows.extend((HERE/(f+".ts")).read_text()for f in files)
    return "\n".join(rows)


def world(root,entries,mode):
    art=[]
    models=root/"models"
    models.mkdir(exist_ok=True)
    roles=["cutter","widow","seawall","crew","hoist","music","instruments"]
    if mode!="logic":
        import storm
        storm.art(models)
        for name in roles:
            if mode=="study" and not (HERE/(name+".py")).exists():
                continue
            module=importlib.import_module(name)
            module.art(models)
            art.append(module)
    for i,layout in enumerate(entries):
        site=Site(root,layout,i)
        if mode!="logic":
            storm.light(site)
        for m in art:
            if m.__name__=="widow" and site.level!="crown":
                continue
            if m.__name__ in ("cutter","widow"):
                m.place(site)
            else:
                m.place(site,layout)
        site.write(root/layout["world"])
    return [m.__name__ for m in art if (HERE/(m.__name__+".ts")).exists()]


def inputs(root,header):
    # Each take uses ordinary player actions. No case is visible to the rules.
    table={"shore":(560,"5 1 +enter\n6 1 -enter\n44 1 +enter\n45 1 -enter\n"
                        "118 1 +north +run\n325 1 -run\n436 1 -north\n"),
           "title":(90,"# No input\n")}
    for row in sorted((HERE/"takes").glob("*.log")):
        first=row.read_text().splitlines()[0].split()
        if first[:2]!=["#","ticks"]:
            raise ValueError(f"{row} needs a tick count")
        table[row.stem]=(int(first[2]),row.read_text())
    header["cases"]={}
    (root/"takes/smoke.log").unlink()
    for name,(ticks,take) in table.items():
        path="takes/"+name+".log"
        (root/path).write_text(take)
        expected="won" if name in ("sever","bind") else "unfinished"
        header["cases"][name]=dict(ticks=ticks,inputs=path,expect=expected)


def build(root,mode):
    root=root.resolve()
    if root.exists():
        raise FileExistsError(root)
    subprocess.run([AUTEUR,"new",root,"--template","empty"],check=True)
    data=chapters()
    (root/"game.levels").write_text(campaign(data))
    manifest=json.loads((root/"auteur.json").read_text())
    manifest["title"]="Shroudtide"
    inputs(root,manifest)
    (root/"auteur.json").write_text(json.dumps(manifest,indent=2)+"\n")
    for name in ("play.keys","PLAY.md"):
        shutil.copyfile(HERE/name,root/name)
    modules=world(root,data,mode)
    (root/"rules/main.ts").write_text(code(data,modules))
    print("Authored",root,mode,flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--mode",choices=("logic","study","game"),default="game")
    args=parser.parse_args()
    build(args.project,args.mode)
