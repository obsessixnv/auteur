"""Rehearse a side-view arm performance in the opening of Two Bells Home."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from authoring.arm import clip
from authoring.index import lines
from authoring.project import Project, destination, digest, require
from authoring.trials import experiment


def rehearse(source, poses, size, facing, out):
    project = Project(source)
    require(not out.resolve().is_relative_to(project.root),"Rehearse outside the source game")
    with destination(out) as work:
        result = experiment(project,work/"game")
        game = Project(work/"game")
        rule = game.local("rules/greet.ts")
        require(digest(rule)==digest(ROOT/"authoring/bells/rules/greet.ts"),
                "Custom greeting found. Use arm-clip and integrate the helper by hand.")
        starts = [fields[2] for _,fields in lines(game.local("game.levels")) if fields[:2]==["timeline","platform"]]
        require(len(starts)==1,"Expected the platform timeline")
        waves = [row for _,row in lines(game.local(starts[0])) if row[0]=="gesture" and row[3:]==["1","wave"]]
        require(len(waves)==1,"Expected one wave for player one")
        start,end = map(int,waves[0][1:3])
        report = clip(game,poses,"platform","63,64",size,facing,end-start,work/"clip")
        target = rule.with_name("arm.ts")
        require(not target.exists(),"arm.ts already exists")
        (work/"clip/arm.ts").rename(target)
        (work/"clip/arm.json").rename(work/"arm.json")
        (work/"clip").rmdir()
        text = rule.read_text()
        i = text.index("  // Blend a greeting")
        j = text.index("  steer({",i)
        k = text.index("      if (joint === 63)",j)
        l = text.index("      w.motor(joint, angle, speed);",k)
        rule.write_text(text[:i]+"""  const waving = p.held("stage_gesture_wave");
  const age = p.value("stage_gesture_age");
"""+text[j:k]+"      if (waving) angle = armTarget(joint, age, angle);\n"+text[l:])
    return dict(project=str(out.absolute()/"game"),source=result["source"],baseline="base",
                start=start,end=end,**report)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("poses",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--size",required=True)
    parser.add_argument("--facing",required=True,choices=["left","right"])
    args = parser.parse_args()
    print(json.dumps(rehearse(args.game,args.poses,args.size,args.facing,args.out),indent=2))
