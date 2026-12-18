"""Qualify a relocated native game against a fresh replay of its source."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from itertools import zip_longest
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from . import evidence
from .project import Project, copy_source, digest, inventory, require
from .trace import actions, fingerprint
from .trials import select

MAX_RESTARTS = 32


def build(game, out, size, **kwargs):
    out = out.absolute()
    require(not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(game.root),
            "Use a new folder outside the game source")
    game.run("build",["--render","pbr","--size",size,"--out",out,
                      "--target","native","--keys","play.keys"],**kwargs)


def suffix(stream, tick):
    """Regenerate held inputs from the first resumed step, including held keys."""
    yield from evidence.input_changes(actions(row["raw"]) for row in evidence.frames(stream,{})
                                      if row["tick"]>tick)


def save_events(events):
    return [s for s in events if s.startswith(("checkpoint ","exit "))]


def event_difference(expected, actual, phase):
    for left,right in zip_longest(expected,actual):
        if left!=right:
            return dict(phase=phase,expected=left,actual=right)


def continuations(stream, ticks, every, work, events):
    """Split after each save. Picture N contains the controls for step N−1."""
    stops = []
    observed = []
    last = -1
    for row in evidence.frames(stream,{}):
        last,event = row["tick"],row["event"]
        if event.startswith(("checkpoint ","exit ")):
            observed.append(f"{event} tick {last} local {row['local']}")
            if 0<last<ticks and (every or not stops):
                stops.append((last,event))
                require(len(stops)<=MAX_RESTARTS,
                        f"At most {MAX_RESTARTS} restarts per case. Use a shorter recording or --resume")
    require(last==ticks,"Incomplete campaign trace")
    require(observed==events,
            "Campaign trace and save events disagree")
    if not stops:
        return
    rows = evidence.frames(stream,{})
    for _ in range(stops[0][0]+1):
        next(rows)
    for i,(start,event) in enumerate(stops):
        end = stops[i+1][0] if i+1<len(stops) else ticks
        rest = work/f"rest-{start}.log"
        with rest.open("w") as log:
            # Reset input_changes at each start so a held action is reasserted.
            log.writelines(evidence.input_changes(actions(next(rows)["raw"]) for _ in range(end-start)))
        yield start, event, end, rest


def shipped(binary, work, ticks, inputs, label, slot=None):
    hashes = work/(label+".hashes")
    args = [binary,"--verify",str(ticks),"--inputs",inputs,"--hashes",hashes]
    if slot:
        args += ["--progress",slot]
    proc = subprocess.run(args,cwd=work,capture_output=True,text=True,check=True,timeout=300)
    records = [row.split() for row in hashes.read_text().splitlines()]
    require(len(records)==ticks+1, "Incomplete package verification")
    return [(int(t),state) for t,state in records],save_events(evidence.events(proc.stdout))


def divergence(expected, got):
    for (t,a),(picture,b) in zip(expected,got,strict=True):
        if (t,a)!=(picture,b):
            return dict(picture=t,expected=a,actual=b,actual_picture=picture)


def _last_picture(trace, levels, ticks):
    """Best effort only. A timeout can leave the final source row half written."""
    try:
        with trace.open("rb") as stream:
            header = stream.readline(4096)
            if not header.endswith(b"\n"):
                return ""
            first = stream.tell()
            limit = 1 << 20
            start = max(first,stream.seek(0,2)-limit)
            stream.seek(start)
            complete = stream.read(limit).rpartition(b"\n")[0]
        _, boundary, row = complete.rpartition(b"\n")
        if not boundary and start>first:
            return ""  # The bounded tail may begin inside this row.
        keys = header.rstrip(b"\r\n").split(b"\t")
        fields = dict(zip(keys,row.rstrip(b"\r").split(b"\t"),strict=True))
        tick, level, local = int(fields[b"tick"]), fields[b"level"].decode(), int(fields[b"local"])
        if len(keys)==len(fields) and level in levels and 0<=local<=tick<=ticks:
            return f", last observed source picture {tick} (stage {level}, local {local})"
    except (OSError,ValueError,KeyError):
        pass
    return ""


def test_case(game, binary, case, work, resume):
    work.mkdir()
    spec = game.cases[case]
    inputs, ticks = game.local(spec["inputs"]),spec["ticks"]

    @contextmanager
    def phase(label,anchor=None):
        try:
            yield
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired,OSError) as exc:
            context = f"Verification case {case}, phase {label}"
            if anchor is not None:
                context += f", resume anchor {anchor}"
            if label=="source":
                context += _last_picture(work/"trace",game.worlds,ticks)
            exc.verification_context = context
            raise

    with phase("source"):
        report, hashes, _ = evidence.replay(game,case,work,for_delivery=True)
    source = dict(case=case,input_sha256=digest(inputs),result=report["result"],score=report["score"],
                 states=len(hashes),states_sha256=digest(work/"states"),source_passed=report["passed"],
                 required=report.get("required",[]))
    if "physics" in report:
        source["physics"] = report["physics"]
    if binary is None:
        return source
    expected = list(enumerate(hashes))
    with phase("full"):
        actual,events = shipped(binary,work,ticks,inputs,"full")
    first = divergence(expected,actual)
    save = None
    # Checkpoints need not alter the state hash. Compare the package's own
    # event stream, even when it would have saved more often than the source.
    planned = save_events(report["events"])
    changed = event_difference(planned,events,"full")
    if resume and not changed:
        slot = work/"progress.save"
        chain = []
        with (work/"trace").open() as stream:
            for start,event,end,rest in continuations(stream,ticks,resume=="all",work,planned):
                if not chain:
                    with phase("prefix",start):
                        prefix,restarted = shipped(binary,work,start,inputs,"prefix",slot)
                    mismatch = divergence(expected[:start+1],prefix)
                require(slot.is_file(),"Standalone game did not save")
                proof = digest(slot)
                with phase("resume",start):
                    remaining,segment = shipped(binary,work,end-start,rest,"resume",slot)
                restarted.extend(segment)
                error = divergence(expected[start:end+1],remaining)
                chain.append(dict(picture=start,event=event,end=end,sha256=proof,
                                  states=len(remaining),first=error))
                mismatch = mismatch or error
                if mismatch:
                    break
        require(chain,f"Case {case} never reached a resumable save point")
        save = dict(picture=chain[0]["picture"],sha256=chain[0]["sha256"],
                    states=sum(item["states"] for item in chain),first=mismatch)
        if resume=="all":
            save["chain"] = chain
        if mismatch is None:
            changed = event_difference(planned,restarted,"restarts")
    passed = report["passed"] and first is None and changed is None and (not save or save["first"] is None)
    return dict(source,states=len(actual),passed=passed,first=first,resume=save,event_difference=changed)


def campaigns(game, cases):
    keys = select(game,cases) if cases is not None else [k for k,s in game.cases.items() if not s.get("stage")]
    require(keys and all(not game.cases[k].get("stage") for k in keys),
            "Only complete campaign recordings can verify a standalone game")
    return keys


def resume_plan(keys, resume, resume_cases):
    """Keep the full replay selection separate from the requested restarts."""
    if resume_cases is not None:
        require(resume is True or resume=="all","Use --resume-cases with --resume or --resume-all")
        require(isinstance(resume_cases,str),"Give comma-separated campaign names to --resume-cases")
        names = [name.strip() for name in resume_cases.split(",")]
        wanted = set(names)
        require(len(names)==len(wanted),"Duplicate name in --resume-cases")
        for key in names:
            require(key in keys,f"--resume-cases expects selected campaign names, got {key!r}")
        keys = [key for key in keys if key in wanted]
    if resume=="all":
        require(len(keys)<=64,"Choose at most 64 campaigns with --resume-all")
    if resume_cases is not None:
        return dict(mode="all" if resume=="all" else "first",cases=keys)


def check_resume_evidence(report):
    """A successful receipt must account for every requested restart."""
    rows = report["reports"]
    resumed = [row for row in rows if row.get("resume") is not None]
    if "resume_plan" not in report:
        require(not resumed or len(resumed)==len(rows),"Missing resume plan for partial coverage")
        return
    plan = report["resume_plan"]
    require(isinstance(plan,dict) and plan.get("mode") in ("first","all") and resumed and
            plan.get("cases")==[row["case"] for row in resumed],"Incomplete resume coverage")
    require(all("resume" in row and row.get("event_difference",True) is None and
                type(row.get("states")) is int for row in rows),"Incomplete full replay evidence")
    for row in resumed:
        save = row["resume"]
        message = f"Invalid resume evidence for {row['case']}"
        require(isinstance(save,dict) and save.get("first",True) is None and
                type(save.get("states")) is int and type(save.get("picture")) is int,message)
        last = row["states"]-1
        if plan["mode"]=="all":
            chain = save.get("chain")
            require(isinstance(chain,list) and 1<=len(chain)<=MAX_RESTARTS,message)
        else:
            require("chain" not in save,message)
            chain = [dict(save,end=last)]
        # Each restart observes the boundary state again.
        start = save.get("picture")
        for step in chain:
            require(isinstance(step,dict) and step.get("first",True) is None and
                    type(step.get("picture")) is int and step["picture"]==start and
                    type(step.get("end")) is int and 0<start<step["end"]<=last and
                    type(step.get("states")) is int and step["states"]==step["end"]-start+1 and
                    isinstance(step.get("sha256"),str) and re.fullmatch("[a-f0-9]{64}",step["sha256"]),message)
            if plan["mode"]=="all":
                require(isinstance(step.get("event"),str) and step["event"].startswith(("checkpoint ","exit ")),message)
            start = step["end"]
        require(start==last and save.get("sha256")==chain[0]["sha256"] and
                save.get("states")==last-save["picture"]+len(chain),message)


def check_jobs(jobs):
    require(type(jobs) is int and 1<=jobs<=4,"Choose 1–4 verification jobs")


def campaigns_in_order(game, keys, jobs, run):
    """Keep the caller's order. Each campaign owns its own trace and save chain."""
    check_jobs(jobs)
    if jobs==1:
        return [run(key) for key in keys]
    # Long campaigns can entail many cold starts. Start them first and
    # preserve the requested order of reports and exception diagnostics.
    order=sorted(keys,key=lambda k:-game.cases[k]["ticks"])
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        tasks={key:pool.submit(run,key) for key in order}
        try:
            return [tasks[key].result() for key in keys]
        finally:
            for task in tasks.values():
                task.cancel()


