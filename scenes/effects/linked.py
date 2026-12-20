"""Check both sides of each particle expiry in two real windows."""
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

sys.path.insert(0,str(Path("fixtures").resolve()))
from local_party import ENG, Window, edits

def match(path, tick):
    team = []
    scene = Path("scenes/effects")
    world = [scene/"drop.world", "--rules", scene/"rules"]
    record = path/"combined.log"
    try:
        host = Window(team,"host",*world,"--port","0","--for",str(tick),
                      "--inputs",scene/"both.log","--record",record)
        port = host.until("listening 127.0.0.1:")
        guest = Window(team,"join","--port",port)
        assert guest.until("local player ") == "2 of 2"
        assert host.p.pid != guest.p.pid
        first, second = host.until(), guest.until()
        found = re.search(rf"^ok tick {tick} hash ([0-9a-f]{{16}})$",first,re.M)
        assert found, first
        digest = found[1]
        assert f"ok tick {tick} from host hash {digest}" in second.splitlines(),second
        want = [(0,1,"+session_players=2")] + [row for row in edits((scene/"both.log").read_text()) if row[0]<tick]
        assert edits(record.read_text()) == want, record.read_text()
        replay = sp.run([ENG,"live",*world,"--inputs",record], input=f"step {tick}\nstatus\nquit\n",
                        check=True,capture_output=True,text=True,timeout=60)
        assert f"ok tick {tick} hash {digest}" in replay.stdout.splitlines()
        assert "value landed 1" in replay.stdout
        assert ("value hit 1" in replay.stdout) == (tick>141)
        print(f"tick {tick} host, guest and cold run {digest}",flush=True)
    finally:
        for w in team:
            if w.p.poll() is None:
                w.p.kill()
            w.p.wait()

if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        for t in (109,110,168,169):
            match(Path(tmp), t)
