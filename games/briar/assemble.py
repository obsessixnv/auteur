"""Start with an empty Auteur project. Build The Sable Orchard into a fresh directory."""

import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import actors
import atelier
import compose
import music
import feedback
import front
import inscriptions
import verify
from castle import path, site
from household import CAST
from authoring import combat, followcam, impact, templates
from authoring.project import Project, destination

TITLE = "The Sable Orchard"
INITIAL = dict(life=1,breath=1,watch=0,display=0,locked=0,threat=0,
               dead=0,leave=0,clean=0,boom=0,fallen=0,returns=0,
               scene=1,cue=0,chapter=0,entered=0,bloom=0,charges=3,reach=0,ink=0,arrived=0,
               caption=0,said=0,process=0,choose=0,order=0,rested=0,pad=0,
               bind=0,fruit_used=0,east_bud=0,west_bud=0,garden=0,ratchet=0,latch=0,lift_catch=0,press_hit=0,
               press_deflect=0,crossed=0,crank_age=0,crank_lost=0,
               grip_mm=0,grip_samples=0,fired=0,thorn_guard=0,thorn_hit=0,
               thorn_ally=0,thorn_miss=0,thorn_wall=0,thorn_return=0)
KEYS = HERE/"play.keys"


def copy_stage(stage, root):
    for name in ("ilex","grove","cliffs","air.png"):
        item = stage/name
        if item.is_dir():
            shutil.copytree(item,root/name)
        else:
            shutil.copy2(item,root/name)
    return (stage/"site.fragment").read_text(encoding="utf-8")


def code(value):
    return json.dumps(value, separators=(",",":"), allow_nan=False)


def layout(terrain, cast):
    spawn = cast[0]["at"]
    frame = dict(south=site.SOUTH,eye=[a-b for a,b in zip(compose.OPENING_EYE,spawn,strict=True)],
                 rise=math.tan(math.radians(compose.ELEVATION)),lens=compose.LENS)
    return f"""// Generated from the same floor planes and solids as scene.world.
interface OrchardTerrace {{w:number,e:number,n:number,s:number,y:number}}
interface OrchardPerson {{kind:BriarKind, base:number, at:[number,number,number], yaw:number}}
const orchardGround: OrchardTerrace[] = {code(terrain.floors)}
const orchardCrests = {code(terrain.crests)}
const orchardWalls = {code(terrain.obstacles)}
const orchardMarks = {code(terrain.named)}
const orchardCast: OrchardPerson[] = {code(cast)}
const orchardFrame: {{eye:[number,number,number],rise:number,lens:number,south:number}} = {code(frame)}
"""


def enemy_declarations(cast):
    ids = [row["base"] for row in cast[1:]]
    program = "\n".join(f.read_text() for f in sorted((HERE/"duel").glob("AI*.ts")))
    program += f"\nprocess.stdout.write(briarEnemyDeclarations({code(ids)}))\n"
    return subprocess.run(["node","--input-type=commonjs-typescript","-"],input=program,
                          check=True, capture_output=True,text=True,timeout=12).stdout


def rules(folder, terrain, cast):
    for name in ["duel","story"]:
        for item in sorted((HERE/name).glob("*.ts")):
            shutil.copy2(item,folder/item.name)
    shutil.copy2(HERE/"atelier"/"cloth.ts",folder)
    shutil.copy2(Path(impact.__file__).with_name("impact.ts"),folder)
    (folder/"ilex.ts").write_text(layout(terrain,cast),encoding="utf-8")


