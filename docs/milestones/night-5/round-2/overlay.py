"""A wall cannot cover dialogue or paused notes, at any of these camera positions."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import subprocess as sp

ENG = Path(os.environ.get("ENG","target/debug/eng")).resolve()
DISTANCES = [0,1,2,4,8,16,32,64,100,128,250,300,512,600,1000,1500,2000,
             3100,4500,5100,8000,9216,10000,15000,19500]


def check(test, *facts):
    if not test:
        raise ValueError(*facts)


def setup(root):
    (root/".git").mkdir(parents=True)
    wall = """1.body static
1.shape box 1 1 1
1.position 0 0 -0.5
1.colour .7 .14 .04
value.route 0
"""
    # Keep the critic's positions, distances and lenses. Hold one view
    # a second time for the last click in the closest group.
    views = []
    for seed in range(70000,70020):
        r = random.Random(seed)
        x, y = r.uniform(-.08,.08), r.uniform(-.08,.08)
        z = r.uniform(.1004,.1025)
        fov = r.randrange(34,54)
        views += [(x,y,z,0,fov), (x,y,z+.01,0,fov)]
    views += [(x,2,x+4,x,40) for x in DISTANCES]
    views.append(views[38])
    timeline = "timeline 1\n"
    for t,(x,y,z,target,fov) in enumerate(views):
        j=20+t
        wall+=f"{j}.view {fov}\n{j}.position {x} {y} {z}\n{j}.target {x} {y} {target}\n"
        timeline+=f"cut {t} {j}\n"
    click = len(views)-1
    files = {
        "game.world":wall+"world.complete\n",
        "shot.timeline":timeline+"timeline.complete\n",
        "shot.strings":"ignored Unused\n",
        "ride.dialogue":"dialogue 1\nstart 0 1 turn\nnode turn clerk question\n"
                        "choice a end route 1\nchoice b end route 2\ndialogue.complete\n",
        "ride.strings":"clerk Inspector\nquestion Which way?\na Summit\nb Valley\n",
        "click.log":"0 1 +pointer_inside +pointer_x=2 +pointer_y=3\n"
                    f"{click} 1 +pointer_x=120 +pointer_y=321 +pointer_click\n",
        "keys.txt":"# recording only\n",
        "notes.txt":"".join(f"{i} save A\n" for i in range(len(views))),
    }
    for name, value in files.items():
        (root/name).write_text(value)
    return len(views)


def pixels(folder,n):
    # Both hit rows and their caption lie within this opaque plate.
    w,h=508,82
    data = sp.check_output(["ffmpeg","-v","error","-i",folder/"tick_%06d.png",
                            "-frames:v",str(n),"-vf",f"crop={w}:{h}:66:252",
                            "-pix_fmt","rgb24","-f","rawvideo","-"],timeout=30)
    size=w*h*3
    check(len(data)==size*n,folder,len(data))
    return [data[i:i+size] for i in range(0,len(data),size)]


def probe(root,mode,n):
    def command(*args):
        p = sp.run([ENG,*args],cwd=root,text=True,capture_output=True,timeout=180)
        check(p.returncode==0,(args,p.stderr[-640:]))
        return p.stdout
    args = ["game.world","--render",mode,"--timeline","shot.timeline","--inputs","click.log"]
    for book in (False,True):
        name=mode+("-story" if book else "-empty")
        if book:
            args += ["--dialogue","ride.dialogue"]
        command("film",*args,"--ticks",str(n),"--trace",name+".tsv","--hashes",name+".hashes","--out",name)
    rows = (root/(name+".tsv")).read_bytes()
    turns = list(csv.DictReader(rows.decode().splitlines(),delimiter="\t"))
    check(len(turns)==n+1 and all(r["dialogue"]=="turn" for r in turns[:-1])
          and turns[-1]["dialogue"]=="-" and "route=2" in turns[-1]["values"],mode,"branch")
    picture = lambda t: (root/name/f"tick_{t:06d}.png").read_bytes()
    on,off = pixels(root/name,n),pixels(root/(mode+"-empty"),n)
    check(on[0].count(0)<len(on[0])*.8 and len(set(on[0]))>=8,"missing ink")
    # Require at least 8,000 large colour changes and real contrasting ink.
    changed = [sum(abs(a-b)>=40 for a,b in zip(i,j,strict=True)) for i,j in zip(on,off,strict=True)]
    check(min(changed)>=24000 and max(on[0])-min(on[0])>160,mode,min(changed))
    check(len(set(on))==1,mode,"a visible panel changed with the camera",len(set(on)))
    print(mode, "20 walls, 20 controls, 25 distances, repeated near click",
          "min changed channels",min(changed),"same 508x82 crop",sha256(on[0]).hexdigest(),flush=True)
    command("run",args[0],*args[3:],"--ticks",str(n),"--trace",mode+".tsv","--hashes",mode+".hashes")
    check(rows==(root/(mode+".tsv")).read_bytes() and
          (root/(mode+".hashes")).read_bytes()==(root/(name+".hashes")).read_bytes(),mode,"trace")
    editor=mode+"-editor"
    output=command("play",*args,"--for",str(n),"--trace",editor+".tsv","--keys","keys.txt",
                   "--pad","off","--audio","off","--rehearse-notes","notes.txt","--note-frames",editor)
    check(rows==(root/(editor+".tsv")).read_bytes(),mode,"paused trace")
    check(len(list((root/editor).glob("*.png")))==3*n,mode,"editor count")
    ids=[line.split()[1] for line in output.splitlines() if line.startswith("note ")]
    check(len(set(ids))==len(ids)==n,mode,len(ids))
    crop=pixels_with_draft(root/editor,n)
    for i,key in enumerate(ids):
        note=root/"review/notes"/key
        meta=json.loads((note/"note.json").read_text())
        check((meta["mode"],meta["tick"],meta["view"],meta["text"])==(mode,i,i+20,"A"),key)
        a,b,c = [(root/editor/f"frame_{j:06}.png").read_bytes() for j in range(3*i,3*i+3)]
        check(len({a,b,c})==3 and c==picture(i)==(note/"picture.png").read_bytes(),mode,i,key)
    print(mode,len(ids),"edits change the draft, original image and simulation restored, choice 2",
          "draft crop",sha256(crop).hexdigest(),flush=True)
    return rows


def pixels_with_draft(folder,n):
    size=512*110*3
    data = sp.check_output(["ffmpeg","-v","error","-i",folder/"frame_%06d.png",
                            "-vf","select=eq(mod(n\\,3)\\,1),crop=512:110:64:226","-fps_mode","passthrough",
                            "-pix_fmt","rgb24","-f","rawvideo","-"], timeout=30)
    check(len(data)==n*size and data==data[:size]*n,"moving editor",folder)
    return data[:size]


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    root=args.out.resolve()
    check(root.is_relative_to(Path("target").resolve()),"use fresh output under target")
    count=setup(root)
    check(probe(root,"judge",count)==probe(root,"pbr",count),"lighting changed the result")
    print("Both modes matched headless play, dialogue click, 132 captures, 396 paused frames.")
