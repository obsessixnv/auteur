"""Run the original failed preview requests twice, directly through MCP."""
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
from score import HASH, decode, restored
from studio import HERE, ROOT, ENG, sha


def run(rows, program):
    launch = rows[0]["launch"]
    args = [program, "mcp", "game.world", "--rules", "rules"]
    if launch["input"]:
        args += ["--inputs", launch["input"]]
    wire = "".join(r["request"] + "\n" for r in rows if "request" in r)
    with restored(launch, launch["revision"]) as game, tempfile.TemporaryDirectory(
            dir=ROOT / "target") as folder:
        # The first preview was made with an empty rules directory.
        (game / "rules").mkdir(exist_ok=True)
        result = sp.run(args, cwd=game, text=True, capture_output=True, timeout=120,
                        input=wire, env=dict(os.environ, TMPDIR=folder, TEMP=folder, TMP=folder))
        assert result.returncode == 0, result.stderr
        replies = [dict(reply=r) for r in result.stdout.splitlines()]
        expected = [r for r in rows if "reply" in r]
        assert len(replies) == len(expected)
        for before, after in zip(expected, replies):
            a, b = json.loads(before["reply"]), json.loads(after["reply"])
            assert a["id"] == b["id"]
            assert "error" not in b and not b["result"].get("isError"), after
            if previous := HASH.search(decode(before)):
                assert previous.groups() == HASH.search(decode(after)).groups()
        pictures = sorted(Path(folder).rglob("tick_*.png"))
        assert len(pictures) == wire.count('"film"')
        return HASH.search(decode(replies[-1])).groups(), [sha(f.read_bytes()) for f in pictures]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    tape = HERE / "repeat/07/wire.jsonl"
    rows = [json.loads(r) for r in tape.read_text().splitlines()]
    failures = [r for r in rows if "did not settle" in r.get("reply", "")]
    assert len(failures) == 2
    program = Path(os.environ.get("ENG", ENG)).resolve()
    for failure, tick in zip(failures, ("1", "361")):
        trace = [r for r in rows if r["channel"] == failure["channel"]]
        first = run(trace, program)
        second = run(trace, program)
        assert first == second and first[0][0] == tick, (first, second)
        print("Recovered", trace[0]["launch"]["revision"][:12], "tick", tick,
              first[0][1], "identical cold PNGs", *first[1], flush=True)
