"""Can the complete keyboard state at every change come from these keys?

A recording can pass the action-by-action check while requiring a subset
of what one key emits. Reconstruct the chord at each change for every seat
and apply the table in the same order as play mode. Pointer and text
events are checked separately in bindings.py.
"""
from collections import defaultdict
from itertools import groupby
import json
import re
import sys
from bindings import terms, setting, binding
from score import candidates, restored
from studio import HERE

# Physical keys used in this experiment. Ignore gamepad-only aliases.
KEY = re.compile(r"[a-z0-9]|left|right|up|down|space|enter|backspace|tab|"
                 r"shift_(left|right)|control_(left|right)|comma|period|slash|minus|equal")

def chord(want, keys):
    # Later key names override earlier ones. Walking backwards, choose a
    # key only if all its still-unassigned outputs have the right values.
    chosen=[]
    covered=set()
    for key in sorted(keys,reverse=True):
        effects=keys[key]
        fresh=effects.keys()-covered
        if fresh and all(want.get(a)==effects[a] for a in fresh):
            covered.update(fresh)
            chosen.append(key)
    got={}
    for key in reversed(chosen):
        got.update(keys[key])
    if got!=want:
        raise ValueError(f"unreachable from this keyboard: want {want}, best match {got}")
    return tuple(reversed(chosen))

def inspect(game,item):
    log=item["input"]
    binding(game, log)
    keys=defaultdict(dict)
    for key,action in terms(game/"play.keys"):
        if KEY.fullmatch(key):
            name,value=setting(action)
            keys[key][name]=value
    held=defaultdict(dict)
    used=set()
    width=0
    count=0
    for tick, group in groupby(terms(game/log),key=lambda row:int(row[0])):
        for _,seat,*changes in group:
            for word in changes:
                name,value=setting(word[1:])
                if name.startswith("pointer_") or re.fullmatch("text_[0-9]+",name):
                    continue
                if word[0]=="-":
                    held[seat].pop(name,None)
                else:
                    held[seat][name]=value
        if tick>=item["ticks"]:
            continue
        for seat,want in held.items():
            pressed=chord(want,keys)
            width=max(width,len(pressed))
            used.update(pressed)
            count+=bool(pressed)
    return width, count, "+".join(sorted(used)) or "pointer/text"

def check(batch,index):
    home=HERE/batch/f"{int(index):02}"
    launches={r["channel"]:r["launch"] for r in
              map(json.loads,(home/"wire.jsonl").read_text().splitlines()) if "launch" in r}
    _,code,pair=candidates(home)[0]
    final=json.loads((home/"score.json").read_text())["observed"]
    for answer in ("won","lost"):
        start=pair[answer]
        with restored(launches[start["pid"]],code) as game:
            before=inspect(game,start)
        after=inspect(home/"game",final[answer])
        print(batch,home.name,answer,"earliest",*before,"delivered",*after)

def controls():
    keys={"q":{"start":1,"jump":1},"z":{"jump":-1}}
    assert chord({"start":1,"jump":-1},keys)==("q","z")
    for want in [{"start":1},{"jump":1},{"jump":2}]:
        try:
            chord(want,keys)
        except ValueError:
            continue
        raise AssertionError(want)
    print("chord with a later override reproduced, three impossible subsets or values rejected")

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    controls()
    for i in sys.argv[2:] or range(1,11):
        check(sys.argv[1],i)
