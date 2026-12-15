"""Connect a local movie frame to a verified input boundary, without decoding video."""
import csv
from pathlib import Path
import tempfile

from .footage import checked_row
from .project import digest, inventory, read, require
from .reel import plan
from .trace import fingerprint


def _frame(path, shots, frame):
    with path.open(encoding="utf-8",newline="") as stream:
        rows=csv.reader(stream,delimiter="\t",strict=True)
        require(next(rows,None)==["frame","shot","case","picture","state","png_sha256"],
                "Invalid reel frame map header")
        for number,shot in enumerate(shots,1):
            for picture in range(shot["start"],shot["end"]+1):
                n=shot["offset"]+picture-shot["start"]
                row=checked_row(rows,n,number,shot["case"],picture)
                if n==frame:
                    result=dict(frame=n,shot=number,case=shot["case"],picture=picture,state=row[4])
        require(next(rows,None) is None,"Extra rows in reel frame map")
        return result


def _context(game, spec, path, log, start, hashes, request):
    """Describe the selected picture separately from the step that led to it."""
    from .evidence import frames, timeline_cues
    from .index import Index
    from .layout import controls
    from .requests import groups, select_requests
    from .trace import captures

    with path.open() as stream:
        rows=list(frames(stream,timeline_cues(game,spec),start))
    require([[str(d["tick"]),d["hash"]] for d in rows]==hashes,"Context trace differs from replay")
    current=rows[-1]
    at=current["tick"]

    def boxes(row):
        items=controls(row).values()
        return sorted(({k:v for k,v in item.items() if k!="overlaps"} for item in items),
                      key=lambda b:not (b["active"] or b["hovered"] or b["clipped"]))

    result=dict(level=current["level"],local=current["local"],event=current["event"],
                controls=boxes(current),sounds=current["sounds"],decision=None)
    observed,index=[],None
    if at:
        before=rows[0]
        origin,local,observed=groups(log,at)
        require((origin,local)==(before["level"],before["local"]),"Wrong stage for observed commands")
        index=Index(game)
        issued=[]
        for rule,commands in observed:
            if commands:
                targets=[":".join(c.split()[:2]) for c in commands if c.startswith(("control ","sound "))]
                if len(targets)>8:
                    # Late cues would otherwise be hidden by a long list of HUD buttons.
                    targets.sort(key=lambda t:not t.startswith("sound:"))
                issued.append(dict(rule=rule,definitions=index.nodes.get("rule:"+rule,[]),
                                   requests=len(commands),targets=targets))
        # Only adjacent pictures are available. Hold duration would require the whole prefix.
        sample,=captures(rows,game,spec,{at},())
        state=sample["raw_state"]
        decision=dict(tick=at-1,level=origin,local=local,rules=issued,inputs=spec["inputs"],
                      edits=sample["input_edits"],raw=sample["raw"],applied=sample["applied"],
                      pressed=state["pressed"],released=state["released"])
        if current["local"]==0:
            # Even a same-level restart replaces last_input and the interface.
            decision.update(applied=None,prior_controls=boxes(before))
        else:
            # Values on either side of a scene cut belong to different worlds.
            # Keep the actual observation independent of the requested number.
            writes=[]
            for rule,commands in observed:
                for command in commands:
                    if not command.startswith("set "):
                        continue
                    _,key,value=command.split()
                    old,new=before["values"].get(key),current["values"].get(key)
                    if old!=new:
                        writes.append(dict(rule=rule,key=key,requested=value,before=old,after=new))
            decision["writes"]=writes
        result.update(decision=decision,scope="Requests precede merging and physics. Targets list controls and sounds. "
                      "Writes show requests for values that changed within a stage. A match does not establish cause.")
    if request is not None:
        result["requests"]=select_requests(observed,index,request,8)

    truncated=False
    def compact(value):
        nonlocal truncated
        if isinstance(value,dict):
            return {k:compact(v) for k,v in value.items()}
        if isinstance(value,list):
            truncated |= len(value)>8
            return [compact(v) for v in value[:8]]
        if isinstance(value,str) and len(value)>128:
            truncated=True
            return value[:127]+"…"
        return value
    scope=result.pop("scope",None)
    output=compact(result)
    if scope is not None:
        output["scope"]=scope
    return dict(output,truncated=truncated or output.get("requests",{}).get("truncated",False)),current


