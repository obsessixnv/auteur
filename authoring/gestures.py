"""Convert timestamped 2D joints into verified digital game inputs offline."""
from contextlib import nullcontext
from decimal import Decimal
import json
from pathlib import Path
import re
import tempfile

from . import evidence
from .index import lines
from .probe import observed
from .project import ENGINE, Project, copy_source, destination, digest, inventory, read, require, write_json
from .trace import fingerprint


# Normalized image coordinates, increasing downwards. Decimal subtraction keeps
# the inclusive 0.1 and 0.04 thresholds stable for human-authored decimals.
PRESS = Decimal("0.10")
RELEASE = Decimal("0.04")
CONFIDENCE = 0.70
TIMEOUT = 6  # Hold through a short dropout, release after 100 ms at 60 Hz.


def joint(name):
    require(isinstance(name,str) and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,62}",name),
            f"Invalid joint name {name!r}")


def digital_keys(game):
    bindings = set()
    for _,(_,action,*seat) in lines(game.local("play.keys")):
        key,_,value = action.partition("=")
        if value in ("","1"):
            bindings.add(f"{seat[0] if seat else '1'}:{key}")
    return bindings


def mappings(controls,bindings):
    require(isinstance(controls,dict) and 1<=len(controls)<=16,"Use 1–16 mapped controls")
    stats = {}
    for key,spec in controls.items():
        require(re.fullmatch(r"[1-4]:[a-z_][a-z0-9_]*",key) and key in bindings,
                f"Choose a digital PLAYER:ACTION bound in play.keys, got {key!r}")
        require(isinstance(spec,dict) and len(spec)==2 and "point" in spec and
                bool(spec.keys() & {"above","below","left_of","right_of"}),
                "Use point and exactly one of above, below, left_of or right_of")
        direction, = spec.keys()-{"point"}
        joint(spec["point"])
        joint(spec[direction])
        require(spec["point"]!=spec[direction],"Use two different joints for each control")
        stats[key] = dict(spec,reliable=0,presses=0,timeouts=0,held_ticks=0)
    return stats


def annotate(game,case,config,out):
    """Prepare a local video annotation page. Never embed source observations."""
    require(config.is_file() and config.stat().st_size<=16*1024*1024,"Use a local pose JSON file up to 16 MiB")
    data = read(config)
    require(isinstance(data,dict) and set(data) in ({"format","controls"},{"format","controls","frames"})
            and type(data["format"]) is int and data["format"]==1,
            "Expected pose format 1 with controls and optional frames")
    mappings(data["controls"],digital_keys(game))
    ticks = game.cases[case]["ticks"]
    require(ticks>0,"Choose a case with input ticks")
    view = dict(format=1,title=game.data["title"],case=case,ticks=ticks,controls=data["controls"])
    return annotation_page(game,view,out)


