"""Verify captured MCP outcomes by replaying the submitted games cold.

Run python3 -B docs/milestones/night-4-authors/score.py first [index ...].
Add --collect while the original local rooms and their tapes still exist.
"""
from pathlib import Path
import base64
from contextlib import contextmanager
import tempfile
import json
import re
import shutil
import statistics
import subprocess as sp
import sys
import os
from collections import defaultdict

from studio import HERE, ROOMS, ROOT, ENG, version, revision, sha
from exchange import verified

END = re.compile(r"^outcome (won|lost) ([^\r\n]+)$",re.M)
HASH = re.compile(r"^ok tick (\d+) hash ([\da-f]+)$",re.M)


def decode(row):
    reply = json.loads(row["reply"])
    result = reply.get("result",{})
    if "error" in reply or result.get("isError"):
        return ""
    return "\n".join(b.get("text","") for b in result.get("content",[]))


def candidates(directory):
    """Only cold channels with successful exits. Use the actual tool replies."""
    tape = [json.loads(line) for line in (directory/"wire.jsonl").read_text().splitlines()]
    exits, latest = {}, {}
    for row in tape:
        pid,ns=row["channel"],row["ns"]
        if type(ns) is not int or ns<=latest.get(pid,0):
            raise ValueError(f"non-monotonic timestamps in child {pid}")
        if pid in exits or ("launch" in row) != (pid not in latest):
            raise ValueError(f"out-of-order launch or exit in child {pid}")
        latest[pid]=ns
        if "exit" in row:
            exits[pid]=row["exit"]
    complete = verified(tape)
    launches, requests = {}, {}
    samples = defaultdict(dict)
    for row in tape:
        pid = row["channel"]
        if "launch" in row:
            launches[pid] = row["launch"]
        elif "edit" in row:
            # A mutable session may already have the result of earlier rules.
            launches.pop(pid,None)
        elif "request" in row:
            q = json.loads(row["request"])
            if q.get("method") == "tools/call":
                name = q["params"]["name"]
                if name in ("sync","fork","queue","review"):
                    launches.pop(pid,None)
                requests[pid,q["id"]] = name
        elif "reply" in row and pid in complete and pid in launches and exits.get(pid)==0:
            rid = json.loads(row["reply"]).get("id")
            if requests.get((pid,rid)) not in ("step","status","judge","film"):
                continue
            text = decode(row)
            result, end = END.search(text), HASH.search(text)
            if result and end and int(end[1])>0:
                data = launches[pid]
                assert revision(data["files"]) == data["revision"]
                files=data["files"]
                if not (files.get("play.keys") and files.get("game.world")
                        and any(k.startswith("rules/") and k.endswith(".ts") for k in files)):
                    continue
                name = data["input"]
                if name not in ("win.log","lose.log"):
                    continue
                if (name=="win.log")!=(result[1]=="won"):
                    continue
                samples[data["revision"]].setdefault(result[1],dict(
                    seconds=row["ns"]/1e9, pid=pid, reply_id=rid, ticks=int(end[1]),
                    score=result[2], state=end[2], input=name,
                    log_hash=sha(data["files"][name].encode())))
    both = [(max(r["seconds"] for r in results.values()), code, results)
            for code,results in samples.items() if len(results)==2]
    return sorted(both)


