"""Run the night 5 motion exam from the repository root."""
import argparse
from pathlib import Path
import tempfile
from courses import DECKS, SEEDS, observe, stage, geometry, repeat, demand
from measure import score


def check(name,root,jobs,fresh=False):
    boards=geometry(name)
    print(name, "boards", boards,flush=True)
    seeds=range(68261,68281) if fresh else SEEDS
    # If two random holds coincide, retain both origins. Add another
    # seed until we have twenty different requests as well.
    primary={}
    extra=[]
    seed=seeds.start
    while len(primary)<len(SEEDS):
        demand(seed<seeds.stop+len(SEEDS),"not enough distinct inputs")
        t=stage(name,seed,root,fresh and name in ("sprint","ascent"))
        log=(t.path/"play.log").read_bytes()
        if log in primary:
            extra.append(t)
            print("also replay",t.seed,"same requests as",primary[log].seed)
        else:
            primary[log]=t
        seed+=1
    trials=list(primary.values())
    demand(len({t.origin for t in trials})==len(SEEDS),"not distinct starts")
    demand(len({(t.path/"play.log").read_bytes() for t in trials})==len(SEEDS),"not distinct inputs")
    trials.extend(extra)
    demand(len({t.origin for t in trials})==len(trials),"duplicate extra start")
    results=observe(trials,jobs=jobs)
    silent=observe(trials,"idle",jobs)
    paired=observe(trials,"no-load",jobs) if name=="shove" else {}
    if name in ("sprint","ascent"):
        paired=observe(trials,"straight",jobs)
    replay=repeat(trials,jobs)
    failures=[]
    matched=0
    for t in trials:
        rows,metrics=results[t.seed]
        end,trace=replay[t.seed]
        report=f"{name} {t.seed} ticks {t.ticks} origin {t.origin} {t.start}-{t.release}"
        for key in ["up","height","anchor","torque","air","hash","trace"]:
            report+=f" {key} {metrics[key]}"
        try:
            demand((end,trace)==(metrics["hash"],metrics["trace"]),f"replay {end} {trace}")
            matched+=t.ticks+1
            info=score(t,boards,(rows,metrics),silent[t.seed],paired.get(t.seed))
            print(report,info,"pass",flush=True)
        except ValueError as e:
            failures.append(t.seed)
            print(report,"FAIL",e,flush=True)
    print(name, "held",len(trials)-len(failures),"of",len(trials),"misses",failures,
          "states in matching traces",matched,flush=True)
    return not failures


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course",choices=[*DECKS,"all"])
    parser.add_argument("--jobs",default=4,type=int)
    parser.add_argument("--fresh",action="store_true",
                        help="additional seeds, including diagonals within the stick radius")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        games=DECKS if args.course=="all" else [args.course]
        failed=[name for name in games if not check(name,Path(tmp),args.jobs,args.fresh)]
    if failed:
        raise SystemExit("Failed "+", ".join(failed))


if __name__=="__main__":
    main()
