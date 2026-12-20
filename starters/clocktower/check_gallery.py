"""Audit the optional gallery's two routes, live contacts and counterweight motion."""
import argparse
import json
from pathlib import Path
import subprocess

CLI=Path(__file__).resolve().parents[2]/"auteur"


def audit(project,data):
    if not __debug__:
        raise RuntimeError("Enable assertions for this check")
    assert data["passed"],data["failed"]
    cases={row["case"]:row for row in data["reports"]}
    service=(project/"crossing.world").is_file()
    if (project/"lantern.world").is_file():
        from check_lantern import audit as check_lantern
        check_lantern(data)
    if service:
        assert cases["pass-miss"]["score"]==360
        assert cases["pass-miss"]["peaks"]["lamps"]==2
        for failure in ("pass-still","pass-late"):
            row=cases[failure]
            assert row["result"]=="lost" and "played" not in row["peaks"]
            assert not any(" tower " in event for event in row["events"])
    for name in ("duo","solo","hoist-cancel"):
        assert cases[name]["score"]==160,name
    assert cases["visitor"]["result"]=="dropped"
    assert cases["duo"]["events"]==cases["hoist-cancel"]["events"]
    for name in ("duo","solo","hoist-cancel"):
        assert all("gallery" not in event for event in cases[name]["events"])
    for name,visits in [("hoist",1),("hoist-retry",2)]:
        row=cases[name]
        assert row["score"]==(460 if service else 160)
        if service:
            assert row["peaks"]["lamps"]==3
            assert sum(event.startswith("checkpoint berthed ") for event in row["events"])==1
        tool,=[r for r in row["required"] if r["tool"]=="bypass.hoist"]
        assert tool["passed"]
        assert tool["visit"]["number"]==tool["visit"]["total"]==visits
        assert sum(event.startswith("checkpoint raised ") for event in row["events"])==1
    for name,at in [("hoist-plates",838),("hoist-cues",988),("hoist-late",968),("hoist-slip",838)]:
        row=cases[name]
        assert row["events"]==[f"checkpoint raised tick {at} local {at}"]
        assert row["peaks"]["latched"]==1 and row["peaks"]["posted"]==1
    for name in ("hoist-alone","hoist-wrong","hoist-straight"):
        row=cases[name]
        assert not row["events"] and row["peaks"]["drive"]==row["peaks"]["latched"]==0

    def observe(command,case,*extra):
        result=json.loads(subprocess.check_output([CLI,command,project,"--case",case,*extra]))
        assert result["stamp"]["source"]==data["source"]
        return result

    if "off-center" in cases:
        lost=cases["off-center"]
        assert lost["result"]=="dropped" and lost["peaks"]["bump"]==0
        advice=observe("layout","off-center","--at","3421")
        keys={box["control"]:box for box in advice["intervals"]}
        assert keys["keys"]["caption"]=="HOLD E + ENTER + D + RIGHT"
        assert keys["hint"]["caption"].startswith("RIGHT ONLY  3 STEPS")
        assert all(not box["clipped"] and not box["overlaps"] for box in keys.values())

    # A running motor alone doesn't establish that anything actually moved.
    def lift(case):
        row=cases[case]
        result=observe("motion",case,"--body","4","--start","0","--end",str(row["ticks"]))
        row["height"]=result["axes"]["y"]
        return row["height"]
    assert lift("hoist-plates")["delta"]>1
    assert lift("hoist-alone")["rise"]["distance"]<.01
    recovery=lift("hoist-slip")
    assert recovery["fall"]["distance"]>.9 and recovery["delta"]>1
    assert 856<recovery["fall"]["end"]<1045

    # These are the directions visible just before the recorded key presses.
    cues=observe("layout","hoist-cues","--start","90","--end","260","--limit","100")
    for tick,key,caption in [(90,"amber","A ONLY 0.9 S"),(185,"red","RIGHT ONLY 0.9 S"),
                             (210,"amber","W ONLY 8.6 S"),(260,"red","UP ONLY 8.6 S")]:
        box,=[item for item in cues["intervals"] if item["control"]==key and item["first"]<=tick<=item["last"]]
        assert box["caption"].endswith(caption) and not box["clipped"] and not box["overlaps"],box
    cover=observe("layout","hoist-plates","--body","4")
    assert cover["projection"]["outside"]==0 and cover["matched_pictures"]==0


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--jobs",type=int,default=1)
    args=parser.parse_args()
    names="hoist*,duo,solo,visitor"
    if (args.project/"takes/off-center.log").is_file():
        names+=",off-center"
    if (args.project/"crossing.world").is_file():
        names+=",pass-*"
    batch=json.loads(subprocess.check_output([CLI,"batch",args.project,"--jobs",str(args.jobs),
                                              "--cases",names]))
    audit(args.project,batch)
    print(json.dumps(batch,indent=2))
