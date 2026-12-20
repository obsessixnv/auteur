"""Record three level-three endings. Four processes supply four seats.

Run from the repo root with a built target/debug/eng and a display.
The new logs and each window transcript go under target/party-finals.
"""
from pathlib import Path
import re
import subprocess as sp
from local_party import ENG, Window, edits

STAGE = Path("target/party-finals")
ROUNDS = [("sundae",2010,"won"),("piggy",2160,"lost"),("tub",2100,"won")]


def actions(game):
    for line in (Path("fixtures")/game/"level3.log").read_text().splitlines():
        tick,player,*buttons = line.split()
        # One pilot misses the final reversal. The others follow the signs.
        if game=="piggy" and player=="4" and int(tick)>=1926:
            buttons = [b.replace("left","right") for b in buttons]
        yield int(tick),int(player)," ".join(buttons)


def record(game,ticks,expected):
    base = Path("fixtures")/game
    out = STAGE/game
    out.mkdir(parents=True,exist_ok=True)
    crew = []
    world = [base/"game.world","--rules",base/"rules"]
    log = out/"final.log"
    source = list(actions(game))
    def seat(p):
        path = out/f"p{p}.log"
        path.write_text("".join(f"{t} 1 {s}\n" for t,n,s in source if n==p))
        return path
    try:
        captain = Window(crew,"host",*world,"--port","0","--players","4",
                         "--for",str(ticks),"--record",log,"--inputs",seat(1))
        port = captain.until("listening 127.0.0.1:")
        for p in (2,3,4):
            guest = Window(crew,"join","--port",port,"--inputs",seat(p))
            assert guest.until("local player ") == f"{p} of 4"
        assert len({w.p.pid for w in crew})==4
        print(game,"127.0.0.1",port,"pids",*(w.p.pid for w in crew),flush=True)
        replies = set()
        for i,w in enumerate(crew,1):
            via = "" if i==1 else " from host"
            text = w.until()
            m = re.search(rf"^outcome (\w+) (\S+)\nok tick {ticks}{via} hash ([0-9a-f]{{16}})$",text,re.M)
            assert m,text
            replies.add(m.groups())
        assert len(replies)==1
        result,score,digest = replies.pop()
        assert result==expected
        want = sorted([(0,1,"+session_players=4")]+[(t,n,b) for t,n,s in source for b in s.split()])
        assert edits(log.read_text()) == want
        replay = sp.run([ENG,"live",*world,"--inputs",log],text=True,timeout=60,check=True,
                        capture_output=True,input=f"step {ticks}\nstatus\nquit\n")
        assert f"outcome {result} {score}\nok tick {ticks} hash {digest}" in replay.stdout
        assert "value level 3" in replay.stdout and "value crew 4" in replay.stdout
        (out/"replay.txt").write_text(replay.stdout)
        print(game,result,score,"tick",ticks,"hash",digest,len(want),"changes, four windows and replay agree",flush=True)
    finally:
        for i,w in enumerate(crew,1):
            if w.p.poll() is None:
                w.p.kill()
            w.p.wait()
            (out/f"window{i}.txt").write_text("\n".join(w.output)+"\n")


if __name__=="__main__":
    for game,ticks,expected in ROUNDS:
        record(game,ticks,expected)
