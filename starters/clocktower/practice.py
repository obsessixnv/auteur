"""Take over a move in the scripted four-key Clocktower lesson."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from authoring.project import Project, digest, require
from authoring.recording import parse_recording, recording_file
from authoring.reel import FPS
from starters.clocktower import lesson


SEATS={"amber":"1","red":"2","both":"all"}
MOVES={"g":"Hoist","e":"Grip","w":"Forward","a":"Left","d":"Right","s":"Back"}


def stops(project,seat):
    game=Project(project)
    spec=game.cases.get(lesson.CASE)
    ticks,_=parse_recording(recording_file(lesson.TAKE))
    require(spec and not spec.get("stage") and spec["ticks"]==ticks and
            digest(game.local(spec["inputs"]))==digest(lesson.TAKE),
            "Expected the original four-keys campaign")
    bindings=lesson.keyboard(game.local("play.keys"))
    events=lesson.changes(game.local(spec["inputs"]),bindings)
    stops=[]
    for i,event in enumerate(events):
        # The lesson button points at the first displayed result. Take over
        # the input that produced it, before the recorded move is applied.
        at=event["tick"]
        held=event["held"]
        if event["press"]:
            move=MOVES[event["press"][0]]
        elif {"e","enter"}<=set(event["release"]):
            # The dock exercise needs a live grip to release. Start in the
            # stationary hold, with half a second until the recorded release.
            move="Lower"
            at-=FPS//2
            held=events[i-1]["held"]
            require(events[i-1]["tick"]<=at and set(held)=={"e","enter"},
                    "Expected steady grips before lowering")
        else:
            continue
        keys=[]
        wait=[]
        for player,hand in enumerate(lesson.HANDS,1):
            if SEATS[seat] not in ("all",str(player)):
                continue
            for key in sorted(held,key=lambda k:k not in ("e","enter")):
                if key in hand:
                    # E and Enter also strike bells in a later stage. A grip
                    # alone identifies their physical key during the carry.
                    action,=[name for _,name in bindings[key] if name!="fire"]
                    wait.append(f"{player}:{action}")
                    keys.append(key.upper() if len(key)==1 else key.title())
        stops.append(dict(move=move,frame=event["frame"],picture=event["picture"],
                          at=at,keys=keys,wait=wait))
    require(len(stops)==8,"Expected eight carry lesson stops")
    return stops


def describe(number,stop):
    keys=" + ".join(stop["keys"]) or "no keys"
    return (f"{number}. {stop['move']} · clip frame {stop['frame']} · source picture "
            f"{stop['picture']} · start tick {stop['at']} · {keys}")


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    choose=parser.add_mutually_exclusive_group(required=True)
    choose.add_argument("--list",action="store_true",help="Show lesson stops for the selected seat")
    choose.add_argument("--stop",type=int,choices=range(1,9),help="Choose the move to practice")
    parser.add_argument("--seat",choices=SEATS,default="both")
    parser.add_argument("--capture",type=Path,help="New folder for the verified attempt")
    parser.add_argument("--for",type=int,dest="duration",help="Live ticks to play after handoff")
    parser.add_argument("--audio",choices=("on","off"))
    args=parser.parse_args(argv)
    try:
        moves=stops(args.project,args.seat)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    if args.list:
        for i,stop in enumerate(moves,1):
            print(describe(i,stop))
        return 0
    if args.capture is None:
        parser.error("Choose a new --capture directory outside the project")
    stop=moves[args.stop-1]
    command=[sys.executable,str(ROOT/"auteur"),"takeover",str(args.project.absolute()),
             "--case",lesson.CASE,"--player",SEATS[args.seat],"--at",str(stop["at"]),
             "--size","960x540","--capture",str(args.capture.absolute())]
    print(describe(args.stop,stop),file=sys.stderr)
    print({"amber":"You control Amber. Red follows the recording.",
           "red":"You control Red. Amber follows the recording.",
           "both":"You control both workers on one keyboard."}[args.seat],file=sys.stderr)
    if stop["wait"]:
        command+=["--wait-for",",".join(stop["wait"])]
        print("Hold "+" + ".join(stop["keys"])+" to start.",file=sys.stderr)
    if stop["move"]=="Hoist":
        print("Release G after the tap." if stop["wait"] else "Amber taps G automatically.",
              "The recorded lift starts about three seconds later.",file=sys.stderr)
    elif stop["move"]=="Lower":
        print("Hold until the start prompt clears. At RELEASE ALL KEYS let go and wait.",file=sys.stderr)
    else:
        print("Hold your grip through turns. Move on one axis at a time.",file=sys.stderr)
    print("Esc ends the attempt and starts replay verification.",file=sys.stderr,flush=True)
    if args.duration is not None:
        command+=["--for",str(args.duration)]
    if args.audio:
        command+=["--audio",args.audio]
    return subprocess.call(command)


if __name__=="__main__":
    sys.exit(main())
