"""Small reports over deterministic replays, with no rendering or model calls."""
from collections import deque
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from . import physics
from .index import lines
from .project import Project, copy_source, digest, inventory, require, version


def events(text):
    return [s for s in text.splitlines() if s.startswith(("exit ","checkpoint ","won ","lost "))]


def values(line):
    return dict(pair.split("=", 1) for pair in line.split("\t")[9].split())


def cues(text):
    # Once-only cues are bare. Spatial and channel cues carry the full
    # engine record inside brackets, including their channel or position.
    for block, single in re.findall(r"\[sound \d+ ([^\]]+)\]|(\S+)",text):
        name, *params = (block or single).split()
        yield dict(name=name, params=params)


class SoundIndex:
    """Keep rare onsets visible even on a continuous music or engine channel."""
    def __init__(self):
        self.cues = {}

    def add(self, name, picture, decision):
        item = self.cues.setdefault(name,dict(cue=name,count=0,first_picture=picture))
        item.update(count=item["count"]+1,last_picture=picture,
                    last_pcm_frame=picture*800,last_rule_tick=decision)

    def summary(self, limit=32, *, response=None):
        ordered = sorted(self.cues.values(),key=lambda d:(d["count"], -d["last_picture"],d["cue"]))
        shown = [dict(d) for d in ordered[:limit]]
        if response is not None:
            for item in shown:
                item["ticks_from_last_onset_to_input"] = response-item["last_picture"]
        return dict(distinct=len(ordered),truncated=len(ordered)>limit,cues=shown)


def timeline_cues(game, spec):
    tracks = {}
    manifest = game.local(spec.get("stage","game")+".levels")
    for _, (kind, stage, *args) in lines(manifest):
        if kind == "timeline":
            for line, fields in lines(game.local(args[0])):
                if fields[0] == "sound":
                    key = (stage,int(fields[1]))
                    tracks.setdefault(key,[]).append(dict(file=args[0],line=line,name=fields[2]))
    return tracks


def frames(stream, timeline, start=0):
    stream.seek(0)
    header = stream.readline().rstrip("\r\n").split("\t")
    require("raw" in header and "event" in header, "Expected a campaign trace")
    for picture, line in enumerate(stream,start):
        d = dict(zip(header,line.rstrip("\r\n").split("\t"),strict=True))
        require(int(d["tick"])==picture, "Non-contiguous trace")
        d["tick"], d["local"] = picture, int(d["local"])
        d["values"] = dict(item.split("=",1) for item in d["values"].split())
        d["sounds"] = list(cues(d["sounds"]))
        # Journey appends timeline onsets after rule cues on each picture.
        onsets = timeline.get((d["level"],d["local"]),[])
        split = len(d["sounds"])-len(onsets)
        require(split>=0,"Timeline cue missing from replay")
        for i,sound in enumerate(d["sounds"]):
            if i>=split:
                source = onsets[i-split]
                require(source["name"]==sound["name"],"Timeline differs from replay")
                sound["timeline"] = source
                sound["decision_tick"] = None
            else:
                sound["decision_tick"] = picture-1
        yield d


def _detail_mode(game,stage,details):
    if details and any(fields[0]=="dialogue" for _,fields in lines(game.local((stage or "game")+".levels"))):
        return "story"
    return "interface"


def prepare_trials(game,key,work,takes,jobs):
    """Run same-length edits in one process. Keep the ordinary evidence checks.

    All folders here are private to the calling experiment. Engines pinned
    before the trials command continue to run one take per process.
    """
    if len(takes)<2:
        return {}
    source,output=work/"inputs",work/"recordings"
    source.mkdir()
    for i,take in enumerate(takes):
        shutil.copyfile(take,source/f"{i}.log")
    spec=game.cases[key]
    stage=spec.get("stage")
    args=["--inputs",source,"--count",str(len(takes)),"--jobs",str(jobs),
          "--ticks",str(spec["ticks"]),"--out",output]
    if stage:
        args+=["--levels",game.local(stage+".levels")]
    if key in game.required:
        args+=["--details",_detail_mode(game,stage,True)]
    if spec.get("physics"):
        args+=["--physics","peaks"]
    try:
        response=game.run("trials",args,stage,capture_output=True,text=True,
                          timeout=300*math.ceil(len(takes)/jobs))
    except subprocess.CalledProcessError as error:
        if error.stderr.startswith("eng: usage:\n") and "  eng trials " not in error.stderr and not output.exists():
            return {}
        raise
    times=response.stdout.splitlines()
    require(len(times)==len(takes),"Incomplete set of trial timings")
    prepared={}
    for i,take in enumerate(takes):
        fields=times[i].split()
        require(len(fields)==3 and fields[:2]==["trial",str(i)],"Unexpected trial order")
        elapsed=float(fields[2])
        require(math.isfinite(elapsed) and elapsed>=0,"Invalid trial duration")
        folder=output/str(i)
        for name in ("states","trace"):
            (folder/name).rename(take.parent/name)
        prepared[take]=((folder/"events").read_text(),elapsed)
    return prepared


