"""Rehearse 20 director notes in the moving ray-lit view and compare with film."""
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import gallery


def check(ok, *data):
    if not ok:
        raise ValueError(*data)


def run(registered, root):
    registered = registered.resolve()
    root = root.resolve()
    for path in (root,registered):
        check(path.is_relative_to(Path("target").resolve()), "scratch directory required")
    root.mkdir(parents=True,exist_ok=False)
    eng=gallery.ENG.resolve()
    scene=gallery.SCENE.resolve()
    last, samples=gallery.starts()
    check(len(samples)==20 and len(set(t for _,t,_ in samples))==20)
    requests={t:f"Light {seed}" for seed,t,_ in samples}
    script="".join(f"{t} save {label}\n" for t,label in requests.items())
    (root/"observe.txt").write_text(script)
    (root/"none.keys").write_text("# Log input only\n")
    (root/"events.log").write_text("0 1 +pointer_inside +pointer_x=2 +pointer_y=3\n"+
                                   (scene/"arrival.log").read_text())
    # Give this rehearsal its own review store, including the world.
    (root/".git").mkdir()
    shutil.copytree(registered/"set",root/"set")
    world=root/"set/show.world"
    base=[world,"--rules",scene/"rules","--timeline",scene/"show.timeline"]
    def cmd(*args, deadline=180, stdin=None):
        out=sp.run([eng,*args],text=True,cwd=root,timeout=deadline,capture_output=True,input=stdin)
        check(out.returncode==0, args, out.stderr[-900:],out.stdout[-300:])
        return out.stdout

    played=cmd("play",*base,"--inputs","events.log","--for",str(last),"--keys","none.keys",
               "--pad","off","--audio","off","--record","played.log","--trace","play.tsv",
               "--render","rays","--size","1280x720","--rehearse-notes","observe.txt",
               deadline=240)
    check(played.count("note ")==20,played[-200:])
    cmd("run",*base,"--inputs","played.log","--ticks",str(last),"--trace","check.tsv",
        "--hashes","run.hashes")
    check((root/"check.tsv").read_bytes()==(root/"play.tsv").read_bytes(),"window replay")
    # The additional pointer controls appear in the recorded input. The
    # camera, physical state and unpaused simulation are unchanged.
    frames=list(csv.DictReader((root/"check.tsv").read_text().splitlines(),delimiter="\t"))
    film=list(csv.DictReader((registered/"run.tsv").read_text().splitlines(),delimiter="\t"))
    check(len(frames)==len(film)==last+1)
    for view, reference in zip(frames,film,strict=True):
        check(all(view[k]==reference[k] for k in ("hash","view","tick","bodies")),view["tick"])
    notes={}
    for folder in (root/"review"/"notes").iterdir():
        record=json.loads((folder/"note.json").read_text())
        t=record["tick"]
        check(t not in notes and record["text"]==requests[t] and record["rehearsal"] and
              record["mode"]=="rays" and record["hash"]==frames[t]["hash"],t)
        notes[t]=folder.name
        picture=(folder/"picture.png").read_bytes()
        check(picture==gallery.frame(registered/"rays",t).read_bytes(),t,"different camera output")
        check(picture!=gallery.frame(registered/"pbr",t).read_bytes(),t,"raster fallback")
        print(t,record["text"],record["hash"],hashlib.sha256(picture).hexdigest())
    check(set(notes)==set(requests))
    listing=cmd("live",world,"--render","rays",stdin="notes\nquit\n")
    check(all(identifier in listing for identifier in notes.values()),listing[:180])
    check(re.search(rf"ok tick {last} hash "+frames[-1]["hash"],played),played[-160:])
    print("20/20 ray-lit notes match the film and differ from PBR, listed in live")
    print(len(frames),"identical window and replay rows, poses and cameras match the film")


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
