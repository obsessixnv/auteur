"""Check the camera trace and sampled poses of the entire carriage for every seed."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from math import asin, cos, dist, floor, hypot, radians, sin, tan
from pathlib import Path
import struct
import subprocess as sp
import tempfile

from variants import SEEDS, inputs
from workshop import HERE, IDENTITY, add, cross, dot, forms, norm, sub

WORLD = HERE/"show.world"
DATA = {s[0]:s[1:] for raw in WORLD.read_text().splitlines() if (s:=raw.split("#")[0].split())}
DURATION = int(DATA["value.duration"][0])
GRADE = float(DATA["value.grade"][0])
RADIUS = float(DATA["value.tyre"][0])
WHEELS = range(int(DATA["value.first_wheel"][0]),int(DATA["value.last_car"][0])+1)


def position(i):
    return tuple(map(float,DATA[f"{i}.position"]))


def envelope():
    # Bound the carriage in narrow sections, including grab rails, lamps
    # and the full swept diameter of the wheels. A camera frustum is
    # convex, so containing all the corners also contains all the faces.
    slabs={}
    for i in range(1,WHEELS.stop):
        path=HERE/DATA[f"{i}.model"][0]
        model=json.loads(path.read_text())
        xyz=model["accessors"][0]
        lo,hi=xyz["min"],xyz["max"]
        if i in WHEELS:
            raw=(path.parent/model["buffers"][0]["uri"]).read_bytes()
            r=max(hypot(x,y) for x,y,z in struct.iter_unpack("<3f",raw[:xyz["count"]*12]))
            lo[:2]=[-r,-r]
            hi[:2]=[r,r]
        q=tuple(map(float,DATA.get(f"{i}.rotation",IDENTITY)))
        for p in product(*zip(lo,hi)):
            v=add(position(i),forms.rotate(q,p))
            slabs.setdefault(floor(6*v[0]),[]).append(v)
    return list({v for slab in slabs.values()
                 for v in product(*[(min(a),max(a)) for a in zip(*slab)])})


def measure(corners,view,travel):
    _,px,py,pz,tx,ty,tz,f=map(float,view.split())
    eye=(px-travel,py-travel*GRADE,pz)
    north=norm((tx-px,ty-py,tz-pz))
    right=norm(cross(north,(0,1,0)))
    up=cross(right,north)
    lens=tan(radians(.5*f))
    margin=.5
    for p in corners:
        q=sub(p,eye)
        depth=dot(q,north)*lens
        assert depth>0
        margin=min(margin,.5-.5*max(abs(dot(q,right))*9/16,abs(dot(q,up)))/depth)
    return margin


def live(eng,common,full,ticks,states):
    # The timeline trace intentionally excludes static bodies. Check
    # their actual transforms through a second process with the same log.
    ids=range(1,WHEELS.stop)
    commands=[]
    last=0
    for t in ticks:
        commands.append(f"step {t-last}")
        commands.extend(f"body {i}" for i in ids)
        last=t
    commands.append("quit")
    out=sp.run([eng,"live",*common],input="\n".join(commands)+"\n",
               text=True,stdout=sp.PIPE,check=True,timeout=90).stdout.splitlines()
    for line in out:
        if line.startswith("ok tick"):
            fields=line.split()
            assert states[int(fields[2])]==fields[4],line
        assert not line.startswith("error"),line
    poses=iter(json.loads(s.split(" ",1)[1]) for s in out
               if s.startswith(("position ","rotation ")))
    travel=phase=height=0.
    for t in ticks:
        dx=full*t/DURATION
        a=-dx*hypot(1,GRADE)/RADIUS
        for i in ids:
            p,q=next(poses),next(poses)
            travel=max(travel,dist(p,add(position(i),(dx,dx*GRADE,0))))
            if i in WHEELS:
                height=max(height,abs((p[1]-GRADE*p[0])/hypot(1,GRADE)-RADIUS))
                s,c=sin(a*.5),cos(a*.5)
                expected=(0,0,s,c) if p[2]>0 else (-s,c,0,0)
            else:
                expected=tuple(map(float,DATA.get(f"{i}.rotation",IDENTITY)))
            phase=max(phase,4*asin(min(dist(q,expected),dist(q,[-v for v in expected]))*.5))
    assert next(poses,None) is None
    return travel,height,phase


def trial(eng,root,tape,corners,seed):
    trace=root/f"{seed}.tsv"
    hashes=root/f"{seed}.hashes"
    log=root/f"{seed}.log"
    script=inputs(seed) if seed else ""
    log.write_text(script)
    drive=next((int(s.split("=")[1]) for s in script.split() if s.startswith("+drive=")),0)
    full=float(DATA["value.run"][0])*(1+drive/1000)
    common=[WORLD,"--rules",HERE/"rules","--inputs",log]
    sp.run([eng,"run",*common,"--timeline",tape,"--trace",trace,
            "--ticks",str(DURATION),"--hashes",hashes],check=True,timeout=90,stdout=sp.PIPE)
    states={}
    margin=1.
    for row in trace.read_text().splitlines()[1:]:
        t,h,view,*_=row.split("\t")
        assert int(t)==len(states)
        states[int(t)]=h
        margin=min(margin,measure(corners,view,full*int(t)/DURATION))
    assert len(states)==DURATION+1
    probes=[72,189,DURATION]
    travel,height,phase=live(eng,common,full,probes,states)
    held=(margin>=.02 and travel<.0005 and height<.0005 and phase<.003)
    return seed,margin,travel,height,phase,states[DURATION],held


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eng",type=Path,default=Path("target/debug/eng"))
    parser.add_argument("--jobs",type=int,default=3)
    args=parser.parse_args()
    corners=envelope()
    failed=[]
    end=set()
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        tape=Path(tmp)/"coverage.timeline"
        tape.write_text("timeline 1\ncut 0 9000\ntimeline.complete\n")
        print("seed margin_percent position_mm tyre_mm angle_rad last_hash result")
        with ThreadPoolExecutor(args.jobs) as workers:
            cases=workers.map(lambda seed:trial(args.eng,Path(tmp),tape,corners,seed),[0,*SEEDS])
            for seed,margin,p,h,a,last,held in cases:
                end.add(last)
                if not held:
                    failed.append(seed)
                print(seed,f"{100*margin:.4f} {1000*p:.5f} {1000*h:.5f} {a:.6f}",last,
                      "pass" if held else "FAIL",flush=True)
    print("hero +",len(SEEDS),"inputs,",len(end),"distinct end hashes, failures",failed)
    if failed or len(end)<21:
        raise SystemExit(1)


if __name__=="__main__":
    main()
