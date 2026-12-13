"""Reproduce the two counterexamples to the first Bell Run course."""
import math
from routes import build, log, Flight, outcome, WIN
from geometry import fields


def mirror(events, delay):
    pilot = [(t,p,key) for t,p,key in events if p==1]
    return log(pilot + [(t+delay,2,key.replace("heat","haul").replace("vent","lower"))
                        for t,_,key in pilot])


def simultaneous(delta):
    pilot = []
    for i, t in enumerate((60,310,510,710,910)):
        start = t + (delta if i else 0)
        action = "vent" if i%2 else "heat"
        pilot += [(start,1,"+"+action), (start+100,1,"-"+action)]
    return mirror(pilot,0)


def descend(events, release):
    return log(({309:319,377:release}.get(t,t) if p==1 else t,p,key) for t,p,key in events)


def old():
    f=Flight(build())
    for name,data in [
        *((f"copy {t}",mirror(f.events,t)) for t in (0,30,50)),
        *((f"both {t}",simultaneous(t)) for t in (-12,0,12)),
        ("vent 368",descend(f.events,368)),
    ]:
        s=f.run(data,WIN)
        print(name,*outcome(s),s["hash"])
        assert outcome(s)==("won","600",5,2,0)

    data=fields(f.game)
    bx,by=(float(x)/2 for x in data["40.shape"][1:3])
    def distance(row,i):
        x,y,_=row[40,"position"]
        cx,cy,_=row[i,"position"]
        return math.hypot(max(0,abs(cx-x)-bx),max(0,abs(cy-y)-by))-float(data[f"{i}.shape"][1])
    path=f.observe(descend(f.events,367),range(420,463),(40,200,201))
    main=min(distance(row,200) for row in path.values())
    cap={t:distance(row,201) for t,row in path.items() if distance(row,201)<0}
    s=path[462]
    print(f"vent 367 at 462 {s['outcome']} {s['score']} {s['hash']}, line {s['line']} m")
    print(f"cap overlap ticks {min(cap)} to {max(cap)}, maximum {-min(cap.values()):.5f} m, bell gap {main:.5f} m")
    assert s["line"]==s["long_line"] and main>0 and min(cap.values())<-.07
    assert path[461]["outcome"]=="playing" and s["outcome"]=="lost" and s["score"]=="100"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    old()