def annotation_page(game,view,out):
    require(not out.resolve().is_relative_to(game.root),"Export outside this game")
    page = Path(__file__).with_name("pose.html").read_text()
    encoded = json.dumps(view,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    with destination(out) as folder:
        (folder/"index.html").write_text(page.replace("__DATA__",encoded),encoding="utf-8",newline="\n")
    return out/"index.html"


def samples(data,ticks,bindings,*,track=None,resumes=False):
    raw,summary = _recognize(data,ticks,bindings,track=track)
    stats = summary["controls"]
    require(resumes or not raw[-1],"Return active joints to neutral or leave time for release before the final input tick")
    for key,stat in stats.items():
        require(stat["reliable"],f"No confident joint pair for {key}")
    require(any(s["presses"] for s in stats.values()),"No gesture activated a control")
    return raw,summary


def _interval(ticks,at,duration):
    if at is None and duration is None:
        return 0,ticks
    require(type(at) is int and at>=0 and type(duration) is int and duration>0,
            "Use --at with a nonnegative input tick and --for with a positive tick count")
    require(at+duration<=ticks,f"Gesture clip extends past the case's {ticks} input ticks")
    return at,at+duration


def calibrate(game,case,poses,*,at=None,duration=None):
    """Rehearse every mapping. Keep rejected controls inspectable, never replay or change the take."""
    require(poses.is_file() and poses.stat().st_size<=16*1024*1024,"Use a local pose JSON file up to 16 MiB")
    ticks = game.cases[case]["ticks"]
    if duration is not None and at is None:
        at = 0
    start,end = _interval(ticks,at,duration)
    sha = digest(poses)
    raw,summary = _recognize(read(poses),end-start,digital_keys(game),check=True)
    if duration is not None:
        summary["clip"] = dict(at=start,ticks=duration,resumes=end<ticks,held=sorted(raw[-1]))
    require(digest(poses)==sha,"Poses changed during calibration")
    for key,stat in summary["controls"].items():
        peak = stat.pop("peak",None)
        if peak is not None:
            stat["peak"] = dict(ms=stat["peak_ms"],distance=float(peak),shortfall=float(max(0,PRESS-peak)))
            del stat["peak_ms"]
        issues = []
        if not stat["reliable"]:
            issues.append("no_confident_pair")
        elif not stat["presses"]:
            issues.append("below_press")
        if stat["timeouts"]:
            issues.append("timeout")
        if end==ticks and key in raw[-1]:
            issues.append("held_at_end")
        stat["issues"] = issues
    return dict(case=case,ticks=ticks,pose_sha256=sha,press=float(PRESS),release=float(RELEASE),
                confidence=CONFIDENCE,timeout_ticks=TIMEOUT,
                passed=all(not s["issues"] for s in summary["controls"].values()),**summary)


def pose_frames(data):
    require(isinstance(data,dict) and data.keys()=={"format","controls","frames"} and
            type(data["format"]) is int and data["format"]==1,
            "Expected pose format 1 with controls and frames")
    frames = data["frames"]
    require(isinstance(frames,list) and 1<=len(frames)<=72000,"Use 1–72000 timestamped frames")
    previous = -1
    for frame in frames:
        require(isinstance(frame,dict) and frame.keys()=={"ms","joints"},
                "A frame needs an integer ms timestamp and joints")
        ms,points = frame["ms"],frame["joints"]
        require(type(ms) is int and ms>previous,"Use nonnegative, strictly increasing integer milliseconds")
        previous = ms
        require(isinstance(points,dict) and len(points)<=128,"Use up to 128 joints per frame")
        for key,p in points.items():
            joint(key)
            require(isinstance(p,list) and len(p)==3 and
                    all(type(n) in (int,float) and 0<=n<=1 for n in p),
                    f"Expected normalized [x, y, confidence] for {key} at {ms} ms")
    return frames


def _recognize(data,ticks,bindings,*,track=None,check=False):
    frames = pose_frames(data)
    controls = data["controls"]
    stats = mappings(controls,bindings)
    pairs = []
    for key,spec in controls.items():
        direction, = spec.keys()-{"point"}
        axis = 0 if direction in ("left_of","right_of") else 1
        sign = 1 if direction in ("left_of","above") else -1
        pairs.append((key,stats[key],spec[direction],axis,sign))

    if check:
        last = {}
        for stat in stats.values():
            stat.update(missing_point=0,missing_reference=0,neither=0,weak=0,review=[])
    poses = {}
    for frame in frames:
        tick = (frame["ms"]*60+999)//1000  # Never read a pose before its observation time.
        require(tick<ticks,"Pose falls outside the case's input ticks")
        poses[tick] = frame  # Most recent frame available at this tick wins.

    held,expires,raw = {},{},[]
    if track is not None:
        track.update(frames={},timeouts={},held=[])
        mapped = {name for spec in controls.values() for name in spec.values()}
    for tick in range(ticks):
        frame = poses.get(tick)
        points = frame["joints"] if frame else {}
        weak = timeout = mask = 0
        for index,(key,stat,reference,axis,sign) in enumerate(pairs):
            a,b = points.get(stat["point"]),points.get(reference)
            if a and b and min(a[2],b[2])>=CONFIDENCE:
                stat["reliable"]+=1
                expires[key]=tick+TIMEOUT
                distance = sign*(Decimal(str(b[axis]))-Decimal(str(a[axis])))
                if check:
                    last[key] = frame["ms"]
                    if "peak" not in stat or distance>stat["peak"]:
                        stat.update(peak=distance,peak_ms=frame["ms"])
                if distance>=PRESS and key not in held:
                    held[key]=1
                    stat["presses"]+=1
                elif distance<=RELEASE:
                    held.pop(key,None)
            else:
                if check and frame:
                    kind = "weak" if a and b else "missing_reference" if a else "missing_point" if b else "neither"
                    stat[kind]+=1
                    if kind!="neither" and len(stat["review"])<8:
                        stat["review"].append(dict(ms=frame["ms"],issue=kind))
                if a and b:
                    weak |= 1<<index
                if key in held and tick>=expires[key]:
                    del held[key]
                    if check and not stat["timeouts"]:
                        stat["first_timeout"] = dict(tick=tick,last_reliable_ms=last[key],
                                                     deadline_ms=tick*1000//60)
                    stat["timeouts"]+=1
                    timeout |= 1<<index
            if key in held:
                stat["held_ticks"]+=1
                mask |= 1<<index
        raw.append(held.copy())
        if track is not None:
            # Keep only the selected joints and the importer's own decisions.
            if frame:
                visible = {k:p for k,p in points.items() if k in mapped}
                track["frames"][tick] = dict(ms=frame["ms"],joints=visible,weak=weak)
            if timeout:
                track["timeouts"][tick] = timeout
            track["held"].append(mask)
    return raw,dict(controls=stats,frames=len(frames),coalesced=len(frames)-len(poses))


def gestures(game,case,poses,out=None,*,player=None,at=None,duration=None):
    """Replace all inputs or one seat on a private replay.

    With at and duration, replace that seat on input ticks [at, at+duration).
    Start neutral, with pose time zero at tick at. The first excluded tick
    resumes the recorded controls, even across a hold. A clip reaching the
    end of the case must release every gesture by the final input tick.
    """
    require(player is None or (type(player) is int and 1<=player<=4),
            "Choose a player from 1 to 4")
    clipped = at is not None or duration is not None
    if clipped:
        require(player is not None,"Choose --player for a gesture clip")
    if out is not None:
        require(not out.resolve().is_relative_to(game.root),"Export outside this game")
    require(poses.is_file() and poses.stat().st_size<=16*1024*1024,"Use a local pose JSON file up to 16 MiB")
    pose_sha = digest(poses)
    data = read(poses)
    files,engine = inventory(game.root),digest(ENGINE)
    with (destination(out) if out is not None else nullcontext()) as exported, tempfile.TemporaryDirectory() as work:
        root = Path(work)
        copy_source(game.root,root/"game")
        trial = Project(root/"game")
        require(inventory(trial.root)==files,"Source changed while preparing gesture replay")
        ticks = trial.cases[case]["ticks"]
        start,end = _interval(ticks,at,duration)
        track = {} if exported else None
        raw,summary = samples(data,end-start,digital_keys(trial),track=track,resumes=end<ticks)
        if player is not None:
            prefix = f"{player}:"
            require(all(key.startswith(prefix) for key in summary["controls"]),
                    f"Map gestures only to player {player}")
            # Replay first. Text logs can encode several changes at a tick and
            # held controls can span levels. Preserve the observed raw stream.
            before = root/"original"
            before.mkdir()
            original,states,_ = evidence.replay(trial,case,before)
            rows = observed(before/"trace")
            require(len(rows)==ticks+1,"Incomplete reference for recorded players")
            proposal = raw
            raw = [previous for _,_,previous in rows[1:]]
            changed = 0
            for tick,sample in enumerate(proposal,start):
                previous = raw[tick]
                sample.update((k,v) for k,v in previous.items() if not k.startswith(prefix))
                changed += sample!=previous
                raw[tick] = sample
            summary["seat"] = dict(player=player,changed_ticks=changed,
                inputs=files[trial.cases[case]["inputs"]],result=original["result"],score=original["score"])
            if clipped:
                summary["seat"]["clip"] = dict(at=start,ticks=duration)
                if track is not None:
                    # The review follows the full replay. Highlight only gesture inputs.
                    for field in ("frames","timeouts"):
                        track[field] = {start+i:v for i,v in track[field].items()}
                    track["held"] = [0]*start+track["held"]+[0]*(ticks-end)
        take = root/"take.log"
        take.write_text("".join(evidence.input_changes(raw)),newline="\n")
        result,actual,_ = evidence.replay(trial,case,root,inputs=take)
        if player is not None:
            first = next((i for i,(a,b) in enumerate(zip(states,actual,strict=True)) if a!=b),None)
            require(changed or first is None,"Unchanged controls produced different states")
            require(first is None or first>start,"Replay changed before the gesture could affect it")
            summary["seat"]["first_changed_picture"] = first
        captured = observed(root/"trace")
        require(len(captured)==ticks+1 and all(row[2]==sample for row,sample in zip(captured[1:],raw,strict=True)),
                "Replay did not reproduce every pose-derived input")
        require(digest(poses)==pose_sha and digest(ENGINE)==engine and inventory(game.root)==files,
                "Poses, engine or source changed during replay")
        del result["seconds"]  # Keep the exported report reproducible.
        report = dict(case=case,ticks=ticks,source=fingerprint(files),engine=engine,pose_sha256=pose_sha,
                      proposed_sha256=digest(take),result=result,passed=result["passed"],**summary)
        if exported:
            (exported/"take.log").write_bytes(take.read_bytes())
            write_json(exported/"report.json",report)
            page = Path(__file__).with_suffix(".html").read_text()
            payload = json.dumps(dict(title=trial.data.get("title",case),report=report,**track),
                                 allow_nan=False,separators=(",",":")).replace("<","\\u003c")
            (exported/"index.html").write_text(page.replace("__DATA__",payload),encoding="utf-8",newline="\n")
        return report
