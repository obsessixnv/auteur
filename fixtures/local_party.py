"""Check four real windows, each with a separate player-one input source.

Run at the repository root, optionally passing a subset of the game names.
The second round gives the host the entire shared keyboard and idles
the three guests. The host must be unable to play their seats.
"""
from pathlib import Path
import queue
import re
import subprocess as sp
import sys
import threading
import time

from party_inputs import GAMES

ENG = Path("target/debug/eng").resolve()
OUT = Path("target/party-play/local")
OUT.mkdir(parents=True, exist_ok=True)
LIMIT = 90

def read_lines(pipe, lines):
    with pipe:
        for line in pipe:
            lines.put(line.rstrip())
    lines.put(None)

class Window:
    def __init__(self, team, *args):
        self.p = sp.Popen([ENG, *args, "--size", "640x360", "--pad", "off"],
                          stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
        team.append(self)
        self.lines = queue.Queue()
        self.output = []
        self.end = time.monotonic() + LIMIT
        threading.Thread(target=read_lines, args=(self.p.stdout, self.lines), daemon=True).start()

    def until(self, prefix=None):
        while True:
            try:
                line = self.lines.get(timeout=max(0,self.end-time.monotonic()))
            except queue.Empty:
                raise RuntimeError(f"window {self.p.pid} stalled: {self.output}")
            if line is None:
                code = self.p.wait(timeout=5)
                if code or prefix:
                    raise RuntimeError(f"window {self.p.pid} exited {code}: {self.output}")
                return "\n".join(self.output)
            self.output.append(line)
            if prefix and line.startswith(prefix):
                return line[len(prefix):]

def edits(text):
    return sorted((int(t),int(p),a) for row in text.splitlines()
                  if row.strip() and not row.startswith("#")
                  for t,p,*actions in [row.split()] for a in actions)

def run(game, shared):
    team = []
    d = Path("fixtures")/game
    wanted = "lost" if shared else "won"
    t = GAMES[game] if not shared else {"sundae":520, "piggy":200, "tub":650}[game]
    folder = OUT/game/wanted
    folder.mkdir(exist_ok=True, parents=True)
    source = (d/("shared.log" if shared else "team4.log")).read_text()
    record = folder/"combined.log"
    world = [d/"game.world", "--rules", d/"rules"]
    def seat(p):
        dest = folder/f"seat{p}.log"
        rows = [row.split() for row in source.splitlines() if row and not row.startswith("#")]
        dest.write_text("".join(f"{r[0]} 1 {' '.join(r[2:])}\n" for r in rows if int(r[1])==p))
        return dest

    start = time.monotonic()
    try:
        host = Window(team, "host", *world, "--players", "4", "--port", "0",
                      "--record", record, "--for", str(t), "--inputs", seat(1))
        port = host.until("listening 127.0.0.1:")
        assert 0 < int(port) < 65536
        for p in (2,3,4):
            guest = Window(team,"join","--port",port,"--inputs",seat(p))
            assert guest.until("local player ") == f"{p} of 4"
        print(game, wanted, "127.0.0.1", port, "pids", *(w.p.pid for w in team), flush=True)
        assert len({w.p.pid for w in team})==4
        replies = [w.until() for w in team]
        results = []
        for i,reply in enumerate(replies):
            (folder/f"window{i+1}.txt").write_text(reply+"\n")
            via = " from host" if i else ""
            match = re.search(rf"^outcome (\w+) (\S+)\nok tick {t}{via} hash ([0-9a-f]{{16}})$",
                              reply, re.MULTILINE)
            assert match, reply
            results.append(match.groups())
        assert len(set(results))==1 and results[0][0]==wanted, results
        # Compare actual input changes from the host tick by tick.
        expected = sorted([(0,1,"+session_players=4")]+[r for r in edits(source) if r[0]<t])
        got = edits(record.read_text())
        assert got==expected, (got,expected)
        replay = sp.run([ENG,"live",*world,"--inputs",record],input=f"step {t}\nquit\n",
                        text=True,capture_output=True,check=True,timeout=LIMIT)
        result,score,digest = results[0]
        assert f"outcome {result} {score}\nok tick {t} hash {digest}" in replay.stdout, replay
        print(game, result, score, "tick",t,"hash",digest,"4/4 agree",len(got),
              "input changes matched, cold replay matched",f"{time.monotonic()-start:.1f}s",flush=True)
    finally:
        for i,w in enumerate(team):
            if w.p.poll() is None:
                w.p.kill()
            w.p.wait()
            (folder/f"window{i+1}.txt").write_text("\n".join(w.output)+"\n")

if __name__=="__main__":
    for shared in (False,True):
        for game in sys.argv[1:] or GAMES:
            run(game,shared)
