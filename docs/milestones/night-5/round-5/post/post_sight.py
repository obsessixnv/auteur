"""Check each part against a darkened control with the same physics."""
from random import Random
import shutil
import subprocess as sp


def check(out,rows,yard,seeds,command):
    for folder in ("models","goods","alps"):
        shutil.copytree(yard/folder,out/folder)
    base=[]
    for row in (yard/"yard.world").read_text().splitlines():
        ident=row.partition(".")[0]
        if (row.startswith("world.") and row!="world.complete") or (
                ident.isdigit() and (int(ident)==1 or 400<=int(ident)<8000)):
            base.append(row)
    data=dict(row.split(" ",1) for row in rows)
    cuts=["timeline 1"]
    for i,seed in enumerate(seeds):
        r=Random(seed+1000)
        for j,body in enumerate((4,5)):
            z=float(data[f"{body}.position"].split()[2])
            k=i*2+j
            x=r.uniform(-1.5,1.5)
            y=r.uniform(1.48,2.38)
            eye=z+(-1 if i%2 else 1)*r.uniform(2.42,3.2)
            v=8000+k
            base.extend([f"{v}.view 44",f"{v}.position {x} {y} {eye}",
                         f"{v}.target 0 .76 {z}"])
            cuts.append(f"cut {k} {v}")
    track=out/"stage.timeline"
    track.write_text("\n".join(cuts+["timeline.complete",""]))
    total=2*len(seeds)

    def film(name,mask):
        folder=out/name
        world=folder.with_suffix(".world")
        proof=folder.with_suffix(".hash")
        dark=[f"{i}.colour .02 .02 .02" for i in mask]
        world.write_text("\n".join(base+rows+dark+["world.complete",""]))
        command("film",world,"--timeline",track,"--render","judge","--ticks",str(total-1),
                "--hashes",proof,"--size","640x360","--out",folder)
        if mask and proof.read_bytes()!=(out/"whole.hash").read_bytes():
            raise ValueError(f"{name} tint changed the physics")
        raw=sp.check_output(["ffmpeg","-v","error","-i",folder/"tick_%06d.png","-frames:v",
                            str(total),"-pix_fmt","rgb24","-f","rawvideo","-"],timeout=30)
        step=640*360*3
        if len(raw)!=total*step:
            raise ValueError(f"incomplete {name}")
        return [raw[i:i+step] for i in range(0,len(raw),step)]

    baseline=film("whole",[])
    print("minimum pixels changing by at least 40 levels in one channel at 640x360")
    for name,ids,index,threshold in (("parcel",[4],0,3000),
                                     ("send_left",[2],0,300),("send_right",[3],0,300),
                                     ("catch_left",[5,6,7],1,300),("catch_right",[8,9,71],1,300)):
        control=film(name,ids)
        differences=[]
        for i in range(index,total,2):
            a,b=baseline[i],control[i]
            changed={j//3 for j,(x,y) in enumerate(zip(a,b)) if abs(x-y)>=40}
            differences.append(len(changed))
        print(name,len(differences),"trials, min",min(differences),"required",threshold,flush=True)
        if len(differences)!=len(seeds) or min(differences)<threshold:
            raise ValueError((name,differences))
