"""Play a D5 two-seat recording through two local windows.

Check the *actual* held inputs at every tick. A losing capture may
deliberately leave one player idle. A win must use both seats.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
from bindings import terms
from score import replay
from studio import HERE, ROOT
sys.path.insert(0,str(ROOT/"fixtures"))
from local_party import Window, ENG


def inputs(path,ticks,session):
    rows=list(terms(path))
    state={(1,"session_players"):2} if session else {}
    pos=0
    for tick in range(ticks):
        while pos<len(rows) and int(rows[pos][0])==tick:
            _,seat,*actions=rows[pos]
            for token in actions:
                name,_,n=token[1:].partition("=")
                key=(int(seat),name)
                if token[0]=="-":
                    state.pop(key,None)
                else:
                    state[key]=int(n or 1)
            pos+=1
        yield dict(state)

def play(folder,room,answer):
    data=json.loads((room/"score.json").read_text())["observed"][answer]
    ticks=data["ticks"]
    game=room/"game"
    source=game/data["input"]
    seats={p for _,p,*a in terms(source) if any(x[0]=="+" for x in a)}
    assert seats<={"1","2"} and (answer=="lost" or seats=={"1","2"})
    def pilot(n):
        tmp=folder/f"seat{n}.log"
        tmp.write_text("".join(f"{t} 1 {' '.join(a)}\n" for t,p,*a in terms(source) if int(p)==n))
        return tmp
    combined=folder/f"{answer}.log"
    team=[]
    try:
        host=Window(team,"host",game/"game.world","--rules",game/"rules",
                    "--port","0","--for",str(ticks),"--record",combined,"--inputs",pilot(1))
        port=host.until("listening 127.0.0.1:")
        assert 0<int(port)<65536
        guest=Window(team,"join","--port",port,"--inputs",pilot(2))
        assert guest.until("local player ")=="2 of 2"
        assert host.p.pid!=guest.p.pid
        for worker,suffix in [(host,""),(guest," from host")]:
            result=worker.until()
            expect=f"outcome {answer} {data['score']}\nok tick {ticks}{suffix} hash {data['state']}"
            assert expect in result,result
        for i,(before,after) in enumerate(zip(inputs(source,ticks,True),inputs(combined,ticks,False),strict=True)):
            assert before==after,(i,before,after)
        assert replay(game,dict(input=combined,ticks=ticks),ENG)==(answer,data["score"],ticks,data["state"])
        print(room.name,answer,ticks,data["state"],"both windows, every held action and replay match",flush=True)
    finally:
        for worker in team:
            if worker.p.poll() is None:
                worker.p.kill()
            worker.p.wait()

if __name__=="__main__":
    if not __debug__ or Path.cwd()!=ROOT:
        raise RuntimeError("Run from project root, assertions enabled")
    args = sys.argv[1:]
    batch = "new"
    if args and args[0] == "--strict":
        batch = "strict"
        args = args[1:]
    for number in args or ("04","08"):
        with tempfile.TemporaryDirectory(dir=ROOT/"target") as path:
            folder=Path(path)
            if sys.platform=="linux":
                config=folder/"alsa.conf"
                config.write_text("pcm.!default { type null }\n")
                os.environ["ALSA_CONFIG_PATH"]=str(config)
            for outcome in ("won","lost"):
                play(folder,HERE/batch/f"{int(number):02}",outcome)
