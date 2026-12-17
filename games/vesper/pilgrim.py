"""Vesper Keep's original articulated pilgrim. All art is generated locally."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from workshop import art
import pilgrim_coat as coat
import pilgrim_limbs as limbs
import pilgrim_mask as mask
import pilgrim_paint as dye
import pilgrim_reed as reed
import pilgrim_weave as weave

HERE=Path(__file__).resolve().parent

# Every moving link has a physical pose but no collider. The plates
# attached to those links share their motion without additional commands.
PARTS={
    100:"coat",101:"belt",102:"hood",130:None,131:"vessel",
    140:"tail_l",141:"tail_r",142:"stole_f",143:"stole_b",
    **{150+i:"silk"+str(i) for i in range(len(coat.STREAMERS))}
}
MOUNTS={103:(102,"visage"),104:(100,"mantle"),105:(100,"cowl"),106:(100,"relic")}
for base,s in ((110,"l"),(120,"r")):
    PARTS.update({base:"breeches",base+1:"greave",base+2:"boot_"+s,
                  base+3:"sleeve",base+4:"bracer_"+s,base+5:"hand_"+s})
    MOUNTS[base+6]=(base+3,"scale_"+s)
MASKS={103:"1.2 .88 .55",105:".9 .8 .6",106:"4 2.8 1.8",
       125:"2 1.4 .6",131:"5 3.8 2.5",142:".9 .65 .42",143:".9 .65 .42"}


def geometry():
    mask.face()
    mask.hood()
    coat.body()
    coat.cowl()
    coat.mantle()
    coat.belt()
    coat.shrine()
    coat.tabard(True)
    coat.tabard(False)
    limbs.breeches()
    limbs.greave()
    limbs.sleeve()
    limbs.vessel()
    reed.geometry()
    for side in (-1,1):
        coat.tails(side)
        limbs.boot(side)
        limbs.bracer(side)
        limbs.pauldron(side)
        limbs.gauntlet(side)
    for i in range(len(coat.STREAMERS)):
        coat.streamer(i)


@lru_cache(None)
def generate(directory):
    directory.mkdir(exist_ok=True,parents=True)
    art.MODELS=directory
    dye.paint()
    weave.install()
    geometry()


def pose(initial,yaw):
    """Use the game solver itself for the authored first frame."""
    solve=(HERE/"pilgrim.ts").read_text()
    probe="""
const poses={}, values={};
function body(n){
    const item=poses[n]??={};
    return {place(...v){item.p=v}, turn(...q){item.q=q}};
}
const w={tick:0,body,value(k){return 0},set(k,v){values[k]=v}};
const [x,y,z,a]=%s;
pilgrim(w,{x,y,z},a,0,0,0,0,1,"idle",0,1,1);
console.log(JSON.stringify({poses,values}));
"""%json.dumps([*initial,yaw],allow_nan=False)
    result=subprocess.run(["node","--input-type=commonjs-typescript","-"],
                          input=solve+"\n"+probe,text=True,stdout=subprocess.PIPE,check=True)
    state=json.loads(result.stdout)
    assert set(map(int,state["poses"]))==set(PARTS)
    return state


def fields(lines,initial,yaw):
    state=pose(initial,yaw)
    for key,value in sorted(state["values"].items()):
        assert key.startswith("pil_")
        lines.append(f"value.{key} {value:.10g}")
    for i,name in sorted(PARTS.items()):
        place=state["poses"][str(i)]
        lines.extend([f"{i}.body static",f"{i}.shape ball .01",f"{i}.collision off",
                      f"{i}.position "+art.numbers(place["p"]),
                      f"{i}.rotation "+art.numbers(place["q"])])
        if name:
            lines.append(f"{i}.model models/pil_{name}.gltf")
    for i,(parent,name) in sorted(MOUNTS.items()):
        lines.extend([f"{i}.mount {parent}",f"{i}.model models/pil_{name}.gltf"])
    for i,mask_value in MASKS.items():
        lines.append(f"{i}.emission {mask_value} mask")
    reed.fields(lines)
    lines.extend(["130.colour .96 .39 .11","130.emission 6 3.9 1.8",
                  "130.light 1 .64 .44 1640 1.7","131.light 1 .617 .299 5860 4.65 shadow .106"])


def build(root:Path,lines:list[str],*,initial=(0.,0.,0.),yaw=0.):
    """Append the complete noncolliding display rig and its initial state."""
    art.MODELS=Path(root)/"models"
    generate(art.MODELS.resolve())
    fields(lines,initial,yaw)
