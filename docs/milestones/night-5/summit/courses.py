"""Independent course geometry, control streams and measured motion."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from decimal import Decimal
import math
import os
from pathlib import Path
import random
import re
import subprocess as sp
import sys

BODY = Path("scenes/body")
ROOT = BODY/"summit"
PROBE = Path(os.environ.get("PROBE","target/debug/examples/summit"))
ENG = Path(os.environ.get("ENG","target/debug/eng"))
sys.path.insert(0,str(BODY))
from rack import digest

PARTS = {10,11,12,20,21,22,23,24,30,31,32,33,34}
JOINTS = {40,41,50,51,52,53,54,60,61,62,63,64}
DECKS = {"gap": 2, "ascent": 4, "sprint": 1, "shove": 1}
SEEDS = range(64101,64121)


def demand(ok, reason):
    if not ok:
        raise ValueError(reason)


def parse(text):
    result = {}
    for line in text.splitlines():
        content = line.split("#")[0].strip()
        if not content:
            continue
        key, *args = content.split()
        demand(key not in result, "duplicate "+key)
        result[key] = args
    demand(list(result)[-1] == "world.complete","incomplete")
    return result


@dataclass
class Board:
    start: float
    end: float
    low: float
    high: float
    angle: float


def board(fields,n):
    x,y,z = map(float,fields[f"{n}.position"])
    kind,*s = fields[f"{n}.shape"]
    width,height,length = map(float,s)
    a,b,c,w = map(float,fields.get(f"{n}.rotation", [0,0,0,1]))
    demand(b==c==0 and width>=2 and kind=="box", f"board {n} shape")
    theta = 2*math.atan2(a,w)
    top_z = z+math.sin(theta)*height/2
    top_y = y+math.cos(theta)*height/2
    half = math.cos(theta)*length/2
    dy = -math.sin(theta)*length/2
    return Board(top_z-half,top_z+half,top_y-dy,top_y+dy,-math.degrees(theta))


def geometry(name):
    fields = parse((ROOT/name/"game.world").read_text())
    original = parse((BODY/"helm/game.world").read_text())
    ids = set(range(1,6 if name=="traverse" else DECKS[name]+1))
    demand({int(k.split('.')[0]) for k in fields if k.endswith(".body")} == PARTS|ids, "unexpected bodies")
    demand({int(k.split('.')[0]) for k in fields if k.endswith(".joint")} == JOINTS, "unexpected joints")
    for key in fields.keys() | original.keys():
        item = key.split(".")[0]
        if item == "world" or item.isdecimal() and int(item) in PARTS|JOINTS:
            if key == "10.load" and name == "shove":
                demand(fields[key] == ["2"],"unexpected test load")
            else:
                demand(fields.get(key)==original.get(key),"rig differs at "+key)
    fixed = (ROOT/name/"game.director").read_text().splitlines()
    locks = [s.split() for s in fixed if s.strip() and not s.startswith("#")]
    demand(len(locks)==1 and locks[0][0].endswith(".fixed") and
           {str(i) for i in ids|PARTS|JOINTS} | {"world.gravity","world.contacts","world.substeps"}
           <= set(locks[0][1:]),"director locks")
    demand(all(fields[f"{i}.body"]==["static"] for i in ids), "moving ground")
    boards = [board(fields,i) for i in sorted(ids)]
    if name in ("sprint","shove"):
        floor, = boards
        demand(floor.angle==0 and abs(floor.low)<1e-6 and abs(floor.high)<1e-6, "level ground")
    if name in ("gap","traverse"):
        a,b = boards[:2]
        demand(.30 <= b.start-a.end < .301 and a.high==b.low==0 and a.angle==b.angle==0, boards)
    if name in ("ascent","traverse"):
        profile=boards[-4:]
        a,b,c,d = profile
        demand(all(abs(x.end-y.start)<1e-6 for x,y in zip(profile,profile[1:])), "broken joins")
        demand(abs(b.low-a.high-.30)<1e-6 and abs(c.angle-15)<1e-5 and c.end-c.start>=1.5
               and a.angle==b.angle==d.angle==0 and abs(c.low-b.high)<1e-6
               and abs(d.low-c.high)<1e-6,boards)
    return boards


@dataclass
class Trial:
    name: str
    seed: int
    path: Path
    ticks: int
    start: int
    release: int
    pushes: list
    origin: tuple


def design(name,rng,seed,circular=False):
    start = rng.randint(1,30)
    axis = circular or seed%2 == 0
    go,off = ("+throttle=-1000","-throttle") if axis else ("+forward","-forward")
    actions = [f"{start} 1 {go}"]
    pushes = []
    if name=="gap":
        start = rng.randint(9,124)
        release = start+rng.randint(2,27)
        actions = [f"{start} 1 +jump",f"{release} 1 -jump"]
        ticks = start+80+180
    else:
        if name=="shove":
            first = rng.randint(150,217)
            second = first+rng.randint(210,243)
            sign = rng.choice([-1,1])
            pushes = [(first,sign),(second,-sign)]
            for t,side in pushes:
                actions += [f"{t} 2 +force_x={100*side}",f"{t+15} 2 -force_x"]
            release = second+rng.randint(215,248)
        else:
            if name=="sprint":
                release = rng.randint(330,366)
                onset = rng.randint(152,189)
                duration = rng.randint(34,58)
            elif name=="ascent":
                release = 864+48*rng.randrange(3)+rng.randint(-9,9)
                onset = rng.randint(60,121)
                duration = rng.randint(54,85)
            else:
                raise ValueError(name)
            steer = rng.choice([-1,1])
            if circular:
                # A round stick can request two axes up to a total of 1000.
                lateral = rng.randint(525,650)
                forward = math.isqrt(1000**2-lateral**2)
                actions.append(f"{onset} 1 +throttle=-{forward}")
                side,let_go = f"+steer={steer*lateral}","-steer"
            elif axis:
                side,let_go = f"+steer={steer*rng.randint(520,1000)}","-steer"
            else:
                key = "left" if steer<0 else "right"
                side,let_go = "+"+key,"-"+key
            actions.extend([f"{onset} 1 {side}",f"{onset+duration} 1 {let_go}"])
            if circular:
                actions.append(f"{onset+duration} 1 +throttle=-1000")
        actions.append(f"{release} 1 {off}")
        ticks = release+190
    return actions,start,release,ticks,pushes


def stage(name,seed,folder,circular=False):
    rng = random.Random(seed+100*DECKS[name])
    actions,start,release,ticks,pushes = design(name,rng,seed,circular)
    x = Decimal(rng.randint(-200,200))/1000
    limit = {"gap":12,"ascent":20}.get(name,200)
    z = Decimal(rng.randint(-limit,limit))/1000
    shift = Decimal(rng.randint(-220,220))/1000
    path = folder / name / str(seed)
    path.mkdir(parents=True)
    src = ROOT/name
    moved = []
    for line in (src/"game.world").read_text().splitlines():
        if line.strip():
            key,*data = line.split()
            if key.endswith(".position") and key.split(".")[0].isdecimal():
                i = int(key.split(".")[0])
                if i in PARTS:
                    line = f"{key} {x+Decimal(data[0])} {data[1]} {z+Decimal(data[2])}"
                elif i <= DECKS[name]:
                    line = f"{key} {shift+Decimal(data[0])} {data[1]} {data[2]}"
            if re.fullmatch(r"value\.p1_[xz]\d+",key):
                line = f"{key} {x if key[9]=='x' else z}"
        moved.append(line)
    (path/"game.world").write_text("\n".join(moved)+"\n")
    (path/"game.director").write_bytes((src/"game.director").read_bytes())
    (path/"play.log").write_text("\n".join(actions)+"\n")
    (path/"idle.log").write_text("# No player input and no external load.\n")
    if name in ("ascent","sprint"):
        straight = [s for s in actions if not re.search(r" (?:[+-](?:left|right|steer))",s)]
        (path/"straight.log").write_text("\n".join(straight)+"\n")
    if pushes:
        (path/"no-load.log").write_text("\n".join(s for s in actions if " 2 " not in s)+"\n")
    return Trial(name,seed,path,ticks,start,release,pushes,(float(x),float(z),float(shift)))


def observe(trials,log="play",jobs=4):
    name = trials[0].name
    data = {}
    # Start a new process per batch and use exactly one line per trial.
    # EARLY is for diagnostics. Every scored trial must reach its final tick.
    env = dict(os.environ,TRACE="1",MEASURE="1",MASKS="1",JOBS=str(jobs))
    env.pop("EARLY",None)
    for i in range(0,len(trials),jobs):
        batch = trials[i:i+jobs]
        payload = "".join(f"{c.path} {c.ticks} log={c.path}/{log}.log\n" for c in batch)
        result = sp.run([PROBE,ROOT/name],env=env,input=payload,
                        text=True,stdout=sp.PIPE,timeout=90,check=True)
        traces = [[] for _ in batch]
        for line in result.stdout.splitlines():
            p = line.split()
            if p[0]=="#":
                keys = p[1:]
            elif p[0]=="T":
                values = list(map(float,p[1:]))
                demand(all(map(math.isfinite,values)),"nonfinite measurement")
                r = dict(zip(keys,values,strict=True))
                rows = traces[int(r['id'])]
                demand(int(r['t'])==len(rows)+1,"trace gap")
                rows.append(r)
            elif p[0]=="S":
                idx = int(p[1])
                c = batch[idx]
                rows = traces[idx]
                stats = dict(zip(p[2::2],p[3::2],strict=True))
                demand(len(rows)==c.ticks==int(stats['ticks']),"short run")
                demand(c.seed not in data and rows[-1]["goals"]>0,"missing motor samples")
                data[c.seed] = rows,stats
        demand(len(data)==i+len(batch),"missing case")
    return data


def replay(trial):
    out = trial.path/"hashes.txt"
    cmd = [ENG,"run",trial.path/"game.world","--rules",ROOT/trial.name/"rules",
           "--inputs",trial.path/"play.log","--ticks",str(trial.ticks),"--hashes",out]
    sp.run(cmd, check=True, stdout=sp.PIPE, timeout=90)
    rows = out.read_text().splitlines()
    demand(len(rows)==trial.ticks+1,"short replay")
    return trial.seed,(rows[-1].split()[1],digest(rows))


def repeat(trials,jobs):
    with ThreadPoolExecutor(jobs) as pool:
        return dict(pool.map(replay,trials))
