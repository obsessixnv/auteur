"""Run from the root with a built eng, FFmpeg and an available display.

Use a fresh destination below target. The three phases can also run separately,
in order, in the same folder. All three are needed for a pass.
"""
from array import array
import argparse
import hashlib
import os
from pathlib import Path
import random
import re
import subprocess as sp
import sys
import wave

ENG = Path(os.environ.get("ENG", "target/debug/eng")).resolve()
SRC = Path("scenes/body/post")
TICKS = 660
SAMPLES = 800  # stereo frames per tick at 48 kHz
DEADLINE = 90
SIZE = "1280x720"


def check(ok, *context):
    if not ok:
        raise ValueError(context)


def call(cmd):
    proc = sp.run(cmd, capture_output=True, text=True, timeout=DEADLINE)
    if proc.returncode:
        raise ValueError(cmd, proc.stdout[-600:], proc.stderr[-900:])
    return proc


def numbers(path):
    return path.read_bytes().splitlines()


def run(root, name, mode, first, steps, from_log=None):
    out = root / name
    out.mkdir()
    cmd = [ENG, mode, SRC / "game.world", "--rules", SRC / "rules"]
    cmd += ["--inputs", from_log or root / "input.log"]
    if not from_log:
        cmd += ["--timeline", SRC / "intro.timeline", "--from", str(first),
                "--trace", out / "take.tsv"]
    if mode == "play":
        cmd += ["--for", str(steps), "--pad", "off", "--size", "960x540",
                "--record", out / "played.log"]
    else:
        cmd += ["--ticks", str(steps), "--hashes", out / "state.hashes"]
    if mode == "film":
        cmd += ["--out", out, "--size", SIZE]
    data = call(cmd)
    (out / "stdout.txt").write_text(data.stdout)
    (out / "stderr.txt").write_text(data.stderr)
    replay = re.search(r"timeline replay (\d+) ticks in ([0-9.]+) ms", data.stderr)
    if first:
        check(replay and int(replay[1]) == first, name, data.stderr[-500:])
    if mode == "film":
        check((out / "film.mp4").stat().st_size > 0, name, "missing film")
        summary = call(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_name,nb_frames,width,height", "-of", "csv",
                        out / "film.mp4"]).stdout
        check("aac" in summary and f"h264,1280,720,{steps + 1}" in summary, name, summary)
    return out, float(replay[2]) if replay else 0.


def pcm(path, channels=2, rate=48000):
    with wave.open(str(path)) as clip:
        check((clip.getframerate(), clip.getnchannels(), clip.getsampwidth()) ==
              (rate, channels, 2), path)
        values = array("h", clip.readframes(clip.getnframes()))
        if sys.byteorder != "little":
            values.byteswap()
        return values


def compare_sound(audio):
    # Independent reference mix from the three authored sample starts.
    air = pcm(SRC / "air.wav", 1, 24000)
    bell = pcm(SRC / "bell.wav", 1, 24000)
    check(max(map(abs, air)) > 500 and max(map(abs, bell)) > 500, "source silence")

    def read(data, at):
        if not 0 <= at < 2 * len(data):
            return 0
        i = at // 2
        if at % 2 == 0:
            return data[i]
        following = data[i + 1] if i + 1 < len(data) else 0
        return data[i] + int((following - data[i]) / 2)

    count = SAMPLES * (TICKS + 1)
    check(len(audio) == 2 * count, len(audio))
    for i in range(count):
        raw = read(air, i) + read(bell, i - SAMPLES * 515) + read(bell, i - SAMPLES * 540)
        expected = min(32767, max(-32768, raw))
        check(audio[2*i] == audio[2*i+1] == expected, "mixer sample", i, expected, audio[2*i])
    print("verified", count, "stereo frames against the source music and both bells")


