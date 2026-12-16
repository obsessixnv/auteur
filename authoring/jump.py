"""Connect a local movie frame to a verified input boundary, without decoding video."""
from collections import deque
import csv
import io
from pathlib import Path
import tempfile

from .footage import checked_row
from .project import Project, copy_source, digest, inventory, read, require
from .reel import plan
from .trace import fingerprint


def _frame(path, shots, frame, prefix=None):
    target=next(s for s in shots if s["offset"]<=frame<s["offset"]+s["pictures"])
    end=target["start"]+frame-target["offset"]
    with path.open(encoding="utf-8",newline="") as stream:
        rows=csv.reader(stream,delimiter="\t",strict=True)
        require(next(rows,None)==["frame","shot","case","picture","state","png_sha256"],
                "Invalid reel frame map header")
        for number,shot in enumerate(shots,1):
            for picture in range(shot["start"],shot["end"]+1):
                n=shot["offset"]+picture-shot["start"]
                row=checked_row(rows,n,number,shot["case"],picture)
                if prefix is not None and shot["case"]==target["case"] and picture<=end:
                    require(prefix.setdefault(picture,row[4])==row[4],"Repeated reel picture has different states")
                if n==frame:
                    result=dict(frame=n,shot=number,case=shot["case"],picture=picture,state=row[4],png_sha256=row[5])
        require(next(rows,None) is None,"Extra rows in reel frame map")
        return result


def _observations(stream, timeline, start, hashes, history):
    """Stream the recording in picture order, independent of the order of the cuts."""
    from .evidence import frames
    rows=deque(maxlen=2)
    entries=deque(maxlen=8)
    total=0
    value=None
    for row in frames(stream,timeline,start):
        i=row["tick"]-start
        require(i<len(hashes) and hashes[i]==[str(row["tick"]),row["hash"]],
                "Context trace differs from replay")
        rows.append(row)
        if history is None:
            continue
        before,value=value,row["values"].get(history)
        boundary=row["local"]==0
        if before!=value or (boundary and value is not None):
            total+=1
            entries.append(dict(picture=row["tick"],level=row["level"],local=row["local"],
                                boundary=boundary,before=before,after=value))
    require(rows and rows[-1]["tick"]-start+1==len(hashes),"Incomplete context trace")
    if history is not None:
        require(total,f"Unknown value {history} through picture {rows[-1]['tick']}")
        return rows,dict(key=history,value=value,total=total,truncated=total>len(entries),
                         entries=list(entries))
    return rows,None


def _context(game, spec, stream, log, start, hashes, request, history):
    """Describe the selected picture separately from the step that led to it."""
    from .evidence import timeline_cues
    from .index import Index
    from .layout import controls
    from .requests import groups, select_requests
    from .trace import captures

    rows,changes=_observations(stream,timeline_cues(game,spec),start,hashes,history)
    current=rows[-1]
    at=current["tick"]

    def boxes(row):
        items=controls(row).values()
        return sorted(({k:v for k,v in item.items() if k!="overlaps"} for item in items),
                      key=lambda b:not (b["active"] or b["hovered"] or b["clipped"]))

    result=dict(level=current["level"],local=current["local"],event=current["event"],
                outcome=current.get("outcome"),controls=boxes(current),sounds=current["sounds"],decision=None)
    if "physics" in spec:
        from .physics import measurements
        result["physics"]=measurements(current,spec["physics"])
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
        result.update(decision=decision,scope="Requests precede merging and physics. Targets cover UI and sound. "
                      "Writes list requests for changed values within a stage.")
    if request is not None:
        result["requests"]=select_requests(observed,index,request,8)

    if changes is not None:
        result["history"]=changes
    truncated=bool(changes and changes["truncated"])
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
    output=compact(result)
    return dict(output,truncated=truncated or output.get("requests",{}).get("truncated",False)),current


# Only an unfilmed revision lacks a reference state. A missing or malformed
# digest in a supplied note must never disable the comparison.
_UNFILMED=object()


def observe_revision(game, key, at, *, request=None, history=None, states=None, cache=None):
    return replay_picture(game,key,at,_UNFILMED,request=request,history=history,collect=states,cache=cache)


