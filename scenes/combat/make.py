"""Generate an original native movement study or a composable scene fragment."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))

from authoring import combat
from scenes.combat import suit

STAGE = """world.sun -.74 .62 .35 1 .829 .639 9600
world.ambient .652 .766 .949 346
world.skylight .582
10000.body static
10000.position 0 -.2 0
10000.shape box 16 .4 18
10000.colour .129 .142 .154
10000.roughness .65
"""
WALL = """298.body static
298.position 0 1 -.218
298.shape box 2.4 2 .12
298.colour .23 .21 .194
"""
READINGS = "contacts parry block wall hit evade time speed energy damaged zone material last " \
           "attacker target move gap x y z nx ny nz dx dy dz"
READINGS = READINGS.split()
POSE = """
const w = {tick:0, value: () => 0, set: () => {}}
const actors = sparringRig.map((_,i)=>combatView(sparringActor(i),combatSpawn(sparringActor(i)),true))
const ground = p => ({point:motionVec(p.x,0,p.z),normal:motionVec(0,1)})
const posed = actors.map(a=>sparringPose(w,a,actors,ground))
console.log(JSON.stringify({rag:humanoidBlock, bind:humanoidBind(), suits:sparringRig, posed, view:sparringView(actors)}))
"""


def read_pose():
    # The canonical lengths and weapon tips live only in TypeScript.
    sources = [combat.ROOT / name for name in combat.FILES] + [HERE/"sparring.ts"]
    code = "\n".join(path.read_text() for path in sources) + POSE
    return json.loads(subprocess.run(["node","--input-type=commonjs-typescript","-"],
                      input=code,text=True,stdout=subprocess.PIPE,timeout=10,check=True).stdout)


def digits(v):
    return " ".join(f"{n:.10g}" for n in v.values())


def operators(folder, data, occlusion=True):
    bind = [tuple(p.values()) for p in data["bind"]]
    declarations = combat.declarations(actor["id"] for actor in data["suits"])
    rows = [declarations.rstrip()]
    for i,actor in enumerate(data["suits"]):
        size = actor["height"] / data["rag"]["height"]
        prefix = "jack" if i else "harness"
        assets = [
            (0,"legs",suit.lower(bind,i),"Plated greaves and articulated tassets"),
            (1,"bodice",suit.upper(bind,i),"Stitched sleeves and layered breast armour"),
            (3,"helm",suit.helm(i),"Forged kettle helm" if i else "Swept fluted sallet with brass comb"),
            (16,"blade",suit.blade(i,actor["edge"],actor["tip"]),"Sharpened blade with an inert grip")
        ]
        if i: assets.append((17,"shield",suit.shield(),"Curved hourglass shield with repoussé feathers"))
        count = 0
        for slot,part,mesh,prompt in assets:
            stem = prefix+"_"+part
            count += mesh.write(folder,stem,prompt,1 if slot>=16 else size,occlusion)
            kind = "deform" if mesh.bones else "model"
            command = f'{actor["id"]+slot}.{kind} combat/{stem}.gltf'
            for bone in mesh.bones[1:]: command += f' {actor["id"]+bone}'
            rows.append(command)
        for part in data["posed"][i]:
            key = part["id"]
            rows += [f"{key}.body static",f"{key}.shape ball .013",f"{key}.collision off",
                     f'{key}.position {digits(part["position"])}',
                     f'{key}.rotation {digits(part["rotation"])}']
        print(f"{prefix} {count:,} triangles on {len(data['posed'][i])} pivots")
    return "\n".join(rows)+"\n"


def make(out, *, fragment=False, draft=False, gate=None, wall=False, occlusion=True,
         impact=False, live=False, lunge=None, lunge_source=None):
    if fragment and (live or gate):
        raise ValueError("A fragment leaves the controls and surrounding stage to the host")
    sampled = lunge is not None or lunge_source is not None
    if sampled:
        from authoring import motionclips
        from scenes.combat import action
        if lunge_source:
            nodes = motionclips.load(lunge_source,lunge)["nodes"]
            parents = {node["name"]:nodes[node["parent"]]["name"] if node["parent"]>=0 else None
                       for node in nodes}
            required = {"Travel":None,"Hips":"Travel","Hilt":"Travel","Ribs":"Hips","Gaze":"Ribs"}
            if any(name not in parents or parents[name]!=parent for name,parent in required.items()):
                raise ValueError("Keep the Travel, Hips, Hilt, Ribs and Gaze control hierarchy")
        elif lunge not in ("Step","Hold"):
            raise ValueError("Choose Step or Hold, or supply an edited --lunge-source")
    out = Path(out)
    out.mkdir(parents=True)
    art = out/"combat"
    art.mkdir()
    data = read_pose()
    combat.rules(out/"rules")
    shutil.copyfile(HERE/"sparring.ts",out/"rules"/"sparring.ts")
    if sampled:
        source = lunge_source or action.write(out/"point.gltf")
        motionclips.rules(out/"rules",source,"lunge",animation=lunge,root="Travel",ticks=action.INTERVALS)
        shutil.copyfile(HERE/"lunge.ts",out/"rules"/"lunge.ts")
    subprocess.run(["node",HERE/"maps.mjs",art,"64" if draft else "512"],check=True,timeout=90)
    text = operators(art,data,occlusion)
    if wall: text += WALL
    if impact:
        from authoring import impact as material_impact
        shutil.copyfile(ROOT/"authoring"/"impact"/"impact.ts",out/"rules"/"impact.ts")
        shutil.copyfile(HERE/"responses.ts",out/"rules"/"responses.ts")
        text += "world.particles impacts\n" + material_impact.sounds(out)
    (out/"drill.log").write_text("# A repeatable sparring study, controlled by sparringWish\n")
    if fragment:
        (out/"combat.fragment").write_text(text)
        return
    stage = STAGE
    if gate:
        stage = (gate/"gate.fragment").read_text().rstrip()+"\n"
        shutil.copytree(gate/"gate",out/"gate")
    metrics = "".join(f"value.drill_{key} 0\n" for key in READINGS)
    (out/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevels.complete\n")
    shot = data["view"]
    view = (f'1.view {shot["fov"]}\n1.position {digits(shot["eye"])}\n'
            f'1.target {digits(shot["target"])}\n')
    (out/"scene.world").write_text(stage+text+view+metrics+"world.complete\n")
    main=(HERE/"study.ts").read_text().replace("STUDY_CONTROL","studyControl(w)" if live else "undefined")
    main=main.replace("STUDY_RUN","lunge" if sampled else "sparring")
    main=main.replace("STUDY_VIEW","lungeView" if sampled else "sparringView")
    main=main.replace("STUDY_OPTIONS",'{obstacles:[{body:298,material:"stone"}]}' if wall else '{}')
    main=main.replace("// STUDY_IMPACT","sparringEffects(w,result)" if impact else "")
    (out/"rules"/"main.ts").write_text(main)
    (out/"play.keys").write_text("w forward\ns back\na left\nd right\nspace evade\n"
                                  "j cut\nk chop\nl thrust\nu guard\ni parry\n")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--fragment",action="store_true",help="omit the floor, camera and main rule")
    parser.add_argument("--draft",action="store_true",help="quick 64 px texture tiles")
    parser.add_argument("--gate",type=Path,help="include a generated gate/gate.fragment")
    parser.add_argument("--wall",action="store_true",help="put a fixed barrier between opponents")
    parser.add_argument("--no-ao",action="store_false",dest="occlusion",help="older renderer")
    parser.add_argument("--impact",action="store_true",help="include impact responses")
    parser.add_argument("--lunge",metavar="ACTION",help="original glTF Step, stationary Hold or an edited action")
    parser.add_argument("--lunge-source",type=Path,help="an edited glTF or GLB of the same control rig")
    parser.add_argument("--live",action="store_true",help="take over the harness using recorded actions")
    make(**vars(parser.parse_args()))
