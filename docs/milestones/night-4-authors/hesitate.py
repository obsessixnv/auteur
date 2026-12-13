"""Introduce a single player's hesitation inside each submitted win.

Hold the first part fixed, wait before the middle press and move that
player's remaining transitions together. Other players keep their timing.
Run all three delays. Preserve losses and unfinished runs in the output.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

from bindings import terms
from score import END, HASH
from studio import HERE, ROOT, ENG, revision, version

DELAYS = (1,3,6)

def shifted(rows, delay):
    presses = sorted({(int(t),int(p)) for t,p,*actions in rows
                      if any(a.startswith("+") for a in actions)})
    if len(presses)<2:
        raise ValueError("no second press to perturb")
    tick, player = presses[len(presses)//2]
    moved = sorted(((int(t)+delay if int(p)==player and int(t)>=tick else int(t)),
                    int(p),i," ".join(actions)) for i,(t,p,*actions) in enumerate(rows))
    return tick, player, "".join(f"{t} {p} {text}\n" for t,p,_,text in moved)

def try_game(room):
    game=room/"game"
    meta=json.loads((room/"score.json").read_text())
    assert revision(version(game))==meta["delivered_revision"]
    ticks=meta["observed"]["won"]["ticks"]
    rows=list(terms(game/"win.log"))
    program=Path(os.environ.get("ENG", ENG)).resolve()
    results=[]
    for delay in DELAYS:
        tick,player,text=shifted(rows,delay)
        assert tick<ticks
        with tempfile.TemporaryDirectory(dir=ROOT/"target") as path:
            log=Path(path)/"late.log"
            log.write_text(text)
            p=sp.run([program,"live","game.world","--rules","rules","--inputs",log],
                     cwd=game,input=f"step {ticks+delay}\nquit\n",text=True,
                     timeout=90,capture_output=True,check=True)
        end=HASH.search(p.stdout)
        assert end and int(end[1])==ticks+delay, p.stdout
        match=END.search(p.stdout)
        result=match[1] if match else "unfinished"
        results.append((result,end[2]))
    return f"{room.name} {ticks:4} P{player} at {tick:4}",results

if __name__=="__main__":
    batch=sys.argv[1]
    rooms=[HERE/batch/f"{i:02}" for i in range(1,11)]
    counts=[0]*len(DELAYS)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for name,results in pool.map(try_game,rooms):
            for i,(result,_) in enumerate(results):
                counts[i]+=result=="won"
            print(name,*[f"+{d} {r:10} {h}" for d,(r,h) in zip(DELAYS,results)],flush=True)
    for d,count in zip(DELAYS,counts):
        print(f"extra wait {d} ticks, wins {count}/{len(rooms)}")
