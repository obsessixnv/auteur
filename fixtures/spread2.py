"""Black-box second spread test. Run with python3 fixtures/spread2.py from the repo."""
import ast
from pathlib import Path
import os
import re
import subprocess

ENG = os.getenv("ENG", "target/debug/eng.exe" if os.name == "nt" else "target/debug/eng")
ROOT = Path(__file__).resolve().parents[1]


def play(game, record, ticks, outcome, inspect=(), before="", missing=()):
    """Two independent processes must agree on every queried tick and result."""
    base = Path("fixtures", game)
    args = [ENG, "live", str(base / "game.world"), "--rules", str(base / "rules"),
            "--inputs", str(base / (record + ".log"))]
    query = before + f"step {ticks}\nstatus\n"
    query += "".join(f"body {i}\n" for i in [*inspect, *missing]) + "quit\n"

    def run():
        proc = subprocess.run(args, cwd=ROOT, input=query, capture_output=True,
                              text=True, timeout=90, check=True)
        return proc.stdout
    a = run()
    assert a == run(), (game, record, "replay differs")
    errors = [s for s in a.splitlines() if s.startswith("error")]
    assert errors == [f"error there is no body {i}" for i in missing], a
    hashes = re.findall(r"^ok tick (\d+) hash ([a-f0-9]+)$", a, re.M)
    final_tick = ticks + sum(int(n) for n in re.findall(r"^step (\d+)$", before, re.M))
    assert hashes and int(hashes[-1][0]) == final_tick and len(hashes[-1][1]) == 16, a
    reported = set(re.findall(r"^outcome (.*)$", a, re.M))
    assert reported == ({outcome} if outcome else set()), a
    values = {k: float(v) for k, v in re.findall(r"^value (\w+) (.+)$", a, re.M)}
    positions = [ast.literal_eval(s) for s in re.findall(r"^position (.+)$", a, re.M)]
    print(f"{game}/{record} tick {hashes[-1][0]} {outcome or 'open'} {hashes[-1][1]} twice")
    return a, values, positions


def hoist():
    for record in ("solo", "vertical"):
        _, _, pos = play("hoist", record, 901, "lost 0", [10])
        assert pos == [[-6, -2, 0]], pos
    _, vals, pos = play("hoist", "drop", 101, "lost 0", [10])
    assert vals["p1"] == vals["p2"] == 1 and -3.1 < pos[0][0] < -2.9
    play("hoist", "late", 330, "lost 0")
    play("hoist", "session", 600, "won 369")
    for record in ("duet", "shared"):
        _, vals, pos = play("hoist", record, 120, "won 634", [10],
                            before="step 180\nbody 10\n")
        assert vals["docked"] == 1 and len(pos) == 2
        for p, expected in zip(pos, [[1.5, -1, 0], [5.8, 1.5, 0]]):
            assert all(abs(q - u) < 0.001 for q, u in zip(p, expected)), pos


def crossfade():
    pieces = range(200, 264)
    # Inspect the actual 64 gold pieces before and after each press.
    bodies = "".join(f"body {i}\n" for i in pieces)
    pre = bodies + ("step 20\n" + bodies) * 10
    _, vals, pos = play("crossfade", "solve", 60, "won 10", pieces, before=pre)
    assert vals["lit"] == 64 and len(pos) == 64 * 12
    touched = set()
    for turn in range(10):
        prior = pos[(turn+1)*64:(turn+2)*64]
        now = pos[(turn+2)*64:(turn+3)*64]
        flips = {i for i in range(64) if prior[i][2] == -now[i][2]}
        assert len(flips) == 15
        assert any(flips == {j for j in range(64) if j//8 == i//8 or j%8 == i%8}
                   for i in flips)
        touched.update(flips)
    assert len(touched) == 64 and all(b[2] == 1 for b in pos[-64:])
    _, v, _ = play("crossfade", "repeat", 260, "lost 22")
    assert v["moves"] == 12
    _, v, _ = play("crossfade", "outside", 265, None)
    assert v["moves"] == 0


def echo():
    out, vals, _ = play("echo", "perfect", 420, "won 8")
    assert vals["hits"] == 8
    sounds = re.findall(r"^sound (\d+) (\w+)$", out, re.M)
    tones = ["low", "high", "high", "low", "high", "low", "low", "high"]
    assert sounds[::2] == [(str(60 + 45*i), n) for i, n in enumerate(tones)]
    assert sounds[1::2] == [(str(t), "chime") for t in (75,121,170,210,254,302,345,391)]
    play("echo", "edges", 420, "won 8")
    for record, tick, score in (("early", 68, 0), ("late", 131, 1), ("wrong", 75, 0)):
        out, _, _ = play("echo", record, 420, f"lost {score}")
        assert f"sound {tick} miss" in out


def sift():
    pieces = range(100, 612)
    before = "".join(f"body {i}\n" for i in pieces)
    before += "step 60\n" + before + "step 10\nstatus\n"
    out, vals, positions = play("sift", "harvest", 410, "won 64", before=before, missing=pieces)
    assert "bodies 514" in out and "value sorted 32\n" in out
    # Both samples follow removals. Check the original population and
    # require the live population to account for every sorted piece.
    loaded = re.findall(r"^loaded bodies (\d+) joints (\d+)$", out, re.M)
    active = re.findall(r"^bodies (\d+) joints (\d+) intents (\d+)$", out, re.M)
    assert loaded == [("514", "0"), ("514", "0")], loaded
    assert active == [("482", "0", "0"), ("2", "0", "0")], active
    assert re.findall(r"^value sorted (\d+)$", out, re.M) == ["32", "512"]
    assert vals["sorted"] == 512 and vals["fruit"] == 64 and vals["husks"] == 0
    assert len(positions) == 1024
    for a, b in zip(positions[:512], positions[512:]):
        assert abs(b[1] - a[1] + 1) < 0.001, (a, b)
    _, vals, _ = play("sift", "still", 480, "lost -80")
    assert vals["sorted"] == 512 and vals["fruit"] == 16 and vals["husks"] == 48


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run Python with assertions enabled")
    for game in (hoist, crossfade, echo, sift):
        game()
    print("4 games, 17 scenarios, 34 processes. All outcomes and replays agree.")
