"""Small game-defined checks. Manifests describe observations, never commands."""
from contextlib import contextmanager
import math
from pathlib import Path
import re
import tempfile

from .evidence import frames, timeline_cues
from .index import Index
from .layout import center, contains, controls, verified_layout
from .project import inventory, name, require
from .spatial import verified_samples
from .trace import matching, recorded


def validate(check):
    require(isinstance(check,dict),"Expected a check object")
    if "on_increase" in check:
        key=check["on_increase"]
        require(set(check)=={"event","on_increase"} and isinstance(key,str) and re.fullmatch(r"[a-z0-9_]+",key),
                "Use on_increase with one value name and one event")
    elif "covered" in check:
        require(set(check)<={"covered","min","max"} and type(check["covered"]) is int and
                check["covered"]>0,"Use a positive body ID for covered")
    elif "body" in check:
        require(set(check)<={"body","delta","min","max"} and type(check["body"]) is int and
                check["body"]>=0 and check.get("delta") in ("x","y","z"),
                "Choose a nonnegative body ID and a delta axis x, y or z")
    else:
        require(set(check)<={"event","value","reduce","min","max"} and
                ("event" in check)!=("value" in check),"Choose one event, value or body delta")
    if "event" in check:
        event = check["event"]
        require(isinstance(event,str) and event and "reduce" not in check,
                "Event checks count occurrences")
        require(event in ("won","lost","exit","checkpoint","subtitle","sound","input","control","clipped","overlap")
                or re.fullmatch(r"(?:sound|value|clipped|overlap|control|input(?::[1-4])?):[a-z0-9_]+|contact:[0-9]+(?::[0-9]+)?",event),
                f"Unknown event {event!r}")
        if "on_increase" in check:
            require(event.partition(":")[0]!="overlap","Use numeric bounds for overlap")
            return
    elif "value" in check:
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
                require("covered" not in check or "stage" in spec,f"Choose a stage for covered in {ident}")
                require("body" not in check or "visit" in spec,f"Choose a stage and visit for body checks in {ident}")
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
    if kind in ("clipped","overlap"):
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
        body = check.get("body",check.get("covered"))
        target = f"body:{spec['stage']}:{body}" if body is not None else symbol(check)
        targets = [target] if target else []
        if check.get("event","").startswith("contact:"):
            targets = ["body:"+body for body in check["event"].split(":")[1:]]
        if "on_increase" in check:
            targets.append("value:"+check["on_increase"])
        for ref in targets:
            require(ref in index.nodes, f"Undeclared symbol {ref} in {key}")
        data.append(dict(check=check,observed=0 if "event" in check or "covered" in check else None,
                         samples=0,pictures=[]))
    return data


def screen_check(check):
    return "covered" in check or check.get("event","").partition(":")[0]=="overlap"


@contextmanager
def screen_trace(game,case,stream,inputs,specs):
    """One optional replay shared by all layout checks on the actual input."""
    checks = [c for spec in specs for c in spec["checks"] if screen_check(c)]
    if not checks:
        yield stream
        return
    body = any("covered" in c for c in checks)
    spec = game.cases[case]
    stage = spec.get("stage")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"layout.tsv"
        args = ["--inputs",inputs if inputs is not None else game.local(spec["inputs"]),
                "--ticks",str(spec["ticks"]),"--details","coverage" if body else "layout",
                "--trace",path,"--hashes",Path(work)/"states"]
        if stage:
            args.extend(["--levels",game.local(stage+".levels")])
        game.run("run",args,stage,capture_output=True,text=True,timeout=300)
        n = sum(1 for _ in verified_layout(frames(stream,{}),path,body))
        require(n==spec["ticks"]+1,"Incomplete layout replay")
        with path.open() as verified:
            yield verified


def required_checks(game,case,stream,inputs):
    """Use this replay, even when the tool defaults to a different case."""
    index = Index(game)
    reports = []
    tools = game.required[case]
    with screen_trace(game,case,stream,inputs,tools.values()) as verified:
        for key,spec in tools.items():
            data = prepare(index,key,spec)
            result = measure_trace(game,case,spec,data,verified,inputs)
            reports.append(dict(tool=key,reason=game.cases[case]["checks"][key],**result))
    return reports


def displacement(game,case,ends,checks,cues,inputs):
    # A fresh spatial snapshot includes static bodies, even if they did not move.
    # Read each endpoint once for all checks. Never infer a pose after removal.
    files = inventory(game.root)
    for role,row in ends.items():
        tick = row["tick"]
        expected = {tick:(row["level"],row["local"],row["hash"],row["view"])}
        frame, = verified_samples(game,case,tick,tick,files,expected,cues,inputs)
        poses = {int(key):xyz for key,*xyz in frame["updates"]}
        for result in checks:
            check = result["check"]
            if check["body"] in poses:
                value = poses[check["body"]]["xyz".index(check["delta"])]
                result["pictures"].append(tick)
                result["samples"]+=1
                result[role]=value
                if result["samples"]==2:
                    result["observed"]=result["destination"]-result["origin"]


def measure(game,case,spec,data,stream,inputs=None):
    with screen_trace(game,case,stream,inputs,[spec]) as verified:
        return measure_trace(game,case,spec,data,verified,inputs)


def screen_hit(check,row,boxes):
    """None means the requested control or on-screen sample was absent."""
    if "covered" in check:
        xy = center(row,check["covered"])
        return None if xy is None else any(contains(box,xy) for box in boxes.values())
    key = check["event"].partition(":")[2]
    if not boxes or key and key not in boxes:
        return None
    return bool(boxes[key]["overlaps"]) if key else any(b["overlaps"] for b in boxes.values())


def measure_trace(game,case,spec,data,stream,inputs):
    stage = spec.get("stage")
    previous = None
    timeline = timeline_cues(game,game.cases[case])
    movements = [item for item in data if "body" in item["check"]]
    ends = {}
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
                if movements:
                    ends["origin" if row["local"]==0 else "destination"]=row
            boxes = None
            for result in data:
                check = result["check"]
                if "on_increase" in check:
                    key=check["on_increase"]
                    if (not previous or not row["local"] or row["level"]!=previous["level"] or
                            key not in previous["values"] or key not in row["values"] or
                            float(row["values"][key])<=float(previous["values"][key])):
                        continue
                    result["samples"]+=1
                    if matching(row,previous,check["event"]):
                        result["observed"]+=1
                    elif len(result["pictures"])<8:
                        result["pictures"].append(row["tick"])
                elif "event" in check or "covered" in check:
                    if screen_check(check):
                        if boxes is None:
                            boxes = controls(row)
                        hit = screen_hit(check,row,boxes)
                        if hit is None:
                            continue
                    else:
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
                elif "value" in check and check["value"] in row["values"]:
                    result["samples"]+=1
                    v = float(row["values"][check["value"]])
                    old = result["observed"]
                    op = check["reduce"]
                    if (old is None or op=="last" or (op=="max" and v>old) or (op=="min" and v<old)):
                        result["observed"]=v
                        result["pictures"]=[row["tick"]]
        previous = row
    if ends:
        displacement(game,case,ends,movements,timeline,inputs)
    for result in data:
        check, v = result["check"],result["observed"]
        if "on_increase" in check:
            result["passed"] = v==result["samples"] and v>0
            continue
        result["passed"] = (result["samples"]>0 and v is not None and
                            check.get("min",-math.inf)<=v<=check.get("max",math.inf))
    return dict(passed=all(d["passed"] for d in data), checks=data,
                **({"visit":visit} if visit is not None else {}))
