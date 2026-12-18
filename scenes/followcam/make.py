"""Generate a playable or measured camera study with existing reference suits."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))

from authoring import combat, followcam
from scenes.combat import make as suits


KEYS="""w forward
s back
a left
d right
q turn_left
e turn_right
r up
f down
c centre
t focus
z previous
x next
j cut
k chop
u guard
space evade
pad_axis_x strafe
pad_axis_y run
pad_view_x pan
pad_view_y tilt
pad_rs focus
pad_l1 previous
pad_r1 next
"""
POSING="""
const mock={tick:0,value:()=>0,set:()=>{}}
const team=courtActors().map(a=>combatView(a,combatSpawn(a),true))
const ground=p=>({point:motionVec(p.x,team[0].position.y,p.z),normal:motionVec(0,1)})
const posed=team.map(f=>courtPose(mock,f,team,ground))
console.log(JSON.stringify({rag:humanoidBlock,bind:humanoidBind(),suits:sparringRig.slice(0,team.length),
    posed,view:followStart(followSubject(team[0]))}))
"""


def read_pose(rules):
    code="function rule(){}\n"+"\n".join(p.read_text() for p in sorted(rules.glob("*.ts")))+POSING
    result=subprocess.run(["node","--input-type=commonjs-typescript","-"],input=code,text=True,
                          stdout=subprocess.PIPE,timeout=10,check=True)
    return json.loads(result.stdout)


def stage(rules,district,route,live):
    lines=[f"const courtLive: boolean = {str(live).lower()}"]
    if district:
        data=json.loads((district/"navigation.json").read_text())
        if route and route not in {p["name"] for p in data["paths"]}:
            raise ValueError(f"Unknown district path {route}")
        nav=district/"navigation.ts"
        if not nav.exists():
            nav=district/"rules"/"navigation.ts"
        shutil.copyfile(nav,rules/"navigation.ts")
        lines.append("""function courtStage(w:World,positions:readonly Vec3[]) {
    return {ground:architectureSlope,obstacles:architectureNearby(positions),step:architectureStep}
}""")
    else:
        lines.append("""function courtStage(w:World,positions:readonly Vec3[]) {
    return {ground:(p:Vec3)=>motionFloor(w,p),obstacles:[],step:.32}
}""")
    path=f"architecturePaths[{json.dumps(route)}]" if route else "[]"
    lines.append(f"function courtPath(): readonly Vec3[] {{ return {path} }}")
    (rules/"stage.ts").write_text("\n".join(lines)+"\n")


def figures(folder,data):
    rows=suits.operators(folder,data).splitlines()
    actors=data["posed"]
    if len(actors)<3:
        return "\n".join(rows)+"\n"
    body=actors[2]
    shapes=[]
    for row in rows:
        key,_,rest=row.partition(" ")
        if key.startswith("2") and key.endswith((".model",".deform")):
            actor=100+int(key[:3])
            model,*slots=rest.split()
            shapes.append(" ".join([str(actor)+key[3:],model,*[str(int(n)+100) for n in slots]]))
    for f in body:
        key=f["id"]
        shapes.extend([f"{key}.body static",f"{key}.shape ball .013",f"{key}.collision off",
                      f'{key}.position {suits.digits(f["position"])}',
                      f'{key}.rotation {suits.digits(f["rotation"])}'])
    values=combat.declarations(group[0]["id"] for group in actors)
    return values+"\n".join(row for row in rows+shapes if not row.startswith("value."))+"\n"


def make(out, *,district=None,route=None,live=False,mouse=False,draft=False):
    if route and not district:
        raise ValueError("A route needs --district")
    out.mkdir(parents=True)
    art=out/"combat"
    art.mkdir()
    rules=out/"rules"
    combat.rules(rules)
    followcam.rules(rules)
    shutil.copyfile(suits.HERE/"sparring.ts",rules/"sparring.ts")
    shutil.copyfile(HERE/"court.ts",rules/"court.ts")
    stage(rules,district,route,live)
    data=read_pose(rules)
    subprocess.run(["node",suits.HERE/"maps.mjs",art,"64" if draft else "512"],check=True,timeout=90)
    room=suits.STAGE
    if district:
        name=json.loads((district/"navigation.json").read_text())["name"]
        room=(district/(name+".fragment")).read_text().rstrip()+"\n"
        shutil.copytree(district/name,out/name)
    view=data["view"]
    initial=(f'1.view {view["fov"]}\n1.position {suits.digits(view["eye"])}\n'
             f'1.target {suits.digits(view["target"])}\n')
    metrics="value.station 0\nvalue.seen 0\nvalue.crowded 0\nvalue.contacts 0\nvalue.clear 0\n"
    scene=room+figures(art,data)+followcam.declarations([1])+initial+metrics+"world.complete\n"
    (out/"scene.world").write_text(scene)
    (out/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevels.complete\n")
    (out/"play.keys").write_text(KEYS+("mouse_dx drag_x\nmouse_dy drag_y\n" if mouse else ""))
    (out/"study.log").write_text("# The camera study drives the controls unless built with --live\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--district",type=Path)
    parser.add_argument("--route",help="walk one named district path")
    parser.add_argument("--live",action="store_true",help="drive the camera and hero with play.keys")
    parser.add_argument("--mouse",action="store_true",help="bind relative mouse movement")
    parser.add_argument("--draft",action="store_true",help="quick texture proof")
    make(**vars(parser.parse_args()))
