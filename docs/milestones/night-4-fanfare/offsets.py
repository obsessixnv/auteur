"""Vary both clocks independently and remove one physical action at a time."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from routes import build, Flight, WIN, LOSS, outcome
from build import SOURCE


def check():
    f=Flight(build())
    assert f.shifted(0,0) == "".join(
        text+"\n" for text in f.win.splitlines() if text.strip() and not text.startswith("#"))
    routes=f.routes()
    trials=[(name,data,LOSS if name=="lose" else WIN) for name,data in routes.items()]
    for i,((start,seat,key),_) in enumerate(f.pairs):
        trials.append((f"omit {i:02} P{seat} {key} at {start}", f.removed(i), WIN))
    offsets=(-12,-6,0,6,12)
    for a,b in product(offsets,repeat=2):
        trials.append((f"timing {a:+3} {b:+3}",f.shifted(a,b), WIN))
    def run(case):
        name,data,ticks=case
        if name.startswith("timing"):
            middle, end = f.observe(data, [333, ticks], (10,40)).values()
            assert middle["outcome"] == "playing"
            end["result"] = end["outcome"]
            return name, end, middle
        return name, f.run(data,ticks), None

    middle = set()
    heights = set()
    lengths = set()
    failures=[]
    wins=cuts=0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name,state,pose in pool.map(run,trials):
            if pose:
                middle.add(pose["hash"])
                heights.add(round(pose[10,"position"][1], 4))
                lengths.add(round(pose[10,"position"][1]-pose[40,"position"][1], 4))
            result=outcome(state)
            print(f"{name:28}",*result,state["hash"],pose["hash"] if pose else "-",flush=True)
            if name=="win" or name.startswith("timing"):
                ok=result==("won","600",5,2,0)
                wins+=int(ok and name!="win")
            elif name=="lose":
                ok=result==("lost","250",2,1,2)
            elif name.startswith("omit"):
                ok=result[0]=="lost" and result[-1]!=0
                cuts+=int(ok)
            elif name=="idle":
                ok=result==("lost","0",0,0,2)
            elif name in ("bridge","truss"):
                ok=result[0]=="lost" and result[-1]==1
            else:
                ok=result==("lost","100",1,0,4)
            if not ok:
                failures.append((name,result))
    print("Successful timing variants", wins,"/ 25. Removing one action cost the game",cuts,"/ 10.")
    print("At tick 333,",len(middle),"distinct states. Heights",sorted(heights),"m, line lengths",sorted(lengths),"m.")
    assert len(middle)==25 and len(heights)==5 and len(lengths)==5
    assert not failures, failures
    archived=Flight(SOURCE/"game")
    for mode, target in [("short","500"),("two","600")]:
        result=archived.run(routes[mode],WIN)
        print("Original",mode,*outcome(result),result["hash"])
        assert result["result"]=="won" and result["score"]==target


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check()
