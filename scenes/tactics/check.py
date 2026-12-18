"""Read the native trace of a shield counter or a pair taking turns."""
import argparse
import csv
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from authoring.project import require


def read(trace):
    with trace.open() as stream:
        return [{k:float(v) for k,v in (s.split("=") for s in row["values"].split())}
                for row in csv.DictReader(stream,delimiter="\t")]


def contacts(data):
    return [(tick,int(r["attacker"]),int(r["action"]),int(r["damage"]),int(r["blocked"]))
            for tick,r in enumerate(data) if tick and r["contact"]==tick]


def gap(r,a,b):
    return math.hypot(*(r[f"cb{a}_{d}"]-r[f"cb{b}_{d}"] for d in "xz"))


def check(trace, other, duel):
    data,fork = read(trace),read(other)
    require(len(data)==len(fork)==(155 if duel else 521),"Wrong trace lengths")
    events,alternative = contacts(data),contacts(fork)
    require(events and alternative and events!=alternative,"The input change needs a different result")
    require(all(data[t]["cb200_move"]==fork[t]["cb200_move"] and
                data[t]["ta200_mode"]==fork[t]["ta200_mode"] for t in range(25,36)),
            "The defender reacted before the visual delay")
    if duel:
        require(len(events)>=2,"Missing counter")
        blocked,counter = events[:2]
        require(blocked[1:]==(100,1,0,1),"The shield failed to intercept the cut")
        require(counter[1:3]==(200,2) and counter[3]>0 and 0<counter[0]-blocked[0]<=55,
                "The sentinel missed the opening")
        require(alternative[0][1:3]==(200,4),"Expected a thrust when the player waits")
        print(f"Blocked on {blocked[0]}, countered on {counter[0]}, "
              f"alternate opening on {alternative[0][0]}")
    else:
        nearest = min(gap(r,200,300) for r in data[1:])
        require(nearest>1.3,"The opponents crowded one another")
        require(not any(r["cb200_move"] and r["cb300_move"] for r in data[1:]),
                "Attacks overlapped")
        sequence = [a for _,a,_,damage,_ in events if damage]
        require(len(sequence)>=4 and set(sequence)=={200,300} and
                all(a!=b for a,b in zip(sequence,sequence[1:])),"Missing attack turns")
        require(alternative[0][1:]==(100,1,0,1),"The fork failed to draw a shield block")
        # Show a real advance and withdrawal before any swing starts.
        windup = next(t for t,r in enumerate(data) if r["cb300_move"])
        feint = [gap(r,100,300) for r in data[:windup] if r["ta300_mode"]==5]
        require(feint and feint[0]-min(feint)>.29 and feint[-1]-min(feint)>.14,
                "No physical checking step")
        print(f"Hits {sequence}, minimum spacing {nearest:.2f} m, "
              f"feint {feint[0]:.2f} to {min(feint):.2f} to {feint[-1]:.2f} m")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("other", type=Path, help="trace made with fork.log")
    parser.add_argument("--duel", action="store_true")
    check(**vars(parser.parse_args()))
