"""Display each prototype in a real window and verify its replay on disk."""
from pathlib import Path
import subprocess as sp
import sys
from party_inputs import GAMES

eng = Path(sys.argv[1] if len(sys.argv)>1 else "target/debug/eng").resolve()
out = Path("target/party-play")
out.mkdir(parents=True,exist_ok=True)
for game in GAMES:
    root = Path("fixtures")/game
    world = root/"game.world"
    games = [
            ("shared", GAMES[game], "0", "won"),
            ("idle", {"sundae":180,"piggy":200,"tub":650}[game], "off", "lost")]
    if "--levels" in sys.argv:
        games += [("level2", {"sundae":1000,"piggy":1260,"tub":750}[game], "0", "won"),
                  ("level3", {"sundae":1920,"piggy":2110,"tub":2010}[game], "off", "won")]
    for log, ticks, pad, result in games:
        record = out/f"{game}-{log}.log"
        options = [world, "--rules",root/"rules"]
        screen = sp.run([eng,"play",*options,"--size","960x540","--for",str(ticks),
                         "--pad",pad,"--inputs",root/(log+".log"),"--record",record],
                        capture_output=True,text=True,timeout=90)
        print(game,log,screen.stdout.strip(),flush=True)
        if screen.returncode:
            raise RuntimeError(screen.stderr)
        replay = sp.run([eng,"live",*options,"--inputs",record], text=True,
                        capture_output=True,input=f"step {ticks}\nquit\n",check=True,timeout=60)
        assert f"outcome {result} " in screen.stdout
        assert screen.stdout.strip().endswith(replay.stdout.strip().splitlines()[-1])
        assert all(line in replay.stdout.splitlines() for line in screen.stdout.splitlines()
                   if line.startswith(("outcome ", "ok tick "))), replay.stdout
        sounds = [line.split()[2] for line in replay.stdout.splitlines() if line.startswith("sound ")]
        assert "change" in sounds and sounds[-1] == ("win" if result == "won" else "lose")
        print("replay matched,", len(sounds), "audio cues",flush=True)
