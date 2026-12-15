"""Generate a synthetic side-to-side pose fixture from the passenger's take."""
import json
from pathlib import Path


def sample(path):
    controls={f"2:{side}":{"point":"head",side+"_of":"hips"} for side in ("left","right")}
    frames=[]
    held=set()
    # Observe the synthetic head every five ticks and at each transition.
    # The driver is deliberately absent. The importer keeps their original input.
    def mark(tick):
        x=.5+.2*(("right" in held)-("left" in held))
        frames.append(dict(ms=tick*1000//60,joints=dict(head=[x,.29,1],hips=[.5,.71,1])))

    previous=0
    for line in path.read_text().splitlines():
        if line.startswith("#"):
            continue
        tick,seat,*keys=line.split()
        if seat!="2":
            continue
        tick=int(tick)
        if held:
            for t in range(previous+5,tick,5):
                mark(t)
        for key in keys:
            if key[0]=="+":
                held.add(key[1:])
            else:
                held.remove(key[1:])
        mark(tick)
        previous=tick
    return dict(format=1,controls=controls,frames=frames)


if __name__=="__main__":
    print(json.dumps(sample(Path(__file__).with_name("duo.log")),separators=(",",":")))
