"""Promote a native window recording to an editable regression case."""
from contextlib import contextmanager, suppress
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from . import evidence
from .project import (Project, copy_source, destination, digest, inventory, name,
                      read, require, save, write_json)
from .trace import fingerprint


def recording_file(path):
    require(path.is_file() and not path.is_symlink(),f"Expected a regular recording file: {path}")
    require(path.stat().st_size<=16*1024*1024,"Recording file exceeds 16 MiB")
    return path.read_bytes()


def parse_recording(raw, *, limit=36_000):
    # The window records an absolute world path in the duration header. Keep
    # timing and input only. Native replay remains the authority on actions.
    ticks = None
    commands = []
    for line in raw.decode().split("\n"):
        text = line.strip()
        if text.startswith("#") and text[1:].lstrip().startswith("played with "):
            require(ticks is None,"Multiple recorded durations")
            match = re.fullmatch(r"played with .+: ([0-9]+) ticks",text[1:].lstrip())
            require(match,"Invalid recorded duration")
            ticks = int(match[1])
        body = line.partition("#")[0].strip()
        if body:
            commands.append(body)
    require(ticks is not None and 1<=ticks<=limit,f"Expected a recorded duration of 1–{limit:,} ticks")
    require(all(0<=int(row.split()[0])<ticks for row in commands),
            "Recording contains inputs outside the recorded ticks")
    return ticks, "\n".join([f"# played with Auteur: {ticks} ticks",*commands,""]).encode()


def window_status(text):
    """Read the status emitted by this process, never an imported claim."""
    end = re.search(r"^ok tick ([0-9]+) hash ([a-f0-9]{16})\s*\Z",text,re.MULTILINE)
    require(end,"Missing final window state")
    outcomes = [line.split() for line in text.splitlines() if line.startswith("outcome ")]
    require(not outcomes or len(outcomes)==1 and len(outcomes[0])==3,"Ambiguous window outcome")
    return dict(ticks=int(end[1]),hash=end[2],result=outcomes[0][1] if outcomes else "unfinished",
                score=int(outcomes[0][2]) if outcomes else None)


def import_recording(game, recording, out, case, *, stage=None, expect=None, final_hash=None, hashes=None,
                     window=None):
    name(case)
    require(case not in game.cases,"Choose a new case name")
    require(not out.resolve().is_relative_to(game.root),"Export outside the project")
    require(stage is None or stage in game.worlds,"Unknown recording stage")
    if expect is not None:
        name(expect)
    if final_hash is not None:
        require(re.fullmatch("[0-9a-f]{16}",final_hash),"Use a 16-digit lowercase final hash")
    raw = recording_file(recording)
    ticks, inputs = parse_recording(raw)
    reference = recording_file(hashes) if hashes is not None else None
    if window is not None:
        require(reference is not None and ticks==window["ticks"] and expect is None,
                "Capture needs the complete window recording and state log")
    files, engine = inventory(game.root), digest(game.engine)
    with destination(out) as dest:
        copy_source(game.root,dest)
        require(inventory(dest)==files,"Source changed while copying")
        relative = f"takes/{case}.log"
        target = dest/relative
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as stream:
            stream.write(inputs)
        data = read(dest/"auteur.json")
        spec = dict(inputs=relative,ticks=ticks,expect=window["result"] if window else expect or "unfinished")
        if stage is not None:
            spec["stage"] = stage
        data["cases"][case] = spec
        write_json(dest/"auteur.json",data)

        def replay():
            candidate = Project(dest,engine=game.engine)
            with tempfile.TemporaryDirectory() as work:
                result,states,_ = evidence.replay(candidate,case,Path(work))
                return candidate,result,states,digest(Path(work)/"states")

        candidate,result,states,checksum = replay()
        if reference is not None:
            rows = reference.decode().splitlines()
            require(len(rows)==len(states),f"Expected {ticks+1} state hashes including tick zero")
            for i,state in enumerate(states):
                require(rows[i]==f"{i} {state}",f"Recording state mismatch at tick {i}")
        require(final_hash is None or states[-1]==final_hash,"Recording final hash mismatch")
        if window is not None:
            # The live window already provides an independent complete run.
            require(all(result[key]==value for key,value in window.items()),
                    "The replay did not reproduce the window ending")
        else:
            if expect is None:
                spec["expect"] = result["result"]
                write_json(dest/"auteur.json",data)
            first = result
            candidate,result,_,again = replay()
            require(checksum==again and first["result"]==result["result"] and first["score"]==result["score"],
                    "Replay changed while verifying the imported case")
        require(inventory(game.root)==files and digest(game.engine)==engine and recording_file(recording)==raw
                and (hashes is None or recording_file(hashes)==reference),"Recording, source or engine changed")
        save(candidate,"base")
        report = dict(case=case,stage=stage,source=fingerprint(files),engine=engine,
                      recording=hashlib.sha256(raw).hexdigest(),inputs=digest(target),hashes=checksum,
                      replayed_states=len(states),matched_states=len(states) if hashes else int(final_hash is not None),
                      expect=spec["expect"],inferred=expect is None,result=result,passed=result["passed"])
        if window is not None:
            report["window"] = window
        write_json(dest/".auteur/recording.json",report)
    return dict(report,project=str(out.absolute()))


@contextmanager
def window_files(game, args, parent=None):
    """Keep the original window outputs even if replay later fails."""
    if args.capture is None:
        yield args.record,args.hashes,None
        return
    require(args.record is None and args.hashes is None,"Use --capture alone or --record with optional --hashes")
    folder = args.capture.absolute()
    require(not folder.resolve().is_relative_to(game.root),"Capture outside the source project")
    stage = game.cases[parent].get("stage") if parent is not None else getattr(args,"stage",None)
    files,engine = inventory(game.root),digest(game.engine)
    case = "visitor"
    serial = 1
    while case in game.cases or f"takes/{case}.log" in files:
        serial += 1
        case = f"visitor-{serial}"
    folder.mkdir(parents=True)
    reserved = folder.stat()
    log,states = folder/"take.log",folder/"take.states"
    print(f"Session files: {folder}",file=sys.stderr,flush=True)
    try:
        with tempfile.TemporaryFile() as output:
            yield log,states,output
            output.seek(0)
            status = output.read().decode()
    except BaseException:
        # A failed launch can be retried. Never remove a partial recording
        # or a different folder that took the place of our reservation.
        with suppress(OSError):
            if os.path.samestat(reserved,folder.lstat()):
                folder.rmdir()
        raise
    print("Checking the recorded states before creating an editable copy…",file=sys.stderr,flush=True)
    require(inventory(game.root)==files and digest(game.engine)==engine,
            "Source or engine changed during play. Keep the session files for manual import.")
    report = import_recording(game,log,folder/"project",case,stage=stage,hashes=states,window=window_status(status))
    summary = dict(project=report["project"],case=case,matched_states=report["matched_states"],
                   result=report["result"]["result"],score=report["result"]["score"],
                   replay=f"./game check --case {case}",compare=f"./game compare base --case {case}")
    if parent is not None and report["window"]["ticks"] < game.cases[parent]["ticks"]:
        summary["simulate_rest"] = f"./game splice --case {parent} --other {case}"
    print(json.dumps(summary,indent=2))
