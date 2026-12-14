"""Follow model inputs and shared media. Inspect bytes without executing providers."""
from collections import Counter
import json
from pathlib import Path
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


def describe(index, key):
    file = key[6:]
    if file in index.issues:
        return dict(file=file,error=index.issues[file])
    path = index.game.local(file)
    item = dict(file=file,bytes=path.stat().st_size,sha256=digest(path))
    try:
        if path.suffix==".wav":
            with wave.open(str(path)) as clip:
                item["audio"] = dict(rate=clip.getframerate(),channels=clip.getnchannels(),
                                     frames=clip.getnframes(),bits=clip.getsampwidth()*8)
        elif path.suffix==".recipe":
            recipe = {}
            for line in path.read_text().splitlines():
                word, _, value = line.partition("#")[0].strip().partition(" ")
                if word in ("provider","seed","scale","triangles","cost","prompt"):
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
            if source.startswith(("body:","sound:")):
                users.add(source)
                if source.startswith("body:"):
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
