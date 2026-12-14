"""Interrupt the held seat with each *standing* gesture, using the critic's starts."""
from pathlib import Path
from random import Random
from itertools import groupby
import csv
import os
import subprocess as sp
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"round-3"/"critique"))
import after,score,takes
import build

SEEDS=range(98431,98451)
KINDS={"hold":0,"wave":160,"point":143}


def starting(seed):
    r=Random(seed)
    req=dict(top=r.uniform(.440,.468),back=-r.uniform(.412,.444),
             x=r.uniform(-.24,.24),z=r.uniform(-.26,.26))
    return req,755+r.randrange(60,181)


def cases(root):
    for seed in SEEDS:
        req,begin=starting(seed)
        for name,length in KINDS.items():
            path=root/f"{seed}-{name}"
            cues=build.DEFAULT+([] if not length else [(begin,begin+length,name)])
            build.build(path,cues=cues,**req)
            yield path,begin+length+180,begin


def report(scenarios,file):
    errors=[]
    frames=0
    with file.open() as f:
        groups=groupby(csv.DictReader(f,delimiter=" "),lambda r:int(r["id"]))
        for i,(path,end,begin) in enumerate(scenarios):
            g,raw=next(groups)
            rows=[{k:float(v) for k,v in row.items() if k!="hash"} for row in raw]
            assert i==g and len(rows)==end+1
            frames+=len(rows)
            bench=rows[755:]
            kind=path.name.split("-")[-1]
            stop=end-180
            absent=[int(r["t"]) for r in bench if any(r[k]!=1 for k in ("foot22","foot32","seat20","seat30"))]
            off=[int(r["t"]) for r in bench for k in r if k.startswith("m") and r[k]!=rows[755][k]
                 and (k not in ("m41","m63","m64") or r["t"]>stop)]
            speed=max(max(r["speed10"],r["speed12"]) for r in bench)
            raised=score.wave(rows,(begin,stop,kind))
            pointed=0
            for key,seq in groupby(rows[begin+1:stop+1],
                    lambda r:abs(score.arm(r)[0])<.18 and score.arm(r)[1]>.5 and score.arm(r)[2]>.98):
                if key:
                    pointed=max(pointed,len(list(seq)))
            motors=all(r["goals"]==(12 if t else 0) and r["t"]==t
                       and 0<=r["joint"]<=r["tolerance"]<=.01
                       and 0<=r["torque"]<=1 and 0<=r["anchor"]<=.005
                       for t,r in enumerate(rows))
            support=[int(r["t"]) for r in bench if not score.seated(r,rows[434]["b12y"])]
            loads=[j+755 for j in range(len(bench)-59) if not after.supported(bench[j:j+60])]
            passed=not absent and not off and not support and not loads and motors
            if kind=="wave":
                passed=passed and raised>=2
            if kind=="point":
                passed=passed and pointed>=30
            if not passed:
                gaps=max(max(r['fgap22'],r['fgap32']) for r in bench)
                missed=[(int(r["t"]),j) for r in bench for j in (20,22,30,32)
                        if r['impulse'+str(j)]<=0]
                print("support",path.name,"max gap",gaps,"m. Zero load",missed)
                errors.append(path.name)
            print(path.name,begin,"lost",len(absent),"first",absent[:1],"goals",len(off),
                  "speed",round(speed,5),"joint",motors,"sit",len(support),support[:1],
                  "load",len(loads),"wave",raised,"point",pointed,"pass" if passed else "FAIL",flush=True)
        assert next(groups,None) is None
    print(len(scenarios)-len(errors),"of",len(scenarios),"passed,",frames,"states")
    return bool(errors)


def run(root):
    root.resolve().relative_to(Path("target").resolve())
    root.mkdir(parents=True)
    inputs=list(cases(root))
    commands="".join(f"{p} {end}\n" for p,end,_ in inputs)
    file=root/"rows.txt"
    with file.open("w") as out:
        sp.run([takes.OBSERVER,takes.RULES],input=commands,stdout=out,check=True,
               text=True,timeout=420,env=dict(os.environ,JOBS=os.getenv("JOBS","4")))
    return report(inputs,file)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.exit(run(Path(sys.argv[1])))
