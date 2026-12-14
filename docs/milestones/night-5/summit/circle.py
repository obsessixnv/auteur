"""Reproduce real axis travel on a round gate before and after the dead zone."""
from pathlib import Path
import math
import random

from courses import demand

SEEDS=range(69401,69421)
FIXTURE=Path(__file__).with_suffix(".tsv")


def predict(raw):
    # Independent, widened axis conversion from the controller contract.
    return round(max(0,abs(raw)-7849)*1000/(32767-7849)) * (1 if raw>=0 else -1)


def samples():
    for seed in SEEDS:
        rng=random.Random(seed)
        radius=rng.randint(32580,32767)
        across=rng.randint(16800,21200)
        ahead=-math.isqrt(radius*radius-across*across)
        yield seed,across,ahead,predict(across),predict(ahead)


def aim(trial):
    axes=list(samples())
    demand(FIXTURE.read_text()==table(axes),"controller fixture changed")
    demand(len({row[1:3] for row in axes})==len(SEEDS),"repeated deflection")
    index=trial.seed-SEEDS.start
    demand(0<=index<len(axes),"unexpected seed")
    seed,x,y,steer,throttle=axes[index]
    demand(seed==trial.seed and x*x+y*y<=32767**2,"outside stick circle")
    folder=trial.path
    out=[]
    direction=0
    pressure=0
    for line in (folder/"play.log").read_text().splitlines():
        t,player,action=line.split()
        if action.startswith("+steer="):
            direction=-1 if action.startswith("+steer=-") else 1
            action=f"+steer={direction*steer}"
        if action.startswith("+throttle=") and action!="+throttle=-1000":
            action=f"+throttle={throttle}"
            pressure+=1
        out.append(f"{t} {player} {action}\n")
    demand(direction and pressure==1,"missing diagonal")
    (folder/"play.log").write_text("".join(out))
    (folder/"straight.log").write_text("".join(s for s in out if "steer" not in s))
    if trial.name=="traverse":
        (folder/"stand.log").write_text("".join(s for s in out if "jump" not in s))
    print("stick",seed,direction*x,y,"mapped",direction*steer,throttle)
    return trial


def table(axes):
    return "".join("\t".join(map(str,row))+"\n" for row in axes)


if __name__=="__main__":
    print(table(samples()),end="")
