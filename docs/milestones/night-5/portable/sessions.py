"""Play three relocatable Linux games. Requires a local display, no speakers.

Run in the checkout with a release eng and an unused target/ subdirectory.
Only the test driver and the initial builder know where the sources live.
"""
from array import array
from contextlib import chdir
from hashlib import sha256
import os
from pathlib import Path
from random import Random
import subprocess as sp
import sys
from unittest.mock import patch

dispatch = Path("scenes/look/crossing/dispatch").resolve()
post = Path("scenes/body/post").resolve()
signal = Path("scenes/body/signal").resolve()
sys.path[:0] = [str(dispatch), str(Path(__file__).resolve().parents[1] / "sound")]
import speakers
from trials import BOOK, ROUTES, WORLD, inspect, recording


def run(cmd):
    child = sp.run(cmd, text=True, capture_output=True, timeout=100)
    assert not child.returncode, (cmd, child.stdout[-700:], child.stderr[-700:])
    return child.stdout


def pack(root, kind, engine, source, story):
    keys = root / "test.keys"
    keys.write_text("# scripted player\n")
    stage = root / "author"
    run([engine, "build", *source, *story, "--keys", keys, "--target", "native",
         "--render", "pbr", "--size", "640x360", "--out", stage])
    folder = root / "on the road" / kind
    folder.parent.mkdir(exist_ok=True)
    (stage / "linux").rename(folder)
    stage.rmdir()
    keys.unlink()
    files = list((folder / "data").rglob("*"))
    assert not {p.suffix for p in files} & {".ts", ".rs", ".js", ".py", ".log"}
    assert (folder / "data/play.keys").is_file()
    print(kind, sum(p.is_file() for p in files), "data files",
          sum(p.stat().st_size for p in files if p.is_file()), "bytes", flush=True)
    return folder / "game"


def window(exe, case, start, stop, audio):
    # The ALSA loopback path feeds a paced FIFO on this machine.
    # Do not let a real device or the checkout supply missing resources.
    speakers.ENG = exe
    room = case / "empty"
    room.mkdir()
    with chdir(room), patch.dict(os.environ, PATH=str(room), HOME=str(room),
                                 ENG_TSC=str(room / "no-such-tool")):
        w = speakers.Window(case / "device",
                            ["--inputs", case / "in.log", "--record", case / "played.log",
                             "--trace", case / "played.tsv", "--from", str(start),
                             "--for", str(stop-start), "--audio", "on" if audio else "off"],
                            "640x360")
        try:
            result = w.program.communicate(timeout=90)[0]
            assert not w.program.returncode, (case, result, (w.path / "err").read_text()[-800:])
        finally:
            w.close()
    samples = array("f", w.pcm)
    peak = max(map(abs, samples), default=0.)
    if audio:
        assert len(samples) >= 44100 and .0001 < peak <= 1, (case, len(samples), peak)
    else:
        assert not samples
    return result, peak


def trial(root, kind, i, engine, source, story, exe):
    seed = 85420 + 20 * ("dispatch", "station", "post").index(kind) + i
    rng = Random(seed)
    case = root / str(seed)
    case.mkdir()
    raw = ""
    if kind == "dispatch":
        end = (*ROUTES, "valley")[i % 4]
        trip = ("pasture" if i % 8 == 3 else "fondue") if end == "valley" else end
        driver = "correct" if end != "valley" else ("absent" if i % 8 == 3 else "reversed")
        raw, answers = recording(seed, trip, i, driver)
        park = "+pointer_inside +pointer_x=2 +pointer_y=3"
        raw = "0 1 "+park+"\n"+raw.replace("-pointer_inside -pointer_x -pointer_y", park)
        start = answers[-1][0] - rng.randint(20, 42)
        stop = answers[-1][0] + 280
    else:
        end = "clip" if kind == "station" else "intro"
        start = i * (34 if kind == "station" else 29) + rng.randrange(26)
        stop = start + rng.randrange(65, 81)
    (case / "in.log").write_text(raw)
    played, peak = window(exe, case, start, stop, kind != "station")
    trace, hashes = case / "source.tsv", case / "source.hashes"
    expected = run([engine, "run", *source, *story,
                    "--ticks", str(stop), "--trace", trace, "--hashes", hashes,
                    "--inputs", case / "played.log"])
    original = trace.read_bytes().splitlines()
    actual = (case / "played.tsv").read_bytes().splitlines()
    assert len(original) == stop+2 and actual == original[:1]+original[1+start:], seed
    final = hashes.read_text().splitlines()[-1].split()[-1]
    assert f"ok tick {stop} hash {final}" in played, (seed, played)
    if kind == "dispatch":
        inspect(trace, hashes, expected, answers, trip, end)
        assert f"outcome {end} 0" in played, played
    digest = sha256(b"\n".join(actual)).hexdigest()
    print(seed, kind, end, start, stop, final, f"peak {peak:.6f}", digest, "pass", flush=True)
    return (len(actual)-1, digest, stop+1)


def check(engine, root):
    root.relative_to(Path("target").resolve())
    root.mkdir(parents=True)
    station = root / "platform"
    run([sys.executable, "-B", signal / "build.py", "--film", "--out", station])
    cases = [
        ("dispatch", [WORLD, "--rules", dispatch / "rules"],
         ["--dialogue", BOOK, "--strings", dispatch / "cs.strings"]),
        ("station", [station / "game.world", "--rules", signal / "rules"],
         ["--timeline", station / "show.timeline"]),
        ("post", [post / "game.world", "--rules", post / "rules"],
         ["--timeline", post / "intro.timeline"]),
    ]
    total = []
    for kind, source, story in cases:
        exe = pack(root, kind, engine, source, story)
        for i in range(20):
            total.append(trial(root, kind, i, engine, source, story, exe))
    assert len({d for _, d, _ in total}) == len(total) == 60
    print(len(total), "sessions", sum(n for n, _, _ in total), "window states matched",
          sum(n for _, _, n in total), "source states, 40 active devices")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    check(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve())
