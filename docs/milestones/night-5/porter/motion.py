"""Compare a measured skeleton with the same body using explicit dimensions."""
from pathlib import Path
import re
import shutil
import sys
import tempfile

SUMMIT = Path("docs/milestones/night-5/summit")
sys.path.insert(0,str(SUMMIT))
from courses import ROOT, demand, observe, repeat, stage
import circle
import measure
import traverse
sys.path.insert(0,str(ROOT.parent))
from porter.build import HERE, fit


def install(trial):
    world=trial.path/"game.world"
    original=world.read_text()
    demand(".skin hiker" in original, "missing reference body")
    root=re.search(r"^12.position (.+)$",original,flags=re.M).group(1).split()
    resolved=fit(original,origin=root)
    demand(".skin mara.gltf" in resolved and resolved.count(".shape bone")==13,
           "body was not converted")
    for p in [*HERE.glob("mara*.png"),HERE/"mara.recipe",HERE/"mara.gltf"]:
        shutil.copyfile(p,trial.path/p.name)
    world.write_text(re.sub(r"^10\.skin .*\n","",original,flags=re.M))
    return resolved


def run(folder,name):
    climbing=name=="traverse"
    trials=[traverse.course(folder,i,True) if climbing else
            circle.aim(stage("sprint",i,folder,True)) for i in circle.SEEDS]
    demand(len({t.origin for t in trials})==20,"duplicate start")
    demand(len({(t.path/"play.log").read_bytes() for t in trials})==20,"duplicate inputs")
    boards=traverse.geometry(name)
    fitted=[install(t) for t in trials]
    reference=repeat(trials,4)
    plain=[(t.path/"hashes.txt").read_bytes() for t in trials]
    for t,text in zip(trials,fitted,strict=True):
        (t.path/"game.world").write_text(text)
    replay=repeat(trials,4)
    total=0
    for t,old in zip(trials,plain,strict=True):
        demand((t.path/"hashes.txt").read_bytes()==old,f"{t.seed} differs from the original rig")
        demand(replay[t.seed]==reference[t.seed],t.seed)
        total+=t.ticks+1
    for start in range(0,len(trials),5):
        cases=trials[start:start+5]
        loaded=observe(cases,jobs=5)
        straight=observe(cases,"straight",5)
        if climbing:
            jump=observe(cases,"land",5)
            walk=observe(cases,"stand",5)
        else:
            idle=observe(cases,"idle",5)
        for t in cases:
            i=t.seed
            rows,stats=loaded[i]
            demand(replay[i]==(stats["hash"],stats["trace"]),"probe replay")
            if climbing:
                receipt=traverse.check(t,loaded[i],replay[i],walk[i],jump[i],straight[i])
            else:
                receipt=measure.score(t,boards,loaded[i],idle[i],straight[i])
            print(i,stats["trace"],"poses",len(rows),"torque",stats["torque"],
                  "anchor",stats["anchor"],receipt)
    print(name,len(trials),"runs",total,"matching states with and without the measured rig")


if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        for name in ("sprint","traverse"):
            run(Path(tmp),name)
