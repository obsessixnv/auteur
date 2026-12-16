"""Find moments in a deterministic campaign replay, without drawing a frame."""
from collections import defaultdict
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import tempfile

from . import evidence, physics
from .index import Index, lines
from . import observations
from .evidence import frames, timeline_cues
from .project import Project, copy_source, digest, inventory, read, require, version, write_json


def fingerprint(files):
    return hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()


@contextmanager
def recorded(project, case, baseline=None, *, refresh=False):
    """Reuse a single verified trace per case. Checks and comparisons always replay."""
    if baseline:
        game, files = version(project.root, baseline, engine=project.engine)
    else:
        game, files = project, inventory(project.root)
    spec = game.cases[case]
    stamp = dict(format=1, case=case, source=fingerprint(files), engine=digest(game.engine),
                 inputs=digest(game.local(spec["inputs"])))
    cache = project.root/".auteur"/"observations"
    require(cache.resolve().is_relative_to(project.root) and not cache.is_symlink(),
            "Use a local observations directory")
    cache.mkdir(parents=True, exist_ok=True)
    label = case + ("."+baseline if baseline else "")
    table, info = cache/(label+".tsv"), cache/(label+".json")
    with tempfile.TemporaryDirectory(dir=cache) as folder:
        tmp = Path(folder)
        hit = False
        if not refresh and all(p.is_file() and not p.is_symlink() for p in (info,table)):
            try:
                meta = read(info)
                hit = isinstance(meta,dict) and meta.get("stamp")==stamp and digest(table)==meta.get("sha256")
            except (OSError,ValueError):
                pass
        if not hit:
            copy_source(game.root, tmp/"source")
            require(inventory(tmp/"source")==files, "Source changed while recording. Retry.")
            report, _, _ = evidence.replay(Project(tmp/"source",engine=game.engine), case, tmp, details=True)
            meta = dict(stamp=stamp, sha256=digest(tmp/"trace"), result=report)
            write_json(tmp/"meta", meta)
        # A failed integrity check must not leave a cache under the old digest.
        active = table if hit else tmp/"trace"
        with active.open() as stream:
            yield game, stream, dict(**meta, cached=hit, baseline=baseline)
        require(digest(active)==meta["sha256"] and inventory(game.root)==files and
                digest(game.engine)==stamp["engine"], "Source, binary or trace changed during query. Retry.")
        if not hit:
            active.replace(table)
            (tmp/"meta").replace(info)


def media_replay(game,case,stream,stamp,tmp,start,end,options):
    """Render a private copy and compare the selected range to the reference trace.

    The prefix is available to identify earlier cue onsets. Callers must consume
    this iterator completely before publishing the media.
    """
    spec = game.cases[case]
    require(0<=start<=end<=spec["ticks"],"Requested interval exceeds the recording")
    require(digest(game.engine)==stamp["engine"],"Media replay engine differs from the reference trace")
    copy_source(game.root,tmp/"game")
    candidate = Project(tmp/"game",engine=game.engine)
    require(fingerprint(inventory(candidate.root))==stamp["source"],"Source changed while copying")
    stage = spec.get("stage")
    args = ["--inputs",candidate.local(spec["inputs"]),"--from",str(start),"--ticks",str(end-start),
            "--hashes",tmp/"states",*options]
    if stage:
        args += ["--levels",candidate.local(stage+".levels")]
    candidate.run("run",args,stage,capture_output=True,text=True,timeout=300)
    hashes = (tmp/"states").read_text().splitlines()
    require(len(hashes)==end-start+1,"Incomplete media replay")
    for row in frames(stream,timeline_cues(candidate,spec)):
        t = row["tick"]
        if t>=start:
            require(hashes[t-start].split()==[str(t),row["hash"]],
                    f"Media replay diverged at picture {t}")
        yield row
        if t==end:
            return
    raise ValueError("Incomplete reference recording")


def actions(text):
    if ":" not in text:
        return {"1:"+k:int(v) for k,v in zip("xyz",text.split(),strict=True) if int(v)}
    result = {}
    for word in text.split():
        key, _, value = word.partition("=")
        result[key] = int(value or 1)
    return result


def contact_key(action):
    parts = action.split(":")[1:]
    require(len(parts) in (1,2) and all(k.isdigit() for k in parts), "Use contact:ID or contact:ID:ID")
    return set(parts)


