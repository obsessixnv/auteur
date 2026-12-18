"""Inspect a level and publish reversible, field-specific moves of authored objects."""
import json
import math
from pathlib import Path
import re
import secrets
import shutil
import tempfile

from .index import lines
from .project import Project, copy_source, inventory, name, read, require

VECTOR = re.compile(r"[ \t]*([-+0-9.eE]+)[ \t]+([-+0-9.eE]+)[ \t]+([-+0-9.eE]+)[ \t]*")


def vector(text):
    match = VECTOR.fullmatch(text)
    require(match is not None, "A position needs three numbers on a single line")
    values = list(map(float,match.groups()))
    require(all(math.isfinite(x) for x in values), "Positions must be finite")
    return values


def locks(world):
    path = world.with_suffix(".director")
    result = {}
    if path.exists():
        require(not path.is_symlink(), "Director file cannot be a link")
        for number, (field,*keys) in lines(path):
            if field.endswith(".fixed"):
                for key in keys:
                    result[key] = dict(line=number, fixed=field)
    return result


def source(game, stage):
    world = game.worlds[stage]
    file = world.relative_to(game.root).as_posix()
    fixed = locks(world)
    objects = {}
    for number,(key,*tokens) in lines(world):
        owner,_,field = key.partition(".")
        if not owner.isdigit():
            continue
        obj = objects.setdefault(owner,dict(id=owner))
        if field in ("body","view"):
            obj.update(kind=tokens[0] if field=="body" else "camera",declaration=number)
            if field=="view":
                obj["fov"]=float(tokens[0])
        elif field=="position":
            obj.update(field=key,position=vector(" ".join(tokens)),line=number,
                       original=" ".join(tokens),lock=fixed.get(key) or fixed.get(owner))
        elif field in ("model","shape","skin","deform","colour","rotation","target","collision"):
            obj[field]=" ".join(tokens)
    return dict(format=1,title=game.data["title"],stage=stage,file=file,
                levels=[key for key,path in game.worlds.items() if path==world],
                objects=[obj for obj in objects.values() if "kind" in obj and "position" in obj])


def scene(game, stage=None, query="", limit=20):
    require(1<=limit<=100,"Use limit 1–100")
    data = source(game,stage or game.first)
    def matches(obj):
        return any(query.casefold() in obj.get(k,"").casefold() for k in ("kind","field","model","skin","deform","shape"))
    hits = sorted((obj for obj in data["objects"] if matches(obj)),key=lambda obj:obj["id"]!=query)
    data.update(total=len(hits),objects=hits[:limit])
    return data


