"""Try all 2^10 signed timing errors. Return failure if any route loses."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import tempfile
import shutil

from controls import Flight, build, log, WIN
from course import ROOT, HERE
from show import CHECKS


def trials(f):
    for offsets in product((-12,12),repeat=10):
        route=log((t+delta,p,key)
                  for pair,delta in zip(f.pairs,offsets,strict=True) for t,p,key in pair)
        label="".join("+" if delta>0 else "-" for delta in offsets)
        yield label,route,WIN+offsets[0]


def check(name,workers):
    with tempfile.TemporaryDirectory(dir=ROOT/"target") as tmp:
        path=Path(tmp)/"game"
        shutil.copytree(build(),path)
        if name=="spaced":
            shutil.copyfile(HERE/"spaced.log",path/"win.log")
        f=Flight(path,WIN)
        before,last=f.observe(f.win,[WIN-1,WIN]).values()
        assert before["outcome"]=="playing" and last["hash"]==CHECKS[0][-1]
        print(name,"unshifted",WIN,last["outcome"],last["score"],last["hash"],flush=True)

        def play(case):
            label,data,finish=case
            # The first hold launches the flight, so its offset also
            # sets the arrival tick. Check that the win happens here.
            before,end=f.observe(data,[finish-1,finish]).values()
            result,hit=end["outcome"],int(end["hit"])
            if result=="won":
                assert before["outcome"]=="playing"
                assert (end["score"],end["gates"],end["bells"],hit)==("650",5,3,0)
            else:
                assert result=="lost" and hit>0
            return label,finish,result,end["score"],hit,end["hash"]

        counts=Counter()
        seen=set()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for label,t,result,score,hit,state in pool.map(play,trials(f)):
                assert label not in seen
                seen.add(label)
                counts[result,score,hit]+=1
                print(label,t,result,score,hit,state,flush=True)
        assert len(seen)==1024
        won=counts["won","650",0]
        print(name,len(seen),"runs",won,"wins",len(seen)-won,"losses")
        for (result,score,hit),number in sorted(counts.items()):
            print(result,score,"hit",hit,"count",number)
        return won==1024


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=("original","spaced"))
    parser.add_argument("--workers",type=int,default=5)
    args=parser.parse_args()
    raise SystemExit(0 if check(args.name,args.workers) else 1)
