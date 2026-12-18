"""Two original armoured roles using the combat study and the optional tactics helper."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))

from authoring import combat, tactics
from authoring.combat import roster
from scenes.combat import make as suits


KEYS = """w forward
s back
a left
d right
space evade
j cut
k chop
l thrust
u guard
i parry
t switch
"""
OPENING = """
const w={value:()=>0,set:()=>{},tick:0}
const team=trialActors().map(a=>combatView(a,combatSpawn(a),true))
const floor=p=>({point:motionVec(p.x,0,p.z),normal:motionVec(0,1)})
console.log(JSON.stringify(team.map(f=>trialPose(w,f,team,floor))))
"""


def opening(settings):
    files = [combat.ROOT / name for name in (*combat.FILES, "roster.ts")]
    files += [tactics.SOURCE, suits.HERE/"sparring.ts", HERE/"trial.ts"]
    code = "function rule(){}\n" + settings + "\n".join(f.read_text() for f in files) + OPENING
    result = subprocess.run(["node","--input-type=commonjs-typescript","-"],input=code,
                            text=True,stdout=subprocess.PIPE,timeout=10,check=True)
    return json.loads(result.stdout)


def make(out, *, duel=False, district=None, draft=False):
    settings = f"const trialDuel: boolean = {str(duel).lower()}\n"
    poses = opening(settings)
    suits.make(out, fragment=True, draft=draft)
    rules = out / "rules"
    tactics.rules(rules)
    roster.rules(rules)
    row = (out/"combat.fragment").read_text()
    row = roster.place(roster.place(row, poses[0]), poses[1])
    if not duel:
        extra = roster.instance(row, 200, poses[2])
        # The second swordsman has neither a shield model nor a guard collider.
        row += "".join(s+"\n" for s in extra.splitlines() if not s.startswith("317.model "))
    row += tactics.declarations([f[0]["id"] for f in poses[1:]])
    row += "".join(f"value.{key} 0\n" for key in
                   ("contact","attacker","victim","action","damage","blocked"))
    room = suits.STAGE
    if district:
        room = (district/"gate.fragment").read_text().rstrip()+"\n"
        shutil.copytree(district/"gate", out/"gate")
        shutil.copyfile(district/"navigation.ts", rules/"navigation.ts")
        settings += """function trialStage(w:World, actors:readonly CombatActor[]) {
    const positions=actors.map(a=>{
        const s=combatLoad(w,a.id)
        return s.ready ? motionVec(s.x,s.y,s.z) : a.spawn
    })
    return {ground:architectureSlope,obstacles:architectureNearby(positions),step:architectureStep}
}
"""
    else:
        settings += """function trialStage(w:World, actors:readonly CombatActor[]) {
    return {ground:(p:Vec3)=>motionFloor(w,p,.36)}
}
"""
    (rules/"trial.ts").write_text(settings+(HERE/"trial.ts").read_text())
    view = ("1.view 38\n1.position -3.49 1.77 2.14\n1.target 0 .944 .33\n" if duel else
            "1.view 39\n1.position -.48 3.55 6.64\n1.target .56 .93 .6\n")
    (out/"scene.world").write_text(room+row+view+"world.complete\n")
    (out/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevels.complete\n")
    (out/"play.keys").write_text(KEYS)
    cut = "24 1 +cut\n25 1 -cut\n"
    wait = "# Wait for the opposing fighters to move.\n"
    (out/"trial.log").write_text(cut if duel else wait)
    (out/"fork.log").write_text(wait if duel else cut)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--duel", action="store_true", help="shield counter exercise")
    parser.add_argument("--district", type=Path, help="surround the central floor with a built district")
    parser.add_argument("--draft", action="store_true", help="quick 64 px texture tiles")
    make(**vars(parser.parse_args()))
