"""Match the sampled crew with source replays at twenty distinct starts."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
from random import Random
import subprocess as sp
import sys

KIT = Path("scenes/look/yard")
sys.path.insert(0,str(KIT.resolve()))
from cast import performance
from build import STYLES

ENG = os.getenv("ENG","target/release/eng")
EXAMPLE = os.getenv("TIMER","target/release/examples/yard")
SEEDS = range(51001,51021)


def starts():
    index = 0
    for line in (KIT/"show.timeline").read_text().splitlines():
        if line.startswith("move "):
            lo,hi = map(int,line.split()[1:3])
            edges = [lo+(hi-lo)*i//5 for i in range(6)]
            for a,b in zip(edges,edges[1:]):
                seed = SEEDS[index]
                yield seed,Random(seed).randrange(a,b)
                index += 1
    if index != len(SEEDS):
        raise ValueError("the four shots must contribute five starts each")


def require(ok,where):
    if not ok:
        raise ValueError(where)


def reference(folder,work,jobs):
    samples = list(starts())
    logs = [(seed,performance(seed)) for seed,_ in samples]
    require(len({s for _,s in logs})==20,"duplicate input sequences")
    (work/"starts").write_text("".join(f"{seed} {tick}\n" for seed,tick in samples))
    def run(pair):
        seed,s = pair
        (work/f"{seed}.log").write_text(s)
        path = work/f"{seed}.hashes"
        game = folder/STYLES[0]
        sp.run([ENG,"run",game/"yard.world","--rules",KIT/"rules","--timeline",
                game/"show.timeline","--ticks","600","--inputs",work/f"{seed}.log",
                "--hashes",path],check=True,timeout=150)
        states = path.read_bytes()
        require(len(states.splitlines())==601,seed)
        return seed,sha256(states).hexdigest()
    with ThreadPoolExecutor(jobs) as pool:
        checked = list(pool.map(run,logs))
    for seed,states in checked:
        print(seed,states)
    require(len({s for _,s in checked}) == 20,"replays are identical")
    print("20 inputs, 20 distinct runs, 12020 states in independent eng run")


def inspect(root,work,mode,jobs):
    d = root/"proof"/mode
    d.mkdir()
    def run(style):
        output = d/style
        with (d/f"{style}.txt").open("x") as sink:
            sp.run([EXAMPLE,"--samples",root/style,work/"starts",output,mode],
                   check=True,stdout=sink,timeout=600)
        print(style,(d/f"{style}.txt").read_text().splitlines()[-1],flush=True)
        for seed in SEEDS:
            trace = f"{seed}.hashes"
            require((output/trace).read_bytes() == (work/trace).read_bytes(),(style,seed))
            require((output/f"{seed}.png").stat().st_size>10000,(style,seed))
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(run,STYLES))
    for seed in SEEDS:
        pictures = {(d/s/f"{seed}.png").read_bytes() for s in STYLES}
        require(len(pictures)==3,("same image",seed))
    print(mode,"60/60 four-dye checks and restorations, 36060/36060 states",
          "matched headless, 20/20 trios differed")


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("mode",choices=("run","judge","pbr"))
    cli.add_argument("--jobs",type=int,default=3)
    args = cli.parse_args()
    base = args.folder/"proof"
    if args.mode=="run":
        base.mkdir()
        reference(args.folder,base,args.jobs)
    else:
        inspect(args.folder,base,args.mode,args.jobs)
