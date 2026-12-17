"""Plan ordinary controls on a scratch copy of the rules, then replay them in Auteur."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from time import perf_counter

from audit import evidence
from make import HERE, build


REPO=HERE.parents[1]
ROUTES={"sever":[], "bind":["--walk"], "fall":[]}


def run(project,args,save=None):
    start=perf_counter()
    if save:
        with (project/save).open("w") as stream:
            subprocess.run(args,cwd=project,stdout=stream,stderr=subprocess.STDOUT,check=True)
    else:
        subprocess.run(args,cwd=project,check=True)
    return round(perf_counter()-start,3)


def rehearse(root,player,selected,jobs):
    tsc=Path(os.environ.get("ENG_TSC",REPO/"node_modules/.bin/tsc")).resolve()
    engine=Path(os.environ.get("AUTEUR_ENGINE",REPO/"target/release/eng")).resolve()
    build(root,"logic")
    run(root,[tsc,"--target","es2022","--noCheck","--module","commonjs",
              "--outDir","projection","rules/main.ts"])
    # The detached planner sees only the logic build. Authoritative validation
    # (including strict TS and the rule state guard) is always the native run.
    source=(root/"projection/main.js").read_text()
    script=root/"route.cjs"
    script.write_text(source+"\n"+(HERE/"passage.cjs").read_text())

    def check(name):
        seconds=run(root,["node",script,name,*ROUTES[name]],name+".plan")
        take=root/(name+".log")
        ticks=int(take.read_text().splitlines()[0].split()[2])
        trace=root/(name+".trace")
        elapsed=run(player or root,[engine,"run","scene.world","--levels","game.levels",
                    "--rules","rules","--ticks",str(ticks),"--inputs",take,
                    "--hashes",root/(name+".hash"),"--trace",trace,"--details","story"],
                    root/(name+".run"))
        report=evidence(trace,name,root/(name+".tsv"))
        report.update(plan_seconds=seconds,replay_seconds=elapsed)
        (root/(name+".audit")).write_text(json.dumps(report,indent=2)+"\n")
        print(name,ticks,report["outcome"],report["final_hash"],flush=True)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(check,selected))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path,help="new directory for the planning project, takes and evidence")
    p.add_argument("--target",type=Path,help="replay in an existing visual export instead of the rules export")
    p.add_argument("--route",choices=ROUTES,nargs="+",default=list(ROUTES))
    p.add_argument("--jobs",choices=(1,2,3),type=int,default=1)
    args=p.parse_args()
    if len(set(args.route))!=len(args.route):
        p.error("each route can only be selected once")
    rehearse(args.work.resolve(),args.target and args.target.resolve(),args.route,args.jobs)
