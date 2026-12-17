"""Exercise physical keys and mouse through Auteur, then verify every recorded tick."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import tempfile


def actions():
    yield "observe",{}
    # Uninterrupted first title, begin and skip, then successive physical moves.
    for name,ticks,keys in (("tap",5,"enter"),("tap",5,"enter"),("hold",30,"w"),
                            ("hold",30,"w shift_left"),("hold",30,"w shift_right"),
                            ("tap",10,"p"),("hold",45,"w shift_left j"),("tap",5,"p"),
                            ("hold",12,"g"),("tap",6,"h"),("tap",6,"h")):
        yield name,dict(ticks=ticks,keys=keys.split())
    yield "mouse",dict(ticks=10,dx=170,dy=35,keys=[],buttons=[])
    yield "mouse",dict(ticks=10,dx=-170,dy=-35,keys=[],buttons=[])
    yield "mouse",dict(ticks=3,dx=0,dy=0,keys=[],buttons=["left"])
    yield "wait",dict(ticks=60)
    yield "mouse",dict(ticks=3,dx=0,dy=0,keys=[],buttons=["right"])
    yield "finish",{}


def stagger():
    # Physical presses from the first blind trial. In that build the Shift
    # binding was incorrect. Walking preserves the approach and the hit.
    yield "observe",{}
    yield "wait",{"ticks":6}
    yield "tap",dict(keys=["enter"],ticks=15)
    yield "wait",{"ticks":592}
    yield "hold",dict(keys=["w"],ticks=261)
    yield "hold",dict(keys=["w","f"],ticks=36)
    yield "hold",dict(keys=["w","j"],ticks=36)
    for ticks in (18,1,25,79):
        yield "hold",dict(keys=["k"],ticks=ticks)
    yield "finish",{}


def run(project,recording,sequence):
    steps=list(sequence())
    watch="started,film,paused,clock,active,x,z,vz,breath,azimuth,slope,action,hidden,ui_play,ui_guide,ui_goal,ui_direction,ui_pause,ui_stick,ui_hint,foe0_hp,wounds,damage"
    inputs="".join(json.dumps(dict(id=i,jsonrpc="2.0",method="tools/call",
        params=dict(name=name,arguments=args)))+"\n" for i,(name,args) in enumerate(steps))
    cli=Path(__file__).resolve().parents[2]/"auteur"
    replies=subprocess.run([cli,"player-mcp",project,recording,"--mouse","--ticks","1200",
                            "--watch",watch],text=True,input=inputs,stdout=subprocess.PIPE,check=True)
    data=[]
    for i,line in enumerate(replies.stdout.splitlines()):
        row=json.loads(line)
        if row.get("id")!=i or "result" not in row or row["result"].get("isError"):
            raise ValueError(f"{steps[i]} failed {row}")
        text=row["result"]["content"][0]["text"]
        if steps[i][0]=="finish":
            if "verified" not in text:raise ValueError(text)
        else:
            data.append(json.loads(text)["readings"])
    if len(data)!=len(steps)-1 or not (recording/"report.json").is_file():
        raise ValueError("Missing player evidence")
    return data


def check(s):
    def require(ok,label):
        if not ok:raise ValueError(label)
    require(not s[0]["started"] and s[1]["film"]==1 and s[2]["started"] and not s[2]["film"],"Enter")
    walk,left,right=(-row["vz"] for row in s[3:6])
    require(4<walk<5 and left>7 and right>7 and s[5]["breath"]<s[4]["breath"]<s[3]["breath"],
            f"Expected both shifts to run. Measured {walk}, {left}, {right} m/s")
    require(all(row["ui_stick"]==0 and row["ui_hint"]==1 for row in s[3:6]),
            "Keyboard walk should teach keyboard movement")
    require(s[6]["paused"] and not s[8]["paused"],"Pause button")
    for key in ("active","x","z","breath","clock","action"):
        require(s[6][key]==s[7][key],f"Pause leaked {key}")
    require(s[9]["ui_guide"] and s[9]["ui_direction"]==0 and s[9]["ui_goal"]==1,"Forward guide")
    require(s[7]["ui_pause"] and not s[7]["ui_play"] and s[10]["hidden"] and not s[10]["ui_play"]
            and s[11]["ui_play"] and not s[11]["ui_guide"],"Display")
    require(s[12]["azimuth"]<-.42 and s[12]["slope"]>s[11]["slope"]+.06
            and abs(s[13]["azimuth"]-s[11]["azimuth"])<.0001,"Mouse look")
    require(s[14]["action"]==2 and s[15]["action"]==0 and s[16]["action"]==4,"Mouse attacks")
    print(f"Walking {walk:g} m/s. Left Shift {left:g}. Right Shift {right:g}.")
    print("Begin, skip, pause, guide, display, relative mouse and both attacks verified.")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path,help="generated visual project with instruments")
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        check(run(args.project.resolve(),Path(temp)/"controls",actions))
        hand=run(args.project.resolve(),Path(temp)/"held",stagger)
        if ([s["action"] for s in hand[-5:]]!=[9,9,4,4,0] or hand[-1]["wounds"]!=1
                or hand[-3]["foe0_hp"]!=50 or hand[-2]["foe0_hp"]!=0):
            raise ValueError(f"Heavy strike after stagger did not match {hand[-5:]}")
        print("A held heavy starts on tick 965, connects on tick 990 and does not repeat.")
