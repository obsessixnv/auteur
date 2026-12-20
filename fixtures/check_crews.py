"""Check the two harder courses of every game with two and three seats."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess as sp
from party_inputs import GAMES, recording

def game(args):
    name,seats,level = args
    d = Path("fixtures")/name
    log = Path("target/party-play") / f"{name}-{seats}-{level}.log"
    log.write_text(recording(name,seats,level=level))
    ticks = 1220 if level == 2 else 2150
    run = sp.run(["target/debug/eng", "live", d/"game.world", "--rules",d/"rules",
                  "--inputs",log], text=True, input=f"step {ticks}\nquit\n",
                 stdout=sp.PIPE, check=True, timeout=140)
    lines = run.stdout.splitlines()
    print(name, seats, "seats", "level", level, *lines[-2:], flush=True)
    if not (lines[-2].startswith("outcome won ") and lines[-1].startswith(f"ok tick {ticks} hash ")):
        raise RuntimeError(run.stdout)

if __name__ == "__main__":
    Path("target/party-play").mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(game, ((name,n,l) for name in GAMES for n in (2,3) for l in (2,3))))
