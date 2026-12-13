"""Offline calibration of the short approach, using only the actual engine.

Build with cargo build --workspace --locked --example stride. Run from
the repository root. This is a fixed-seed, rank-based search over gains.
It scores short approaches and stops, never a full ten-metre course.
"""
from pathlib import Path
import os
import random
import subprocess as sp
import sys
import time

# Parameter, centre, initial standard deviation, bounds.
ranges = dict(
    ramp=(2.65,.45,1.4,3.8), prepare=(22.,4.,14.,31.),
    hips=(.749,.009,.717,.765), bounce=(.008,.007,-.009,.025),
    lift=(.084,.012,.057,.127), lead=(.62,.35,.15,1.75),
    pitch=(.065,.051,-.09,.205), trunk=(.27,.23,-.27,.96),
    trunk_rate=(.026,.018,-.015,.095), velocity=(.071,.05,-.07,.26),
    fore=(.055,.046,-.075,.23), tracking=(.96,.21,.15,1.3),stride=(.25,.13,-.05,.62),
    drive=(.05,.024,.002,.16),push=(1.34,.53,.2,3.),
    brace=(-.03,.05,-.20,.20), ankle=(-.003,.009,-.045,.055),
    bend=(.012,.011,-.032,.044), speed=(.77,.35,.1,1.5),
    roll=(.024,.075,-.25,.25), phase=(.01,.23,-.84,.84), arms=(.26,.136,-.09,.72),
    shift=(0.,.66,-3.,3.), lateral=(0.,.16,-.7,.7),
)

if os.getenv("BRAKE"):
    ranges=dict(early=(0.6,.72,-.9,2.4),brake=(.03,.026,-.05,.10),back=(.145,.086,-.10,.33),
                plant=(.04,.05,-.08,.22),ease=(1.5,.4,.7,2.4),finish=(.15,.095,-.16,.5))

if os.getenv("LEVEL"):
    ranges.update(level=(.11,.072,-.015,.30),damp=(.005,.005,-.01,.018),
                  balance=(.48,.46,-1.2,2.),sway=(.01,.075,-.24,.21),lean_stop=(.23,.23,-.33,.75))
    if os.getenv("LEVEL") == "lock":
        ranges={k:v for k,v in ranges.items() if k in ("level","damp","balance","sway","lean_stop")}

def unpack(vector):
    return {k:round(min(hi,max(lo,mu+value*sd)),7)
            for (k,(mu,sd,lo,hi)),value in zip(ranges.items(),vector)}

def load(line):
    found={k:float(v) for k,v in (word.split("=") for word in line.split() if "=" in word)}
    return [(found.get(k,m)-m)/sd for k,(m,sd,_,_) in ranges.items()]

def args(parameters):
    return " ".join(f"{k}={v}" for k,v in parameters.items())

def candidates(rng, elite, count, sigma):
    centre=[sum(row)/len(row) for row in zip(*elite)]
    yield elite[0]
    yield centre
    for _ in range(count-2):
        a,b,c=rng.choices(elite,k=3)
        f=rng.uniform(.16,.85)
        s=sigma*rng.uniform(.3,1.3)
        origin=rng.choice([a,elite[0],centre])
        yield [x+f*(y-z)+s*rng.gauss(0,1) for x,y,z in zip(origin,b,c)]

def train(root,stages,seed=610,scale=1.,warm=""):
    rng=random.Random(seed)
    pop=int(os.getenv("POP",56))
    root=Path(root)
    root.mkdir(exist_ok=True,parents=True)
    elite=[load(Path(warm).read_text().splitlines()[0] if warm else "")]
    start=time.monotonic()
    process=sp.Popen([os.getenv("CALIBRATOR","target/debug/examples/stride")],
                     env={**os.environ,"WORKERS":os.getenv("WORKERS","10")},
                     text=True,stdin=sp.PIPE,stdout=sp.PIPE)
    counter=0
    for number,(horizon,temperature) in enumerate(stages):
        runs=list(candidates(rng,elite,pop,temperature*scale))
        inputs=[args(unpack(row))+" "+os.getenv("FIXED","") for row in runs]
        tasks=[]
        per_row=1
        for row in inputs:
            if "FLOORS" in os.environ:
                floors=os.environ["FLOORS"].split(",")
                per_row=len(floors)
                tasks.extend(f"{row} shift={x}" for x in floors)
            elif "SHORT" in os.environ:
                ramp=float(next(item[5:] for item in row.split() if item.startswith("ramp=")))
                lengths=list(map(int,os.environ["SHORT"].split(",")))
                per_row=len(lengths)
                tasks.extend(f"{row} steps={n} goal={10.16/(25-ramp)*(n-ramp)}" for n in lengths)
            else:
                tasks.append(row)
        process.stdin.write("".join(f"{horizon} {row}\n" for row in tasks))
        process.stdin.flush()
        result=[]
        measured=[[] for _ in runs]
        for _ in tasks:
            line=process.stdout.readline().strip()
            if not line:
                raise RuntimeError(f"calibration process exited {process.poll()}")
            rank, data = line.split(" ",1)
            i=int(rank)-counter
            measured[i//per_row].append((float(data.split()[0]),data))
        for i,series in enumerate(measured):
            series.sort()
            worst,data=series[-1]
            score=(sum(v for v,_ in series)/per_row+worst)/2
            result.append((score,i,data))
        result.sort()
        counter+=len(tasks)
        elite=[load(inputs[i]) for _,i,_ in result[:pop//6]]
        rows=[f"{data} {inputs[i]}" for _,i,data in result]
        (root/f"{number:03}").write_text("\n".join(rows)+"\n")
        print(f"{time.monotonic()-start:6.1f}s {number:2} {horizon:3} {result[0][2]} stable {sum(int(row[2].split()[1])==horizon for row in result)}",flush=True)
    process.stdin.close()
    assert process.wait()==0

if __name__=="__main__":
    stages=[(int(l),float(t)) for l,k,a,b in
            (entry.split(":") for entry in sys.argv[2].split(",")) for t in
            [float(a)+(float(b)-float(a))*i/max(1,int(k)-1) for i in range(int(k))]]
    train(sys.argv[1],stages,int(os.getenv("SEED","610")),warm=os.getenv("WARM",""))
