"""An extra thirty seconds under load. Run after the critic's after.py."""
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import groupby
import os
from pathlib import Path
import subprocess as sp
import sys
import support
from support import after
from after import takes

LENGTH=1800


def revisit(folder,end,seed):
    begin=end+50+seed%1397
    out=folder/"late.hashes"
    sp.run([takes.ENG,"run",folder/"game.world","--rules",takes.RULES,
            "--timeline",folder/"show.timeline","--from",str(begin),
            "--ticks",str(end+LENGTH-begin),"--hashes",out],check=True,
           timeout=150,stdout=sp.PIPE)
    return begin,out


def check(root):
    table=root/"extended.csv"
    runs=[(root/str(seed)/"actor",takes.script(seed)[0][-1][1],seed) for seed in after.SEEDS]
    for folder,end,_ in runs:
        assert len((folder/"play.hashes").read_text().splitlines())==end+181
    with ThreadPoolExecutor(3) as pool, table.open("w") as out:
        jobs=[pool.submit(revisit,*run) for run in runs]
        commands="".join(f"{path} {end+LENGTH}\n" for path,end,seed in runs)
        sp.run([takes.OBSERVER,takes.RULES],env=dict(os.environ,JOBS=os.getenv("JOBS","5")),
               input=commands,text=True,stdout=out,timeout=420,check=True)
        revisits=[j.result() for j in jobs]
    count=0
    with table.open() as f:
        groups=groupby(csv.DictReader(f,delimiter=" "),lambda r:int(r["id"]))
        for i,((folder,end,_),(begin,path)) in enumerate(zip(runs,revisits,strict=True)):
            key,raw=next(groups)
            rows=[f"{r['t']} {r['hash']}" for r in raw]
            assert key==i and len(rows)==end+LENGTH+1
            assert rows[:end+181]==(folder/"play.hashes").read_text().splitlines()
            assert rows[begin:]==path.read_text().splitlines()
            count+=len(rows)-begin
        assert next(groups,None) is None
    print(len(revisits),"late seeks,",count,"matching states")
    with table.open() as f:
        support.check(f,LENGTH)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    root=Path(sys.argv[1])
    root.resolve().relative_to(Path("target").resolve())
    check(root)