def studio(game, out, stage, storyboard=False, view=None, case=None, at=None, radius=None):
    require(not out.resolve().is_relative_to(game.root),"Export the editor outside the project")
    clip=None
    if case is not None or at is not None or radius is not None:
        from .spatial import window
        require(case is not None and at is not None and stage is None and view!="top",
                "Replay mode needs --case and --at. The recording selects the stage and 3D view.")
        view=view or "3d"
    files=inventory(game.root) if view in ("3d","colliders") else None
    if case is not None:
        clip=window(game,case,at,60 if radius is None else radius,files)
        stage=clip["stage"]
    data = timeline(game,stage) if storyboard else source(game,stage or game.first)
    template = Path(__file__).with_name("storyboard.html" if storyboard else "studio.html").read_text()
    if files is not None:
        from .geometry import preview
        data["preview"]=preview(game,data,files,meshes=view!="colliders")
        if clip:
            require(data["preview"]["engine"]==clip["stamp"]["engine"],"Engine changed after replay")
            if view=="3d" and any(frame.get("panels") for frame in clip["frames"]):
                from base64 import b64encode
                level=game.worlds[stage]
                atlas=next(" ".join(args) for _,(key,*args) in lines(level,world=True)
                           if key=="world.atlas")
                art=game.local(level.parent/atlas)
                clip["atlas"]=b64encode(art.read_bytes()).decode("ascii")
                require(inventory(game.root)==files,"Source changed during panel export")
            if "anchor_error" in clip.get("limits",{}):
                clip["joints"]={key.split(".")[0]:values[1:3]
                                for _,(key,*values) in lines(game.worlds[stage],world=True)
                                if key.endswith(".joint")}
                require(inventory(game.root)==files,"Source changed during joint inspection")
            data["replay"]=clip
            template=template.replace("/*__PLAYBACK__*/",Path(__file__).with_name("playback.js").read_text())
        template=template.replace("/*__VIEWPORT__*/",Path(__file__).with_name("viewport.js").read_text())
    encoded = json.dumps(data,separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x") as f:
        f.write(template.replace("__SCENE_DATA__",encoded))
    kind = "events" if storyboard else "objects"
    return dict(file=str(out.absolute()),stage=data["stage"],**{kind:len(data[kind])})


def changes(game, patch):
    require(set(patch)=={"format","stage","file","moves"} and patch["format"]==1,
            "Expected format, stage, file and moves")
    stage = name(patch["stage"])
    data = source(game,stage)
    require(data["file"]==patch["file"], "World filename changed. Reinspect the stage.")
    rows = {obj["field"]:obj for obj in data["objects"]}
    require(isinstance(patch["moves"],list) and patch["moves"],"No moves to apply")
    world = game.worlds[stage]
    text = world.read_bytes().decode().splitlines(keepends=True)
    touched, reverse = set(), []
    for move in patch["moves"]:
        require(set(move)=={"field","from","to"},"A move needs field, from and to")
        key = move["field"]
        require(key in rows and key not in touched,f"Unknown or repeated position {key}")
        touched.add(key)
        obj = rows[key]
        require(not obj["lock"],f"{key} fixed by director {obj['lock']}")
        require(obj["original"]==" ".join(move["from"].split()),f"Conflict at {key}. Reinspect the stage.")
        to = move["to"]
        require(vector(to)!=obj["position"],f"Unchanged position {key}")
        i = obj["line"]-1
        match = re.fullmatch(r"([ \t]*"+re.escape(key)+r"[ \t]+)(.*?)([ \t]*(?:#.*)?(?:\r?\n)?)",text[i])
        require(match is not None and vector(match[2])==obj["position"], f"Position changed at {key}")
        text[i]=match[1]+to+match[3]
        reverse.append({"field":key,"from":to,"to":match[2]})
    return world, "".join(text).encode(), dict(patch,moves=reverse)


def apply(game, patch, dry_run=False):
    """Check all moves together. Never attempt to rewrite a director file."""
    root = game.root
    files = inventory(root)
    if "words" in patch:
        from .story import change
        world, output, reverse = change(game,patch)
        require(world.suffix==".strings", "Expected an authored .strings file")
    elif "parameter" in patch:
        from .tuning import change
        world, output, reverse = change(game,patch,files)
        require(world.suffix==".world", "Expected an authored .world file")
    elif "timing" in patch:
        world, output, reverse = retime(game,patch)
    else:
        world, output, reverse = changes(game,patch)
        require(world.suffix==".world", "Expected an authored .world file")
    require(patch["file"] in files, "Expected an authored file")
    report = dict(patch,dry_run=dry_run)
    edits = root/".auteur"/"edits"
    require(edits.resolve()==edits,"The local edits directory cannot cross links")
    edits.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=edits) as work:
        dest = Path(work)/"candidate"
        copy_source(root,dest)
        require(inventory(dest)==files,"Source changed while validating the edit")
        updated = dest/patch["file"]
        updated.write_bytes(output)
        # Campaign loading checks all levels, cue order, referenced views,
        # translations and timing overlaps without stepping the simulation.
        Project(dest).run("run",["--ticks","0","--hashes",Path(work)/"initial"],
                          text=True,capture_output=True,timeout=90)
        # Keep a reversible source record before replacing the one source file.
        # Cooperating writers use one lock. External edits are checked again
        # immediately before publication.
        lock = edits/"publishing"
        try:
            lock.mkdir()
        except FileExistsError:
            raise ValueError(f"Editor lock busy at {lock}. Retry when publication finishes.") from None
        try:
            require(inventory(root)==files,"Source changed during validation. Retry.")
            if not dry_run:
                token = "edit-"+secrets.token_hex(8)
                with (edits/(token+".json")).open("x") as record:
                    json.dump(reverse,record,indent=2)
                shutil.copymode(world,updated)
                updated.replace(world)
                report["undo"]=token
        finally:
            lock.rmdir()
    return report


