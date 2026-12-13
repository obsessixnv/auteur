"""Reproduce the state at every claimed step, picture and status in the strict trial.

The launch counter decides eligibility separately. A channel that added a
scratch log stays rejected, even when every observation can be reproduced.
"""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess as sp
import sys

from exchange import verify
from openings import order, read
from score import candidates, decode, END, HASH, restored
from studio import HERE, ENG, revision, sha, version


def replay(rows, item, code, game, program):
    assert rows[0]["launch"]["revision"] == code == revision(version(game))
    name = item["input"]
    assert rows[0]["launch"]["input"] == name
    assert sha((game / name).read_bytes()) == item["log_hash"]
    endpoints = verify(rows, inspect_additions=True)
    by_stamp = {r["ns"]:r for r in rows if "reply" in r}
    ticks = sorted({t for _,_,_,t,_ in endpoints})
    commands = []
    pos = 0
    for tick in ticks:
        commands.append(f"step {tick-pos}" if tick != pos else "status")
        pos = tick
    commands.append("quit")
    proc = sp.run([program, "live", "game.world", "--rules", "rules", "--inputs", name],
                  cwd=game, text=True, capture_output=True, timeout=90,
                  input="\n".join(commands)+"\n", check=True)
    observed = HASH.findall(proc.stdout)
    assert [int(t) for t,_ in observed] == ticks
    states = {int(t):h for t,h in observed}
    found = False
    for ns, request_id, method, t, state in endpoints:
        assert states[t] == state, (item["input"], request_id, t, states[t], state)
        result = END.findall(decode(by_stamp[ns]))
        if t == item["ticks"] and request_id == item.get("reply_id", item.get("claim_reply")):
            assert state == item["state"]
            assert result == [("won" if name == "win.log" else "lost", item["score"])]
            found = True
    assert found
    return Counter(method for _,_,method,_,_ in endpoints)


def examine(home, program):
    rows = read(home / "wire.jsonl")
    ids = order(rows, read(home / "attempts.jsonl"))
    metadata = json.loads((home / "score.json").read_text())
    _, first_revision, first = candidates(home)[0]
    assert first_revision == metadata["first_revision"]
    final_revision = metadata["delivered_revision"]
    assert final_revision == revision(version(home / "game"))
    result = Counter()
    seen = set()
    for stage, code, pair in [("first",first_revision,first),
                              ("submitted",final_revision,metadata["observed"])]:
        for answer, proof in pair.items():
            pid = proof.get("pid", proof.get("claim_pid"))
            assert pid in ids
            trace = [r for r in rows if r["channel"] == pid]
            earned = not any("edit" in r for r in trace)
            if earned:
                verify(trace)
            else:
                assert stage == "submitted"
                inspection = json.loads((home / "inspection.json").read_text())
                assert inspection["observations"][answer]["statuses"][0]["claim_pid"] == pid
            with restored(trace[0]["launch"], code) as game:
                stats = replay(trace, proof, code, game, program)
            print(home.name, stage, answer, "channel", pid, stats.total(), "endpoints matched",
                  "clean" if earned else "added a log, rejected", flush=True)
            result += stats
            seen.add(pid)
    return result, len(seen)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    stats = Counter()
    count = 0
    for number in sys.argv[1:] or range(1,11):
        data, channels = examine(HERE / "strict" / f"{int(number):02}", Path(os.getenv("ENG", ENG)).resolve())
        stats += data
        count += channels
    print(count, "distinct channels.", stats.total(), "observations including repeated roles", dict(stats))
