"""Check an editable Relay project using the public engine interface."""
import argparse
import json
from pathlib import Path
import subprocess

CLI = Path(__file__).resolve().parents[2]/"auteur"


def check(project, jobs):
    raw=subprocess.check_output([CLI,"batch",project,"--jobs",str(jobs)],text=True)
    data=json.loads(raw)
    by_name={r["case"]:r for r in data["reports"]}
    for key in ["solo","duo"]:
        assert by_name[key]["score"]==160
    for route,helper in [("00",2),("01",1),("19",1)]:
        for kind in ("clean","slip"):
            assert by_name[f"lift-{route}-{kind}"]["result"]=="delivered"
        missed=by_name["miss-"+route]
        saved=by_name["rescue-"+route]
        assert missed["result"]=="dropped" and missed["peaks"]["catches"]==0
        assert saved["result"]=="delivered" and saved["peaks"]["catches"]==1
        assert saved["peaks"]["brace_for"]==helper
        assert saved["peaks"]["supported"]>=480 and saved["peaks"]["walked"]>=300
    for key in ["wrong-seat","too-late","never-regrip"]:
        assert by_name[key]["result"]=="dropped" and by_name[key]["peaks"]["catches"]==0
    print(raw)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("project",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args=parser.parse_args()
    check(args.project,args.jobs)
