"""Summarize measured values and contact spans on each distinct level visit."""
from collections import Counter
import math

from .evidence import frames, timeline_cues
from .index import lines
from .project import require
from .trace import recorded


def entry_motion(first,second):
    """Compare the incoming world view with the first update inside that world."""
    def camera(text):
        parts=text.split()
        if len(parts)!=8:
            return None
        eye=tuple(map(float,parts[1:4]))
        direction=tuple(float(n)-e for n,e in zip(parts[4:7],eye))
        length=math.hypot(*direction)
        if not length:
            return None
        return eye,tuple(x/length for x in direction),float(parts[7])
    a,b=camera(first),camera(second)
    if a is None or b is None:
        return None
    # Unit vectors give a stable angle even when the change is tiny.
    return dict(distance=math.dist(a[0],b[0]),
                turn_degrees=math.degrees(2*math.asin(min(1,math.dist(a[1],b[1])/2))),
                fov_change_degrees=b[2]-a[2])


def summarize_flags(attempt, flags):
    changes=sorted((dict(value=k,**info) for k,info in flags.items() if info["changes"]),
                   key=lambda r:(r["first"],r["value"]))
    attempt["binary_changes"]=changes[:12]
    attempt["other_changes"]=max(0,len(changes)-12)


def visits(project,case,stage=None,values="",body=None,contact=None,baseline=None,limit=20):
    fields=list(dict.fromkeys(k.strip() for k in values.split(",") if k.strip()))
    require(len(fields)<=12 and 1<=limit<=100,"Use up to 12 values and 1–100 visits")
    pair=body is not None or contact is not None
    if pair:
        require(body is not None and contact is not None and body!=contact and min(body,contact)>=0,
                "For contacts specify both body and contact with distinct nonnegative IDs")
    with recorded(project,case,baseline) as (game,stream,info):
        require(stage is None or stage in game.worlds,"Unknown stage")
        eligible=set()
        if pair:
            for level,path in game.worlds.items():
                ids={k for _,(k,*_) in lines(path) if k.endswith(".body")}
                if {f"{body}.body",f"{contact}.body"}<=ids:
                    eligible.add(level)
            require(eligible and (stage is None or stage in eligible),"No stage declares both contact bodies")
            keys={f"{body}:{contact}",f"{contact}:{body}"}
        order=Counter()
        selected=[]
        total=0
        attempt=None
        flags={}
        seen=set()
        for row in frames(stream,timeline_cues(game,game.cases[case])):
            level,t=row["level"],row["tick"]
            if row["local"]==0:
                if attempt:
                    attempt["exit"]=row["event"]
                    attempt["exit_picture"]=t
                    summarize_flags(attempt,flags)
                attempt=None
                order[level]+=1
                if stage is None or stage==level:
                    total+=1
                    flags={k:dict(initial=int(v),last=int(v),first=None,changes=0)
                           for k,v in row["values"].items() if v in ("0","1")}
                    opening=row["view"]
                    attempt=dict(entry_camera=None,stage=level,visit=order[level],start=t,entry=row["event"],exit=None,exit_picture=None,
                                 values={k:None for k in fields})
                    if len(selected)<limit:
                        selected.append(attempt)
                    if pair:
                        attempt["contact"]=None
                        if level in eligible:
                            attempt["contact"]=dict(samples=0,first=None,last=None,intervals=0)
            if attempt is None:
                continue
            if t==attempt["start"]+1:
                attempt["entry_camera"]=entry_motion(opening,row["view"])
            attempt.update(end=t,pictures=t-attempt["start"]+1,last_hash=row["hash"])
            for k in list(flags):
                v=row["values"].get(k)
                if v not in ("0","1"):
                    del flags[k]
                elif int(v)!=flags[k]["last"]:
                    flag=flags[k]
                    if not flag["changes"]:
                        flag["first"]=t
                    flag.update(last=int(v),changes=flag["changes"]+1)
            if pair and attempt["contact"] is not None:
                require("contacts" in row,"This engine cannot observe contact pairs")
                if not keys.isdisjoint(row["contacts"].split()):
                    record=attempt["contact"]
                    if record["first"] is None:
                        record["first"]=t
                    if record["last"]!=t-1:
                        record["intervals"]+=1
                    record.update(samples=record["samples"]+1,last=t)
            for k in fields:
                if k not in row["values"]:
                    continue
                seen.add(k)
                value=float(row["values"][k])
                item=attempt["values"][k]
                if item is None:
                    item=attempt["values"][k]=dict(initial=value,first_change=None,first_nonzero=None,
                                                   peak=value,peak_picture=t)
                if value!=item["initial"] and item["first_change"] is None:
                    item["first_change"]=t
                if value and item["first_nonzero"] is None:
                    item["first_nonzero"]=t
                if value>item["peak"]:
                    item.update(peak=value,peak_picture=t)
                item["last"]=value
        if attempt:
            summarize_flags(attempt,flags)
        require(total>0,"No matching visits in this recording")
        require(set(fields)==seen,f"No observations for {sorted(set(fields)-seen)}")
        return dict(case=case,baseline=baseline,stamp=info["stamp"],result=info["result"]["result"],
                    score=info["result"]["score"],total=total,truncated=len(selected)<total,visits=selected,
                    pair=[body,contact] if pair else None,
                    timing="Inclusive global pictures. Picture N is the state at tick N, after input N-1. "
                           "An exit picture begins the next visit. Contacts count pictures, including persistent contact. "
                           "Check binary_changes and requested values for earlier failures. Contact alone does not establish cause.")
