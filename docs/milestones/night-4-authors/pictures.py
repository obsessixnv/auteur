"""Show what the player saw on the earliest revision and on delivery.

Film both outcomes twice, including tick zero. Each sheet shows the opening, part of a winning route, the win and the loss.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

from score import candidates, restored, revision, version
from studio import HERE, ROOT, ENG

PROGRAM = Path(os.environ.get("ENG", ENG)).resolve()
VIEWS = ROOT / "target/night4/author-evidence"


def capture(game, item, output):
    trace = output / "states.txt"
    output.mkdir()
    n = item["ticks"]
    result = sp.run([PROGRAM, "film", "game.world", "--rules", "rules", "--inputs", item["input"],
                     "--ticks", str(n), "--out", output, "--hashes", trace], cwd=game,
                    capture_output=True, text=True, timeout=420)
    if result.returncode:
        raise RuntimeError(result.stderr[-800:])
    rows = trace.read_text().splitlines()
    assert len(rows) == n + 1 and rows[-1] == f"{n} {item['state']}"
    pictures = sorted(output.glob("tick_*.png"))
    assert [p.name for p in pictures] == [f"tick_{i:06}.png" for i in range(n + 1)]
    hashes = [hashlib.sha256(p.read_bytes()).digest() for p in pictures]
    assert len(set(hashes)) > 1, "no visible change"
    return rows, hashes, pictures


def compare(game, item, out, answer):
    a, ha, images = capture(game, item, out / "a")
    b, hb, _ = capture(game, item, out / "b")
    assert a == b, "two different simulations"
    assert ha == hb, "two different films"
    print(answer, len(ha), "pictures twice,", len(set(ha)), "distinct,", item["state"],
          hashlib.sha256(b"".join(ha)).hexdigest(), flush=True)
    return [images[i].read_bytes() for i in [1, max(1, item["ticks"] // 2), -1]]


def pair(room, stage, sources, sample):
    folder = VIEWS / room.parent.name / room.name
    folder.mkdir(parents=True, exist_ok=True)
    frames = []
    for answer in ("won", "lost"):
        proof = sample[answer]
        with tempfile.TemporaryDirectory(dir=ROOT / "target") as tmp:
            out = Path(tmp)
            if stage == "first":
                launch = sources[proof["pid"]]
                with restored(launch, launch["revision"]) as game:
                    shots = compare(game, proof, out, answer)
            else:
                shots = compare(room / "game", proof, out, answer)
        frames.extend(shots if answer == "won" else shots[-1:])
    assert frames[2] != frames[3], "both endings look identical"
    # Keep each picture at the engine's original 640 by 360 resolution.
    inputs = []
    for i, data in enumerate(frames):
        source = folder / f"{stage}-{i}.png"
        source.write_bytes(data)
        inputs += ["-i", source]
    sheet = folder / f"{stage}.png"
    sp.run(["ffmpeg", "-y", "-loglevel", "error", *inputs,
            "-filter_complex", "[0][1]hstack=inputs=2[top];[2][3]hstack=inputs=2[bottom];"
            "[top][bottom]vstack=inputs=2", "-frames:v", "1", sheet], check=True)
    return sheet


def verify(batch, index):
    home = HERE / batch / f"{int(index):02}"
    launches = {r["channel"]: r["launch"] for r in
                map(json.loads, (home / "wire.jsonl").read_text().splitlines()) if "launch" in r}
    _, code, earliest = candidates(home)[0]
    score = json.loads((home / "score.json").read_text())
    assert code == score["first_revision"]
    assert revision(version(home / "game")) == score["delivered_revision"]
    for stage, sample in [("first", earliest), ("submitted", score["observed"])]:
        print(batch, home.name, stage, flush=True)
        sheet = pair(home, stage, launches, sample)
        if stage == "submitted":
            print("sheet", home.name, hashlib.sha256(sheet.read_bytes()).hexdigest(), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for number in sys.argv[2:] or range(1, 11):
        verify(sys.argv[1], number)