def replay_picture(game, key, at, expected, *, context=True, request=None):
    """Check one picture and optionally explain its preceding step in the same replay."""
    if request is not None:
        from .requests import check_query
        check_query(request)
        context=True
    spec=game.cases[key]
    stage=spec.get("stage")
    with tempfile.TemporaryDirectory() as work:
        states=Path(work)/"state"
        start=at-1 if at and context else at
        args=["--inputs",game.local(spec["inputs"]),"--from",str(start),"--ticks",str(at-start),"--hashes",states]
        if context:
            trace=Path(work)/"trace"
            args.extend(["--trace",trace,"--details","layout"])
            if at:
                args.extend(["--requests",str(at)])
        if stage:
            args.extend(["--levels",game.local(stage+".levels")])
        log=game.run("run",args,stage,capture_output=True,text=True,timeout=300).stdout
        hashes=[s.split() for s in states.read_text().splitlines()]
        require(len(hashes)==at-start+1 and hashes[-1]==[str(at),expected],
                f"Replay differs at {key} picture {at}")
        if context:
            return _context(game,spec,trace,log,start,hashes,request)


def resolve(game, folder, frame, *, context=False, request=None):
    root=folder.resolve()
    def file(name):
        path=root/name
        require(path.resolve()==path and path.is_file(),f"Missing or linked reel file {name}")
        return path

    def stamp(path):
        status=path.stat()
        return status.st_dev,status.st_ino,status.st_size,status.st_mtime_ns,status.st_ctime_ns

    receipt=digest(file("report.json"))
    report=read(file("report.json"))
    shots=read(file("shots.json"))
    try:
        size=f"{report['width']}x{report['height']}"
        expected=plan(game,shots,size)
        require(type(frame) is int and 0<=frame<expected["pictures"],
                f"Choose reel frame 0–{expected['pictures']-1}")
        require(all(type(report[k]) is int and report[k]==expected[k] for k in ("width","height","fps","pictures")) and
                isinstance(report["shots"],list) and len(report["shots"])==len(shots),"Reel plan changed")
        for shot,old in zip(expected["shots"],report["shots"]):
            require(old["inputs"]==shot["inputs"],f"Reel recording changed for {shot['case']}")
            if "last_playable" in old:
                require(old["last_playable"]==shot["last_playable"],"Reel takeover range changed")
            require(all(old[k]==shot[k] and type(old[k]) is type(shot[k])
                        for k in ("case","offset","start","end","pictures")),"Reel shot list changed")
        require(report["source"]==fingerprint(inventory(game.root)),
                "Reel source changed. Restore the original project or render a new reel.")
        require(report["engine"]==digest(game.engine),"Reel engine changed. Select the original AUTEUR_ENGINE.")
        media={}
        for name in ("film.mp4","timeline.wav","frames.tsv"):
            proof=report["files"][name]
            path=file(name)
            media[name]=stamp(path)
            require(path.stat().st_size==proof["bytes"] and digest(path)==proof["sha256"],
                    f"Reel {name} changed")
        result=_frame(file("frames.tsv"),expected["shots"],frame)
    except (KeyError,TypeError,csv.Error) as exc:
        raise ValueError(f"Invalid reel report or frame map: {exc}") from exc

    key,at=result["case"],result["picture"]
    spec=game.cases[key]
    detail=replay_picture(game,key,at,result["state"],context=context,request=request)
    if detail is not None:
        result["context"]=detail[0]
    require(report["source"]==fingerprint(inventory(game.root)) and report["engine"]==digest(game.engine)
            and receipt==digest(file("report.json")) and shots==read(file("shots.json"))
            and all(stamp(file(name))==before for name,before in media.items()),
            "Project, engine or reel changed during verification")
    result.update(receipt=receipt,source=report["source"],engine=report["engine"],
                  size=size,takeover_tick=None,trace=f"./game trace --case {key} --at {at}")
    if at==spec["ticks"]:
        result["reason"]="Final picture of the recording. Choose an earlier frame to take over."
    elif not (game.root/"play.keys").is_file():
        result["reason"]="Missing play.keys for takeover"
    else:
        result["takeover_tick"]=at
    return result