def replay_picture(game, key, at, expected, *, context=True, request=None, history=None, prefix=None, collect=None, cache=None):
    """Check one picture and optionally explain its preceding step in the same replay."""
    if request is not None:
        from .requests import check_query
        check_query(request)
        context=True
    if history is not None:
        require(isinstance(history,str) and 0<len(history)<=128 and not any(c.isspace() for c in history),
                "Use one value name for --history")
        context=True
    spec=game.cases[key]
    stage=spec.get("stage")
    start=max(0,at-1) if context else at
    if history is not None or collect is not None or cache is not None:
        start=0

    def inspect(stream,log,hashes):
        require(len(hashes)==at-start+1 and (expected is _UNFILMED or hashes[-1]==[str(at),expected]),
                f"Replay differs at {key} picture {at}")
        if prefix is not None:
            for picture,state in prefix.items():
                require(hashes[picture]==[str(picture),state],f"Reel differs from history at {key} picture {picture}")
        if context:
            result=_context(game,spec,stream,log,start,hashes,request,history)
            if collect is not None:
                collect.extend(state for tick,state in hashes)
            return result

    # Only the bound MCP session supplies a cache. Keep one full observation per
    # side so a follow-up can ask about another value or request without running
    # the whole recording again. Still check the reel and all mapped states.
    if cache is not None:
        require(context,"Observation reuse requires context")
        side="edited" if expected is _UNFILMED else "original"
        stamp=fingerprint(inventory(game.root)),digest(game.engine),key,at
        hit=cache.get(side)
        if hit and hit[0]==stamp:
            _,data,raw_log,raw_states=hit
            hashes=[s.split() for s in raw_states.decode().splitlines()]
            with io.TextIOWrapper(io.BytesIO(data),encoding="utf-8") as stream:
                return inspect(stream,raw_log.decode(),hashes)
    with tempfile.TemporaryDirectory() as work:
        if cache is not None:
            # Cache only what can be reconstructed from inventoried source.
            # A local dependency in review/ or .auteur/ would otherwise remain
            # usable without contributing to the cache key.
            source=Path(work)/"source"
            copy_source(game.root,source)
            require(fingerprint(inventory(source))==stamp[0],"Source changed during replay copy")
            game=Project(source,engine=game.engine)
            spec=game.cases[key]
            stage=spec.get("stage")
        states=Path(work)/"state"
        args=["--inputs",game.local(spec["inputs"]),"--from",str(start),"--ticks",str(at-start),"--hashes",states]
        if context:
            trace=Path(work)/"trace"
            args.extend(["--trace",trace,"--details","layout"])
            if "physics" in spec:
                args.extend(["--physics","peaks"])
            if at:
                args.extend(["--requests",str(at)])
        if stage:
            args.extend(["--levels",game.local(stage+".levels")])
        log=game.run("run",args,stage,capture_output=True,text=True,timeout=300).stdout
        raw_states=states.read_bytes()
        hashes=[s.split() for s in raw_states.decode().splitlines()]
        if not context:
            return inspect(None,log,hashes)
        with trace.open(encoding="utf-8") as stream:
            result=inspect(stream,log,hashes)
        if cache is not None:
            cache.pop(side,None)
            raw_log=log.encode()
            if trace.stat().st_size+len(raw_states)+len(raw_log)<=32*1024*1024:
                cache[side]=stamp,trace.read_bytes(),raw_log,raw_states
        return result


def reel_positions(shots, case, picture):
    return [s["offset"]+picture-s["start"] for s in shots
            if s["case"]==case and s["start"]<=picture<=s["end"]]


def locate_picture(shots, case, picture):
    """Report source neighbours independently of the editor's shot order."""
    frames=reel_positions(shots,case,picture)
    location=dict(picture=picture,in_original_reel=bool(frames),frames=frames)
    if not frames:
        earlier=max((s["end"] for s in shots if s["case"]==case and s["end"]<picture),default=None)
        later=min((s["start"] for s in shots if s["case"]==case and s["start"]>picture),default=None)
        for label,t in (("earlier",earlier),("later",later)):
            if t is not None:
                location[label]=dict(picture=t,frames=reel_positions(shots,case,t))
    return location


def resolve(game, folder, frame, *, context=False, request=None, history=None):
    result,_,_=observe_reel(game,folder,frame,context=context,request=request,history=history)
    return result


def file_stamp(path):
    status=path.lstat()
    return status.st_dev,status.st_ino,status.st_size,status.st_mtime_ns,status.st_ctime_ns


def observe_reel(game, folder, frame, *, context=False, request=None, history=None, states=None, cache=None):
    root=folder.resolve()
    def file(name):
        path=root/name
        require(path.resolve()==path and path.is_file(),f"Missing or linked reel file {name}")
        return path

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
            media[name]=file_stamp(path)
            require(path.stat().st_size==proof["bytes"] and digest(path)==proof["sha256"],
                    f"Reel {name} changed")
        prefix={} if history is not None or states is not None or cache is not None else None
        result=_frame(file("frames.tsv"),expected["shots"],frame,prefix)
    except (KeyError,TypeError,csv.Error) as exc:
        raise ValueError(f"Invalid reel report or frame map: {exc}") from exc

    key,at=result["case"],result["picture"]
    spec=game.cases[key]
    detail=replay_picture(game,key,at,result["state"],context=context or states is not None,
                          request=request,history=history,prefix=prefix,collect=states,cache=cache)
    if detail is not None:
        result["context"]=detail[0]
    if history is not None:
        from .note_spans import value_spans
        observed=result["context"]["history"]
        result["context"]["reel_values"]=value_spans(expected["shots"],key,at,observed)
        for entry in observed["entries"]:
            t=entry["picture"]
            entry["frames"]=reel_positions(expected["shots"],key,t)
            entry["in_original_reel"]=bool(entry["frames"])
    require(report["source"]==fingerprint(inventory(game.root)) and report["engine"]==digest(game.engine)
            and receipt==digest(file("report.json")) and shots==read(file("shots.json"))
            and all(file_stamp(file(name))==before for name,before in media.items()),
            "Project, engine or reel changed during verification")
    result.update(receipt=receipt,source=report["source"],engine=report["engine"],
                  size=size,takeover_tick=None,trace=f"./game trace --case {key} --at {at}")
    if at==spec["ticks"]:
        result["reason"]="Final picture of the recording. Choose an earlier frame to take over."
    elif not (game.root/"play.keys").is_file():
        result["reason"]="Missing play.keys for takeover"
    else:
        result["takeover_tick"]=at
    return result,detail[1] if detail is not None else None,expected["shots"]
