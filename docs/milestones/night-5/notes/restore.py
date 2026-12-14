"""Cross-check note restoration in a scene with 552 poses per tick."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import os
import statistics
import subprocess as sp
import time

ENG = Path(os.environ.get("ENG", "target/debug/eng")).resolve()
SCENE = Path("scenes/look/crossing")


def run(root, seed):
    log = root / f"{seed}.log"
    snap = log.with_suffix(".snapshot")
    full = log.with_suffix(".txt")
    new = log.with_suffix(".resumed")
    tick = 91 + (seed*7) % 23
    source = [SCENE / "show.world", "--rules", SCENE / "rules", "--inputs", log]
    sp.run([ENG, "snapshot", *source, "--at-tick", str(tick), "--out", snap],
           check=True, timeout=30)
    sp.run([ENG, "run", *source, "--ticks", str(tick+6), "--hashes", full],
           check=True, timeout=30)
    start = time.monotonic()
    sp.run([ENG, "resume", snap, *source[1:], "--ticks", "6", "--hashes", new],
           check=True, timeout=30)
    elapsed = time.monotonic() - start
    lines = full.read_text().splitlines()
    if len(lines) != tick + 7 or lines[tick:] != new.read_text().splitlines():
        raise ValueError(f"{seed} replay changed at tick {tick} or in the next 6")
    print(seed, lines[tick], snap.stat().st_size, round(elapsed, 4), "7/7 exact", flush=True)
    return elapsed


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--jobs", type=int, default=1)
    args = cli.parse_args()
    args.folder.mkdir(parents=True)
    sp.run(["python3", "-B", SCENE/"variants.py", args.folder], check=True, stdout=sp.DEVNULL)
    with ThreadPoolExecutor(args.jobs) as pool:
        secs = list(pool.map(lambda s: run(args.folder, s), range(70201, 70223)))
    print("22 runs, 154/154 hashes, resume seconds min/median/max",
          *(round(v, 4) for v in (min(secs), statistics.median(secs), max(secs))))
