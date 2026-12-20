"""Measure the optional Lantern Run, its early return and the unmodified tram."""
import argparse
import json
from pathlib import Path
import subprocess

CLI=Path(__file__).resolve().parents[2]/"auteur"


def audit(batch):
    if not __debug__:
        raise RuntimeError("Enable assertions for this check")
    assert batch["passed"],batch["failed"]
    cases={row["case"]:row for row in batch["reports"]}
    for name,points in (("hoist",460),("pass-miss",360)):
        row=cases[name]
        assert row["score"]==points and all(" lantern " not in e for e in row["events"]),name
    elapsed={}
    for name,points,snags in (("lantern",560,0),("lantern-snag",460,1)):
        row=cases[name]
        assert row["score"]==points and row["peaks"]["errors"]==0,row
        assert row["peaks"]["snags"]==snags and row["peaks"]["passes"]==3,row
        checks={t["tool"] for t in row["required"] if t["passed"]}
        assert {"winch.deliver","winch.snag" if snags else "winch.clean"}<=checks,checks
        def at(prefix):
            stamp,=[e for e in row["events"] if e.startswith(prefix+" tick ")]
            return int(stamp.split(" tick ")[1].split()[0])
        entry=at("exit crossing dispatch lantern")
        end=at("exit lantern returned tower")
        assert entry<at("checkpoint first_drop")<at("checkpoint second_drop")<end, name
        elapsed[name]=end-entry
        assert 1800<=elapsed[name]<=3600,elapsed
    assert elapsed["lantern-snag"]>elapsed["lantern"]
    early=cases["lantern-skip"]
    assert early["score"]==460 and early["peaks"]["passes"]==0,early
    alone=cases["lantern-alone"]
    assert alone["result"]=="unfinished" and not alone["events"],alone
    assert alone["peaks"]["snags"]==1 and alone["peaks"]["blocked"]==1,alone
    return elapsed


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args=parser.parse_args()
    data=json.loads(subprocess.check_output([CLI,"batch",args.project,"--jobs",str(args.jobs),
                                         "--cases","hoist,pass-miss,lantern*"]))
    print(json.dumps(dict(source=data["source"],engine=data["engine"],ticks=audit(data)),indent=2))
