"""Check both outcomes and the measured response of the freely carried load."""
import argparse
import json
from pathlib import Path
import subprocess

from check import CLI, check


def verify(project, jobs):
    data = check(project, jobs)
    cases = {r["case"]: r for r in data["reports"]}
    for key in ["counter", "counter-early", "counter-limit", "counter-amber", "near-counter"]:
        row = cases[key]
        peak = row["peaks"]
        assert row["result"] == "delivered" and peak["bump"] == 0
        assert peak["retreated"] == peak["catches"] == 1
        assert peak["walked"] >= 750 and peak["supported"] >= 1000
    for key in ["counter-late", "counter-open", "counter-wrong", "counter-overlap", "counter-release"]:
        row = cases[key]
        assert row["result"] == "dropped" and row["peaks"]["retreated"] == 0
        assert row["peaks"]["catches"] == int(key == "counter-release")
    for key in ["near-catch", "blocked-counter", "blocked-catch"]:
        row = cases[key]
        assert row["result"] == "dropped" and row["peaks"]["bump"] > 0
    # Compare exactly the same grip and steering inputs up to the recentering.
    def prefix(key):
        text = (project/"takes"/(key+".log")).read_text()
        return [s for s in text.splitlines() if int(s.split()[0]) < 944]
    a, b = prefix("near-catch"), prefix("near-counter")
    assert a != b and [line.replace("brace","back") for line in a] == b
    for key in ["catch", "counter", "near-catch", "near-counter"]:
        motion = json.loads(subprocess.check_output(
            [CLI,"motion",project,"--case",key,"--body","4","--start","745",
             "--end","943","--contact","8181"],text=True))
        assert motion["stamp"]["source"] == data["source"]
        assert motion["samples"] == 199
        assert (motion["contact"]["samples"] > 0) == (key == "near-catch")
        reverse = motion["axes"]["z"]["fall"]["distance"]
        if key.endswith("counter"):
            assert .10 <= reverse <= .22, (key,reverse)
        elif key == "catch":
            assert reverse < .03
        row = cases[key]
        row["retreat"] = motion["axes"]["z"]["fall"]
        row["post"] = motion["contact"]
    print(json.dumps(data,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args=parser.parse_args()
    verify(args.project,args.jobs)
