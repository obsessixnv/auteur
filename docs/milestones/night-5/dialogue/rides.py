"""Replay the rest of a conversation and steer the cart in real muted windows."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

SET=Path("scenes/look/crossing/dispatch").resolve()
sys.path.insert(0,str(SET))
from trials import BOOK, ROUTES, WORLD, inspect, recording, require

ENG=Path(os.environ.get("ENG","target/debug/eng")).resolve()


def one(root,i):
    end=(*ROUTES,"valley")[i%4]
    trip = ("pasture" if i%8==3 else "fondue") if end=="valley" else end
    driver = "correct" if end!="valley" else ("absent" if i%8==3 else "reversed")
    seed=75071+i
    raw,answers=recording(seed,trip,i,driver)
    release=answers[-1][0]
    start=release-31
    stop=release+280
    p=root/str(seed)
    p.mkdir()
    # Park the pointer outside the panel when no click is due. Keep
    # a real cursor crossing the window from changing these scripted runs.
    park="+pointer_inside +pointer_x=2 +pointer_y=3"
    raw="0 1 "+park+"\n"+raw.replace("-pointer_inside -pointer_x -pointer_y",park)
    (p/"in.log").write_text(raw)
    (p/"test.keys").write_text("# named actions only\n")
    args=[WORLD,"--dialogue",BOOK,"--rules",SET/"rules"]
    cmd=[ENG,"play",*args,"--inputs","in.log","--record","written.log",
         "--trace","play.tsv","--keys","test.keys","--pad","off","--audio","off",
         "--size","640x360","--render","pbr","--strings",SET/"cs.strings",
         "--from",str(start),"--for",str(stop-start)]
    played=sp.check_output(cmd,cwd=p,timeout=180,text=True,stderr=sp.STDOUT)
    expected=sp.check_output([ENG,"run",*args,"--ticks",str(stop),
                              "--inputs","written.log","--trace","replay.tsv",
                              "--hashes","run.txt"],cwd=p,timeout=30,text=True)
    truth=(p/"replay.tsv").read_bytes().splitlines()
    seen=(p/"play.tsv").read_bytes().splitlines()
    require(seen==truth[:1]+truth[1+start:],f"window {seed} diverged")
    result=inspect(p/"replay.tsv",p/"run.txt",expected,answers,trip,end)
    final=result.split()[-1]
    require(f"outcome {end} 0" in played and f"ok tick {stop} hash {final}" in played,played)
    digest=sha256((p/"replay.tsv").read_bytes()).hexdigest()
    print(seed,end,start,stop,result.replace("\t"," "),digest,"pass",flush=True)
    return stop+1,len(seen)-1,digest


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs",type=int,default=1)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir="target") as path,ThreadPoolExecutor(args.jobs) as pool:
        out=list(pool.map(lambda i:one(Path(path),i),range(20)))
        require(len({d for _,_,d in out})==20,"duplicate replay")
        print(len(out),"games",sum(n for n,_,_ in out),"replay rows,",
              sum(m for _,m,_ in out),"window rows reproduced.")
