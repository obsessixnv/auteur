"""Separate post-submission inspection for rooms with a rejected final tape.

This is never an author result. Leave score.py failing. Verify both the
unaltered earliest pair and fresh, isolated MCP and live replays of each
final recording at each terminal status, including the first and last.
"""
import json
import os
from pathlib import Path
import subprocess as sp
import sys

from score import candidates, decode, END, HASH, replay, replay_earliest, restored
from studio import HERE, ENG, revision, sha, version
from exchange import verify as inspect_exchange


def source(room, files, answer):
    """Find the claim, even when the tape ALSO recorded a new scratch log.

    A claim only identifies a frame to inspect. It cannot certify itself.
    No loss of a source file, change to a binding, or edit to any existing
    recording is allowed. Check the entire child through exit, too.
    """
    name = "win.log" if answer == "won" else "lose.log"
    rows = [json.loads(s) for s in (room / "wire.jsonl").read_text().splitlines()]
    launches = [row for row in rows if "launch" in row and row["launch"]["input"] == name
                and row["launch"]["revision"] == revision(files)]
    [row] = launches
    pid = row["channel"]
    start = row["launch"]["files"]
    # Extra exploratory logs may be present in the launch but absent in
    # the delivery. Compare every consumed file, including both routes.
    required = {k for k in files if not k.endswith(".log")} | {"win.log", "lose.log"}
    assert all(start[k] == files[k] for k in required)
    assert revision(start) == revision(files)
    trace = [r for r in rows if r["channel"] == pid]
    assert trace[0] == row and trace[-1].get("exit") == 0
    endpoints = inspect_exchange(trace, inspect_additions=True)
    pending = {}
    extras, claims = [], []
    for r in trace[1:-1]:
        assert "timeout" not in r
        if "edit" in r:
            new = r["edit"]["files"]
            assert all(new.get(k) == v for k, v in start.items())
            added = new.keys() - start.keys()
            assert added and all(k.endswith(".log") and "/" not in k for k in added)
            extras.extend(sorted(added))
            start = new
        elif "request" in r:
            q = json.loads(r["request"])
            if "id" not in q:
                assert q["method"] == "notifications/initialized"
                continue
            method = q["method"]
            if method == "tools/call":
                method = q["params"]["name"]
                assert method in ("status", "step", "film")
            else:
                assert method in ("initialize", "tools/list")
            assert q["id"] not in pending
            pending[q["id"]] = method
        elif "reply" in r:
            obj = json.loads(r["reply"])
            action = pending.pop(obj["id"])
            assert "error" not in obj and not obj["result"].get("isError")
            text = decode(r)
            end, tick = END.search(text), HASH.search(text)
            if action == "status" and end and tick:
                assert end[1] == answer
                claims.append(dict(ticks=int(tick[1]), state=tick[2], score=end[2], input=name,
                                   log_hash=sha(files[name].encode()), claim_pid=pid,
                                   claim_reply=obj["id"]))
    assert not pending and claims
    assert endpoints[-1][2:] == ("status", claims[-1]["ticks"], claims[-1]["state"])
    return claims, extras


def inspect(game, program, item, answer):
    calls = [
        dict(id=1, method="initialize", params=dict(protocolVersion="2025-06-18", capabilities={},
                                                 clientInfo=dict(name="independent",version="1"))),
        dict(method="notifications/initialized"),
        dict(id=2, method="tools/call", params=dict(name="status", arguments={})),
        dict(id=3, method="tools/call", params=dict(name="step", arguments=dict(ticks=item["ticks"]))),
        dict(id=4, method="tools/call", params=dict(name="status", arguments={})),
    ]
    text = "".join(json.dumps(dict(jsonrpc="2.0", **r)) + "\n" for r in calls)
    child = sp.run([program, "mcp", "game.world", "--rules", "rules", "--inputs", item["input"]],
                   cwd=game, text=True, input=text, capture_output=True, timeout=90, check=True)
    lines = child.stdout.splitlines()
    replies = list(map(json.loads, lines))
    assert [r["id"] for r in replies] == [1, 2, 3, 4]
    assert all("error" not in r and not r["result"].get("isError") for r in replies)
    opening, step, status = [decode(dict(reply=line)) for line in lines[1:]]
    assert HASH.search(opening)[1] == "0" and not END.search(opening)
    for result in (step, status):
        assert END.findall(result) == [(answer, item["score"])]
        assert HASH.findall(result) == [(str(item["ticks"]), item["state"])]
    assert replay(game, item, program) == (answer, item["score"], item["ticks"], item["state"])
    return HASH.search(opening)[2]


def verify(room, program):
    samples = candidates(room)
    first, code, _ = samples[0]
    replay_earliest(room, samples[0], program)
    files = version(room / "game")
    final = revision(files)
    assert all(pair[1] != final for pair in samples), "use score.py for certified submissions"
    published = json.loads((room / "score.json").read_text())
    assert published["first_revision"] == code and published["first_seconds"] == first
    assert published["delivered_revision"] == final
    pair = {}
    starts = set()
    for answer in ("won", "lost"):
        claims, extras = source(room, files, answer)
        item = published["observed"][answer]
        for key in ("ticks", "state", "score", "input", "log_hash"):
            assert claims[0][key] == item[key]
        assert item.get("pid", item.get("claim_pid")) == claims[0]["claim_pid"]
        assert item.get("reply_id", item.get("claim_reply")) == claims[0]["claim_reply"]
        if "additions" in item:
            assert item["additions"] == extras
        take = {k:v for k,v in files.items() if not k.endswith(".log") or k == item["input"]}
        for proof in claims:
            with restored(dict(files=take), final) as game:
                starts.add(inspect(game, program, proof, answer))
                assert version(game) == take
            print(room.name, answer, proof["score"], proof["ticks"], proof["state"],
                  "independent MCP + live. Author channel", proof["claim_pid"],
                  "status", proof["claim_reply"], "added", extras, flush=True)
        pair[answer] = dict(additions=extras, statuses=claims)
    assert len(starts) == 1
    won, lost = (pair[key]["statuses"][0] for key in ("won", "lost"))
    assert won["claim_pid"] != lost["claim_pid"] and won["log_hash"] != lost["log_hash"]
    assert any(item["additions"] for item in pair.values())
    initial = starts.pop()
    assert published.get("initial_state", initial) == initial
    return dict(certification="Independent post-submission check only. Author's final tape rejected.",
                delivered_revision=final, initial_state=initial, observations=pair)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for n in (1, 9, 10):
        home = HERE / "strict" / f"{n:02}"
        inspected = verify(home, Path(os.getenv("ENG", ENG)).resolve())
        dest = home / "inspection.json"
        if "--collect" in sys.argv and not dest.exists():
            with dest.open("x") as f:
                f.write(json.dumps(inspected, indent=2) + "\n")
        else:
            assert inspected == json.loads(dest.read_text())
    print("Three deliveries remain uncertified. All six submitted routes matched through the last status.")
