"""Optional keyboard suggestions for taking over on the selected reel picture."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import tempfile

from .evidence import frames
from .index import lines
from .player import KEYS
from .project import require
from .trace import actions


def keyboard(path):
    """Only physical keys with wholly digital effects on one seat are eligible."""
    players=set()
    by_key=defaultdict(set)
    for _,fields in lines(path):
        require(len(fields) in (2,3),"Expected key action [player] in play.keys")
        key,action=fields[:2]
        seat=fields[2] if len(fields)==3 else "1"
        require(seat in ("1","2","3","4"),"Expected a player numbered 1 to 4")
        players.add(int(seat))
        if key in KEYS:
            by_key[key].add((int(seat),action))
    require(players,"No controls in play.keys")
    hands=defaultdict(list)
    for key,bindings in by_key.items():
        who={seat for seat,_ in bindings}
        if len(who)==1 and all(re.fullmatch(r"[a-z0-9_]{1,63}",a) and
                              not a.startswith(("pointer_","text_")) for _,a in bindings):
            hands[next(iter(who))].append((key,frozenset(a for _,a in bindings)))
    for choices in hands.values():
        choices.sort(key=lambda item:(-len(item[1]),item[0]))
    return sorted(players),hands


def hints(hands,raw):
    """Show one equivalent set of keys per seat. Never publish pointer or text input."""
    active=defaultdict(set)
    for pair,value in actions(raw).items():
        seat,action=pair.split(":")
        if action.startswith(("pointer_","text_")):
            continue
        active[int(seat)].add((action,value))
    keys=[]
    for seat in sorted(active):
        needed={name for name,value in active[seat] if value==1}
        if len(needed)!=len(active[seat]):
            continue
        selected=[]
        held=set()
        for key,bound in hands.get(seat,()):
            if bound<=needed and not bound<=held:
                selected.extend([seat,action,key.upper()] for action in sorted(bound-held))
                held.update(bound)
        if held==needed:
            keys.extend(selected)
    return keys


def opening_inputs(game,case,pictures,hands):
    """Verify every pictured state. Row T+1 describes the controls applied from T."""
    spec=game.cases[case]
    start=min(pictures)
    end=min(max(pictures)+1,spec["ticks"])
    stage=spec.get("stage")
    result={}
    with tempfile.TemporaryDirectory() as work:
        trace=Path(work)/"trace"
        args=["--inputs",game.local(spec["inputs"]),"--from",str(start),"--ticks",str(end-start),
              "--trace",trace,"--hashes",Path(work)/"hashes"]
        if stage:
            args.extend(["--levels",game.local(stage+".levels")])
        game.run("run",args,stage,capture_output=True,text=True,timeout=300)
        with trace.open() as stream:
            for tick,row in zip(range(start,end+1),frames(stream,{},start),strict=True):
                if tick in pictures:
                    require(row["hash"]==pictures[tick],f"Controls replay differs at {case} picture {tick}")
                if tick>start and tick-1 in pictures:
                    result[tick-1]=hints(hands,row["raw"])
    return result


def handoff(game,report,table):
    players,hands=keyboard(game.local("play.keys"))
    states=defaultdict(dict)
    order=[]
    with table.open(encoding="utf-8",newline="") as stream:
        rows=csv.DictReader(stream,delimiter="\t")
        for shot in report["shots"]:
            case=shot["case"]
            for t in range(shot["start"],shot["end"]+1):
                row=next(rows,None)
                require(row and row["case"]==case and int(row["picture"])==t and int(row["frame"])==len(order),
                        "Unexpected frame in takeover map")
                require(states[case].setdefault(t,row["state"])==row["state"],"Conflicting states in takeover map")
                order.append((case,t))
        require(next(rows,None) is None,"Extra frames in takeover map")
    controls={case:opening_inputs(game,case,pictures,hands) for case,pictures in states.items()}
    changes=[]
    size=0
    for frame,(case,t) in enumerate(order):
        keys=controls[case].get(t,[])
        if not changes or changes[-1][1]!=keys:
            row=[frame,keys]
            size+=len(json.dumps(row))+2
            require(size<=2*1024*1024,"Takeover hints exceed 2 MiB. Shorten the reel or omit --controls.")
            changes.append(row)
    return dict(players=players,changes=changes)
