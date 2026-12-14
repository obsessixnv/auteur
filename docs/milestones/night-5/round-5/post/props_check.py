"""Check dimensions, support after a drop and texture visibility across 20 starts."""
from argparse import ArgumentParser
import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from math import cos, sin
import os
from pathlib import Path
from random import Random
import struct
import subprocess as sp
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[5]/"scenes/last-post"))
import dispatch
import props

ENG = Path(os.environ.get("ENG","target/release/eng")).resolve()
SEEDS = range(51071,51091)
TICKS = 180
PROBE = """rule("weigh", w => {
    const box = w.body(4)!;
    const support = w.value("left");
    const still = Math.hypot(box.velocity.x,box.velocity.y,box.velocity.z) < .02;
    const both = w.touching(4,support) && w.touching(4,w.value("right"));
    const ok = still && both && Math.abs(box.position.y-w.value("seat"))<.003;
    const count = ok ? w.value("rest")+1 : 0;
    w.set("rest",count);
    if(w.tick===w.value("end"))w.report(count>=60?"won":"lost",count);
});"""


def verify(yes, detail):
    if not yes:
        raise ValueError(detail)


def dimensions(path, size):
    gltf=json.loads(path.read_text())
    data=base64.b64decode(gltf["buffers"][0]["uri"].split(",")[1])
    def values(index,fmt):
        attr=gltf["accessors"][index]
        view=gltf["bufferViews"][attr["bufferView"]]
        values=list(struct.iter_unpack(fmt,data[view["byteOffset"]:][:view["byteLength"]]))
        verify(len(values)==attr["count"],(path,index))
        return values
    primitive=gltf["meshes"][0]["primitives"][0]
    points=values(primitive["attributes"]["POSITION"],"<fff")
    normals=values(primitive["attributes"]["NORMAL"],"<fff")
    verify(len(points)==len(normals) and
           all(abs(sum(v*v for v in n)-1)<1e-5 for n in normals),path)
    indices=values(primitive["indices"],"<H")
    edges=Counter()
    for i in range(0,len(indices),3):
        triangle=[points[k] for (k,) in indices[i:i+3]]
        verify(len(set(triangle))==3,path)
        edges.update(zip(triangle,triangle[1:]+triangle[:1]))
    # Weld the UV seams. Every directed edge must have a unique opposite.
    verify(all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()),path)
    error=max(abs(side*extent/2-edge)
              for axis,extent in zip(zip(*points),size,strict=True)
              for side,edge in ((1,max(axis)),(-1,min(axis))))
    verify(error<1e-6,(path,error))
    verify(len(gltf["images"])==3,path)
    return error,len(indices)//3


def prepare(out):
    start,travel=dispatch.START,dispatch.TRAVEL
    rows=props.build(out,start,travel)+props.receiver(start,travel)
    files={p.name:p.read_bytes() for p in (out/"post").iterdir()}
    rebuilt=props.build(out/"second",start,travel)+props.receiver(start,travel)
    copies={p.name:p.read_bytes() for p in (out/"second/post").iterdir()}
    verify(len(files)==25 and rows==rebuilt and files==copies,"rebuild differs")
    fields=dict(row.split(" ",1) for row in rows)
    checks={}
    for i,name in props.PARTS.items():
        path=fields[f"{i}.model"]
        size=tuple(map(float,fields[f"{i}.shape"].split()[1:]))
        checks[name]=dimensions(out/path,size)
    verify(len(checks)==5 and fields["4.mass"]=="20","missing mesh or mass")
    errs,triangles=zip(*checks.values())
    print("25/25 files rebuilt. Five textured meshes,", sum(triangles),
          "triangles, maximum face error", max(errs), "metres",flush=True)
    (out/"rules").mkdir()
    (out/"rules/weigh.ts").write_text(PROBE+"\n")
    return rows


def command(*args):
    proc=sp.run([ENG,*args],text=True,capture_output=True,timeout=120)
    verify(proc.returncode==0,(args,proc.stderr[-1024:]))
    return proc.stdout


def drop(out,rows,seed):
    rng=Random(seed)
    x=rng.uniform(-.027,.027)
    drift=rng.uniform(-.024,.024)
    height=rng.uniform(.035,.18)
    yaw=rng.uniform(-.087,.087)
    source=dict(row.split(" ",1) for row in rows)
    rest=float(source["4.position"].split()[1])
    prefix=["world.contacts fresh","world.impacts loose","world.substeps 48","world.gravity 0 -9.81 0",
            "1.body static","1.shape box 20 .214 15","1.position 0 -.107 -.5",
            "90.view 45","90.position 0 2 6","90.target 0 1 0",
            "value.rest 0",f"value.seat {rest}",f"value.end {TICKS-1}",
            f"4.rotation 0 {sin(yaw/2)} 0 {cos(yaw/2)}"]
    result=[]
    for left,right in ((2,3),(5,8)):
        centre=float(source[f"{left}.position"].split()[2])
        support=[f"value.left {left}",f"value.right {right}"]
        def run(mode):
            root=out/f"{seed}-{left}-{mode}"
            scene=root.with_suffix(".world")
            proof=root.with_suffix(".hash")
            z=centre+drift+(.88 if mode=="miss" else 0)
            take=[s for s in rows if not s.startswith("4.position ")
                  and not (mode=="plain" and ".model " in s)]
            take.extend([f"4.position {x} {rest+height} {z}","world.complete"])
            scene.write_text("\n".join(prefix+support+take)+"\n")
            levels=root.with_suffix(".levels")
            levels.write_text(f"levels 1\nlevel freight {scene.name}\nlevels.complete\n")
            text=command("run",scene,"--rules",out/"rules","--levels",levels,
                         "--ticks",str(TICKS),"--hashes",proof)
            outcome=next((s.split() for s in text.splitlines() if s.startswith("outcome ")),None)
            verify(outcome is not None, (root,"missing outcome",text))
            verify(outcome[1]==("lost" if mode=="miss" else "won"),(root,outcome))
            states=proof.read_bytes()
            verify(len(states.splitlines())==TICKS+1,root)
            return states,int(outcome[2])
        loaded=run("loaded")
        verify(loaded==run("plain"),(seed,left,"physics changed"))
        verify(run("miss")[1]==0,(seed,left,"phantom support"))
        result.append(loaded[1])
    return seed,*result


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--yard",type=Path,required=True)
    parser.add_argument("--jobs",type=int,default=1)
    args=parser.parse_args()
    out=args.out.resolve()
    if not out.is_relative_to(Path("target").resolve()) or out.exists():
        parser.error("choose a fresh output folder inside target")
    out.mkdir(parents=True)
    rows=prepare(out)
    print("seed consecutive_slow_ticks_at_both_senders consecutive_slow_ticks_at_both_receivers")
    with ThreadPoolExecutor(args.jobs) as pool:
        for record in pool.map(lambda seed:drop(out,rows,seed),SEEDS):
            print(*record,flush=True)
    print("40 drops, 40 misses,",len(SEEDS)*2*(TICKS+1),"states identical without models")
    from post_sight import check
    check(out,rows,args.yard,SEEDS,command)


if __name__=="__main__":
    main()
