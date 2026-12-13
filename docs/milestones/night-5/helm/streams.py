"""Independently drive one CLI process per steering stream, using decimal text."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess as sp
import sys

sys.path.insert(0,"scenes/body")
import rack

BODY = Path("scenes/body/helm")
ENG = Path(os.environ.get("ENG","target/debug/eng"))
ROOT = Path(os.environ.get("HELM_RUN","target/helm-replay"))
FIRST = 50101
LAST = 18000


def inputs(seed, end=LAST, analog=False, directed=False):
    state = seed

    def draw(n):
        nonlocal state
        state = (1664525*state+1013904223) % 2**32
        return (state >> 8) % n

    origin = [draw(16001)-8000 for _ in range(4)]
    if directed:
        lines = []
        t = 0
        for i,actions in enumerate(["forward","forward slow","left" if seed%2 else "right","forward","back"]):
            n = 300 if i<2 else 240+draw(36 if i==2 else 60)
            lines.append(f"{t} 1 +"+" +".join(actions.split()))
            t += n
            lines.append(f"{t} 1 -"+" -".join(actions.split()))
            t += 180+draw(36)
        return origin,"\n".join(lines)+"\n",t
    before = {}
    t = 0
    lines = []
    while t < end:
        n = 1+draw(179)
        f = (0,1,-1,1,-1)[draw(5)]
        r = (0,1,-1,0,0)[draw(5)]
        slow = draw(3) == 0
        now = {}
        if slow:
            now["slow"] = 1
        if analog:
            if f:
                now["throttle"] = -f*(1+draw(1000))
            if r:
                now["steer"] = -r*(1+draw(1000))
        else:
            if f:
                now["forward" if f>0 else "back"] = 1
            if r:
                now["left" if r>0 else "right"] = 1
        changes = ["-"+a for a in sorted(set(before)-set(now))]
        for name,value in sorted(now.items()):
            if value != before.get(name):
                changes.append(f"+{name}" if value==1 else f"+{name}={value}")
        if changes:
            lines.append(f"{t} 1 "+" ".join(changes))
        before = now
        t += n
    return origin,"\n".join(lines)+"\n",end


def place(origin):
    x,z,fx,fz = (Decimal(v)/1000 for v in origin)
    lines = []
    moved = values = 0
    for line in (BODY/"game.world").read_text().splitlines():
        if not line.strip():
            lines.append(line)
            continue
        key,*data = line.split()
        if re.fullmatch(r"(?:1[012]|[23][0-4])\.position",key):
            line = f"{key} {x+Decimal(data[0])} {data[1]} {z+Decimal(data[2])}"
            moved += 1
        elif key=="1.position":
            line = f"{key} {fx} {data[1]} {fz}"
        elif re.fullmatch(r"value\.p1_[xz][0-9]+",key):
            line = f"{key} {x if key[9]=='x' else z}"
            values += 1
        lines.append(line)
    if moved!=13 or values!=22:
        raise ValueError(f"moved {moved} parts and {values} footstep coordinates")
    return "\n".join(lines)+"\n"


def files(seed, n, analog=False, directed=False):
    folder = ROOT/str(seed)
    folder.mkdir(exist_ok=True,parents=True)
    origin,log,last = inputs(seed,n,analog,directed)
    (folder/"game.world").write_text(place(origin))
    (folder/"game.director").write_bytes((BODY/"game.director").read_bytes())
    (folder/"play.log").write_text(log)
    return folder,last


def common(path):
    return [path/"game.world","--rules",BODY/"rules","--inputs",path/"play.log"]


def preview(seed,n,analog):
    if n > 6000 or n%6:
        raise ValueError("use a short window divisible by six")
    folder,_=files(seed,n,analog)
    result=sp.run([ENG,"live",*common(folder)],input="step 6\nbody 10\nbody 12\n"*(n//6)+"quit\n",
                  capture_output=True,text=True,timeout=120)
    if result.returncode:
        raise RuntimeError(result.stderr[:1200])
    (folder/"sample.txt").write_text(result.stdout)
    pos,rot=[],[]
    for line in result.stdout.splitlines():
        if line.startswith("position "):
            pos.append(json.loads(line[9:]))
        if line.startswith("rotation "):
            rot.append(json.loads(line[9:]))
    if len(pos)!=len(rot) or len(pos)!=n//3:
        raise ValueError("incomplete preview")
    low=min(p[1] for p in pos[::2])
    up=min(1-2*(a*a+c*c) for a,b,c,d in rot[::2])
    first=next((6*(1+i) for i,(p,(a,b,c,d)) in enumerate(zip(pos[::2],rot[::2]))
                if p[1]<=1 or 1-2*(a*a+c*c)<=.8),0)
    return f"{seed} first {first} low {low:.4f} up {up:.4f} end {pos[-1]}"


def replay(seed,n,analog,directed=False):
    folder,n=files(seed,n,analog,directed)
    trace=folder/"trace.txt"
    trace.unlink(missing_ok=True)
    sp.run([ENG,"run",*common(folder),"--ticks",str(n),"--hashes",trace],check=True,timeout=300)
    content=trace.read_text()
    rows=content.splitlines()
    if len(rows)!=n+1:
        raise ValueError("incomplete trace")
    return f"{seed} hash {rows[-1].split()[1]} trace {rack.digest(rows)} sha256 {hashlib.sha256(content.encode()).hexdigest()}"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs",type=int,default=6)
    parser.add_argument("--first",type=int,default=FIRST)
    parser.add_argument("--cases",type=int,default=20)
    parser.add_argument("--preview",type=int)
    parser.add_argument("--analog",action="store_true")
    parser.add_argument("--directed",action="store_true")
    args=parser.parse_args()
    def task(seed):
        if args.preview:
            return preview(seed,args.preview,args.analog)
        return replay(seed,LAST,args.analog,args.directed)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for record in pool.map(task,range(args.first,args.first+args.cases)):
            print(record,flush=True)


if __name__=="__main__":
    main()