def undo(game, token, dry_run=False):
    path = game.root/".auteur"/"edits"/(name(token)+".json")
    require(path.resolve()==path,"Invalid undo path")
    return apply(game,read(path),dry_run)


def timeline(game,stage=None):
    tracks = {fields[1]:fields[2] for _,fields in lines(game.local("game.levels")) if fields[0]=="timeline"}
    stage = stage or next(iter(tracks),None)
    require(stage in tracks and stage in game.worlds, f"Choose a stage with a timeline from {list(tracks)}")
    file = tracks[stage]
    path = game.local(file)
    require(path.relative_to(game.root).as_posix()==file and path.suffix==".timeline",
            "Use a local .timeline path")
    events = []
    for line,fields in lines(path):
        kind = fields[0]
        if kind=="timeline":
            continue
        require(kind in ("cut","move","sound","subtitle","release","walk_to","look_at","gesture","clip"),
                f"Unknown timeline command {kind}")
        count = 1 if kind in ("cut","sound","release") else 2
        times = fields[1:1+count]
        require(len(times)==count and all(x.isdecimal() for x in times),"Invalid timing")
        events.append(dict(line=line,kind=kind,times=times,label=" ".join(fields[1+count:]),
                           original=" ".join(fields)))
    return dict(format=1,title=game.data["title"],stage=stage,file=file,events=events,
                levels=[key for key,track in tracks.items() if track==file])


def retime(game,patch):
    require(set(patch)=={"format","stage","file","timing"} and patch["format"]==1,
            "Expected format, stage, file and timing")
    data = timeline(game,name(patch["stage"]))
    require(data["file"]==patch["file"],"Timeline filename changed")
    path = game.local(data["file"])
    content = path.read_bytes().decode().splitlines(keepends=True)
    by_line = {e["line"]:e for e in data["events"]}
    require(isinstance(patch["timing"],list) and patch["timing"], "No timing changes")
    reverse = []
    for edit in patch["timing"]:
        require(set(edit)=={"line","from","to"} and type(edit["line"]) is int,
                "A timing edit needs line, from and to")
        n = edit["line"]
        require(n in by_line, f"Unknown or repeated timeline line {n}")
        event = by_line.pop(n)
        require(event["original"]==edit["from"],f"Conflict on timeline line {n}. Reinspect the timeline.")
        times = edit["to"]
        require(isinstance(times,list) and len(times)==len(event["times"]) and
                all(re.fullmatch(r"[0-9]{1,16}",str(v)) for v in times), "Use nonnegative integer ticks")
        require(len(times)==1 or int(times[1])>int(times[0]),"End must follow start")
        times = list(map(str,times))
        require(times!=event["times"],"No change in timing")
        row = content[n-1]
        tokens = list(re.finditer(r"[^\s#]+",row.partition("#")[0]))
        for i in range(len(times),0,-1):
            row=row[:tokens[i].start()]+times[i-1]+row[tokens[i].end():]
        content[n-1]=row
        reverse.append({"line":n,"from":" ".join(row.partition("#")[0].split()),"to":event["times"]})
    return path,"".join(content).encode(),dict(patch,timing=reverse)
