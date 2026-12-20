"""Exercise the inherited carry checks and Clocktower's movement and sound checks."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

CLI=Path(__file__).resolve().parents[2]/"auteur"


def check_entry(run,case):
    visit,=run("visits","--case",case,"--stage","freight")["visits"]
    camera=visit["entry_camera"]
    assert camera and camera["distance"]<.0001 and camera["turn_degrees"]<.001,camera
    assert camera["fov_change_degrees"]==0,camera


def additional(project, data):
    if not __debug__:
        raise RuntimeError("Enable assertions for this check")
    def run(*args):
        raw=subprocess.check_output([CLI,args[0],project,*args[1:]],text=True)
        result=json.loads(raw)
        assert result["stamp"]["source"]==data["source"]
        return result

    check_entry(run,"duo")
    cases={row["case"]:row for row in data["reports"]}
    for name in ("early90","early54","early30","swerve","late30","late54","late90"):
        row=cases[name]
        assert row["result"]=="delivered" and row["peaks"]["bump"]==0
        assert row["peaks"]["walked"]>=750 and row["peaks"]["supported"]>=1000
    if "hoist" in cases:
        from check_gallery import audit
        audit(project,data)
    if "handover" in cases:
        handover=cases["handover"]
        assert handover["score"]==158
        chimes,=handover["required"]
        assert chimes["tool"]=="bypass.chimes" and chimes["passed"]
        counts={r["check"].get("value",r["check"].get("event")):r["observed"]
                for r in chimes["checks"]}
        assert counts["played"]==6 and counts["errors"]==2 and counts["clipped"]==0
        if 'w.button("award"' in (project/"rules/tower.ts").read_text():
            assert counts["control:award"]>=1
    if "manual" in cases:
        manual=cases["manual"]
        assert manual["peaks"]["guided"]==0 and manual["peaks"]["walk_gate"]==1
        assert not any("skip" in row or "retry" in row for row in (project/"takes/manual.log").read_text().splitlines())
    if "visitor" in cases:
        assert cases["newcomer"]["score"]==156
        lost,corrected=cases["visitor"],cases["dock"]
        assert lost["result"]=="dropped" and lost["peaks"]["bump"]==0
        assert corrected["peaks"]["dropped"]==corrected["peaks"]["bump"]==0
        assert any("exit freight delivered tower tick 3146" in s for s in corrected["events"])
        original=(project/"takes/visitor.log").read_text()
        assert original==(Path(__file__).parent/"visitor.log").read_text()
        assert (project/"takes/dock.log").read_text().startswith(original+"2730 ")
    for tool in ("arrival","retry"):
        result=run("tool","bypass."+tool)
        assert result["passed"] and result["visit"]["total"]==2
        assert result["visit"]["number"]==(1 if tool=="retry" else 2)
    result=run("emitters","--case","swerve","--body","8200","--sounds","tick,tock",
               "--tolerance-mm","1","--limit","100")
    assert result["passed"] and result["samples"]==cases["swerve"]["peaks"]["beats"]
    assert 24<=result["samples"]<=40
    cues=result["examples"]
    assert cues[0]["sound"]=="tick"
    assert all(a["sound"]!=b["sound"] and 35<=b["picture"]-a["picture"]<=55
               for a,b in zip(cues,cues[1:]))
    result=run("sightline","--case","swerve","--at","200","--radius","120","--body","8200")
    assert result["counts"]["clear"]==result["samples"]==241
    print(json.dumps(data,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args=parser.parse_args()
    inherited=CLI.parent/"starters/switchyard/check_counterstep.py"
    batch=json.loads(subprocess.check_output([sys.executable,"-B",inherited,args.project,"--jobs",str(args.jobs)]))
    additional(args.project,batch)