def matching(d, prev, event, limits=None):
    marker = d["event"]
    outcome = d.get("outcome","").split()
    if outcome and outcome[0] in ("lost","won") and (not prev or d["outcome"]!=prev["outcome"]):
        marker = outcome[0]
    if not event:
        return bool(marker or d["sounds"])
    kind, _, key = event.partition(":")
    if kind == "physics":
        return physics.crossing(d, prev, key, limits or {})
    if kind == "answer":
        require("answer" in d, "This recording lacks dialogue answer observations")
        return bool(d["answer"]) and (not key or key==d["answer"])
    if kind == "sound":
        return any(not key or cue["name"]==key for cue in d["sounds"])
    if kind == "input":
        a, b = actions(prev["raw"]) if prev else {}, actions(d["raw"])
        return any(key in ("",k,k.split(":")[1]) for k in evidence.differences(a,b))
    if kind == "value":
        return (prev is not None and d["local"]>0 and d["level"]==prev["level"]
                and key in d["values"] and d["values"][key]!=prev["values"].get(key))
    if kind == "contact":
        require("contacts" in d, "This binary does not support detailed contacts")
        wanted = contact_key(event)
        before = set(prev["contacts"].split()) if prev and d["local"] else set()
        return any(wanted <= set(pair.split(":")) for pair in before ^ set(d["contacts"].split()))
    if kind in ("control","clipped"):
        require("controls" in d and "clipped" in d,"This engine lacks interface observations")
        items = d["controls" if kind=="control" else "clipped"].split()
        return any(not key or word.partition(":")[0]==key for word in items)
    if kind == "subtitle":
        return d["subtitle"] != (prev["subtitle"] if prev else "") and (not key or key==d["subtitle"])
    return marker==event or marker.startswith(event+" ")


def position(bodies, body):
    words = bodies.split()
    for i in range(0,len(words),8):
        if words[i]==str(body):
            return dict(position=list(map(float,words[i+1:i+4])),rotation=list(map(float,words[i+4:i+8])))


def touching(row, body):
    if "contacts" not in row:
        return None
    return sorted(int(k) for pair in row["contacts"].split()
                  if str(body) in pair.split(":") for k in pair.split(":") if k!=str(body))


def motion_context(index, row, metric, subject):
    """Keep authored endpoints separate from contacts observed in this picture."""
    kind = "joint" if metric == "anchor_error" else "body"
    key = f"{kind}:{row['level']}:{subject}"
    bodies = [key] if kind=="body" else [edge["to"] for edge in index.edges.get(key,())
                                         if edge["relation"]=="joins" and edge["from"]==key]
    def details(node):
        ident = int(node.rsplit(":",1)[1])
        return dict(id=ident, definitions=index.nodes.get(node,[]),
                    pose=position(row["bodies"],ident), touching=touching(row,ident))
    return dict(source_key=key, definitions=index.nodes.get(key,[]),
                bodies=[details(node) for node in bodies])


def capture(d, wanted, body, edits, markers):
    tick = d["tick"]
    result = dict(picture=tick, level=d["level"], local=d["local"], hash=d["hash"],
                  input_tick=tick-1 if tick else None, input_edits=edits.get(tick-1,[]),
                  raw=d["raw"], applied=d["input"], event=d["event"], outcome=d.get("outcome"),
                  subtitle=d["subtitle"], view=d["view"], sounds=d["sounds"],
                  pcm_frame=tick*800, match=tick in markers)
    if "answer" in d:
        result.update(answer=d["answer"] or None, dialogue=d["dialogue"], selected=d["selected"])
    if "controls" in d:
        result["controls"] = d["controls"].split()
        result["clipped"] = [dict(name=name,length=int(length),fits=int(fits))
                             for name,length,fits in (item.split(":") for item in d["clipped"].split())]
    if wanted:
        result["values"] = {name:d["values"].get(name) for name in wanted}
    if body is not None:
        result["body"] = position(d["bodies"],body)
        result["touching"] = touching(d,body)
    return result


def captures(rows, game, spec, selected, markers, wanted=(), body=None, *, focus=None):
    """Read the whole prefix, even when returning sparse pictures or a late window."""
    edits = defaultdict(list)
    for n, fields in lines(game.local(spec["inputs"])):
        tick = int(fields[0])
        if tick in selected or tick+1 in selected:
            edits[tick].append(dict(line=n, text=" ".join(fields)))
    before, since = {}, {}
    for d in rows:
        t = d["tick"]
        raw = actions(d["raw"])
        # A nonzero value change is still one continuous hold. Raw controls
        # can span level exits where the applied input belongs to a new world.
        since = {key:since.get(key,t-1) for key in raw}
        if t in selected:
            item = capture(d,wanted,body,edits,markers)
            if "physics" in spec:
                item["physics"] = physics.measurements(d,spec["physics"])
            if focus and item["match"]:
                index, metric = focus
                subject = item["physics"][metric]["subject"]
                item["motion_context"] = motion_context(index,d,metric,subject)
            item["raw_state"] = dict(held_since_tick=since,
                                     pressed=sorted(raw.keys()-before.keys()),
                                     released=sorted(before.keys()-raw.keys()),
                                     changed={k:{"from":before[k],"to":v} for k,v in raw.items()
                                              if k in before and before[k]!=v})
            # These lines are scheduled after this picture. They can cancel
            # each other, and are not evidence of a change until the next sample.
            if t<spec["ticks"] and t in edits:
                item["next_input_edits"] = dict(input_tick=t, result_picture=t+1, lines=edits[t])
            yield item
        before = raw


