"""A jump, a supported climb and a stop in a single unbroken simulation."""
import argparse
from decimal import Decimal
from pathlib import Path
import math
import random
import sys
import tempfile

from courses import ROOT, PARTS, Trial, board, parse, demand, geometry, observe, repeat
import measure
import circle
sys.path.insert(0,str(ROOT/"traverse"))
from build import build


def course(folder,seed,pad=False):
    rng = random.Random(seed)
    path = folder / str(seed)
    offset = Decimal(rng.randint(826,878))/1000
    build(path,offset)
    start = rng.randint(2,106)
    held = start+rng.randint(190,293)
    tone = rng.choice([-1,1])
    analog = pad or seed%2
    early = seed%2==0 if pad else seed>=69131
    if early:
        held = start+162
    release = held+864
    when = held+rng.randint(78,133)
    side = "left" if tone==1 else "right"
    jump = [f"{start} 1 +jump",f"{start+rng.randint(1,38)} 1 -jump"]
    go = f"{0 if early else held} 1 "+("+throttle=-1000" if analog else "+forward")
    if analog:
        turn = [f"{when} 1 +steer={-tone*600}",f"{when} 1 +throttle=-800",
                f"{when+68} 1 -steer",f"{when+68} 1 +throttle=-1000"]
    else:
        turn = [f"{when} 1 +{side}",f"{when+68} 1 -{side}"]
    end = f"{release} 1 "+("-throttle" if analog else "-forward")
    walk = [go,*turn,end]
    actions = [go,*jump,*turn,end] if early else [*jump,*walk]
    straight = [s for s in actions if not any(w in s for w in ["left","right","steer"])]
    for name,log in [("play",actions),("stand",walk),("land",jump),("straight",straight)]:
        (path/(name+".log")).write_text("\n".join(log)+"\n")
    x = Decimal(rng.randint(-144,144))/1000
    z = Decimal(rng.randint(-12,12))/1000
    world = path/"game.world"
    lines = []
    for line in world.read_text().splitlines():
        key,*data = line.split()
        i = key.split(".")[0]
        if key.endswith(".position") and i.isdecimal() and int(i) in PARTS:
            line = f"{key} {x+Decimal(data[0])} {data[1]} {z+Decimal(data[2])}"
        lines.append(line)
    world.write_text("\n".join(lines)+"\n")
    trial = Trial("traverse",seed,path,release+190,start,release,[],(float(x),float(z),float(offset)))
    return circle.aim(trial) if pad else trial


