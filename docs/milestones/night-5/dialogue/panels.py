"""An independent check of actual translated pixels, clicks, replay and seeks.

Use from the repository root with eng and ffmpeg on this machine.
The optional --windows pass opens 20 muted windows on the current display.
No screenshots, microphone, controller or remote connection are needed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
import subprocess as sp
import tempfile
import unicodedata

ENG = Path(os.environ.get("ENG","target/debug/eng")).resolve()
SEEDS = range(74131,74151)
W,H = 640,360


def check(ok,*data):
    if not ok:
        raise ValueError(*data)


def generate(folder,seed):
    rng = random.Random(seed)
    folder.mkdir()
    start = rng.randint(1,4)
    slot = rng.randint(1,2)
    pick = start + rng.randint(3,5)
    close = pick + rng.randint(2,5)
    stop = close + 2
    # The scene is static, so any lost or stale text leaves an exact witness.
    (folder/"test.world").write_text(f"""1.body static
1.shape box 1 1 1
1.position 0 {rng.uniform(0.7,1.3):.3f} 0
20.view {rng.randrange(36,61)}
20.position {rng.uniform(-1.5,1.5):.3f} 0 6
20.target 0 0 0
value.route 0
value.signed 0
world.complete
""")
    (folder/"book.dialogue").write_text(f"""dialogue 1
start {start} 1 platform
node platform conductor question
choice north sign route 1
choice east sign route 2
choice south sign route 3
node sign driver confirm
choice accept end signed {seed}
dialogue.complete
""")
    (folder/"book.strings").write_text(f"""conductor Inspector {seed}
question Where shall we go?
north Through the pass
east Call the ferry
south Take me home
driver Engineer
confirm Ready to leave?
accept Depart
""")
    localized = f"""conductor Průvodčí {seed}