def match(root, out, first, steps, window=False):
    a = first
    b = first + steps + 1
    plain = root / "plain"
    full = root / "film-a"
    trace = numbers(plain / "take.tsv")
    expected = numbers(plain / "state.hashes")[a:b]
    check(len(expected) == steps + 1, "missing baseline", out)
    check(numbers(out / "take.tsv") == [trace[0]] + trace[1+a:1+b], "trace mismatch", out)
    if window:
        tail = f"ok tick {expected[-1].decode().replace(' ', ' hash ')}"
        check(tail in (out / "stdout.txt").read_text(), tail, out)
        # Reconstruct the physics without reapplying any timeline input.
        replay, _ = run(root, out.name + "-recorded", "run", 0, b-1, out / "played.log")
        check(numbers(replay / "state.hashes") == numbers(plain / "state.hashes")[:b],
              "input recording lost the prefix", out)
        return
    check(numbers(out / "state.hashes") == expected, "state mismatch", out)
    pictures = sorted(out.glob("tick_*.png"))
    check(len(pictures) == steps + 1, out, "picture count")
    for tick, pic in enumerate(pictures, start=a):
        check(pic.name == f"tick_{tick:06}.png", pic)
        check(pic.read_bytes() == (full / pic.name).read_bytes(), out, "pixels", tick)
    selected = pcm(out / "timeline.wav")
    check(selected == pcm(full / "timeline.wav")[2*a*SAMPLES:2*b*SAMPLES], out, "PCM")
    check(max(map(abs, selected)) > 0, out, "silent excerpt")


def continuous(root):
    root.mkdir(exist_ok=True, parents=True)
    # Give the pointer an explicit position. An incidental local cursor must
    # not contaminate the actual input log being compared with the replay.
    (root / "input.log").write_text("0 1 +pointer_inside +pointer_x=36 +pointer_y=11\n")
    plain, _ = run(root, "plain", "run", 0, TICKS)
    check(numbers(plain / "stdout.txt") == [b"sound 0 air", b"sound 515 bell", b"sound 540 bell"],
          "wrong onsets")
    check(len(numbers(plain / "take.tsv")) == TICKS + 2, "trace length")
    for name in ["film-a", "film-b"]:
        out, _ = run(root, name, "film", 0, TICKS)
        match(root, out, 0, TICKS)
        print(name, (out / "stderr.txt").read_text().splitlines()[-1], flush=True)
    full = root / "film-a"
    compare_sound(pcm(full / "timeline.wav"))
    for name in ["film.mp4", "timeline.wav"]:
        raw = (full / name).read_bytes()
        check(raw == (root / "film-b" / name).read_bytes(), name, "repeat bytes")
        print(name, hashlib.sha256(raw).hexdigest())
    print("661 identical picture pairs and matching traces, hashes and sound")


def cases():
    # Stratify around cuts, the middle of camera moves, subtitle edges,
    # gesture phases and the two bell tails. Jitter both start and length.
    marks = [0, 22, 79, 141, 147, 156, 260, 275, 282, 296, 330, 348, 358,
             394, 400, 503, 515, 540, 562, 654]
    for seed, mark in enumerate(marks, start=52401):
        rng = random.Random(seed)
        start = max(0, mark - rng.randrange(0, 7))
        yield seed, start, min(TICKS - start, rng.randint(8, 15))


def seeks(root, window):
    count = frames = 0
    worst = 0.
    failures = []
    mode = "play" if window else "film"
    if window:
        full, _ = run(root, "window", "play", 0, TICKS)
        match(root, full, 0, TICKS, True)
        print("window replay matched every input, state and cue in 661 frames")
    for seed, first, steps in cases():
        try:
            out, ms = run(root, f"{mode}-{seed}", mode, first, steps)
            match(root, out, first, steps, window)
            worst = max(worst, ms)
            print(seed, mode, "first", first, "last", first+steps,
                  "engine replay ms", ms, "matched", flush=True)
            count += 1
            frames += steps + 1
        except (ValueError, OSError, sp.TimeoutExpired) as exc:
            failures.append(seed)
            print(seed, str(exc)[:900], flush=True)
    print(mode, "seeks held", count, "of 20,", frames,
          "frames, worst prefix", worst, "ms, failed", failures)
    check(count == 20, failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("phases", nargs="*")
    args = parser.parse_args()
    for phase in args.phases or ["continuous", "film", "window"]:
        if phase == "continuous":
            continuous(args.out)
        elif phase in ["film", "window"]:
            seeks(args.out, phase == "window")
        else:
            parser.error("phases are continuous, film, window")