def collect(directory, room):
    if not (room/"NOTES.md").is_file() or not (room/".wire").is_file():
        raise ValueError(f"{room.name} incomplete room")
    meta = json.loads((room/".run").read_text())
    directory.mkdir(exist_ok=True,parents=True)
    (directory/"start.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False)+"\n")
    shutil.copyfile(room/".wire",directory/"wire.jsonl")
    if meta["room"].startswith("strict/"):
        shutil.copyfile(room/".attempts",directory/"attempts.jsonl")
    shutil.copyfile(room/"NOTES.md",directory/"NOTES.md")
    # Keep the author's client and any generators referenced in NOTES.md.
    for script in room.glob("*.py"):
        shutil.copyfile(script,directory/script.name)
    # Some authors keep model generators alongside their generated assets.
    # Preserve these tools without treating them as engine inputs.
    for script in (room/"game").rglob("*.py"):
        dest = directory / script.relative_to(room)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(script, dest)
    files = version(room/"game")
    for rel in files:
        dest = directory/"game"/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(room/"game"/rel,dest)
    assert files==version(directory/"game")


def replay(game,record,program):
    command = [program,"live","game.world","--rules","rules","--inputs",record["input"]]
    result = sp.run(command, cwd=game, text=True, capture_output=True, timeout=90,
                   input=f"step {record['ticks']}\nstatus\nquit\n")
    # Each live command ends with its own status line. Names such as
    # "outer_error" and player-facing captions are data. Check both the
    # step and the status response, including their order and full hash.
    text = result.stdout
    replies = re.findall(r"^outcome (won|lost) ([^\r\n]+)\nok tick ([1-9]\d*) hash ([0-9a-f]{16})$",
                         text, re.M)
    if (result.returncode or re.search(r"^error(?:\s|$)", text, re.M)
            or len(re.findall(r"^(?:ok tick|outcome) ", text, re.M)) != 4
            or len(replies) != 2 or replies[0] != replies[1]
            or int(replies[0][2]) != record["ticks"]):
        raise ValueError(f"{command}: {result.stderr[-600:]} {text[-300:]}")
    answer, score, tick, state = replies[0]
    return answer, score, int(tick), state


@contextmanager
def restored(launch,code):
    """Reconstruct only the files on the tape, inside a fresh directory."""
    with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
        game = Path(folder)
        for name,data in launch["files"].items():
            dest = (game/name).resolve()
            if not dest.is_relative_to(game):
                raise ValueError(f"Outside the game: {name}")
            dest.parent.mkdir(parents=True,exist_ok=True)
            if isinstance(data,str):
                dest.write_bytes(data.encode("utf8"))
            else:
                dest.write_bytes(base64.b64decode(data["base64"], validate=True))
        assert revision(version(game))==code
        yield game


def replay_earliest(directory, sample, program):
    """Materialize the recorded launch files, even for superseded versions."""
    _, code, pair = sample
    assert pair["won"]["pid"] != pair["lost"]["pid"]
    assert pair["won"]["log_hash"] != pair["lost"]["log_hash"]
    tape = [json.loads(line) for line in (directory/"wire.jsonl").read_text().splitlines()]
    for answer, item in pair.items():
        launch = next(row["launch"] for row in tape
                      if "launch" in row and row["channel"]==item["pid"])
        assert code==revision(launch["files"])
        with restored(launch,code) as game:
            observed = replay(game,item,program)
            assert observed==(answer,item["score"],item["ticks"],item["state"]), (observed,item)


def check(directory,program):
    samples = candidates(directory)
    if not samples:
        raise ValueError(f"{directory.name} no independent won and lost replies for one revision")
    seconds, code, _ = samples[0]
    replay_earliest(directory,samples[0],program)
    game = directory/"game"
    files = version(game)
    final = revision(files)
    pairs = [pair for pair in samples if pair[1]==final]
    if not pairs:
        raise ValueError(f"{directory.name} final files unproven")
    results = pairs[0][2]
    assert results["won"]["pid"]!=results["lost"]["pid"]
    assert results["won"]["log_hash"]!=results["lost"]["log_hash"]
    assert "play.keys" in files and any(key.endswith(".ts") for key in files)
    evidence = {}
    for answer in ["won","lost"]:
        item = results[answer]
        assert sha(files[item["input"]].encode())==item["log_hash"]
        observed = replay(game,item,program)
        assert observed==(answer,item["score"],item["ticks"],item["state"]), (observed,item)
        evidence[answer]=item
    return dict(first_seconds=seconds,first_revision=code,delivered_revision=final,
                observed=evidence)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    args = sys.argv[1:]
    collecting = "--collect" in args
    args = [a for a in args if a!="--collect"]
    batch = args[0]
    ids = list(map(int,args[1:])) or list(range(1,11))
    all_times = []
    program = Path(os.environ.get("ENG",ENG)).resolve()
    for i in ids:
        directory = HERE/batch/f"{i:02}"
        try:
            if collecting:
                collect(directory,ROOMS/batch/directory.name)
            evidence = check(directory,program)
            data = evidence["observed"]
            seconds = evidence["first_seconds"]
            if collecting:
                (directory/"score.json").write_text(json.dumps(evidence,indent=2)+"\n")
            else:
                if evidence != json.loads((directory/"score.json").read_text()):
                    raise ValueError(f"{directory.name} published evidence disagrees with clean replies")
            print(f"{i:02}  {seconds:7.2f}s  won {data['won']['ticks']:4} {data['won']['state']}  "
                  f"lost {data['lost']['ticks']:4} {data['lost']['state']}",flush=True)
            all_times.append(seconds)
        except Exception as problem:
            print(f"{i:02} failed {problem}",flush=True)
    print(f"{batch} {len(all_times)}/{len(ids)} cold replay pairs")
    if all_times:
        print(f"Median time to both outcomes {statistics.median(all_times):.2f} s")
    if len(all_times)!=len(ids):
        raise SystemExit(1)


if __name__=="__main__":
    main()