question Kam pojedeme dál?
north Přes průsmyk
east Zavolejte přívoz
south Chci jet domů
driver Řidič
confirm Můžeme vyrazit?
accept Teď
"""
    (folder/"cs.strings").write_text(localized)
    (folder/"bare.strings").write_text("".join(
        c for c in unicodedata.normalize("NFD",localized) if not unicodedata.combining(c)))
    (folder/"empty.keys").write_text("# replay recorded actions alone\n")
    actions = ["0 1 +pointer_inside +pointer_x=2 +pointer_y=3"]
    if seed%2:
        key = "down" if slot==1 else "up"
        actions += [f"{start} 1 +{key}",f"{start+1} 1 -{key}",
                    f"{pick} 1 +ok",f"{pick+1} 1 -ok"]
    else:
        x = rng.randint(66,573)
        y = 252 + 28*slot + rng.randint(0,24)
        actions += [f"{start} 1 +pointer_x={x} +pointer_y={y}",
                    f"{pick} 1 +pointer_click",f"{pick+1} 1 -pointer_click"]
    actions += [f"{close} 1 +ok",f"{close+1} 1 -ok"]
    (folder/"raw.log").write_text("\n".join(actions)+"\n")
    return start,slot,pick,close,stop


def run(folder,tag,command,locale,inputs,*args):
    cmd = [ENG,command,"test.world","--dialogue","book.dialogue",
           "--inputs",inputs,"--trace",tag+".tsv",*args]
    if locale:
        cmd.extend(["--strings",locale+".strings"])
    out = sp.run(cmd,cwd=folder,stdout=sp.PIPE,stderr=sp.STDOUT,
                 text=True,timeout=30 if command=="run" else 180)
    check(not out.returncode,folder,cmd,out.stdout[-600:])
    return (folder/(tag+".tsv")).read_bytes().splitlines()


def decoded(path):
    frame=sp.check_output(["ffmpeg","-v","error","-threads","1","-i",path,
                           "-filter_threads","1","-pix_fmt","rgb24","-f","rawvideo","-"],
                          timeout=20)
    check(len(frame)==3*W*H,path,len(frame))
    return frame


def pixels(a,b,x,y,w,h):
    n=0
    for j in range(y,y+h):
        i=(j*W+x)*3
        n+=sum(abs(l-r)>60 for l,r in zip(a[i:i+w*3:3],b[i:i+w*3:3]))
    return n


def one(root,seed,windows):
    folder=root/str(seed)
    start,slot,pick,close,stop = generate(folder,seed)
    full=run(folder,"original","run",None,"raw.log","--ticks",str(stop),"--hashes","run.txt")
    values=list(csv.DictReader([s.decode() for s in full],delimiter="\t"))
    check(len(values)==stop+1,seed,len(values))
    for tick,row in enumerate(values):
        expected="-" if tick<start or tick>close else "platform" if tick<=pick else "sign"
        selected=0 if expected=="-" else slot+1 if start<tick<=pick else 1
        check((row["dialogue"],int(row["selected"]))==(expected,selected),seed,tick,row)
        got=dict(item.split("=") for item in row["values"].split())
        check(int(got["route"])==(slot+1 if tick>pick else 0),seed,tick,got)
        check(int(got["signed"])==(seed if tick>close else 0),seed,tick,got)
    digest=sha256(b"\n".join(full)).hexdigest()
    if windows:
        play=run(folder,"play","play","cs","raw.log","--keys","empty.keys",
                 "--for",str(stop),"--record","written.log","--size","640x360",
                 "--audio","off","--pad","off","--render","pbr")
        replay=run(folder,"replay","run",None,"written.log","--ticks",str(stop),
                   "--hashes","replay.txt")
        check(full==play==replay,seed,"window trace or replay diverged")
        check((folder/"run.txt").read_bytes()==(folder/"replay.txt").read_bytes(),seed)
        check(b"_dialogue_" not in (folder/"written.log").read_bytes(),seed)
        print(seed,slot+1,stop+1,digest,"window + replay pass",flush=True)
        return stop+1,digest

    def film(tag,locale,first,last):
        trace=run(folder,tag,"film",locale,"raw.log","--from",str(first),
                  "--ticks",str(last-first),"--size",f"{W}x{H}","--out",tag,
                  "--render","judge")
        check(trace==full[:1]+full[first+1:last+2],seed,tag,"trace")
        return {t:folder/tag/f"tick_{t:06}.png" for t in range(first,last+1)}

    en=film("en",None,0,stop)
    cs=film("cs","cs",0,stop)
    bare=film("bare","bare",start,start)
    seek=film("seek","cs",start+1,stop)
    for t,png in seek.items():
        check(png.read_bytes()==cs[t].read_bytes(),seed,t,"seek")
    initial=en[0].read_bytes()
    for t in range(stop+1):
        a,b=en[t].read_bytes(),cs[t].read_bytes()
        if start<=t<=close:
            check(a!=initial and b!=initial and a!=b,seed,t,"missing translated panel")
        else:
            check(a==b==initial,seed,t,"ink outside the turn")
    # Compare speaker, question and every answer independently. Removing
    # only diacritics should also change each patch. Colours alone cannot pass.
    a,b,c = (decoded(v[start]) for v in [en,cs,bare])
    boxes=[(96,186,225,26),(76,218,480,26)]+[(96,252+i*28,470,25) for i in range(3)]
    changed=[pixels(a,b,*box) for box in boxes]
    accents=[pixels(b,c,*box) for box in boxes]
    check(min(changed)>100 and min(accents)>=5,seed,changed,accents)
    focused=decoded(cs[start+1])
    for i in range(3):
        at=(W*(252+28*i+12)+553)*3
        check((b[at]>190)==(i==0) and (focused[at]>190)==(i==slot),seed,"focus",i)
    print(seed,slot+1,stop+1,digest,"letters",changed,"accent",accents,
          "seek",len(seek),"pass",flush=True)
    return stop+1,digest


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--windows",action="store_true")
    p.add_argument("--jobs",type=int,default=1)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir="target") as path,ThreadPoolExecutor(args.jobs) as pool:
        out=list(pool.map(lambda seed:one(Path(path),seed,args.windows),SEEDS))
        check(len({d for _,d in out})==len(SEEDS),"not distinct")
        print(len(out),"of",len(SEEDS),"held.",sum(n for n,_ in out),"state rows.")