def references(game, keys, index=None):
    if not keys:
        return {}
    index = index or Index(game)
    result = {}
    remaining = 12
    files = {}
    # Prefer the code requesting observed sounds and writes. The same sound
    # can also play from a timeline or a different branch of the rule.
    for k in sorted(keys,key=lambda key:(not key.startswith("sound:"),key)):
        sites = [e for e in index.edges.get(k,()) if e["relation"] in ("plays","writes","binds","reads","sets")]
        sites.sort(key=lambda e: e["relation"]=="reads")
        locations = []
        for site in sites[:6]:
            item = dict(site)
            if remaining and site.get("line") and site["relation"] in ("plays","writes","sets"):
                file,line = site["file"],site["line"]
                if file not in files:
                    files[file] = game.local(file).read_text().splitlines()
                text = files[file]
                first = max(1,line-2)
                section = text[first-1:line+1]
                item["context"] = dict(first=first,lines=[s[:220] for s in section],
                                       shortened=any(len(s)>220 for s in section))
                remaining-=1
            locations.append(item)
        result[k] = dict(locations=locations,total=len(sites),source_key=k)
    return result


def trace(project, case, baseline=None, event=None, at=None, radius=0, values="", body=None,
          limit=12, start=0, end=None):
    index_only = limit==0 and event=="sound" and not radius and not values and body is None
    require((1<=limit<=100 or index_only) and 0<=radius<=60,
            "Use limit 1–100 and radius 0–60. For a cue index alone use event sound and limit 0.")
    require(at is None or not event, "Choose one anchor, either at or event")
    wanted = list(dict.fromkeys(k.strip() for k in values.split(",") if k.strip()))
    if event and event.startswith("value:") and event[6:] not in wanted:
        wanted.append(event[6:])
    require(len(wanted)<=16, "Select up to 16 values")
    if event and event.startswith("contact:"):
        contact_key(event)
        body = int(event.split(":")[1])
    with recorded(project, case, baseline) as (game, stream, info):
        spec = game.cases[case]
        end = spec["ticks"] if end is None else end
        require(0<=start<=end<=spec["ticks"] and (at is None or start<=at<=end),
                f"Choose a picture between 0 and {spec['ticks']}")
        timeline = timeline_cues(game, spec)
        markers, selected, prev = [], set(), None
        matches = [] if event and "observations" in spec else None
        total = 0
        sounds = evidence.SoundIndex() if event=="sound" else None
        for d in frames(stream,timeline):
            t = d["tick"]
            if start<=t<=end and (t==at if at is not None else matching(d,prev,event,spec.get("physics"))):
                total += 1
                if sounds is not None:
                    for cue in d["sounds"]:
                        sounds.add(cue["name"],t,cue["decision_tick"])
                if matches is not None:
                    matches.append(t)
                if len(markers)<limit:
                    markers.append(t)
                    selected.update(range(max(start,t-radius),min(end,t+radius)+1))
            prev = d
        require(prev is not None and prev["tick"]==spec["ticks"], "Incomplete trace")
        if sounds is not None:
            info["sound_index"] = sounds.summary()
        if index_only:
            return dict(case=case,stamp=info["stamp"],matches=total,sound_index=info["sound_index"])
        require(len(selected)<=240, "Narrow the window or lower the limit to return at most 240 pictures")
        focus = None
        if markers and event and event.startswith("physics:"):
            focus = Index(game), event.split(":",1)[1]
        rows = list(captures(frames(stream,timeline),game,spec,selected,markers,wanted,body,focus=focus))
        # Ordinary traces omit static poses even when a rule moves them.
        missing = [row for row in rows if body is not None and row["body"] is None]
        if missing:
            absent = next((r for r in missing if r["match"]),missing[0])
            hint = dict(body=body,missing=len(missing),picture=absent["picture"],stage=absent["level"],
                        scope="A null pose can mean a static prop or an absent body. Trace omits static poses.")
            if baseline is None:
                hint["moment"] = dict(case=case,at=absent["picture"],query=str(body))
            info["body_hint"] = hint
        if any("dialogue" in row for row in rows):
            from .story import panels
            locations = {}
            words=panels(game,spec,locations=locations)
            for row in rows:
                node = row["level"],row["dialogue"]
                row["panel"]=words.get(node)
                if node in locations:
                    row["panel_sources"]=locations[node]
        keys = {"value:"+k for k in wanted}
        if event and event.startswith("input:"):
            keys.add("action:"+event.split(":")[-1])
        keys.update("sound:"+s["name"] for r in rows for s in r["sounds"] if s["name"]!="-")
        playtest = observations.context(game,spec,info["stamp"],rows,stream,matches=matches,limit=limit)
        return dict(case=case, **info, **playtest, detailed="contacts" in prev, markers=markers, matches=total,
                    truncated=total>len(markers), pictures=rows, possible_sources=references(game,keys,focus[0] if focus else None))
