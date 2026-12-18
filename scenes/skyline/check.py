"""Native matched views of a finished district or mountain observatory, off screen."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from authoring import skyline
from authoring.art_direction.buffer import decode
from authoring.project import ENGINE, Project, destination, digest, read, require, require_engine


def _xyz(p):
    return dict(zip("xyz",p,strict=True))


def _views(text, port, sun):
    records = {key: tail for line in text.splitlines() if line.strip()
               for key,*tail in [line.split()]}

    def authored(view):
        return [list(map(float,records[f"{view}.position"])),list(map(float,records[f"{view}.target"])),
                float(records[f"{view}.view"][0])]

    if port:
        eye = [.41,1.9,-1.72]
        aim = [x+12*d for x,d in zip(eye,sun)]
        aim[1] -= 2.44
        return dict(approach=authored(18), gallery=authored(22), rose=authored(20),
                    moon=[eye,aim,54], quay=[[7.996,7.387,5.1],[-5.124,10.48,7.6],53],
                    bridge=[[-28.416,19.54,16.618],[-57.276,17.95,33.2],63])
    return dict(mechanism=authored(1), balcony=authored(3), orbit=authored(5),
                causeway=authored(6), ravine=[[.6,1.854,5],[9.78,4.114,13.269],62],
                snow=[[.718,1.714,3.8],[-1.42,3.481,10.05],58])


def _script(views):
    records = [dict(eye=_xyz(eye),target=_xyz(aim),fov=fov) for eye,aim,fov in views.values()]
    return "const views = "+json.dumps(records)+"\n"+"""rule("plates",w => {
    const frame = views[w.tick % views.length]
    w.view(1)!.look(frame.eye,frame.target,frame.fov)
})
"""


def _observation(out, tick, protected, added):
    def picture(case):
        samples = decode((out/case/f"tick_{tick:06d}.survey").read_bytes())
        return samples,[int(samples.owners[k]["id"] or 0) for k in samples.slots]

    before,left = picture("before")
    after,right = picture("after")
    for field in ("eye","target","fov","step","width","height","tick"):
        require(before.header[field] == after.header[field], f"Changed {field} at {tick}")
    old = sum(a in protected for a in left)
    lost = sum(a in protected and a!=b for a,b in zip(left,right,strict=True))
    changed = sum(abs(a-b)>=8 for a,b in zip(before.luma,after.luma,strict=True))
    return dict(camera=after.header, total=len(left), changed=changed,
                visible=sum(b in added for b in right), sky=right.count(0),
                protected=old, missing=lost)


def inspect(source, out, *, jobs=1, draft=False):
    """Both worlds share the original host files, lights, timing and lens sequence."""
    require_engine(ENGINE)
    original = read(source/"report.json")
    host = original["name"]
    require(host in ("gate","observatory") and not original["blockout"], "Use a finished host")
    port = host == "gate"
    place = "port" if port else "alpine"
    world = (source/"scene.world").read_text(encoding="utf-8")
    require("world.irradiance" not in world, "Use an isolated host without a cached light field")
    payload = out/"payload"
    result = skyline.build(payload, source=world, place=place, jobs=jobs, draft=draft)
    stage = out/"stage"
    shutil.copytree(source/host,stage/host)
    shutil.copytree(payload/"skyline",stage/"skyline")
    merged = skyline.merge(world,payload/"skyline.fragment")
    views = _views(world,port,result["sky"]["sun"])
    ticks = ",".join(str(i) for i in range(1,len(views)+1))
    plates = out/"rules"
    plates.mkdir()
    (plates/"views.ts").write_text(_script(views),encoding="utf-8")
    for name,file,text in (("before","original.world",world),("after","scene.world",merged)):
        scene = stage/file
        scene.write_text(text,encoding="utf-8")
        subprocess.run([ENGINE,"survey",scene,"--rules",plates,"--view","1","--pictures",ticks,
                        "--out",out/name,"--size","1280x720","--step","5","--render","pbr"],
                       env=Project.environment(),check=True,timeout=120)
    subject = "fronton" if port else "armillary"
    protected = {m["id"] for m in original["models"] if m["assembly"] == subject}
    added = {m["id"] for m in result["models"]}
    pictures = {key:_observation(out,i,protected,added) for i,key in enumerate(views,1)}
    checks = dict(geometry=0<result["triangles"]<=60000, batches=0<len(added)<=24,
                  bytes=result["bytes"]<=16*1024*1024,
                  lens=all(p["changed"]>=p["total"]*.01 for p in pictures.values()),
                  landscape=max(p["visible"] for p in pictures.values())>=500,
                  sky=max(p["sky"] for p in pictures.values())>=500,
                  subject=sum(p["protected"] for p in pictures.values())>=500,
                  occlusion=all(p["missing"]==0 for p in pictures.values()))
    evidence = dict(place=place,engine=digest(ENGINE),source=digest(stage/"original.world"),
                    scene=digest(stage/"scene.world"),triangles=result["triangles"],
                    batches=len(added),subject=subject,checks=checks,pictures=pictures)
    (out/"inspection.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print(f"{place}  {len(views)} pairs  {result['triangles']} triangles  {len(added)} batches")
    return [key for key,passed in checks.items() if not passed]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path,help="finished district or observatory build")
    p.add_argument("out",type=Path)
    p.add_argument("--jobs",type=int,default=1)
    p.add_argument("--draft",action="store_true",help="lower resolution panorama")
    args = p.parse_args()
    with destination(args.out) as folder:
        errors = inspect(args.source,folder,jobs=args.jobs,draft=args.draft)
    if errors:
        raise SystemExit(f"Review {args.out/'inspection.json'} for {', '.join(errors)}")
