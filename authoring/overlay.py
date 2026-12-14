"""Read a project's annotated map from the same world and replay as its checks."""
import json
from pathlib import Path

from .evidence import frames, timeline_cues
from .index import lines
from .project import inventory, name, require
from .story import panels
from .trace import fingerprint, recorded


def catalog(game):
    result = {}
    for extension, meta in game.components.items():
        specs = meta.get("overlays", {})
        require(isinstance(specs,dict) and len(specs)<=8, "Use up to eight overlays per extension")
        for key,spec in specs.items():
            ident = extension+"."+name(key)
            required = {"stage","case","title","states","nodes"}
            require(isinstance(spec,dict) and required<=spec.keys()<=required|{"links","metrics"},
                    f"Invalid overlay fields in {ident}")
            stage,case = spec["stage"],spec["case"]
            require(stage in game.worlds and case in game.cases, f"Unknown stage or case in {ident}")
            world = {field:args for _,(field,*args) in lines(game.worlds[stage])}
            def label(value,limit=48):
                require(isinstance(value,str) and value.strip() and len(value)<=limit,
                        f"Expected a label of up to {limit} characters in {ident}")
            label(spec["title"],96)
            states = spec["states"]
            require(isinstance(states,list) and 2<=len(states)<=6, "Declare two to six state names")
            for text in states:
                label(text,24)
            require(len(set(states))==len(states),"Use distinct state names")
            nodes,links,metrics = spec["nodes"],spec.get("links",{}),spec.get("metrics",{})
            require(isinstance(nodes,dict) and 1<=len(nodes)<=32 and isinstance(links,dict) and
                    len(links)<=64 and isinstance(metrics,dict) and len(metrics)<=12,
                    "Use 1–32 nodes, up to 64 links and up to 12 metrics")
            require(nodes.keys().isdisjoint(links),"Node and link names must be distinct")
            positions = {}
            for part,item in {**nodes,**links}.items():
                name(part)
                keys = {"label","value"} | ({"body"} if part in nodes else {"from","to"})
                require(isinstance(item,dict) and item.keys()==keys, f"Expected {sorted(keys)} on {part}")
                label(item["label"])
                require("value."+name(item["value"]) in world, f"Missing {item['value']} in {stage}")
                if part in nodes:
                    body = item["body"]
                    require(type(body) is int and world.get(f"{body}.body")==["static"],
                            f"Use a static body for {part}")
                    x,_,z = world[f"{body}.position"]
                    positions[part] = [float(x),float(z)]
                else:
                    a,b = item["from"],item["to"]
                    require(a in nodes and b in nodes and a!=b, f"Invalid endpoints on {part}")
            for field,text in metrics.items():
                require("value."+name(field) in world, f"Missing {field} in {stage}")
                label(text)
            result[ident] = dict(spec,links=links,metrics=metrics,positions=positions,
                                 file=f"extensions/{extension}/extension.json",version=meta["version"],
                                 ticks=game.cases[case]["ticks"])
    return result


def observe(game,case,spec,baseline):
    parts = {**spec["nodes"],**spec["links"]}
    fields = list(dict.fromkeys([p["value"] for p in parts.values()]+list(spec["metrics"])))
    with recorded(game,case,baseline) as (source,stream,info):
        locations = {}
        words = panels(source,source.cases[case],locations=locations)
        samples = {}
        last = None
        for row in frames(stream,timeline_cues(source,source.cases[case])):
            if row["level"]!=spec["stage"]:
                continue
            values = {k:float(row["values"][k]) for k in fields}
            for p in parts.values():
                n = values[p["value"]]
                require(n.is_integer() and 0<=n<len(spec["states"]),
                        f"Unknown state {n} for {p['value']} at picture {row['tick']}")
            if last!=values:
                last = values
            samples[row["tick"]] = dict(values=last,sounds=[s["name"] for s in row["sounds"]],
                                         subtitle=row["subtitle"],dialogue="" if row.get("dialogue")=="-" else row.get("dialogue",""),
                                         panel=words.get((row["level"],row.get("dialogue"))),
                                         entry=row["local"]==0)
            node = row["level"],row.get("dialogue")
            if node in locations:
                samples[row["tick"]]["panel_sources"]=locations[node]
        require(samples,"Stage never visited in this recording")
        require(row["tick"]==source.cases[case]["ticks"],"Incomplete trace")
        return dict(stamp=info["stamp"],result=info["result"]["result"],samples=samples,ticks=row["tick"])


def compare_rows(left,right,*,include_entry=True):
    if left is None or right is None:
        return ["presence"]
    return ([k for k,v in left["values"].items() if v!=right["values"][k]]+
            [k for k in ("sounds","subtitle","dialogue","panel") if left[k]!=right[k]]+
            (["entry"] if include_entry and left["entry"]!=right["entry"] else []))


