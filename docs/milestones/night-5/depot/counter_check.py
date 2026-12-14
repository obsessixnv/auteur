"""Audit the prop kit and all 600 isolated close-ups against an empty counter."""
import csv
import json
from hashlib import sha256
from pathlib import Path
import struct
import subprocess as sp
import sys
from random import Random

SCENE = Path("scenes/look/depot")
sys.path.insert(0,str(SCENE))
from solids import Prop, FINISH
from join import join


def demand(ok,reason):
    if not ok:
        raise ValueError(reason)


def table(file):
    with file.open() as stream:
        return list(csv.DictReader(stream,delimiter="\t"))


def geometry(folder,name):
    asset = folder/(name+".gltf")
    model = json.loads(asset.read_text())
    first = model["meshes"][0]["primitives"][0]
    accessor = model["accessors"][first["attributes"]["POSITION"]]
    view = model["bufferViews"][accessor["bufferView"]]
    data = asset.with_suffix(".bin").read_bytes()
    start = view["byteOffset"]
    positions = struct.iter_unpack("<fff",data[start:start+view["byteLength"]])
    lo = accessor["min"]
    size = [x-y for x,y in zip(accessor["max"],lo)]
    # Ignore world location, individual axis scales, ordering and UV/colour changes.
    shape = {tuple(round((x-y)/z,4) for x,y,z in zip(point,lo,size)) for point in positions}
    return sha256(str(sorted(shape)).encode()).hexdigest()


def separated():
    for seed in range(56321,56351):
        rng = Random(seed)
        size = rng.uniform(.21,.32)
        r = rng.uniform(.01,.04)
        for suspended in (True,False):
            p = Prop()
            p.box("blue",(0,0,0),(size,size,size),.004)
            y = size/2 + r*(1.09 if suspended else .33)
            p.rod("gold",(-size/3,y,0),(size/3,y,0),r,n=rng.randint(9,24))
            try:
                join(p)
            except ValueError as ex:
                demand(suspended and "unjoined" in str(ex),(seed,ex))
            else:
                demand(not suspended,(seed,"floating grip accepted"))
    print("handles 30 joined, 30 suspended rejected")


def differences(where):
    # Compare every picture in order. Count pixels whose average absolute
    # channel error exceeds 8/255. The shadows belong to the changed image.
    cmd = ["ffmpeg","-v","error","-nostdin"]
    for clip in ("test","test-empty"):
        folder = where/clip
        demand(sorted(folder.glob("tick_*.png"))==[
            folder/f"tick_{i:06}.png" for i in range(600)],f"frame gap in {clip}")
        cmd.extend(["-threads","3","-i",folder/"tick_%06d.png"])
    cmd.extend(["-filter_complex_threads","3","-filter_complex",
                "[0:v]format=gbrp[a];[1:v]format=gbrp[b];"
                "[a][b]blend=all_mode=difference,scale=320:180:flags=area,"
                "format=rgb24,geq=r='if(gt(r(X,Y)+g(X,Y)+b(X,Y),24),255,0)':g=0:b=0,"
                "format=gbrp,extractplanes=r","-f","rawvideo","-"])
    data = sp.run(cmd,check=True,stdout=sp.PIPE,timeout=150).stdout
    area = 320*180
    demand(len(data)==600*area,"short comparison")
    return [100*data.count(255,i,i+area)/area for i in range(0,len(data),area)]


def check(root,where,film):
    separated()
    kit = table(root/"manifest.tsv")
    items = [r for r in kit if r["family"]!="sample"]
    demand(len(items)==30,"missing object")
    demand(len({geometry(root/"models",r["slug"]) for r in items})==30,"repeated silhouette")
    demand({r["surfaces"] for r in kit if r["family"]=="sample"}==set(FINISH),"sample coverage")
    print("30 different normalised meshes and six material samples")
    print("triangles",sum(int(r["triangles"]) for r in items))
    shots = table(root/"test-shots.tsv")
    demand(len(shots)==len({r["seed"] for r in shots})==600,"duplicate seed or missing cut")
    views = {k:v for k,v in (l.split(" ",1) for l in (root/"test.world").read_text().splitlines()
                             if ".position " in l or ".target " in l or ".view " in l)}
    marks = table(where/"look/frames.tsv")
    empty = table(where/"empty-look/frames.tsv")
    movie = table(film/"frames.tsv")
    demand(len(marks)==len(empty)==600 and len(movie)==1800,"incorrect film durations")
    changed = differences(where)
    faults = []
    with (where/"coverage.tsv").open("w") as out:
        print("name\tviews\tmin_changed_percent\tmean_test_score\tempty_score\tmean_film_score",file=out)
        for i,row in enumerate(items):
            name = row["slug"]
            inds = [n for n,s in enumerate(shots) if s["name"]==name]
            distinct = {tuple(views[shots[j]["view"]+"."+k] for k in ("position","target","view"))
                        for j in inds}
            demand(len(inds)==len(distinct)==20,"repeated perspective "+name)
            show = range(i*60,i*60+60)
            mean = lambda data,idx: sum(float(data[j]["total"]) for j in idx)/len(idx)
            visibility = min(changed[j] for j in inds)
            scores = mean(marks,inds),mean(empty,inds),mean(movie,show)
            print(name,len(inds),f"{visibility:.4f}",*[f"{v:.4f}" for v in scores],sep="\t",file=out)
            if visibility<2 or min(scores[0],scores[2])<60:
                faults.append(name)
    print("min changed percent",round(min(changed),4),"over",len(changed),"comparisons")
    print("held",len(items)-len(faults),"of",len(items),"misses",faults)
    demand(not faults,"check the failed shots")
    values = sorted(float(r["total"]) for r in movie)
    score = sum(values)/1800*.8+sum(values[:90])/90*.2
    print("measured film score",round(score,2))
    demand(score>=70,"outside the proposal")


if __name__=="__main__":
    check(*map(Path,sys.argv[1:]))
