"""Check the caption warning on every displayed tick, including transient states."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess as sp
import sys
from score import END, HASH, candidates, restored
from studio import HERE, ENG


def trace(game, item, answer):
    eng = Path(os.environ.get("ENG", ENG)).resolve()
    count = item["ticks"]
    result = sp.run([eng, "live", "game.world", "--rules", "rules", "--inputs", item["input"]],
                    cwd=game, text=True, capture_output=True, timeout=180, check=True,
                    input="step 1\nstatus\n" * count + "quit\n")
    states = HASH.findall(result.stdout)
    assert len(states) == 2 * count and states[::2] == states[1::2]
    assert [int(t) for t, _ in states[::2]] == list(range(1, count + 1))
    assert states[-1][1] == item["state"]
    assert END.findall(result.stdout)[-1] == (answer, item["score"])
    warnings = Counter()
    seen = 0
    for line in result.stdout.splitlines():
        if line.startswith(("button ", "field ")):
            control = line
            seen += 1
        if line.startswith("clipped "):
            assert control.split()[1] == line.split()[1]
            warnings[(line, control.rsplit(" ", 2)[0])] += 1
    return count, seen, warnings


def scan(batch, early):
    total_ticks = total_controls = clips = 0
    for i in range(1, 11):
        home = HERE / batch / f"{i:02}"
        if early:
            _, code, pair = candidates(home)[0]
            launches = {r["channel"]: r["launch"] for r in
                        map(json.loads, (home / "wire.jsonl").read_text().splitlines()) if "launch" in r}
        else:
            pair = json.loads((home / "score.json").read_text())["observed"]
        for answer, item in pair.items():
            if early:
                with restored(launches[item["pid"]], code) as game:
                    stats = trace(game, item, answer)
            else:
                stats = trace(home / "game", item, answer)
            ticks, controls, warnings = stats
            total_ticks += ticks
            total_controls += controls
            clips += sum(warnings.values())
            for (message, control), number in warnings.most_common():
                print(batch, home.name, answer, number, "ticks", message, control, flush=True)
    label = "earliest" if early else "submitted"
    print(batch, label, "20 runs matched,", total_ticks, "ticks,",
          total_controls, "control appearances,", clips, "clip warnings")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    scan(sys.argv[1], "--earliest" in sys.argv)