def package_files(runner):
    assets = runner.parent/"data"
    require(runner.is_file() and not runner.is_symlink() and assets.is_dir() and not assets.is_symlink(),
            "Choose a trusted native game executable beside its data folder")
    # All runtime files count. The editable project's local directory
    # exceptions have no meaning in the native data folder.
    return digest(runner),inventory(assets,skip=())


@contextmanager
def relocated_game(game, runner):
    """Keep local progress out of verification and check both copies on return."""
    runner = runner.absolute()
    assets = runner.parent/"data"
    program,bundle=package_files(runner)
    source, engine = inventory(game.root),digest(game.engine)
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        copy_source(game.root,tmp/"source")
        require(inventory(tmp/"source")==source, "Project changed during copy")
        copy = Project(tmp/"source",engine=game.engine)
        relocated = tmp/"relocated"/runner.name
        shutil.copytree(assets,relocated.parent/"data",symlinks=True)
        shutil.copy2(runner,relocated)
        require(package_files(relocated)==(program,bundle),
                "Package changed while relocating")
        proof = dict(source=fingerprint(source),engine=engine,binary=program,data=fingerprint(bundle))
        yield copy,relocated,tmp,proof
        require(inventory(copy.root)==source and inventory(game.root)==source and
                digest(game.engine)==engine and package_files(runner)==package_files(relocated)==(program,bundle),
                "Source, engine or package changed")


def verify(game, runner, cases=None, resume=False, jobs=1, resume_cases=None):
    check_jobs(jobs)
    keys = campaigns(game,cases)
    plan = resume_plan(keys,resume,resume_cases)
    with relocated_game(game,runner) as (copy,relocated,tmp,proof):
        def run(key):
            mode = resume if plan is None or key in plan["cases"] else False
            return test_case(copy,relocated,key,tmp/("case-"+key),mode)
        results=campaigns_in_order(copy,keys,jobs,run)
    require([row["case"] for row in results]==keys,"Incomplete campaign verification")
    report = dict(passed=all(r["passed"] for r in results),source=proof["source"],
                  binary=proof["binary"],data=proof["data"],reports=results)
    if plan is not None:
        report["resume_plan"] = plan
    if report["passed"]:
        check_resume_evidence(report)
    return report
