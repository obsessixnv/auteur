"""Build Shroudtide with the local Auteur CLI, starting from the empty template."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import importlib
import json
from pathlib import Path
import shutil
import subprocess

from shoal import chapters
from sitecraft import Site, DIVER_LIFE, VITALITY, campaign, initial, residents


HERE=Path(__file__).resolve().parent
AUTEUR=HERE.parents[1]/"auteur"


def encoded(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False)


ROLES=["cutter","widow","seawall","crew","water","hoist","music","instruments"]


def code(data, modules):
    fields=[key for key in initial(data[0],0) if not key.startswith('lift')]
    tags=list(residents(data[0])[0])
    rows=[f"const maps:Port[]={encoded(data)}",
          f"const names={encoded(fields)}",
          f"const tags={encoded(tags)}",
          f"const health={encoded(VITALITY)}",
          f"const diverLife={encoded(DIVER_LIFE)}"]
    if "instruments" in modules:
        from soundings import charts
        rows.append(f"const charts:Chart[]={encoded(charts(data))}")
    files=["logbook","channel","capstan","fencing","widow_arc","powder","watch","voyage","lens"]
    if modules:
        files.append("rig")
    files.extend(modules)
    render=[]
    order=list(modules)
    # The diver aims at this frame's moving rings on the crew and Widow.
    for socket in ("widow","crew"):
        if socket in order and "cutter" in order:
            order.remove(socket)
            order.insert(order.index("cutter"),socket)
    for name in order:
        if name in ("cutter","widow"):
            files.append(name+"_view")
        if name=="hoist":
            files.append("spindrift")
        guard="if(!g.d.paused)"
        if name in ("cutter","widow","crew","hoist"):
            guard='if(!g.d.paused&&!g.world.value("freeze"))'
        if name in ("instruments","music"):
            guard=""
        render.append("  "+guard+name+"Frame(g)")
    rows.append("function display(g:Deck){\n"+"\n".join(render)+"\n}")
    files.append("helm")
    rows.extend((HERE/(f+".ts")).read_text()for f in files)
    return "\n".join(rows)


def produce(job):
    name,models,part=job
    builder=importlib.import_module(name)
    if part is None:
        print("Preparing",name,flush=True)
        builder.art(models)
    else:
        builder.bake(models,part)


def world(root,entries,mode,only=None,jobs=1):
    art=[]
    models=root/"models"
    models.mkdir(exist_ok=True)
    if mode!="logic":
        import storm
        storm.art(models)
        for name in ROLES:
            if mode=="study":
                if only and name not in only:
                    continue
                if not only and not (HERE/(name+".py")).exists():
                    continue
            art.append(importlib.import_module(name))
        work=[(module.__name__,models,part) for module in art
              for part in (module.jobs() if module.__name__=="music" else [None])]
        if jobs==1:
            for job in work:
                produce(job)
        else:
            with ProcessPoolExecutor(max_workers=jobs) as pool:
                list(pool.map(produce,work))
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
    return (["storm"] if mode!="logic" else [])+[m.__name__ for m in art if (HERE/(m.__name__+".ts")).exists()]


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


def build(root,mode,only=None,jobs=1):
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
    modules=world(root,data,mode,only,jobs)
    (root/"rules/main.ts").write_text(code(data,modules))
    print("Authored",root,mode,flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--mode",choices=("logic","study","game"),default="game")
    parser.add_argument("--only",nargs="+",choices=ROLES)
    parser.add_argument("--jobs",type=int,choices=range(1,9),default=1)
    args=parser.parse_args()
    if args.only and args.mode!="study":
        parser.error("--only requires --mode study")
    build(args.project,args.mode,args.only,args.jobs)
