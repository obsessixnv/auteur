"""Do both authors' tugboats work with the players in separate windows?"""
import json
import os
import sys
import tempfile
from pathlib import Path
from bindings import terms
from score import replay
from studio import HERE, ROOT

sys.path.insert(0, str(ROOT / "fixtures"))
from local_party import Window, edits, ENG


def voyage(batch, outcome, scratch):
    room = HERE / batch / "03"
    game = room / "game"
    item = json.loads((room / "score.json").read_text())["observed"][outcome]
    ticks = item["ticks"]
    log = game / item["input"]
    rows = list(terms(log))
    assert {p for _, p, *_ in rows} == {"1", "2"}

    def pilot(number):
        seat = scratch / f"station{number}.log"
        seat.write_text("".join(f"{t} 1 {' '.join(inputs)}\n"
                                for t, p, *inputs in rows if int(p) == number))
        return seat

    crew = []
    record = scratch / "both.log"
    try:
        captain = Window(crew, "host", game / "game.world", "--rules", game / "rules",
                         "--port", "0", "--for", str(ticks), "--inputs", pilot(1),
                         "--record", record)
        port = captain.until("listening 127.0.0.1:")
        assert 0 < int(port) < 65536
        engineer = Window(crew, "join", "--port", port, "--inputs", pilot(2))
        assert engineer.until("local player ") == "2 of 2"
        assert engineer.p.pid != captain.p.pid
        for worker, suffix in [(captain, ""), (engineer, " from host")]:
            reply = worker.until()
            expected = (f"outcome {outcome} {item['score']}\nok tick {ticks}{suffix}"
                        f" hash {item['state']}")
            assert expected in reply, reply
        expected = sorted([(0, 1, "+session_players=2")] +
                          [r for r in edits(log.read_text()) if r[0] < ticks])
        assert edits(record.read_text()) == expected
        assert replay(game, dict(input=record, ticks=ticks), ENG) == (
            outcome, item["score"], ticks, item["state"])
        print(batch, outcome, ticks, item["state"], len(expected),
              "changes, two windows and replay match the author", flush=True)
    finally:
        for window in crew:
            if window.p.poll() is None:
                window.p.kill()
            window.p.wait()


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise RuntimeError("Run from the root with assertions enabled")
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as folder:
        scratch = Path(folder)
        if sys.platform == "linux":
            config = scratch / "alsa.conf"
            config.write_text("pcm.!default { type null }\n")
            os.environ["ALSA_CONFIG_PATH"] = str(config)
        for batch in sys.argv[1:] or ("first", "repeat"):
            for answer in ("won", "lost"):
                voyage(batch, answer, scratch)
