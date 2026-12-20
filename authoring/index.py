"""Rebuild a source map from the active game. Never run its rules to index them."""
from collections import defaultdict
from functools import lru_cache
import json
import subprocess

from .assets import asset_name, expand
from .project import ROOT, name, require


def rules(game):
    sources = {"engine.d.ts": (ROOT/"crates/script/api/engine.d.ts").read_text()}
    for path in game.sources:
        sources[path.relative_to(game.root).as_posix()] = path.read_text()
    # Reuse only the parser's output. Every request rereads the ordered
    # paths, source texts and API, then builds a fresh mutable graph.
    script = ROOT/"authoring/rule_index.mjs"
    return json.loads(_symbols(json.dumps(sources), script.read_bytes()))


@lru_cache(maxsize=1)
def _symbols(payload, indexer):
    script = ROOT/"authoring/rule_index.mjs"
    proc = subprocess.run(["node", script], input=payload,
                          capture_output=True, text=True, timeout=30, cwd=ROOT)
    require(proc.returncode == 0, "TypeScript index failed. Check npm ci. " + proc.stderr[-800:])
    require(script.read_bytes() == indexer, "TypeScript indexer changed. Retry.")
    return proc.stdout


def lines(path, *, world=False):
    for line, text in enumerate(path.read_text().splitlines(), 1):
        body = text.partition("#")[0].strip()
        # The world reader keeps spaces inside a sound's filename.
        if world and body.startswith("sound."):
            fields = body.split(None,1)
            require(len(fields)==2,f"{path.name}:{line}: expected a sound file")
        else:
            fields = body.split()
        if len(fields) >= 2:
            yield line, fields


