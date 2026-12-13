"""Check real eng play samples in Linux with ALSA's file plugin and a display.

Run from the root after cargo build. The output stays in target and the
private audio configuration applies only to the engine child process.
"""
import array
import math
import os
from pathlib import Path
import select
import subprocess
import tempfile
import time

RATE = 44100
DEADLINE = 20
ENGINE = ["target/debug/eng", "play", "scenes/sound/game.world",
          "--rules", "scenes/sound/rules", "--for", "120", "--pad", "off"]


def capture(directory):
    fifo = directory / "samples.fifo"
    os.mkfifo(fifo)
    config = directory / "alsa.conf"
    config.write_text(f'''
pcm.silent {{ type null }}
pcm.!default {{
  type file
  slave.pcm "silent"
  file "{fifo}"
  format "raw"
}}
''')
    env = dict(os.environ, ALSA_CONFIG_PATH=str(config))
    out = bytearray()
    fd = os.open(fifo, os.O_NONBLOCK | os.O_RDWR)
    player = subprocess.Popen(ENGINE, env=env)
    start = time.monotonic()
    first = None
    try:
        while player.poll() is None:
            if time.monotonic() - start > DEADLINE:
                raise RuntimeError("eng play did not complete within 20 seconds")
            if not select.select([fd], [], [], 0.1)[0]:
                continue
            block = os.read(fd, 4096)
            if not block:
                continue
            if first is None:
                first = time.monotonic()
            out.extend(block)
            # ALSA's null sink has no clock. Pace the reader for stereo f32.
            due = first + len(out) / (8 * RATE)
            time.sleep(max(0, due - time.monotonic()))
    finally:
        if player.poll() is None:
            player.kill()
            player.wait()
        os.close(fd)
    if player.returncode:
        raise RuntimeError(f"eng exited with status {player.returncode}")
    return array.array("f", out)[::2]


def amplitude(window, hz):
    angle = 2 * math.pi * hz / RATE
    def component(wave):
        return sum(x * wave(n * angle) for n, x in enumerate(window))
    return round(2 * math.hypot(component(math.sin), component(math.cos)) / len(window), 4)


def check(samples):
    events = []
    for i in range(0, len(samples), 441):
        if max(map(abs, samples[i:i+441])) > 0.005:
            if not events or i > events[-1][1] + 4410:
                events.append([i, i])
            else:
                events[-1][1] = i
    powers = [(amplitude(samples[i:i+3000], 440), amplitude(samples[i:i+3000], 880))
              for i, _ in events]
    print("amplitude (440 Hz, 880 Hz)", powers)
    assert len(events) == 3, events
    assert powers[0][0] > 2 * powers[0][1]
    assert powers[1][1] > 2 * powers[1][0]
    assert min(powers[2]) > 0.03
    print("low, high, both verified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with tempfile.TemporaryDirectory(dir=Path("target").resolve()) as tmp:
        check(capture(Path(tmp)))
