"""Line up a recorded participant's requests with a simulation replay."""
from bisect import bisect_left
import hashlib
import re

from .project import digest, read, require, write_json


DEFAULT_MOVES = 120
MAX_MOVES = 600
JOURNEY_MOVES = 1800


def visual_budget(moves, handoff, journey=False):
    require(type(journey) is bool,"Invalid journey mode")
    ceiling = JOURNEY_MOVES if journey else MAX_MOVES
    require(type(moves) is int and 1<=moves<=ceiling,f"Use --moves from 1 to {ceiling}")
    require(not handoff or moves>=2,"A handoff needs at least two moves including observe")
    return moves


def validate(record):
    limit = visual_budget(record.get("move_limit",DEFAULT_MOVES),"handoff" in record,
                          record.get("journey",False))
    steps = record["actions"]
    require(isinstance(steps,list) and 1<=len(steps)<=limit,"Invalid observation count")
    start = record.get("handoff",{}).get("picture",0)
    require(type(start) is int and start>=0,"Invalid starting picture")
    audio = record.get("audio",False)
    require(type(audio) is bool,"Invalid audio mode")
    pause = record.get("pause_at_exit",False)
    require(type(pause) is bool,"Invalid pause mode")
    now = start
    for i,step in enumerate(steps):
        require(isinstance(step,dict),"Invalid observation")
        if i==0 and "handoff" in record:
            require(step.get("action")=="observe" and "ticks" not in step,"Missing handoff observation")
        else:
            n = step.get("ticks")
            kind = step.get("action")
            minimum = 3 if kind in ("click","tap") else 1
            require(kind in ("click","tap","hold","wait","mouse","pad") and type(n) is int and minimum<=n<=600,
                    "Invalid recorded action")
            now+=n
        if "requested" in step:
            require(pause and step["action"]!="observe" and type(step["requested"]) is int and
                    step["ticks"]<step["requested"]<=600,"Invalid shortened move")
        if audio and step["action"]!="observe":
            require(isinstance(step.get("wav"),str) and re.fullmatch("[0-9a-f]{64}",step["wav"]),
                    "Missing observation audio")
        else:
            require("wav" not in step,"Unexpected observation audio")
        require(type(step.get("picture")) is int and step["picture"]==now and
                isinstance(step.get("png"),str) and re.fullmatch("[0-9a-f]{64}",step.get("png","")),"Invalid observation sequence")
    require(now==record["ticks"] and now>start,"Incomplete observation sequence")


def attach(dest,case,spec,folder,record):
    """Preserve timings and digests only. Keep the actual images with their owner."""
    validate(record)
    for step in record["actions"]:
        path = folder/f"tick_{step['picture']:06}.png"
        require(path.is_file() and not path.is_symlink() and digest(path)==step["png"],
                f"Player picture {step['picture']} changed or missing")
    relative = f"takes/{case}.views.json"
    target = dest/relative
    require(not target.exists(),"Observation file already exists")
    data = {k:record[k] for k in ("engine","source","inputs","hashes","ticks","handoff",
                                        "audio","pause_at_exit","move_limit","journey") if k in record}
    data["actions"] = [{k:step[k] for k in ("action","ticks","picture","png","wav","requested") if k in step}
                       for step in record["actions"]]
    write_json(target,data)
    spec["observations"] = dict(file=relative,sha256=digest(target))


def windows(matches,times,first,last,limit):
    """Intersect runs of consecutive matching pictures with observation times."""
    groups=[]
    for tick in matches:
        if not groups or groups[-1][1]+1!=tick:
            groups.append([tick,tick])
        else:
            groups[-1][1]=tick
    results=[]
    skipped=outside=0
    for start,end in groups:
        i=bisect_left(times,start)
        j=bisect_left(times,end+1)
        if end<first or start>last:
            outside+=1
        elif i==j:
            skipped+=1
        if len(results)<limit:
            results.append(dict(start=start,end=end,shown=times[i:j],
                                previous=times[i-1] if i else None,
                                next=times[j] if j<len(times) else None))
    return dict(count=len(groups),unseen=skipped,outside=outside,
                truncated=len(groups)>limit,intervals=results)


def context(game,spec,stamp,rows,stream=None,*,matches=None,limit=12,spans=(),mix=None):
    """Describe historical observations. Current art may differ even at equal hashes."""
    entry = spec.get("observations")
    if entry is None:
        return {}
    path = game.local(entry["file"])
    require(digest(path)==entry["sha256"],"Observation file changed")
    record = read(path)
    validate(record)
    steps = record["actions"]
    times = [s["picture"] for s in steps]
    summary = dict(count=len(steps),first=times[0],last=times[-1],
                   same_inputs=record["inputs"]==stamp["inputs"],same_engine=record["engine"]==stamp["engine"])
    if record.get("pause_at_exit"):
        summary["shortened_moves"] = [dict(picture=s["picture"],requested=s["requested"],ticks=s["ticks"])
                                      for s in steps if "requested" in s]
    if record.get("audio"):
        summary["audio"] = dict(first=record.get("handoff",{}).get("picture",0),last=steps[-1]["picture"],
                                clips=sum("wav" in step for step in steps))
    if not summary["same_inputs"]:
        return dict(playtest=summary)
    if mix is not None:
        first,last,sha256 = mix
        segments = []
        start = record.get("handoff",{}).get("picture",0)
        for step in steps:
            if "wav" not in step:
                continue
            end = step["picture"]
            if first<=end and start<=last:
                clip = dict(start=start,end=end,sha256=step["wav"])
                if (start,end)==(first,last):
                    clip["same_wav"] = step["wav"]==sha256
                segments.append(clip)
            start=end+1
        summary["audio_clips"] = segments
    if stream is not None:
        from .evidence import frames
        h = hashlib.sha256()
        for d in frames(stream,{}):
            h.update(f"{d['tick']} {d['hash']}\n".encode())
            if d["tick"]==times[-1]:
                break
        summary["same_states"] = h.hexdigest()==record["hashes"]
    if matches is not None:
        first=times[0] if "handoff" in record else 0
        summary["event_windows"]=windows(matches,times,first,times[-1],limit)
    for span in spans:
        left = bisect_left(times,span["first"])
        right = bisect_left(times,span["last"]+1)
        span["observations"] = times[left:right]
    for row in rows:
        t = row["picture"]
        i = bisect_left(times,t)
        if i==len(times):
            observation = dict(status="after_finish",previous=times[-1])
        elif not i and "handoff" in record and t<times[0]:
            observation = dict(status="before_handoff",next=times[0])
        else:
            step = steps[i]
            observation = dict(status="shown" if times[i]==t else "between" if i else "before_first",
                               action=step["action"],start=times[i]-step.get("ticks",0),end=times[i])
            if times[i]==t:
                observation["png"] = step["png"]
                if "sha256" in row:
                    observation["same_png"] = row["sha256"]==step["png"]
        row["observation"] = observation
    return dict(playtest=summary)