def event_at(samples,t):
    # When one run leaves the stage, retain the first gap in the other run's clock.
    # An entry is an event only on arrival, not again when its flag clears.
    row,previous = samples.get(t),samples.get(t-1)
    if row is None:
        return previous is not None
    return row["entry"] or row["sounds"] or compare_rows(previous,row,include_entry=False)


def history(samples, spec):
    """Report what was said and what changed within each run, even across a shared outcome."""
    parts = {**spec["nodes"],**spec["links"]}
    changes = []
    for t,row in samples.items():
        prev = samples.get(t-1) if not row["entry"] else None
        item = {"picture":t}
        if row["entry"]:
            item["entry"]=True
        if row["sounds"]:
            item["sounds"]=row["sounds"]
        for field in ("panel","subtitle"):
            if row[field] and (not prev or row[field]!=prev[field]):
                item[field]=row[field]
                if field=="panel":
                    item["panel_sources"]=row["panel_sources"]
        if prev and row["values"]!=prev["values"]:
            diff = {k:v for k,v in row["values"].items() if v!=prev["values"][k]}
            states = {k:spec["states"][int(diff[p["value"]])] for k,p in parts.items()
                      if p["value"] in diff}
            if states:
                item["states"]=states
            metrics = {k:diff[k] for k in spec["metrics"] if k in diff}
            if metrics:
                item["metrics"]=metrics
        if len(item)>1:
            if len(changes)==24:
                return dict(rows=changes,truncated=True)
            changes.append(item)
    return dict(rows=changes,truncated=False)


def exposed(game):
    for ident,spec in catalog(game).items():
        yield dict(name="map."+ident,
                   description=spec["title"]+". Read the named landmarks, routes, dialogue, sound cues and "
                               "state changes on a recorded run. Pass baseline for both histories.",
                   inputSchema=dict(type="object",properties={
                       "case":dict(type="string",enum=list(game.cases),default=spec["case"]),
                       "at":dict(type="integer",minimum=0),
                       "baseline":dict(type="string")},additionalProperties=False))


def overlay(game,key,case=None,at=None,baseline=None,out=None):
    specs = catalog(game)
    require(key in specs, f"Unknown overlay. Choose from {list(specs)}")
    spec = specs[key]
    case = spec["case"] if case is None else case
    now = observe(game,case,spec,None)
    old = None
    if baseline is not None:
        old = observe(game,case,spec,baseline)
        require(old["stamp"]["inputs"]==now["stamp"]["inputs"],"Changed recording. Use matching inputs.")
        require(old["ticks"]==now["ticks"],"Use recordings with the same tick count")
        require(old["stamp"]["engine"]==now["stamp"]["engine"],"Engine changed between recordings")
        require(fingerprint(inventory(game.root))==now["stamp"]["source"],"Source changed between recordings")
    current = now["samples"]
    prior = old["samples"] if old else {}
    ticks = sorted(current.keys()|prior.keys())
    if at is None:
        at = max(current)
    require(at in ticks, f"No observation of {spec['stage']} at picture {at}")
    parts = {**spec["nodes"],**spec["links"]}
    def describe(samples):
        row = samples.get(at)
        if row is not None:
            return dict(row,states={k:spec["states"][int(row["values"][p["value"]])]
                                    for k,p in parts.items()})
    events,first,changed = [],{},0
    for t in ticks:
        a,b = prior.get(t),current.get(t)
        if old:
            diff = compare_rows(a,b)
            changed += bool(diff)
            for k in diff:
                first.setdefault(k,t)
        if event_at(prior,t) or event_at(current,t):
            events.append(t)
    report = dict(overlay=key,title=spec["title"],stage=spec["stage"],case=case,file=spec["file"],
                  stamp=now["stamp"],result=now["result"],picture=at,current=describe(current),
                  samples=len(current),events=len(events),event_pictures=events[:24],
                  legend={k:dict(label=p["label"],value=p["value"]) for k,p in parts.items()},
                  history=history(current,spec))
    if old:
        report.update(baseline=baseline,previous=old["stamp"],previous_result=old["result"],
                      before=describe(prior),first_difference=first,different_pictures=changed,
                      previous_history=history(prior,spec))
    if out is not None:
        require(not out.resolve().is_relative_to(game.root) and out.suffix==".html",
                "Write a new .html file outside the project")
        # A run of identical observations needs just its first row. Null ends a visit.
        def compact(samples):
            data = {}
            for t,row in samples.items():
                if row!=samples.get(t-1):
                    data[t]=row
                if t+1 not in samples:
                    data[t+1]=None
            return data
        payload = json.dumps(dict(spec=spec,report=report,events=events,ticks=ticks,
                                  current=compact(current),prior=compact(prior)),allow_nan=False,
                             separators=(",",":")).replace("<","\\u003c")
        require(len(payload)<=8*1024*1024,"Use a shorter case for the overlay page")
        template = Path(__file__).with_suffix(".html").read_text()
        with out.open("x") as page:
            page.write(template.replace("__DATA__",payload))
        report["page"]=str(out)
    return report
