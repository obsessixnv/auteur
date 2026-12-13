"""Count every start of the game, including a preview without a recording.

Use with score.py and timing.py. Those check the cold replays and time.
The stricter group has an extra record before argument and file checks.
Earlier experiments can only count the starts recorded in wire.jsonl.
"""
import json
import sys

from score import candidates, decode, END, HASH
from studio import HERE


def read(path):
    return [json.loads(row) for row in path.read_text().splitlines()]


def order(rows, receipts):
    launches = {r["channel"]: r for r in rows if "launch" in r}
    if receipts is None:
        return [r["channel"] for r in sorted(launches.values(), key=lambda r: r["ns"])]
    seen = {}
    for entry in receipts:
        pid = entry["channel"]
        assert type(entry["ns"]) is int and entry["ns"] > 0 and pid not in seen
        seen[pid] = entry
        if pid in launches:
            record = launches[pid]
            name = record["launch"]["input"]
            assert entry["in_game"] and entry["ns"] < record["ns"]
            assert entry["args"] == ([] if name is None else [name])
    # An early launcher error can have a receipt but no child. The opposite
    # would let a missing preview disappear and invalidate the count.
    assert launches.keys() <= seen.keys()
    assert len({r["ns"] for r in receipts}) == len(receipts)
    return sorted(seen, key=lambda pid: seen[pid]["ns"])


def result(rows, pid):
    trace = [r for r in rows if r["channel"] == pid]
    if not trace:
        return "launcher/error"
    name = trace[0]["launch"]["input"] or "(none)"
    if trace[-1].get("exit") != 0:
        return name + "/exit"
    for r in trace:
        if "reply" in r:
            text = decode(r)
            end = END.search(text)
            if end and HASH.search(text):
                return name + "/" + end[1]
    return name + "/unfinished"


def audit(room, strict):
    rows = read(room / "wire.jsonl")
    receipts = read(room / "attempts.jsonl") if strict else None
    ids = order(rows, receipts)
    samples = candidates(room)
    pair = samples[0][2] if samples else {}
    used = {p["pid"] for p in pair.values()}
    ok = len(used) == 2 and used == set(ids[:2])
    if ok:
        for ending, proof in pair.items():
            pid = proof["pid"]
            ok &= result(rows, pid) == proof["input"] + "/" + ending
            for row in rows:
                if row["channel"] != pid:
                    continue
                if "edit" in row or "timeout" in row:
                    ok = False
                if "request" in row:
                    call = json.loads(row["request"])
                    if (call.get("method") == "tools/call" and
                            call["params"]["name"] in ("fork", "sync", "review", "queue")):
                        ok = False
                if "reply" in row:
                    reply = json.loads(row["reply"])
                    if "error" in reply or reply.get("result", {}).get("isError"):
                        ok = False
    positions = [ids.index(pair[k]["pid"]) + 1 for k in ("won", "lost")] if pair else []
    assert not ok or pair["won"]["log_hash"] != pair["lost"]["log_hash"]
    return ok, len(ids), [result(rows, p) for p in ids[:2]], positions


def main(batch):
    print("Room  starts    first                     second                    win,loss  pair")
    successes = 0
    for i in range(1, 11):
        ok, count, early, indices = audit(HERE / batch / f"{i:02}", batch == "strict")
        first, second = (early + ["-", "-"])[:2]
        line = ",".join(map(str, indices)) or "-"
        print(f"{i:02} {count:8}    {first:26}{second:26}{line:10}{ok}")
        successes += ok
    print(f"{batch} first two starts proved both endings for {successes}/10 games")
    if batch == "strict" and successes < 9:
        raise SystemExit(1)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main(sys.argv[1])