class Index:
    def __init__(self, game):
        self.nodes = defaultdict(list)
        self.edges = defaultdict(list)
        self.game = game
        self.issues = {}
        symbols = rules(game)
        self.dynamic = symbols["dynamic"]
        self.strings = symbols["strings"]
        for key, meta in game.components.items():
            file = f"extensions/{key}/extension.json"
            self.define(f"extension:{key}", file, description=meta["description"], version=meta["version"])
            for tool in meta.get("tools",{}):
                self.link(f"extension:{key}", "provides", f"tool:{key}.{tool}", file)
            for dep in meta["requires"]:
                self.link(f"extension:{key}", "requires", f"extension:{dep}", file)
        from .overlay import catalog
        for ident,spec in catalog(game).items():
            node,file = "overlay:"+ident,spec["file"]
            self.define(node,file,description=spec["title"])
            self.link("extension:"+ident.partition(".")[0], "provides", node, file)
            self.link(node, "replays", "case:"+spec["case"], file)
            for anchor in spec["nodes"].values():
                self.link(node,"anchors",f"body:{spec['stage']}:{anchor['body']}",file)
            fields = {p["value"] for part in ("nodes","links") for p in spec[part].values()}
            for field in sorted(fields.union(spec["metrics"])):
                self.link(node, "observes", "value:"+field, file)
        for src in game.sources:
            file = src.relative_to(game.root).as_posix()
            self.define("file:"+file, file)
            if file.startswith("extensions/"):
                self.link("extension:"+src.stem, "provides", "file:"+file, file)
        for item in symbols["defs"]:
            self.define(item["key"], item["file"], item["line"], end=item["endLine"])
            self.link("file:"+item["file"], "defines", item["key"], item["file"], item["line"])
        for edge in symbols["links"]:
            self.link(edge["from"], edge["relation"], edge["to"], edge["file"], edge["line"],
                      **{k:edge[k] for k in ("column","method") if k in edge})
        self.levels()
        for stage, path in game.worlds.items():
            self.world(stage, path)
        expand(self)
        for line, fields in lines(game.local("play.keys")):
            key, action, *seat = fields
            action, _, value = action.partition("=")
            self.link("key:"+key, "binds", "action:"+action, "play.keys", line,
                      player=int(seat[0]) if seat else 1, value=int(value or 1))
        for key, spec in game.cases.items():
            case = "case:"+key
            self.define(case, "auteur.json", ticks=spec["ticks"], expect=spec["expect"])
            self.link(case, "starts", "level:"+spec.get("stage", game.first), "auteur.json")
            self.link(case, "replays", "file:"+spec["inputs"], "auteur.json")
        for key, group in game.data.get("groups", {}).items():
            node = "group:"+name(key)
            self.define(node, "auteur.json", description=group["description"])
            for member in group["members"]:
                self.link(node, "includes", member, "auteur.json", unresolved=member not in self.nodes)

    def define(self, key, file, line=None, **data):
        self.nodes[key].append(dict(file=file, line=line, **data))

    def link(self, source, relation, dest, file, line=None, **data):
        edge = {"from":source, "relation":relation, "to":dest, "file":file, "line":line, **data}
        for key in {source, dest}:
            self.nodes.setdefault(key, [])
            self.edges[key].append(edge)

    def levels(self):
        file = "game.levels"
        for line, (op, key, *args) in lines(self.game.local(file)):
            level = "level:"+key
            if op == "level":
                self.define(level, file, line, world=args[0])
            elif op == "exit":
                event = "exit:"+key+":"+args[0]
                self.define(event, file, line)
                self.link(level, "exits", event, file, line)
                self.link(event, "when", "value:"+args[0], file, line)
                self.link(event, "enters", "level:"+args[1], file, line)
            elif op == "carry":
                self.link("campaign", "carries", "value:"+key, file, line)
            elif op == "checkpoint":
                self.link(level, "saves_at", "value:"+args[0], file, line)
            elif op == "dialogue":
                from .story import dialogue, index_graph
                index_graph(self,dialogue(self.game,key,args[0]),file,line)
            elif op == "timeline":
                timeline = "timeline:"+key
                self.link(level, "opens", timeline, file, line)
                self.define(timeline, args[0])
                for n, fields in lines(self.game.local(args[0])):
                    kind = fields[0]
                    if kind in ("sound","subtitle"):
                        self.link(timeline, "plays" if kind=="sound" else "shows",
                                  kind+":"+fields[-1], args[0], n, tick=int(fields[1]))
                    elif kind in ("cut","move"):
                        for view in fields[-(1 if kind=="cut" else 2):]:
                            self.link(timeline, kind, f"view:{key}:{view}", args[0], n, tick=int(fields[1]))

    def world(self, stage, path):
        file = path.relative_to(self.game.root).as_posix()
        level = "level:"+stage
        rows = list(lines(path,world=True))
        mounts = {field.partition(".")[0] for _, (field, *_) in rows if field.endswith(".mount")}
        panels = {field.partition(".")[0] for _, (field, *_) in rows if field.endswith(".panel")}
        atlas = next((" ".join(args) for _, (field,*args) in rows if field=="world.atlas"), None)
        projections = next((" ".join(args) for _, (field,*args) in rows if field=="world.projections"), None)
        decals = next((" ".join(args) for _, (field,*args) in rows if field=="world.decals"), None)
        for line, (field, first, *rest) in rows:
            key, _, attr = field.partition(".")
            if field in ("world.horizon","world.irradiance"):
                self.link(level, attr, asset_name(file,first), file, line)
                if field == "world.horizon" and "detail" in rest:
                    start = rest.index("detail")+1
                    if start < len(rest):
                        self.link(level, "sky_detail", asset_name(file,rest[start]), file, line)
                continue
            if field == "world.atlas":
                self.link(level, "atlas", asset_name(file,atlas), file, line)
                continue
            if field == "world.projections":
                self.link(level, "projections", asset_name(file,projections), file, line)
                continue
            if field == "world.decals":
                self.link(level, "decals", asset_name(file,decals), file, line)
                continue
            if field in ("world.focus","world.grade"):
                roles = ("distance","aperture") if attr=="focus" else ("exposure","saturation")
                for role, value in zip(roles,(first,*rest)):
                    self.link(level, role, "value:"+value, file, line)
                continue
            if key in ("value","sound"):
                node = key+":"+attr
                self.define(node, file, line, stage=stage, initial=first)
                self.link(level, "declares", node, file, line)
                if key == "sound":
                    self.link(node, "uses", asset_name(file,first), file, line)
            elif key.isdigit():
                if attr in ("body","joint","view","mount","panel"):
                    node = f"{attr}:{stage}:{key}"
                    self.define(node, file, line, kind=first)
                    self.link(f"{attr}:{key}", "instance", node, file, line)
                    self.link(level, "contains", node, file, line)
                    if attr == "joint":
                        for body in rest[:2]:
                            self.link(node, "joins", f"body:{stage}:{body}", file, line)
                    if attr == "mount":
                        self.link(node, "follows", f"body:{stage}:{first}", file, line)
                    if attr == "panel" and atlas:
                        self.link(node,"draws",asset_name(file,atlas),file,line)
                elif attr == "projector" and projections:
                    self.link(f"body:{stage}:{key}","projects",asset_name(file,projections),file,line)
                elif attr == "decal" and decals:
                    self.link(f"body:{stage}:{key}","paints",asset_name(file,decals),file,line)
                elif attr in ("fade","opacity") and key not in panels:
                    owner = "mount" if key in mounts else "body"
                    self.link(f"{owner}:{stage}:{key}",attr,"value:"+first,file,line)
                elif key in panels and attr in ("opacity","frame","fill","digits","show"):
                    self.link(f"panel:{stage}:{key}",attr,"value:"+first,file,line)
                elif key in panels and attr == "offset":
                    for value in (first,*rest):
                        self.link(f"panel:{stage}:{key}",attr,"value:"+value,file,line)
                elif key in mounts and attr == "span":
                    self.link(f"mount:{stage}:{key}",attr,f"body:{stage}:{first}",file,line)
                elif key in mounts and attr in ("show","slide","end_slide","rotate","sag"):
                    for value in ([first] if attr in ("show","sag") else rest[::2]):
                        self.link(f"mount:{stage}:{key}",attr,"value:"+value,file,line)
                elif attr in ("model","skin","deform"):
                    target = asset_name(file,first) if attr=="model" or first.endswith(".gltf") else "skin:"+first
                    owner = "mount" if key in mounts else "body"
                    self.link(f"{owner}:{stage}:{key}", attr, target, file, line)
                    if attr in ("skin","deform"):
                        for body in rest:
                            self.link(f"body:{stage}:{key}", "follows", f"body:{stage}:{body}", file, line)

    def find(self, query, limit=30):
        require(0 < limit <= 100 and query.strip(), "Supply a query and a limit of 1–100")
        term = query.strip().casefold()
        phrase = " ".join(term.split())
        literals = defaultdict(list)
        for site in self.strings:
            text = " ".join(site["text"].split())
            if phrase in text.casefold() and len(literals[site["owner"]])<3:
                literals[site["owner"]].append(dict(file=site["file"],line=site["line"],
                    column=site["column"],text=text[:160],shortened=len(text)>160))
        hits = []
        for key, sites in self.nodes.items():
            text = key.casefold()
            if key in literals or term in text or any(term in s.get(field,"").casefold() for s in sites
                                   for field in ("description","text")):
                hits.append((term != text, term != text.split(":")[-1], term not in text, key))
        matches = [dict(key=k, definitions=self.nodes[k][:3], references=len(self.edges[k]))
                   for *_, k in sorted(hits)[:limit]]
        for row in matches:
            if row["key"] in literals:
                row["literal_sites"] = literals[row["key"]]
        return dict(matches=matches, total=len(hits), dynamic_references=len(self.dynamic))

    def dependencies(self, key, depth=1, limit=60):
        require(key in self.nodes, f"Unknown key {key!r}. Use find to get the full name.")
        require(1 <= depth <= 3 and 1 <= limit <= 200, "Use depth 1–3 and limit 1–200")
        visited, queue, seen, links = {key}, [(key,0)], set(), []
        for node, distance in queue:
            if distance == depth:
                continue
            for edge in self.edges[node]:
                if id(edge) in seen:
                    continue
                seen.add(id(edge))
                if len(links) >= limit:
                    continue
                links.append(edge)
                for other in (edge["from"],edge["to"]):
                    if other not in visited:
                        visited.add(other)
                        queue.append((other,distance+1))
        dynamic = [row for row in self.dynamic if row["from"] in visited]
        return dict(key=key, definitions=self.nodes[key], links=links,
                    dynamic=dynamic[:limit], truncated=len(links)<len(seen) or len(dynamic)>limit)
