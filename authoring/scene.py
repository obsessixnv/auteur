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
        elif field=="position":
            obj.update(field=key,position=vector(" ".join(tokens)),line=number,
                       original=" ".join(tokens),lock=fixed.get(key) or fixed.get(owner))
        elif field in ("model","shape","skin","colour","rotation","target"):
            obj[field]=" ".join(tokens)
    return dict(format=1,title=game.data["title"],stage=stage,file=file,
                levels=[key for key,path in game.worlds.items() if path==world],
                objects=[obj for obj in objects.values() if "kind" in obj and "position" in obj])


def scene(game, stage=None, query="", limit=20):
    require(1<=limit<=100,"Use limit 1–100")
    data = source(game,stage or game.first)
    def matches(obj):
        return any(query.casefold() in obj.get(k,"").casefold() for k in ("kind","field","model","skin","shape"))
    hits = sorted((obj for obj in data["objects"] if matches(obj)),key=lambda obj:obj["id"]!=query)
    data.update(total=len(hits),objects=hits[:limit])
    return data


def studio(game, out, stage):
    require(not out.resolve().is_relative_to(game.root),"Export the editor outside the project")
    data = source(game,stage or game.first)
    template = Path(__file__).with_name("studio.html").read_text()
    encoded = json.dumps(data,separators=(",",":")).replace("<","\\u003c")
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x") as f:
        f.write(template.replace("__SCENE_DATA__",encoded))
    return dict(file=str(out.absolute()),stage=data["stage"],objects=len(data["objects"]))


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
    world, output, reverse = changes(game,patch)
    require(world.suffix==".world" and patch["file"] in files, "Expected an authored .world file")
    report = dict(stage=patch["stage"],file=patch["file"],moves=patch["moves"],dry_run=dry_run)
    edits = root/".auteur"/"edits"
    require(edits.resolve()==edits,"The local edits directory cannot cross links")
    edits.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=edits) as work:
        dest = Path(work)/"candidate"
        copy_source(root,dest)
        require(inventory(dest)==files,"Source changed while validating the edit")
        updated = dest/patch["file"]
        updated.write_bytes(output)
        Project(dest).run("live",[],patch["stage"],input="quit\n",text=True,capture_output=True,timeout=60)
        # Keep a reversible source record before replacing the one world.
        # Cooperating writers use one lock. External edits are checked again
        # immediately before publication.
        lock = edits/"publishing"
        lock.mkdir()
        try:
            require(inventory(root)==files,"Source changed during validation. Retry.")
            if not dry_run:
                token = "move-"+secrets.token_hex(8)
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
