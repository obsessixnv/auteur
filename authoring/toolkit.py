"""Small game-defined checks. Manifests describe observations, never commands."""
import math
import re

from .evidence import frames, timeline_cues
from .index import Index
from .project import name, require
from .trace import matching, recorded


def validate(check):
    require(isinstance(check,dict) and set(check)<={"event","value","reduce","min","max"},
            "A check accepts event or value, reduce, min and max")
    require(("event" in check) != ("value" in check), "Choose exactly one event or value")
    if "event" in check:
        event = check["event"]
        require(isinstance(event,str) and event and "reduce" not in check,
                "Event checks count occurrences")
        require(event in ("won","lost","exit","checkpoint","subtitle","sound","input","control","clipped")
                or re.fullmatch(r"(?:sound|value|clipped|control|input(?::[1-4])?):[a-z0-9_]+|contact:[0-9]+(?::[0-9]+)?",event),
                f"Unknown event {event!r}")
    else:
        require(isinstance(check["value"],str) and check["value"] and
                check.get("reduce") in ("min","max","last"), "Reduce a value with min, max or last")
    bounds = [check[k] for k in ("min","max") if k in check]
    require(bounds and all(type(b) in (float,int) and math.isfinite(b) for b in bounds),
            "Supply at least one finite numeric bound")
    require(check.get("min",-math.inf) <= check.get("max",math.inf),"Inverted bounds")


def definitions(game):
    for extension, meta in game.components.items():
        tools = meta.get("tools",{})
        require(isinstance(tools,dict) and len(tools)<=16, "Use up to 16 tools per extension")
        for key, spec in tools.items():
            ident = extension+"."+name(key)
            require(isinstance(spec,dict) and set(spec)<={"description","case","stage","visit","checks"},
                    f"Unexpected field in tool {ident}")
            require(isinstance(spec.get("description"),str) and 1<=len(spec["description"])<=320,
                    f"Give {ident} a description")
            require(spec.get("case") in game.cases, f"Unknown default case in {ident}")
            require("stage" not in spec or spec["stage"] in game.worlds, f"Unknown stage in {ident}")
            if "visit" in spec:
                visit=spec["visit"]
                require("stage" in spec and (visit=="last" or type(visit) is int and visit>0),
                        f"Use a named stage and a positive visit number or last in {ident}")
            require(isinstance(spec.get("checks"), list) and 1<=len(spec["checks"])<=24,
                    f"Use 1–24 checks in {ident}")
            for check in spec["checks"]:
                validate(check)
            yield ident, dict(**spec, file=f"extensions/{extension}/extension.json",
                              version=meta["version"], requires=meta["requires"],
                              ticks=game.cases[spec["case"]]["ticks"])


def catalog(game):
    return dict(definitions(game))


def exposed(game):
    for ident, spec in definitions(game):
        yield dict(name="game."+ident, description=spec["description"],
                   inputSchema=dict(type="object",properties={"case":dict(type="string",enum=list(game.cases),
                                    default=spec["case"])},additionalProperties=False))


def symbol(check):
    if "value" in check:
        return "value:"+check["value"]
    event = check["event"]
    if ":" not in event:
        return None
    kind, _, key = event.partition(":")
    if kind=="input":
        return "action:"+key.split(":")[-1]
    if kind=="clipped":
        # Dynamic control IDs are resolved by observing the named control in the trace.
        return None
    if kind=="contact":
        return "body:"+key.split(":")[0]
    return event


def run_tool(game, key, case=None):
    tools = catalog(game)
    require(key in tools, f"Unknown game tool {key!r}. Choose from {list(tools)}")
    spec = tools[key]
    case = spec["case"] if case is None else case
    require(case in game.cases, f"Unknown case {case!r}")
    data = prepare(Index(game),key,spec)
    with recorded(game,case) as (_,stream,info):
        report = measure(game,case,spec,data,stream)
        return dict(tool=key,case=case,stage=spec.get("stage"),version=spec["version"],file=spec["file"],
                    passed=report["passed"], checks=data, result=info["result"]["result"],
                    **({"visit":report["visit"]} if "visit" in report else {}),
                    cached=info["cached"], stamp=info["stamp"],trace_sha256=info["sha256"])


def prepare(index,key,spec):
    data = []
    for check in spec["checks"]:
        target = symbol(check)
        targets = [target] if target else []
        if check.get("event","").startswith("contact:"):
            targets = ["body:"+body for body in check["event"].split(":")[1:]]
        for ref in targets:
            require(ref in index.nodes, f"Undeclared symbol {ref} in {key}")
        data.append(dict(check=check,observed=0 if "event" in check else None,
                         samples=0,pictures=[]))
    return data


def measure(game,case,spec,data,stream):
    stage = spec.get("stage")
    previous = None
    timeline = timeline_cues(game,game.cases[case])
    requested = spec.get("visit")
    visit = None
    if requested is not None:
        starts = [r["tick"] for r in frames(stream,timeline) if r["level"]==stage and r["local"]==0]
        visit = dict(requested=requested,total=len(starts),start=None,end=None)
        number = len(starts) if requested=="last" else requested
        if 1<=number<=len(starts):
            visit.update(number=number,start=starts[number-1])
    for row in frames(stream,timeline):
        if (stage is None or row["level"]==stage) and (
                visit is None or row["tick"]-row["local"]==visit["start"]):
            if visit is not None:
                visit["end"]=row["tick"]
            for result in data:
                check = result["check"]
                if "event" in check:
                    event=check["event"]
                    hit=matching(row,previous,event)
                    if event.partition(":")[0]=="clipped":
                        target=event.partition(":")[2]
                        present=row["controls"].split()
                        if not present or (target and target not in present):
                            continue
                    result["samples"]+=1
                    if hit:
                        result["observed"]+=1
                        if len(result["pictures"])<8:
                            result["pictures"].append(row["tick"])
                elif check["value"] in row["values"]:
                    result["samples"]+=1
                    v = float(row["values"][check["value"]])
                    old = result["observed"]
                    op = check["reduce"]
                    if (old is None or op=="last" or (op=="max" and v>old) or (op=="min" and v<old)):
                        result["observed"]=v
                        result["pictures"]=[row["tick"]]
        previous = row
    for result in data:
        check, v = result["check"],result["observed"]
        result["passed"] = (result["samples"]>0 and v is not None and
                            check.get("min",-math.inf)<=v<=check.get("max",math.inf))
    return dict(passed=all(d["passed"] for d in data), checks=data,
                **({"visit":visit} if visit is not None else {}))
