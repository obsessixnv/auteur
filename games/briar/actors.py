"""Generate initial poses by running the same TypeScript poses as the player."""

from pathlib import Path
import json
import subprocess

from authoring import combat

HERE = Path(__file__).parent
GRAFTER = dict(kind="grafter", base=100, at=(0, 0, 19.052), yaw=0.0)


def performance():
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted((HERE/"duel").glob("[0-9]*.ts")))


def poses(cast):
    source = "\n".join((combat.ROOT/f).read_text(encoding="utf-8") for f in combat.FILES)
    source += "\n" + performance() + "\nconst cast = " + json.dumps(cast)
    source += """
const w = {tick: 0, value: () => 0, set() {}, body: () => undefined}
const rows = cast.map(({kind,base,at,yaw}) => {
    const actor = briarActor(kind,base,motionVec(...at),yaw)
    const f = combatView(actor,combatSpawn(actor),true)
    const ground = p => ({point: motionVec(p.x,at[1],p.z), normal: motionVec(0,1,0)})
    return briarPose(w, f, kind, ground)
})
process.stdout.write(JSON.stringify(rows))
"""
    data = subprocess.run(["node", "--input-type=commonjs-typescript", "-"], input=source, text=True,
                          capture_output=True, timeout=20)
    if data.returncode:
        raise ValueError(f"Unable to pose this cast\n{data.stderr}")
    return json.loads(data.stdout)


def rig(cast, *, equipped=True, fields=True):
    import atelier
    keys = [actor["base"] for actor in cast]
    if any(first + 100 > second for first, second in zip(sorted(keys), sorted(keys)[1:])):
        raise ValueError("Each actor needs a hundred reserved IDs")
    out = [combat.declarations(keys)] if fields else []
    for actor, joints in zip(cast, poses(cast), strict=True):
        base, kind = actor["base"], actor["kind"]
        if kind == "grafter":
            out.append(f"value.bearing{base} 0\n")
        if [p["id"] for p in joints] != list(range(base, base+18)):
            raise ValueError(f"Unexpected skeleton on {kind} {base}")
        for p in joints:
            owner = p["id"]
            pos = " ".join(f"{p['position'][axis]:.10g}" for axis in "xyz")
            rot = " ".join(f"{p['rotation'][axis]:.10g}" for axis in "xyzw")
            out.append(f"{owner}.body static\n{owner}.shape ball .007\n{owner}.collision off\n"
                       f"{owner}.position {pos}\n{owner}.rotation {rot}\n")
        if equipped:
            out.extend((atelier.equip(actor.get("wardrobe",kind), base), atelier.cloth(kind, base, joints)))
    return "".join(out)
