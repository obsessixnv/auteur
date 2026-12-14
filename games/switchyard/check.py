"""Rehearse the full game, successful detours, a scrape and failures."""
import argparse
import json
from pathlib import Path
import subprocess

CLI=Path(__file__).resolve().parents[2]/"auteur"


def check(project,jobs):
    if not __debug__:
        raise RuntimeError("Enable assertions for this check")
    raw=subprocess.check_output([CLI,"batch",project,"--jobs",str(jobs)],text=True)
    data=json.loads(raw)
    cases={r["case"]:r for r in data["reports"]}
    for key in ["duo","solo"]:
        assert cases[key]["score"]==160 and cases[key]["peaks"]["bump"]==0
        assert .22<=cases[key]["peaks"]["drift"]<=.55
    for key in ["swerve","directions","catch","lift-00-slip"]:
        assert cases[key]["result"]=="delivered"
        peak=cases[key]["peaks"]
        assert .22<=peak["drift"]<=.55 and peak["bump"]==0
        assert peak["supported"]>=1000 and peak["walked"]>=750
    assert cases["catch"]["peaks"]["catches"]==1
    assert cases["miss"]["result"]=="dropped" and cases["miss"]["peaks"]["catches"]==0
    assert cases["scrape"]["result"]=="delivered" and cases["scrape"]["peaks"]["bump"]>0
    for key in ["straight","wrong-way","disagree"]:
        assert cases[key]["result"]=="dropped" and cases[key]["peaks"]["bump"]>0
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args=parser.parse_args()
    print(json.dumps(check(args.project,args.jobs),indent=2))
