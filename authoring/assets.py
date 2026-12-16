"""Follow model inputs and shared media. Inspect bytes without executing providers."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import wave

from .project import digest, require, version


def asset_name(parent, ref):
    candidate = Path(parent).parent / ref
    require(not candidate.is_absolute() and ".." not in candidate.parts and ":" not in ref,
            f"Nonlocal asset reference in {parent}")
    return "asset:"+candidate.as_posix()


def expand(index):
    """Follow glTF inputs in addition to the model declared on each body."""
    for key in list(index.nodes):
        if not key.startswith("asset:") or not key.endswith(".gltf"):
            continue
        file = key[6:]
        recipe = "asset:"+Path(file).with_suffix(".recipe").as_posix()
        index.link(key,"recipe",recipe,file)
        try:
            path = index.game.local(file)
            data = json.loads(path.read_text())
            for kind in ("buffers","images"):
                for item in data.get(kind,[]):
                    ref = item.get("uri")
                    if ref and not ref.startswith("data:"):
                        index.link(key,"texture" if kind=="images" else "buffer",
                                   asset_name(file,ref),file)
        except (ValueError,TypeError,AttributeError,OSError) as exc:
            index.issues[file] = str(exc)
    for key in list(index.nodes):
        if not key.startswith("asset:"):
            continue
        file = key[6:]
        try:
            path = index.game.local(file)
            require(path.relative_to(index.game.root).as_posix()==file, "Asset path crosses a link")
            index.define(key,file,bytes=path.stat().st_size)
        except (ValueError,OSError) as exc:
            index.issues[file] = str(exc)


def audio(path):
    with wave.open(str(path)) as clip:
        return dict(rate=clip.getframerate(),channels=clip.getnchannels(),
                    frames=clip.getnframes(),bits=clip.getsampwidth()*8)


def describe(index, key):
    file = key[6:]
    if file in index.issues:
        return dict(file=file,error=index.issues[file])
    path = index.game.local(file)
    item = dict(file=file,bytes=path.stat().st_size,sha256=digest(path))
    try:
        if path.suffix==".wav":
            item["audio"] = audio(path)
        elif path.suffix==".recipe":
            recipe = {}
            for line in path.read_text().splitlines():
                word, _, value = line.partition("#")[0].strip().partition(" ")
                if word in ("provider","seed","scale","triangles","parts","cost","prompt"):
                    recipe[word]=value[:320]
            item["recipe"] = recipe
        elif path.suffix==".gltf":
            item["inputs"]=sorted({e["to"][6:] for e in index.edges[key] if e["from"]==key})
    except (ValueError,EOFError,OSError,wave.Error) as exc:
        item["error"] = str(exc) or "Unreadable asset"
    return item


def usage(index, key):
    """Walk backwards from a texture or recipe to its users in each level."""
    keys, users, levels = {key},set(),set()
    queue = [key]
    for node in queue:
        for edge in index.edges.get(node,()):
            if edge["to"]!=node:
                continue
            source = edge["from"]
            if source.startswith("asset:") and source not in keys:
                keys.add(source)
                queue.append(source)
            if source.startswith(("body:","sound:","level:","mount:","panel:")):
                users.add(source)
                if source.startswith(("body:","level:","mount:","panel:")):
                    levels.add(source.split(":")[1])
                else:
                    levels.update(d["stage"] for d in index.nodes[source] if "stage" in d)
    return dict(models=sorted(k[6:] for k in keys if k.endswith(".gltf")),levels=sorted(levels),
                users=sorted(users)[:12],total_users=len(users))


def audit(game, query="", limit=20, baseline=None):
    from .index import Index
    require(1<=limit<=100,"Use limit 1–100")
    current = Index(game)
    old = Index(version(game.root,baseline)[0]) if baseline else None
    def collect(index):
        return {k:describe(index,k) for k in index.nodes if k.startswith("asset:")}
    now = collect(current)
    previous = collect(old) if old else {}
    hits, errors = [], []
    for key in sorted(set(now)|set(previous)):
        if key in now and "error" in now[key]:
            errors.append(now[key])
        if query.casefold() not in key.casefold():
            continue
        if not old or now.get(key)!=previous.get(key):
            hits.append(key)
    rows = []
    for key in hits[:limit]:
        row = dict(key=key,current=now.get(key),usage=usage(current,key))
        if old:
            row.update(previous=previous.get(key), previous_usage=usage(old,key))
        rows.append(row)
    return dict(passed=not errors,baseline=baseline,files=len(now),
                bytes=sum(obj.get("bytes",0) for obj in now.values()),
                types=dict(Counter(Path(k).suffix for k in now)),matches=len(hits),
                assets=rows,issues=errors[:limit],issue_count=len(errors),truncated=len(hits)>limit)


WAV_LIMIT = 16*1024*1024


def sound_pair(left,right):
    """Check the shared mixer namespace before combining two editable projects."""
    from .index import lines
    projects = {"left":left,"right":right}
    by_name = defaultdict(list)
    hashes = {}
    for side,game in projects.items():
        for stage,world in game.worlds.items():
            file = world.relative_to(game.root).as_posix()
            seen = set()
            for line,(field,ref,*_) in lines(world,world=True):
                if not field.startswith("sound."):
                    continue
                key = field[6:]
                where = f"{side} {file}:{line} {field}"
                require(re.fullmatch("[a-z_][a-z0-9_]*",key),f"{where}: invalid sound name")
                require(key not in seen,f"{where}: duplicate sound in one world")
                seen.add(key)
                require(ref.endswith(".wav") and not re.search(r"[\\\x00-\x1f\x7f-\x9f]",ref),
                        f"{where}: invalid WAV path")
                wav = asset_name(file,ref)[6:]
                path = game.local(wav)
                require(path==game.root/wav,f"{where}: asset path crosses a link")
                if path not in hashes:
                    require(path.stat().st_size<=WAV_LIMIT,f"{where}: WAV exceeds 16 MiB")
                    try:
                        audio(path)
                    except (EOFError,wave.Error) as exc:
                        raise ValueError(f"{where}: unreadable WAV {wav}") from exc
                    hashes[path] = digest(path)
                by_name[key].append(dict(project=side,stage=stage,file=file,line=line,
                                         wav=wav,sha256=hashes[path]))

    # Manifest compares FNV-1a on the entire WAV, including ancillary chunks.
    # Run the Python loop only for IDs with differing files. Cache aliases.
    revisions = {}
    def revision(row):
        sha = row["sha256"]
        if sha not in revisions:
            with projects[row["project"]].local(row["wav"]).open("rb") as f:
                data = f.read(WAV_LIMIT+1)
            require(hashlib.sha256(data).hexdigest()==sha,"Sound changed during comparison")
            value = 0xcbf29ce484222325
            for byte in data:
                value = (value^byte)*0x100000001b3 & 0xffffffffffffffff
            revisions[sha] = value
        return revisions[sha]

    conflicts,shared = [],[]
    for key,rows in sorted(by_name.items()):
        if len({r["sha256"] for r in rows})>1 and len({revision(r) for r in rows})>1:
            conflicts.append(dict(id=key,definitions=rows))
        elif len({r["project"] for r in rows})==2:
            shared.append(dict(id=key,definitions=rows))
    return dict(passed=not conflicts,scope="Sound IDs in declared stages only",
                projects={side:g.data.get("title",side) for side,g in projects.items()},
                names=len(by_name),conflicts=conflicts,shared=shared)
