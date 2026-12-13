"""Give the strict trial's review copies the sounds that the rules requested.

Run films.py first. Read the actual cues from both the video run and a
cold replay. Copy the original H.264 stream and add the author's samples.
"""
from array import array
import hashlib
import json
from math import sqrt
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import wave

from studio import HERE, ROOT, ENG, revision, version

RATE = 48000
FRAME = RATE // 60
SOUND = re.compile(r"^sound (\d+) (\w+)$", re.M)


def pcm(data):
    signal = array("h", data)
    if sys.byteorder != "little":
        signal.byteswap()
    return signal


def waveform(source):
    # The submitted games use 16-bit mono samples. Measure the input
    # rate from each clip and interpolate at integer 48 kHz sample times.
    with wave.open(str(source), "rb") as f:
        assert f.getnchannels() == 1 and f.getsampwidth() == 2
        rate = f.getframerate()
        data = pcm(f.readframes(f.getnframes()))
    values = array("h")
    data.append(0)
    for t in range(0, (len(data)-1)*RATE, rate):
        i, frac = divmod(t, RATE)
        values.append(data[i] + int((data[i+1]-data[i])*frac/RATE))
    assert any(values)
    return values


def mix(game, cues, frames):
    files = {k: game/v for k,v in re.findall(r"^sound\.(\w+) (\S+)",
                                             (game / "game.world").read_text(), re.M)}
    bank = {name:waveform(files[name]) for name in set(name for _, name in cues)}
    track = array("i", [0]) * (frames * FRAME)
    for t, name in cues:
        start = (int(t)+1)*FRAME
        assert 0 < start < len(track)
        for i, sample in enumerate(bank[name][:len(track)-start], start):
            track[i] += sample
    return array("h", (max(-32768, min(32767, v)) for v in track))


def video_hash(path):
    return sp.check_output(["ffmpeg", "-v", "error", "-i", path, "-map", "0:v:0",
                            "-c:v", "copy", "-f", "hash", "-hash", "sha256", "-"], timeout=45)


def similarity(a, b):
    energy = sum(x*x for x in a) * sum(y*y for y in b)
    if energy == 0:
        raise ValueError("silent sample range")
    return sum(x*y for x,y in zip(a,b,strict=True)) / sqrt(energy)


def render(room, temp):
    game = room / "game"
    meta = json.loads((room / "score.json").read_text())
    assert revision(version(game)) == meta["delivered_revision"]
    take = ROOT / "target/night4/author-films/strict" / room.name
    original = take / "film.mp4"
    out = temp / "review.mp4"
    frames = meta["observed"]["won"]["ticks"] + 31
    events = (take / "output.txt").read_text()
    cues = SOUND.findall(events)
    program = Path(os.environ.get("ENG", ENG)).resolve()
    check = sp.check_output([program, "live", "game.world", "--rules", "rules", "--inputs", "win.log"],
                            cwd=game, text=True, input=f"step {frames-1}\nquit\n", timeout=90)
    assert SOUND.findall(check) == cues and not re.search(r"^error ", check, re.M)
    final = check.splitlines()[-1]
    assert final.startswith(f"ok tick {frames-1} hash ") and final == events.splitlines()[-1]
    if not cues:
        shutil.copyfile(original, out)
        print(room.name, "no sound requested", flush=True)
        return out
    track = mix(game, cues, frames)
    data = array("h", track)
    if sys.byteorder != "little":
        data.byteswap()
    sp.run(["ffmpeg", "-v", "error", "-y", "-i", original, "-f", "s16le", "-ar", str(RATE),
            "-ac", "1", "-i", "pipe:0", "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out],
           input=data.tobytes(), check=True, timeout=90)
    assert video_hash(original) == video_hash(out)
    info = json.loads(sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", out]))
    video, audio = info["streams"]
    assert video["nb_frames"] == str(frames) and video["r_frame_rate"] == "60/1"
    assert audio["channels"] == 1 and int(audio["sample_rate"]) == RATE
    assert all(float(s["start_time"]) == 0 and abs(float(s["duration"])-frames/60) < .001 for s in (video,audio))
    decoded = pcm(sp.check_output(["ffmpeg", "-v", "error", "-i", out, "-map", "0:a:0",
                                   "-f", "s16le", "-"], timeout=60))
    assert len(track) <= len(decoded) < len(track)+1024
    whole = similarity(track, decoded[:len(track)])
    last = (int(cues[-1][0])+1)*FRAME
    end = similarity(track[last:], decoded[last:len(track)])
    assert min(whole,end) > .97, (whole, end)
    print(room.name, frames, "frames unchanged,", len(cues), "cues, correlations",
          f"{whole:.6f}", f"{end:.6f}", hashlib.sha256(out.read_bytes()).hexdigest(), flush=True)
    return out


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for n in sys.argv[1:] or range(1,11):
        home = HERE / "strict" / f"{int(n):02}"
        with tempfile.TemporaryDirectory(dir=ROOT / "target") as folder:
            movie = render(home, Path(folder))
            shutil.copyfile(movie, home / "win.mp4")
