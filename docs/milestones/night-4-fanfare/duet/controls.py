"""Try copying, removing, mistiming and shortening the two real input streams."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from course import build
from routes import Flight, log, outcome
from build import build as previous
from review import mirror, simultaneous, descend

WIN = 1360
DELAYS = range(-50,51)
OFFSETS = (-12,-6,0,6,12)


def change(flight, i, shift=0, duration=0):
    return log((t + (shift+k*duration if j==i else 0),p,key)
               for j,pair in enumerate(flight.pairs) for k,(t,p,key) in enumerate(pair))


def cases(flight):
    return dict(win=flight.win, lose=flight.loss, copy=mirror(flight.events,0),
                cap=descend(flight.events,367), high=change(flight,8,90),
                miss=descend(flight.events,365), short=flight.crew((61,82)))


def trials(f, earlier):
    yield "win", "recording", f.win, True
    yield "lose", "recording", f.loss, False
    for offset in DELAYS:
        yield "copy", str(offset), mirror(f.events,offset), False
    for t in (0,30,50):
        yield "old-copy", str(t), mirror(earlier.events,t), False
    for t in (-12,0,12):
        yield "old-both", str(t), simultaneous(t), False
    for i in range(len(f.pairs)):
        yield "omit", str(i), f.removed(i), False
        for t in (-12,12):
            yield "start", f"{i}:{t}", change(f,i,t), True
        for t in (-6,6):
            yield "duration", f"{i}:{t}", change(f,i,0,t), True
    for a,b in product(OFFSETS,repeat=2):
        yield "independent", f"{a}:{b}", f.shifted(a,b), True
    for t in (365,366,367,368):
        yield "graze", str(t), descend(f.events,t), t>=366
    for name in ("short","two","long","idle","fixed","bridge","truss"):
        yield "shortcut", name, f.routes()[name], False
    yield "late", "last-haul", cases(f)["high"], False


def check():
    f=Flight(build(),WIN)
    earlier=Flight(previous())
    def play(trial):
        kind,name,keys,expect=trial
        # Starting twelve ticks late changes the end of the run. Check
        # every case after the longest recording can reach the line.
        state=f.run(keys,WIN+60)
        return kind,name,expect,state

    failures=[]
    totals=Counter()
    endings=Counter()
    with ThreadPoolExecutor(max_workers=5) as pool:
        for kind,name,expect,state in pool.map(play,trials(f,earlier)):
            result,score,gates,bells,hit=outcome(state)
            print(kind,name,result,score,gates,bells,hit,state["hash"],flush=True)
            correct=outcome(state)==("won","650",5,3,0) if expect else (
                result=="lost" and hit in range(1,7))
            if kind=="lose":
                correct &= outcome(state)==("lost","250",2,1,2)
            if kind=="graze" and not expect:
                correct &= hit==5 and state["line"]==state["long_line"]
            if kind=="late":
                correct &= hit==6 and bells==2
            if not correct:
                failures.append((kind,name,outcome(state)))
            totals[kind]+=1
            endings[kind,result]+=1
    print("category total won lost")
    for kind,n in totals.items():
        print(kind,n,endings[kind,"won"],endings[kind,"lost"])
    print("unexpected",len(failures),failures)
    assert not failures
    assert totals["copy"]==101 and totals["independent"]==25
    assert totals["duration"]==totals["start"]==20 and totals["omit"]==10


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check()
