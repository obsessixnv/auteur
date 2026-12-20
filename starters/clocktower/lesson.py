"""Publish the scripted four-key Clocktower carry with a synchronized keyboard."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from authoring.index import lines
from authoring.project import Project, destination, digest, inventory, require
from authoring.recording import parse_recording, recording_file
from authoring.reel import reel
from authoring.trace import fingerprint


CASE="four-keys"
TAKE=Path(__file__).with_name(CASE+".log")
START,END=1619,4109
# The lesson names physical keys. Refuse to teach it over different controls.
HANDS=(dict(w="forward",a="left",s="back",d="right",e="grab fire",g="hoist"),
       dict(up="forward",left="left",down="back",right="right",enter="grab fire"))


def keyboard(path):
    bindings={key:set() for hand in HANDS for key in hand}
    for _,(key,action,*owner) in lines(path):
        if key in bindings:
            bindings[key].add((owner[0] if owner else "1",action))
    for player,hand in enumerate(HANDS,1):
        for key,actions in hand.items():
            require(bindings[key]=={(str(player),a) for a in actions.split()},
                    f"Expected Clocktower keyboard bindings for {key}")
    return bindings


def changes(path,bindings,start=START,end=END):
    """One edit batch per input tick, reflected in the following source picture."""
    batches=defaultdict(list)
    for _,(tick,player,*edits) in lines(path):
        batches[int(tick)+1].extend((player,edit) for edit in edits)
    active=set()
    events=[]
    held=[]

    def chord(picture):
        held=[key for key,actions in bindings.items() if actions<=active]
        require(active==set().union(*(bindings[key] for key in held)),
                f"Input at picture {picture} has no exact keyboard chord")
        return held

    # An earlier press may still be down when the shot starts. A held key
    # only counts as a new press when it changed on this picture.
    for picture in sorted(set(batches) | {start}):
        if picture>end:
            break
        if picture==start:
            held=chord(picture-1)
        for player,edit in batches[picture]:
            require(edit[0] in "+-" and edit[1:].isidentifier(),"Expected digital input edits")
            action=player,edit[1:]
            if edit[0]=="+":
                active.add(action)
            else:
                active.discard(action)
        if picture<start:
            continue
        before,held=held,chord(picture)
        if picture==start or held!=before:
            events.append(dict(frame=picture-start,picture=picture,tick=picture-1,held=held,
                               press=[k for k in held if k not in before],
                               release=[k for k in before if k not in held]))
    return events


def page(data):
    template=Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    payload=json.dumps(data,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    return template.replace("__DATA__",payload)


def lesson(project,out,reuse=None):
    game=Project(project)
    require(not out.resolve().is_relative_to(game.root),"Publish outside the game")
    require(reuse is None or not out.resolve().is_relative_to(reuse.resolve()),
            "Publish outside the source reel")
    files=inventory(game.root)
    spec=game.cases.get(CASE)
    ticks,_=parse_recording(recording_file(TAKE))
    take_hash=digest(TAKE)
    require(spec and not spec.get("stage") and spec["ticks"]==ticks and
            digest(game.local(spec["inputs"]))==take_hash,"Expected the original four-keys campaign")
    events=changes(game.local(spec["inputs"]),keyboard(game.local("play.keys")))
    shots=[dict(case=CASE,start=START,end=END)]
    with destination(out) as folder:
        film=folder/"film"
        report=reel(game,shots,film,"960x540",keep_frames=True,reuse=reuse)
        require(report["source"]==fingerprint(files) and report["shots"][0]["inputs"]==take_hash,
                "Game changed while preparing the lesson")
        data=dict(case=CASE,keys=[list(hand) for hand in HANDS],events=events,
                  receipt=digest(film/"report.json"),input_sha256=take_hash,
                  bindings_sha256=files["play.keys"],width=report["width"],height=report["height"],
                  count=report["pictures"],fps=report["fps"],retained=report["kept_frames"])
        (folder/"index.html").write_text(page(data),encoding="utf-8",newline="\n")
    return dict(page=str(out/"index.html"),case=CASE,start=START,end=END,pictures=data["count"],
                changes=sum(bool(e["press"] or e["release"]) for e in events),
                max_keys=max(len(e["held"]) for e in events),receipt=data["receipt"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--reuse",type=Path,help="Use a matching 960×540 reel with retained frames")
    args=parser.parse_args()
    print(json.dumps(lesson(args.project,args.folder,args.reuse),indent=2))