def check(c,observed,replay,stand,land,straight):
    actions=(c.path/"play.log").read_text().splitlines()
    for name,key,keep in [("stand","jump",False),("land","jump",True)]:
        paired=(c.path/(name+".log")).read_text().splitlines()
        demand(paired==[s for s in actions if (key in s)==keep],name+" inputs differ")
    forward=[s for s in actions if not any(w in s for w in ["left","right","steer"])]
    demand(forward==(c.path/"straight.log").read_text().splitlines(),"straight inputs differ")
    fields = parse((c.path/"game.world").read_text())
    boards = [board(fields,i) for i in range(1,6)]
    demand(.30 <= boards[1].start-boards[0].end < .301 and
           abs(boards[2].low-boards[1].high-.3)<1e-6 and abs(boards[3].angle-15)<1e-5,
           "course changed")
    rows,stats = observed
    demand(replay==(stats["hash"],stats["trace"]),"independent replay")
    for mode,(_,s) in [("play",observed),("walk only",stand),("jump only",land),("straight",straight)]:
        demand(not int(s["bad"]) and not int(s["judges"]),f"{mode} fell at {s['bad']}")
        demand(float(s["up"])>.8 and float(s["height"])>1.0,mode+" upright")
        demand(float(s["torque"])<=1. and float(s["anchor"])<.01,
               f"{mode} torque {s['torque']} joint separation {s['anchor']}")
    demand(all(r["left"]<=1 and r["right"]<=1 and
               math.hypot(r["px"]-c.origin[0],r["pz"]-c.origin[1])<.15 for r in stand[0]),
           "crossed without a jump")
    entering = c.release-864
    motion = ["px","py","pz","vx","vy","vz","lx","ly","lz","rx","ry","rz"]
    demand(all(a[k]==b[k] for a,b in zip(rows[:entering],land[0][:entering],strict=True) for k in motion),
           "walk affected the jump")
    demand(all(r["left"]==r["right"]==2 for r in land[0][entering:]), "walked without forward")
    jump = measure.gap(c,rows[:entering],boards[:2],None)
    demand(rows[entering-1]["left"]==rows[entering-1]["right"]==2, "began walking in air")
    for side in ("left","right"):
        measure.support(rows,side,5)
    # The unmodified ascent judge numbers its own boards from one.
    climbing=[]
    for frame in rows[entering:]:
        r=frame.copy()
        for side in ("left","right"):
            demand(r[side]!=1,"went back to the first bank")
            r[side]=max(0,r[side]-1)
            key=side[0]+"boards"
            r[key]=int(r[key])>>1
        climbing.append(r)
    measure.turn(c,climbing[510])
    climb = measure.ascent(c,climbing,boards[1:],None)
    sign = math.copysign(1,measure.turn(c,rows[-1]))
    response = sign*(rows[-1]["px"]-straight[0][-1]["px"])
    demand(response>.03,f"only {response:.4f} m against straight")
    stopped = measure.stopped(rows,c.release+120,5)
    return f"{jump} {climb} against_straight {response:.4f} {stopped}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs",default=4,type=int)
    parser.add_argument("--pad",action="store_true",help="20 additional raw stick positions")
    parser.add_argument("--audit",action="store_true",help="40 more records including twenty early forward holds")
    args = parser.parse_args()
    if args.audit and args.pad:
        parser.error("--audit and --pad require separate runs")
    print("traverse",geometry("traverse"),flush=True)
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        folder=Path(tmp)
        build(folder)
        for item in ["game.world","game.director","play.keys"]:
            demand((folder/item).read_bytes()==(ROOT/"traverse"/item).read_bytes(),"stale "+item)
        if args.pad:
            trials=[course(folder,seed,True) for seed in circle.SEEDS]
            demand(len({c.origin for c in trials})==20,"duplicate pad start")
            demand(len({(c.path/"play.log").read_bytes() for c in trials})==20,"duplicate pad commands")
        else:
            starts=range(69111,69151)
            if args.audit:
                starts=[*range(61761,61781),*range(85761,85781)]
            trials=[course(folder,seed) for seed in starts]
            demand(len({c.origin for c in trials})==40,"duplicate start")
            demand(len({(c.path/"play.log").read_bytes() for c in trials})==40,"duplicate commands")
        failures=[]
        traces=0
        for start in range(0,len(trials),2*args.jobs):
            batch=trials[start:start+2*args.jobs]
            results,stand,land,straight=[observe(batch,mode,args.jobs) for mode in ["play","stand","land","straight"]]
            replays=repeat(batch,args.jobs)
            for c in batch:
                i=c.seed
                stats=results[i][1]
                extra=f"{i} {c.origin} jump {c.start} walk {c.release-864} stop {c.release} anchor {stats['anchor']} trace {stats['trace']}"
                try:
                    outcome=check(c,results[i],replays[i],stand[i],land[i],straight[i])
                    print(extra,outcome,"pass",flush=True)
                except ValueError as err:
                    failures.append(i)
                    print(extra,"FAIL",err,flush=True)
                if replays[i]==(stats["hash"],stats["trace"]):
                    traces+=c.ticks+1
        print("traverse",len(trials)-len(failures),"of",len(trials),"misses",failures,"states in matching traces",traces)
        if failures:
            raise SystemExit(1)


if __name__=="__main__":
    main()
