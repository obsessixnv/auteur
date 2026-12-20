"""Start with an empty Auteur project. Build The Sable Orchard into a fresh directory."""

import argparse
import json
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
import hunt
import music
import feedback
from grove import gust
import front
import inscriptions
import suite
import verify
from castle import path, site
from household import CAST
from authoring import combat, followcam, impact, templates
from authoring.project import Project, destination

INITIAL = dict(life=1,breath=1,watch=0,display=0,locked=0,threat=0,repose=0,
               dead=0,leave=0,clean=0,boom=0,fallen=0,returns=0,
               scene=1,cue=0,chapter=0,entered=0,bloom=0,charges=3,reach=0,ink=0,arrived=0,
               caption=0,said=0,process=0,choose=0,order=0,rested=0,pad=0,
               bind=0,fruit_used=0,east_bud=0,west_bud=0,garden=0,ratchet=0,latch=0,lift_catch=0,press_hit=0,
               press_deflect=0,crossed=0,crank_age=0,crank_lost=0,
               grip_mm=0,grip_samples=0,fired=0,thorn_guard=0,thorn_hit=0,
               lift_high=1,lift_time=0,lift_move=0,lift_rider=0,lift_trips=0,lift_ready=0,
               ride_gap=0,ride_samples=0,sole_gap=0,
               exposure=0,chroma=1,pupil=0,focus_m=2,
               visit=0,remembered=0,vigil=0,litany=0,bier=0,tears=0,
               bolt=0,door_samples=0,door_mm=0,retold=0,weft=0,warp=0,weft_by=0,warp_by=0,tithe=0,
               branch=0,grasp_mm=0,grasp_samples=0,
               sworn=0,duel=0,victory=0,unmasked=0,answer=0,curtain=0,
               severed=0,crowned=0,challenge=0,pear_mm=0,pear_samples=0,
               thorn_ally=0,thorn_miss=0,thorn_wall=0,thorn_return=0)
KEYS = HERE/"play.keys"


def install_stage(stage, root, *, temporary):
    """Only take ownership of a scratch stage created inside this build.
    Preserve an independent copy when the artist supplied a stage.
    """
    for name in ("ilex","grove","cliffs","mycelium","air.png","selene.png","effigies","standards",
                 "rules/standards.ts","knot","cord","garth","rules/knot.ts"):
        item = stage/name
        # Older supplied stages carry a single panorama.
        if name == "selene.png" and not item.exists():
            continue
        if temporary:
            item.rename(root/name)
        elif item.is_dir():
            shutil.copytree(item,root/name)
        else:
            shutil.copy2(item,root/name)
    return (stage/"site.fragment").read_text(encoding="utf-8")


def code(value):
    return json.dumps(value, separators=(",",":"), allow_nan=False)


def layout(terrain, cast):
    spawn = cast[0]["at"]
    frame = dict(south=site.SOUTH,eye=[a-b for a,b in zip(compose.OPENING_EYE,spawn,strict=True)],
                 axis=compose.OPENING_AXIS,lens=compose.LENS)
    return f"""// Generated from the same floor planes and solids as scene.world.
interface OrchardTerrace {{w:number,e:number,n:number,s:number,y:number}}
interface OrchardPerson {{kind:BriarKind, wardrobe?:string, base:number, at:[number,number,number], yaw:number}}
const orchardGround: OrchardTerrace[] = {code(terrain.floors)}
const orchardCrests = {code(terrain.crests)}
const orchardWalls = {code(terrain.obstacles)}
const orchardMarks = {code(terrain.named)}
const orchardCast: OrchardPerson[] = {code(cast)}
const orchardRegent = {next(i for i,c in enumerate(cast) if c["kind"]=="regent")}
const orchardFrame: {{eye:[number,number,number],axis:[number,number,number],lens:number,south:number}} = {code(frame)}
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
    (folder/"cloth.ts").write_text(atelier.CLOTH,encoding="utf-8")
    shutil.copy2(HERE/"cord"/"cord.ts",folder)
    shutil.copy2(Path(impact.__file__).with_name("impact.ts"),folder)
    shutil.copy2(Path(impact.__file__).parent/"combat"/"transfer.ts",folder)
    (folder/"ilex.ts").write_text(layout(terrain,cast),encoding="utf-8")


def assemble(root, stage, *, attire=None, draft=True, temporary=False):
    templates.generate(root,"empty")
    terrain = path.Terrain(**json.loads((stage/"walk.json").read_text(encoding="utf-8")))
    kinds = sorted({c.get("wardrobe",c["kind"]) for c in CAST})
    if attire:
        atelier.check_attire(attire,kinds)
        shutil.copytree(attire/"atelier",root/"atelier")
    else:
        atelier.build(root,kinds,draft=draft)
    scene = install_stage(stage,root,temporary=temporary)
    scene += actors.rig(CAST,fields=False)
    scene += compose.camera("stair",1)+compose.camera("stair",2)
    scene += hunt.build(root/"rules",terrain,(900,))
    scene += enemy_declarations(CAST)
    scene += "".join(f"value.{key} {value}\n" for key,value in INITIAL.items())
    scene += "".join(f"value.arm{a['base']} 0\n" for a in CAST)
    scene += "world.particles soft impacts\nworld.focus focus_m pupil\nworld.grade exposure chroma\n"
    scene += impact.sounds(root)
    scene += music.bake(root,draft=draft)
    scene += feedback.build(root)
    scene += gust.bake(root,stage)
    scene += front.build(root,draft=draft,name=inscriptions.TITLE,lines=inscriptions.LINES,
                         titles=inscriptions.TITLES,prompts=inscriptions.PROMPTS)
    (root/"scene.world").write_text(scene+"world.complete\n",encoding="utf-8")
    rules(root/"rules",terrain,CAST)
    combat.install(root,[c["base"] for c in CAST])
    project = followcam.install(root,[2])
    shutil.copy2(KEYS,root/"play.keys")
    shutil.copy2(HERE/"PLAY.md",root/"PLAY.md")
    project.data.update(title=inscriptions.TITLE,cover=front.COVER)
    suite.install(root,project)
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
        assemble(out,stage,attire=args.attire,draft=args.draft,temporary=args.stage is None)
        Project(out)
    print(f"Built {inscriptions.TITLE} in {args.project}")


if __name__=="__main__":
    main()