def assemble(root, stage, *, attire=None, draft=True):
    templates.generate(root,"empty")
    terrain = path.Terrain(**json.loads((stage/"walk.json").read_text(encoding="utf-8")))
    if attire:
        shutil.copytree(attire/"atelier",root/"atelier")
    else:
        atelier.build(root,sorted({c["kind"] for c in CAST}), draft=draft)
    scene = copy_stage(stage,root)
    scene += actors.rig(CAST,fields=False)
    scene += compose.camera("stair",1)+compose.camera("stair",2)
    scene += enemy_declarations(CAST)
    scene += "".join(f"value.{key} {value}\n" for key,value in INITIAL.items())
    scene += "".join(f"value.arm{a['base']} 0\n" for a in CAST)
    scene += "world.particles soft impacts\n"
    scene += impact.sounds(root)
    scene += music.bake(root,draft=draft)
    scene += feedback.build(root)
    scene += front.build(root,draft=draft,lines=inscriptions.LINES,
                         titles=inscriptions.TITLES,prompts=inscriptions.PROMPTS)
    (root/"scene.world").write_text(scene+"world.complete\n",encoding="utf-8")
    rules(root/"rules",terrain,CAST)
    combat.install(root,[c["base"] for c in CAST])
    project = followcam.install(root,[2])
    shutil.copy2(KEYS,root/"play.keys")
    shutil.copy2(HERE/"PLAY.md",root/"PLAY.md")
    project.data["title"] = TITLE
    for name,ticks,outcome,sounds in (
            ("gate",734,"fallen",["block","blood","parry","hotmetal"]),
            ("court",1055,"arrived",["block","blood","parry","hotmetal"]),
            ("return",1010,"returns",["hotmetal"]),
            ("rest",1260,"rested",["parry","blood"]),
            ("mend",450,"fruit_used",["hotmetal"]),
            ("shear",1880,"press_deflect",["parry","wood"]),
            ("slip",2190,"crank_lost",["parry","blood"]),
            ("press",2840,"crossed",["parry","blood","hotmetal"]),
            ("barb",3310,"thorn_hit",["blood"]),
            ("shield",3310,"thorn_guard",["block"]),
            ("sidestep",3364,"thorn_miss",["swing"]),
            ("parry",3540,"thorn_ally",["parry","blood"]),
            ("stone",160,"unfinished",["chips"])):
        take = templates.case(name,ticks,outcome)
        if name in ("barb","shield","sidestep","parry"):
            preamble = (HERE/"takes"/"lanterns.log").read_text()
            suffix = (HERE/"takes"/(name+".finish")).read_text()
            (root/take["inputs"]).write_text(preamble+suffix)
        else:
            shutil.copy2(HERE/take["inputs"],root/take["inputs"])
        required = [f"impact_{cue}_" for cue in sounds]
        if name=="mend":
            required.append("ilex_heal")
        if name=="rest":
            required.append("ilex_bind")
        if name=="press":
            required.extend(["ilex_unlock","ilex_gate","ilex_break"])
        if name=="slip":
            required.append("ilex_break")
        take.update(outcomes=["thorn_ally","thorn_hit","thorn_guard","thorn_miss",
                              "crossed","latch","crank_lost","press_deflect","press_hit",
                              "rested","arrived","fallen","returns","fruit_used"],
                    require=required,measure=["cb100_stun","cb200_stun","boom","crank_age"])
        project.cases[name] = take
    verify.install(root,project)
    templates.write_json(root/"auteur.json",project.data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--stage",type=Path,help="A complete castle made by compose.py --tree")
    parser.add_argument("--attire",type=Path,help="A matching build of the atelier")
    parser.add_argument("--cache",type=Path,help="Local cache for editing the castle")
    parser.add_argument("--draft",action="store_true",help="Faster bake for staging and tests")
    parser.add_argument("--jobs",type=int,default=5,choices=range(1,9))
    args = parser.parse_args()
    with destination(args.project.resolve()) as out, tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = args.stage
        if not stage:
            stage = Path(tmp)/"stage"
            compose.build_stage(stage,resolution=256 if args.draft else 2048,jobs=args.jobs,tree=True,
                                cache=args.cache)
        assemble(out,stage,attire=args.attire,draft=args.draft)
        Project(out)
    print(f"Built {TITLE} in {args.project}")


if __name__=="__main__":
    main()
