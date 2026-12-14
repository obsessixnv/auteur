"""Audit continuous support after the final cue, including all rolling seconds."""
from argparse import ArgumentParser
import csv
from itertools import groupby
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"round-3"/"critique"))
import after
from score import seated


def check(table, length):
    groups = groupby(csv.DictReader(table,delimiter=" "),lambda r:int(r["id"]))
    bad = []
    observed = windows = 0
    for i,seed in enumerate(after.SEEDS):
        index,group=next(groups)
        rows=[{k:float(v) for k,v in row.items() if k!="hash"} for row in group]
        start,end,_=after.takes.script(seed)[0][-1]
        height=rows[start]["b12y"]
        observed+=len(rows)
        assert i==index and len(rows)==end+length+1
        tail=rows[end-59:]
        assert all(r["t"]==j and r["goals"]==(12 if j else 0)
                   and 0<=r["joint"]<=r["tolerance"]<=.01
                   and 0<=r["torque"]<=1 and 0<=r["anchor"]<=.005
                   for j,r in enumerate(rows))
        lost=[int(r["t"]) for r in tail if not seated(r,height)]
        goals=[k for k in rows[0] if k.startswith("m")]
        assert len(goals)==24
        assert all(r[k]==rows[end][k] for r in rows[end:] for k in goals)
        failures=[]
        least=[float("inf")]*4
        largest_error=0.
        for j in range(len(tail)-59):
            currents=tail[j:j+60]
            if not after.supported(currents):
                failures.append(end+j)
            load=[sum(r["impulse"+n] for r in currents) for n in ("22","32","20","30")]
            least=[min(a,b) for a,b in zip(least,load)]
            largest_error=max(largest_error,abs(sum(load)-70*9.81))
            windows+=1
        print(seed,"at",end,"load minima N",*(round(x,3) for x in least),
              "total error N",round(largest_error,3),"movement m/s",
              round(max(max(r["speed10"],r["speed12"]) for r in tail),5),
              "lost",len(lost),"bad seconds",len(failures),flush=True)
        if lost or failures:
            bad.append((seed,lost[:1],failures[:1]))
    assert next(groups,None) is None
    print(len(after.SEEDS)-len(bad),"of",len(after.SEEDS),"held on",length,
          "extra ticks,",observed,"states,",windows,"rolling seconds")
    assert not bad,bad


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("table",type=Path)
    cli.add_argument("--length",type=int,default=180)
    args=cli.parse_args()
    with args.table.open() as f:
        check(f,args.length)