def report_fields(spec):
    """Return a native column selection or fall back to the full trace."""
    names = dict.fromkeys([*spec.get("outcomes", []), *spec.get("measure", [])])
    if len(names) <= 24 and all(re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", k) for k in names):
        return ",".join(names) or "-"


def check_fields(spec, tools):
    """Include every value a required tool reads, in declaration order.

    Layout and displacement tools compare against a second spatial
    replay. Keep the complete witness for those comparisons.
    """
    from .toolkit import screen_check
    names = dict.fromkeys([*spec.get("outcomes", []), *spec.get("measure", [])])
    for tool in tools:
        for check in tool["checks"]:
            if "body" in check or screen_check(check):
                return None
            for key in ("value", "on_increase"):
                if key in check:
                    names[check[key]] = None
            if "event" in check:
                kind, _, key = check["event"].partition(":")
                if kind == "value":
                    names[key] = None
                elif kind not in {"won", "lost", "exit", "checkpoint", "sound", "input",
                                  "subtitle", "contact", "control", "clipped"}:
                    return None
    if len(names) <= 64 and all(re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", k) for k in names):
        return ",".join(names) or "-"


def case_outcome(spec, terminal, active):
    """Use a native outcome first, then the first declared value equal to one."""
    if terminal is not None:
        return terminal, "report"
    names = spec.get("outcomes", [])
    if names and active is None:
        return None, "unavailable"
    for key in names:
        if key in active:
            return key, "value"
    return "unfinished", "none"


def replay(game, key, work, details=False, *, inputs=None, mix=None, layout=False, history=None,
           motion_trace=False, mounted=False, report_time=False, prepared=None, for_delivery=False):
    spec = game.cases[key]
    ticks = spec["ticks"]
    explicit_details = details
    details = details or key in game.required
    stage = spec.get("stage")
    hashes = work/"states"
    trace = work/"trace"
    started = time.monotonic()
    args = ["--inputs",inputs if inputs is not None else game.local(spec["inputs"]), "--ticks",str(ticks), "--hashes",hashes, "--trace",trace]
    if stage:
        args += ["--levels", game.local(stage+".levels")]
    if mix is not None:
        args += ["--mix",mix]
    budgets = physics.begin(spec.get("physics", {}))
    if budgets or motion_trace:
        args += ["--physics", "peaks"]
    def run(extra):
        return game.run("run", args+extra, stage, capture_output=True, text=True, timeout=300).stdout
    mode=_detail_mode(game,stage,details)
    if layout:
        mode="layout"
    if mounted:
        mode="mounted"
    fields = None
    projection = "events"
    if (for_delivery and not any((budgets, motion_trace, explicit_details, layout, mounted, report_time))
            and history is None and mix is None and prepared is None):
        if not details:
            fields = report_fields(spec)
        if fields is None:
            projection = "checks"
            fields = check_fields(spec, game.required.get(key, {}).values())
    try:
        if prepared is not None:
            log,seconds=prepared
            started-=seconds
        elif fields is not None:
            try:
                log = run(["--watch", fields, "--details", projection])
            except subprocess.CalledProcessError as e:
                # The first watch implementation had no event columns.
                # Fall back only for known rejections before a trace opens.
                if trace.exists() or (e.stderr or "").strip() not in (
                    "eng: unknown option --watch",
                    "eng: --watch cannot be combined with --details or --physics",
                    "eng: use --watch alone or with --details events and omit --physics",
                    "eng: unknown option --details",
                ):
                    raise
                log = run(["--details",mode] if details else [])
        else:
            log = run(["--details",mode] if details or layout or mounted else [])
    except subprocess.CalledProcessError as e:
        # A saved project may deliberately pin the previous engine binary.
        if mounted:
            raise
        if layout and re.fullmatch(r"eng: (?:unknown option --details|use --details [a-z, ]+ with --trace)",
                                   exc_message := e.stderr.strip()) and "layout" not in exc_message:
            # Replay in the caller's original mode on engines without control rectangles.
            return replay(game,key,work,details,inputs=inputs,mix=mix,history=history,motion_trace=motion_trace)
        if not details or layout:
            raise
        if mode=="story" and e.stderr.strip() in ("eng: use --details full or interface with --trace",
                                                  "eng: use --details full, interface or spatial with --trace"):
            log = run(["--details","interface"])
        elif e.stderr.strip()=="eng: use --details full with --trace to record contacts and outcomes":
            log = run(["--details","full"])
        elif e.stderr.strip()=="eng: unknown option --details":
            log = run([])
        else:
            raise
    states = [line.split()[1] for line in hashes.read_text().splitlines()]
    require(len(states)==ticks+1, "Incomplete replay")
    emitted = []
    if history is not None:
        changes=deque(maxlen=8)
        total=0
        first=last=None
    previous_outcome = reported_at = None
    with trace.open() as f:
        peak = {}
        for row in frames(f,timeline_cues(game,spec)):
            if report_time and row.get("outcome") != previous_outcome:
                previous_outcome = row.get("outcome")
                reported_at = row["tick"] if previous_outcome else None
            if budgets:
                physics.observe(budgets, row)
            fields = row["values"]
            if history is not None:
                value=fields.get(history)
                if row["tick"]==0:
                    first=value
                elif last!=value:
                    total+=1
                    changes.append(dict(picture=row["tick"],before=last,after=value))
                last=value
            for sound in row["sounds"]:
                emitted.append(dict(picture=row["tick"], cue=sound["name"], params=sound["params"],
                                    decision_tick=sound["decision_tick"]))
            for field in spec.get("measure", []):
                if field in fields:
                    peak[field] = max(float(fields[field]),peak.get(field,float("-inf")))
    terminal = next((s.split()[1:] for s in log.splitlines() if s.startswith("outcome ")), [])
    expect = spec["expect"]
    verdict, _ = case_outcome(spec, terminal[0] if terminal else None,
                              {key for key, value in fields.items() if value == "1"})
    missing = [s for s in spec.get("require",[]) if not any(s in line for line in log.splitlines())]
    result = dict(case=key, passed=verdict==expect and not missing, result=verdict,
                  score=int(terminal[1]) if terminal else None, missing=missing,
                  ticks=ticks, hash=states[-1], events=events(log), peaks=peak)
    if report_time:
        result["report_picture"] = reported_at
    if budgets:
        result["physics"] = budgets
        result["passed"] = result["passed"] and all(r["passed"] for r in budgets.values())
    if history is not None:
        result["history"]=dict(initial=first,final=last,changes=list(changes),total=total,truncated=total>len(changes))
    if key in game.required:
        from .toolkit import required_checks
        with trace.open() as stream:
            result["required"] = required_checks(game,key,stream,inputs)
        result["passed"] = result["passed"] and all(r["passed"] for r in result["required"])
    result["seconds"] = round(time.monotonic()-started,2)
    return result, states, emitted


def check(project, key):
    # The same report verifies a delivery. Neither caller publishes
    # the private trace or hands it to a tool that needs full poses.
    with tempfile.TemporaryDirectory() as temp:
        return replay(project, key, Path(temp),for_delivery=True)[0]


def differences(old, new):
    return sorted(k for k in set(old)|set(new) if old.get(k)!=new.get(k))


def bound_actions(game):
    return {(row[2] if len(row)>2 else "1")+":"+row[1] for _,row in lines(game.local("play.keys"))
            if len(row)>=2 and re.fullmatch(r"[a-z0-9_]+",row[1])}


def bound_controls(game, controls):
    require(1<=len(controls)<=8 and len(set(controls))==len(controls)
            and all(re.fullmatch(r"[1-4]:[a-z0-9_]+",c) for c in controls),
            "Use 1–8 distinct PLAYER:ACTION controls, for example 1:forward,2:forward")
    require(set(controls)<=bound_actions(game),"Choose controls bound in play.keys")


def input_changes(samples):
    """Encode raw per-player actions as a canonical log starting at tick zero."""
    previous = {}
    for tick, now in enumerate(samples):
        for key in differences(previous,now):
            seat, action = key.split(":")
            change = f"+{action}={now[key]}" if key in now else "-"+action
            yield f"{tick} {seat} {change}\n"
        previous = now


def shared_case(old, files, game, key, baseline):
    require(key in old.cases, f"Case {key} missing in {baseline}")
    spec = old.cases[key]
    require(spec == game.cases[key] and digest(game.local(spec["inputs"])) == files[spec["inputs"]],
            f"Case or input changed since {baseline} for {key} ({spec['inputs']}). "
            f"Restore the take or choose a shared case. Test the changed recording with ./game check --case {key}.")
    require(old.required.get(key)==game.required.get(key),
            f"Required tool definition changed for {key} since {baseline}")
    return spec


def compare(game, baseline, key):
    old, files = version(game.root, baseline)
    now = inventory(game.root)
    spec = shared_case(old,files,game,key,baseline)
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        copy_source(game.root,tmp/"candidate")
        copy_source(old.root,tmp/"previous")
        require(inventory(tmp/"candidate")==now and inventory(tmp/"previous")==files,
                "Source changed while copying")
        result = pair(Project(tmp/"previous"),Project(tmp/"candidate"),key)
        require(inventory(game.root)==now and inventory(old.root)==files, "Files changed during comparison")
        return dict(**result, baseline=baseline, changed_files=differences(files,now),
                    input_sha256=files[spec["inputs"]])


def pair(old, candidate, key, *, observe=None, inputs=None, other_case=None, history=None):
    spec = candidate.cases[other_case or key]
    if other_case is not None:
        require(inputs is None and spec["ticks"]==old.cases[key]["ticks"] and
                spec.get("stage")==old.cases[key].get("stage"),"Use equal-length takes from the same start")
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        # Comparing two takes can involve different case requirements.
        # Keep trace columns aligned without applying either budget to its peer.
        options = dict(details=observe is not None, layout=True, inputs=inputs, history=history,
                       motion_trace="physics" in spec or "physics" in old.cases[key])
        a, ha, ca = replay(old, key, tmp, **options)
        # Keep each side's trace long enough to show the first changed values.
        (tmp/"trace").rename(tmp/"before")
        if inputs is not None:
            earlier_states = digest(tmp/"states")
        (tmp/"states").unlink()
        b, hb, cb = replay(candidate, other_case or key, tmp, **options)
        changed = [i for i,(l,r) in enumerate(zip(ha,hb,strict=True)) if l!=r]
        delta = {}
        preceding = None
        if changed:
            tick = changed[0]
            def sample(path):
                with path.open() as f:
                    return values(next(row for row in f if row.startswith(f"{tick}\t")))
            l,r = sample(tmp/"before"), sample(tmp/"trace")
            delta = {k:[l.get(k),r.get(k)] for k in differences(l,r)[:12]}
            for _, tokens in lines(inputs if inputs is not None else candidate.local(spec["inputs"])):
                if int(tokens[0]) < tick:
                    preceding = " ".join(tokens)
        # Camera, subtitle, and audio differences can leave physics hashes
        # unchanged. Compare the ordered cue lists, including repeated notes.
        from .story import panels
        original=panels(old,spec)
        revised=panels(candidate,spec)
        first_presentation = {}
        with (tmp/"before").open() as left, (tmp/"trace").open() as right:
            columns = next(left).rstrip().split("\t")
            require(columns==next(right).rstrip().split("\t"),"Incompatible trace headers")
            fields = {k:columns.index(k) for k in ("view","subtitle","sounds","dialogue","selected","event")}
            layout=columns.index("layout") if "layout" in columns else None
            level=columns.index("level")
            compare_text=bool(original or revised)
            for picture,(x,y) in enumerate(zip(left,right,strict=True)):
                if x==y and not compare_text:
                    continue
                xs, ys = x.rstrip("\r\n").split("\t"), y.rstrip("\r\n").split("\t")
                if layout is not None and "layout" not in first_presentation and xs[layout]!=ys[layout]:
                    from .layout import controls
                    before,after = (controls(dict(zip(columns,row,strict=True))) for row in (xs,ys))
                    names = differences(before,after)
                    def select(items):
                        return {name:items.get(name) for name in names[:8]}
                    first_presentation["layout"]=dict(picture=picture,before=select(before),
                                                      after=select(after),truncated=len(names)>8)
                if compare_text:
                    before=original.get((xs[level],xs[fields["dialogue"]]))
                    after=revised.get((ys[level],ys[fields["dialogue"]]))
                    if before!=after:
                        first_presentation["dialogue_text"]=dict(picture=picture,before=before,after=after)
                        compare_text=False
                for k,idx in fields.items():
                    if xs[idx]!=ys[idx] and k not in first_presentation:
                        first_presentation[k] = dict(picture=picture,before=xs[idx],after=ys[idx])
        def unmatched(xs,ys):
            from collections import Counter
            def identity(item):
                return item["picture"],item["cue"],tuple(item["params"]),item["decision_tick"]
            remaining = Counter(map(identity,ys))
            misses = []
            for item in xs:
                k = identity(item)
                if remaining[k]:
                    remaining[k]-=1
                elif len(misses)<32:
                    misses.append(item)
            return misses
        report = dict(case=key, first=changed[0] if changed else None,
                    last=changed[-1] if changed else None, different_states=len(changed),
                    preceding_input=preceding, first_values=delta, before=a, after=b,
                    first_presentation=first_presentation,layout_checked=layout is not None,
                    cues_before=unmatched(ca,cb), cues_after=unmatched(cb,ca))
        if inputs is not None:
            report["states_sha256"] = dict(before=earlier_states,after=digest(tmp/"states"))
        # A rehearsal can test these private traces before this pair expires.
        if observe is not None:
            report["observations"] = observe(tmp/"before",tmp/"trace")
        return report
