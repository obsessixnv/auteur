"""Follow the on-screen wait instruction, or press the steering key too soon."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import os
import random
import subprocess as sp
import sys
import tempfile

SET = Path("scenes/look/crossing/dispatch").resolve()
sys.path.insert(0,str(SET))
from trials import BOOK, ROUTES, WORLD, inspect, recording, require

ENG = Path(os.environ.get("ENG","target/debug/eng")).resolve()
MODES = ("absent","reversed","early","same-tick","reset","after")


def probe(root,seed,mode):
    rng = random.Random(seed)
    trip = ("pasture", "fondue")[seed % 2]
    which = ("dispatch","cs")[(seed//2) % 2]
    go = "right" if trip=="pasture" else "left"
    direction=ROUTES[trip]
    log,answers=recording(seed,trip,seed,"absent")
    end = answers[-1][0]
    # No actual second gamepad in this test. Simulate both porters
    # sharing the keyboard, including the lateral axis aliases.
    start = end+rng.randint(1,35)
    early = end-rng.randint(11,31)
    finish = start+rng.randint(98,119)
    if mode=="reversed":
        direction=-direction
        go="right" if go=="left" else "left"
    press = f"1 +{go} +x={direction}"
    free = f"1 -{go} -x"
    if mode in ("early","same-tick","reset"):
        log += f"{end if mode=='same-tick' else early} {press}\n"
    if mode=="reset":
        log += f"{end-rng.randint(1,9)} {free}\n"
    if mode in ("reset","after","reversed"):
        log += f"{start} {press}\n"
    if mode!="absent":
        log += f"{finish} {free}\n"
    raw = "\n".join(sorted(log.splitlines(),key=lambda line:int(line.split()[0])))+"\n"
    case = root/f"{seed}-{mode}"
    case.mkdir()
    (case/"play.log").write_text(raw)
    expected = trip if mode in ("reset","after") else "valley"
    result = sp.run([ENG, "run", WORLD, "--rules", SET/"rules", "--dialogue", BOOK,
        "--strings", SET/(which+".strings"), "--inputs", "play.log", "--trace", "trace.tsv",
        "--hashes", "run.hashes", "--ticks", str(end+280)],cwd=case, capture_output=True, text=True, timeout=30)
    require(result.returncode==0, (case,result.stderr[:280]))
    facts = inspect(case/"trace.tsv",case/"run.hashes",result.stdout,answers,trip,expected)
    return (seed,mode,which,trip,expected,end,start,raw,facts.split()[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs",type=int,default=3)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(dir="target") as path,ThreadPoolExecutor(args.jobs) as pool:
        cases = [(seed,m) for seed in range(83541,83581) for m in MODES]
        seen = {m:set() for m in MODES}
        for seed,mode,lang,trip,end,tick,start,raw,state in pool.map(lambda v:probe(Path(path), *v),cases):
            print(seed,mode,lang,trip,end,tick,start,state,"pass",flush=True)
            seen[mode].add(raw)
        for key,requests in seen.items():
            require(len(requests)==40,key)
            print(key,"40/40 distinct inputs, 20 per direction and per language")


if __name__=="__main__":
    main()
