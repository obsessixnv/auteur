"""Re-earn a checkpoint after edits. This comparison permits different state hashes."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack
import gzip
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import tempfile

from . import upgrade
from .journey import status
from .project import Project, copy_source, destination, digest, inventory, read, require, write_json
from .trace import fingerprint


# These are the ordinary --verify columns shared by source and packaged games.
COLUMNS = "level local event raw input bodies view subtitle dialogue selected sounds".split()
MAX_ROW = 4*1024*1024
MAX_TABLE = 256*1024*1024


@contextmanager
def trace_output(path, run):
    """Stream wide traces one row at a time. --progress needs a real path for --trace."""
    if os.name!="posix":
        run()
        with path.open("rb") as stream:
            yield stream
        return
    os.mkfifo(path)
    reader = os.open(path,os.O_RDONLY | os.O_NONBLOCK)
    with ThreadPoolExecutor(max_workers=1) as pool, os.fdopen(reader,"rb") as stream:
        os.set_blocking(reader,True)
        # Keep a writer open through startup, closing even if the native game
        # fails before opening its trace. Close our reader before joining on error.
        writer = path.open("wb")
        def send():
            with writer:
                run()
        job = pool.submit(send)
        if not stream.peek(1):
            job.result()
        yield stream
        job.result()


def earn(player, work, ticks, take, slot, label, columns):
    """Keep scalar text and a digest per bulky or private column for the comparison."""
    trace,log,states,table = (work/(label+ext) for ext in (".trace",".log",".states",".table"))
    def run():
        args = ["--inputs",take,"--progress",slot,"--trace",trace,"--hashes",states]
        with log.open("wb") as stream:
            options = dict(stdout=stream,stderr=subprocess.PIPE,timeout=300)
            try:
                if isinstance(player,Project):
                    if "outcome" in columns:
                        args += ["--details","full"]
                    player.run("run",["--ticks",str(ticks),*args],**options)
                else:
                    subprocess.run([player,"--verify",str(ticks),*args],cwd=work,check=True,**options)
            except subprocess.CalledProcessError as e:
                # A malformed input log can put player text in a diagnostic.
                raise ValueError(f"{label} replay failed (exit {e.returncode}). Check the game and save.") from e

    history = sha256()
    events = []
    count = 0
    with trace_output(trace,run) as stream, table.open("wb") as compact, \
            gzip.GzipFile(fileobj=compact,mode="wb",compresslevel=1) as output:
        keys = stream.readline(4096).decode().rstrip("\r\n").split("\t")
        required = ["tick","hash","values",*columns]
        require(all(keys.count(k)==1 for k in required),f"Missing or ambiguous {label} trace columns")
        while line := stream.readline(MAX_ROW+1):
            require(len(line)<=MAX_ROW and line.endswith(b"\n"),f"Incomplete {label} trace or row over 4 MiB")
            row = dict(zip(keys,line.rstrip(b"\r\n").split(b"\t"),strict=True))
            require(count<=ticks and row["tick"]==str(count).encode() and re.fullmatch(rb"[0-9a-f]{16}",row["hash"]),
                    f"Invalid {label} state at picture {count}")
            count += 1
            history.update(row["tick"]+b" "+row["hash"]+b"\n")
            if row["event"]:
                events.append(row["event"]+b" tick "+row["tick"]+b" local "+row["local"])
            for key in columns:
                if key not in ("level","local","event","outcome"):
                    row[key] = sha256(row[key]).hexdigest().encode()
            output.write(b"\t".join(row[k] for k in required)+b"\n")
            require(compact.tell()<=MAX_TABLE,"Compressed checkpoint trace exceeds 256 MiB")
    require(count==ticks+1,f"Incomplete {label} trace")
    require(table.stat().st_size<=MAX_TABLE,"Compressed checkpoint trace exceeds 256 MiB")
    end = status(log,ticks)
    if "outcome" in columns:
        result = "" if end["score"] is None else f'{end["result"]} {end["score"]}'
        require(row["outcome"].decode()==result,f"{label} score or outcome disagrees with trace")
    with log.open("rb") as stream:
        observed = [line.rstrip(b"\r\n") for line in stream if line.startswith((b"checkpoint ",b"exit ",b"won ",b"lost "))]
    require(events==observed and digest(states)==history.hexdigest() and row["hash"].decode()==end["hash"],
            f"{label} trace, states and events disagree")
    trace.unlink()
    return dict(table=table,columns=columns,events=len(events),**end)


def changed(tick, prior, current, columns):
    """Report the first differing field without exposing control or caption text."""
    for key in columns:
        if prior[key]!=current[key]:
            return dict(picture=tick,column=key)
    for key,value in prior["values"].items():
        if current["values"].get(key)!=value:
            return dict(picture=tick,column="values",name=key,missing=key not in current["values"])


def compare(before, after, columns, *, exact=False):
    first = difference = None
    samples = 0
    def unpack(line, run):
        row = dict(zip(["tick","hash","values",*run["columns"]],line.rstrip("\n").split("\t"),strict=True))
        items = row["values"].split()
        row["values"] = dict(pair.split("=",1) for pair in items)
        require(len(items)==len(row["values"]),"Ambiguous checkpoint values")
        return row

    with gzip.open(before["table"],"rt") as left, gzip.open(after["table"],"rt") as right:
        for tick,(a,b) in enumerate(zip(left,right,strict=True)):
            prior,current = unpack(a,before),unpack(b,after)
            require(prior["tick"]==current["tick"]==str(tick),"Incomplete checkpoint comparison")
            if first is None and prior["hash"]!=current["hash"]:
                first = dict(picture=tick,expected=prior["hash"],actual=current["hash"],actual_picture=tick)
            samples += len(prior["values"])
            difference = difference or changed(tick,prior,current,columns)
            if exact and difference is None:
                added = current["values"].keys()-prior["values"].keys()
                if added:
                    difference = dict(picture=tick,column="values",name=min(added),unexpected=True)
                elif prior["hash"]!=current["hash"]:
                    difference = dict(picture=tick,column="hash")
                elif prior["state"]!=current["state"]:
                    difference = dict(picture=tick,column="state")
    require(before["ticks"]==after["ticks"]==tick,"Incomplete checkpoint comparison")
    for field in ("result","score"):
        if difference is None and before[field]!=after[field]:
            difference = dict(picture=tick,column=field)
    extra = sorted(current["values"].keys()-prior["values"].keys())
    return dict(first=first,difference=difference,states=tick+1,prior_value_samples=samples,
                checkpoint=dict(level=prior["level"],local=int(prior["local"]),event=prior["event"],
                                prior_fields=len(prior["values"]),added_fields=len(extra),added_names=extra[:32],
                                previous_hash=prior["hash"],current_hash=current["hash"]))


def packaged_save(binary, proof, work, take, source, expected):
    """The target package must match the revised source, including every state."""
    slot = work/"target.save"
    tick = source["ticks"]
    native = earn(binary,work,tick,take,slot,"target",COLUMNS+["state"])
    comparison = compare(source,native,COLUMNS,exact=True)
    # Both games must produce their own complete file. Ignore only the game
    # identity and its resulting checksum when comparing canonical records.
    def history(data):
        return data.split(b"\n",2)[2].rsplit(b"checksum ",1)[0]
    data = upgrade.read_slot(slot)[0] if slot.is_file() else None
    same = data is not None and history(data)==history(expected)
    if not same and comparison["difference"] is None:
        comparison["difference"] = dict(picture=tick,column="earned_save")
    passed = comparison["difference"] is None and comparison["first"] is None
    if passed:
        upgrade.verify_load(binary,work,take,slot,(tick,native["hash"]),"target-load")
        require(slot.read_bytes()==data,"Target save changed during verification")
    return data,dict(**proof,**comparison,passed=passed,same_record=same,reopened=passed,
                     columns=["hash","state","values",*COLUMNS],score_coverage="checkpoint only")


def reearn(game, slot, *, runner=None, baseline=None, previous_engine=None, out=None, to_build=None):
    raw,tick,inputs = upgrade.read_slot(slot)
    # Compare canonical tick, level, local clock and event in both native saves.
    def stamp(data):
        lines = data.split(b"\n",8)
        return lines[2:5]+[lines[6]]
    require(stamp(raw)[-1].startswith((b"event checkpoint ",b"event exit ")),
            "Choose a checkpoint or exit. For completed saves use upgrade-save.")
    builds = [p.resolve().parent for p in (runner,to_build) if p is not None]
    if out is not None:
        require(not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(game.root)
                and all(not out.resolve().is_relative_to(folder) for folder in builds),
                "Choose a new directory outside the project and builds")
        out = out.resolve()
    files,engine = inventory(game.root),digest(game.engine)
    columns = COLUMNS + (["contacts","outcome"] if baseline is not None else [])
    with tempfile.TemporaryDirectory() as work, ExitStack() as publication:
        tmp = Path(work)
        require(not tmp.resolve().is_relative_to(game.root) and
                all(not tmp.resolve().is_relative_to(folder/"data") for folder in builds),
                "Choose a temporary directory outside the project and build data")
        take,before,after = tmp/"controls",tmp/"prior.save",tmp/"current.save"
        take.write_bytes(inputs)
        with ExitStack() as checks:
            player,origin = checks.enter_context(upgrade.old_game(game,tmp,runner,baseline,previous_engine))
            if to_build is not None:
                # Pin both trusted programs before replay and recheck both before publication.
                binary,proof = checks.enter_context(upgrade.old_game(game,tmp/"release",to_build,None,None))
            a = earn(player,tmp,tick,take,before,"original",columns)
            require(before.is_file() and before.read_bytes()==raw,
                    "Previous game did not earn this exact save. Check the build and file integrity.")
            upgrade.verify_load(player,tmp,take,before,(tick,a["hash"]),"original-load")
            copy_source(game.root,tmp/"source")
            current = Project(tmp/"source",engine=game.engine)
            require(inventory(current.root)==files and take.read_bytes()==inputs,"Source or controls changed")
            capture = columns+["state"] if to_build is not None else columns
            b = earn(current,tmp,tick,take,after,"current",capture)
            evidence = compare(a,b,columns)
            a["table"].unlink()
            same = False
            if after.is_file():
                data,_,controls = upgrade.read_slot(after)
                same = stamp(raw)==stamp(data) and inputs==controls
            if not same and evidence["difference"] is None:
                evidence["difference"] = dict(picture=tick,column="earned_save")
            passed = evidence["difference"] is None
            if passed:
                upgrade.verify_load(current,tmp,take,after,(tick,b["hash"]),"current-load")
            excluded = ["full state equality","new values","static poses","velocities","active effects",
                        "UI controls","pixels","mixed audio","later play"]
            if runner is not None:
                excluded += ["contacts","intermediate outcomes and scores"]
            report = dict(format=1,method="reearn-save",passed=passed,picture=tick,**evidence,
                          original=origin,source=fingerprint(files),engine=engine,previous_save=sha256(raw).hexdigest(),
                          save=digest(after) if passed else None,same_checkpoint=same,prior_events=a["events"],
                          reopened=dict(previous=True,current=passed),columns=["values",*columns],
                          score_coverage="every picture" if baseline else "checkpoint only",excluded=excluded)
            if to_build is not None:
                report.update(source_save=report["save"],target=None)
                if passed:
                    data,target = packaged_save(binary,proof,tmp,take,b,data)
                    passed = target["passed"]
                    report.update(target=target,passed=passed,save=sha256(data).hexdigest() if passed else None)
                    if not passed:
                        report["difference"] = dict(phase="target",**target["difference"])
            if passed and out is not None:
                staged = publication.enter_context(destination(out))
                if to_build is None:
                    copy_source(current.root,staged)
                    folder = staged/".auteur"
                    folder.mkdir(mode=0o700)
                else:
                    folder = staged
                    folder.chmod(0o700)
                progress = folder/"progress.save"
                progress.write_bytes(data)
                write_json(folder/"reearn.json",report)
                require(digest(progress)==report["save"] and read(folder/"reearn.json")==report and
                        (inventory(staged)==files if to_build is None else
                         {p.name for p in staged.iterdir()}=={"progress.save","reearn.json"}),
                        "Copy changed during export")
        require(upgrade.read_slot(slot)[0]==raw and take.read_bytes()==inputs and
                inventory(game.root)==inventory(current.root)==files and digest(game.engine)==engine,
                "Source, engine or original save changed during replay")
        return report
