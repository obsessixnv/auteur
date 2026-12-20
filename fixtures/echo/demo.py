"""Make a reference movie with the cues heard in play. Run from repository root."""
from pathlib import Path
import os
import re
import struct
import subprocess
import wave

base = Path("fixtures/echo")
movie = Path("target/echo-demo")
eng = os.getenv("ENG", "target/debug/eng")
ticks = 420
result = subprocess.run([eng, "film", base / "game.world", "--rules", base / "rules",
                         "--inputs", base / "perfect.log", "--ticks", str(ticks),
                         "--out", movie], check=True, text=True, capture_output=True)
rate = 24000
events = re.findall(r"^sound (\d+) (\w+)$", result.stdout + "\n" + result.stderr, re.M)
assert len(events) == 16, events
mix = [0] * ((ticks+1) * rate // 60)
for tick, name in events:
    offset = int(tick) * rate // 60
    with wave.open(str(base / (name + ".wav")), "rb") as w:
        assert (w.getframerate(), w.getsampwidth(), w.getnchannels()) == (rate, 2, 1)
        for i, (n,) in enumerate(struct.iter_unpack("<h", w.readframes(w.getnframes()))):
            mix[offset + i] += n
audio = struct.pack(f"<{len(mix)}h", *mix)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", movie / "film.mp4",
                "-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", "pipe:0",
                "-c:v", "copy", "-c:a", "aac", movie / "echo.mp4"],
               input=audio, check=True)
print(movie / "echo.mp4", len(events), "events")
