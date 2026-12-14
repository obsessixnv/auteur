"""Repeat the additional sprint speed and restart trials on level ground.

Run at the repo root after building eng and the summit example.
"""
from argparse import ArgumentParser
import math
from pathlib import Path
from random import Random
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from interruptions import ROOT, Trial, actions, demand, observe, repeat, stopped
from plant import stances


def inputs():
    for tag in ["pad","hold","pause"]:
        for seed in range(91781,91801):
            yield f"{tag}-{seed}",actions(tag,seed)
    for first in [81230,82030,72050]:
        for seed in range(first,first+20):
            r=Random(seed)
            start,stop=r.randint(0,30),r.randint(330,366)
            off,pause=r.randint(126,242),r.randint(4,86)
            yield f"pause-{seed}",[(start,"+forward"),(off,"-forward"),
                                  (off+pause,"+forward"),(stop+95,"-forward")]
            state=r.getstate()
            for group,limits in [("pad",(100,790)),("padmed",(335,427))]:
                if group=="padmed" and first!=81230:
                    continue
                r.setstate(state)
                yield f"{group}-{seed}", [(start,f"+throttle=-{r.randint(*limits)}"),
                                          (stop,"-throttle")]
    for amount in range(50,801,10):
        yield f"pad{amount}",[(10,f"+throttle=-{amount}"),(343,"-throttle")]


def stage(folder):
    for i,(tag,play) in enumerate(inputs()):
        root=folder/tag
        root.mkdir()
        for name in ("game.world","game.director"):
            (root/name).write_bytes((ROOT/"sprint"/name).read_bytes())
        (root/"play.log").write_text("".join(f"{t} 1 {a}\n" for t,a in play))
        release=play[-1][0]
        yield Trial("sprint",i,root,release+190,play[0][0],release,[],(0.,0.,0.))


def grade(case, rows, info):
    demand(not int(info["bad"]) and not int(info["judges"]),f"fall {info['bad']}")
    demand(float(info["height"])>1. and float(info["up"])>.8, "balance")
    demand(float(info["torque"])<=1. and float(info["anchor"])<.01,"limits")
    return stopped(rows,case.release+120,1)


def check(folder, jobs):
    cases=list(stage(folder))
    assert len(cases)==276
    misses=[]
    skids=[]
    matched=0
    for i in range(0,len(cases),jobs):
        batch=cases[i:i+jobs]
        data=observe(batch,jobs=jobs)
        traces=repeat(batch,jobs)
        for t in batch:
            tag=t.path.name
            rows,stats=data[t.seed]
            assert traces[t.seed]==(stats["hash"],stats["trace"])
            matched+=t.ticks+1
            slip=float("inf")
            try:
                slip=max((sum(parts) for side in ["left","right"]
                          for start,parts,_ in stances(rows,side)
                          if start<=312 and start+len(parts)>=144),default=0.)
                demand(math.isfinite(slip),"bad contact")
                if slip>.05:
                    skids.append(tag)
                status=grade(t,rows,stats)
            except ValueError as ex:
                misses.append(tag)
                status=f"FAIL {ex}"
            print(tag,stats["hash"],stats["trace"],status,"slide",round(slip,6),flush=True)
    print("balance and stop",len(cases)-len(misses),"of",len(cases),misses)
    print("over 50 mm",len(skids),skids)
    print("matched states",matched)
    return bool(misses or skids)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=3)
    with tempfile.TemporaryDirectory(dir="target") as folder:
        sys.exit(check(Path(folder),cli.parse_args().jobs))
