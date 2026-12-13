"""Make mono PCM cues, feedback and captured input sequences using no assets."""
from math import sin, tau
from pathlib import Path
from struct import pack
import wave

base = Path(__file__).resolve().parent
rate = 24000
for name, hz, duration in (("low", 261.63, 0.23), ("high", 783.99, 0.23),
                           ("chime", 1174.66, 0.08), ("miss", 196, 0.27)):
    n = int(rate * duration)
    def sample(i):
        t = i / rate
        phase = tau * hz * (t - t*t if name == "miss" else t)
        level = min(1.0, i / 90) * (1 - i / (n - 1))**2
        return round(4600 * level * (sin(phase) + 0.17 * sin(phase * 2.01)))
    with wave.open(str(base / (name + ".wav")), "wb") as w:
        w.setparams((1, 2, rate, n, "NONE", "PCM"))
        w.writeframes(b"".join(pack("<h", sample(i)) for i in range(n)))

def play(name, offsets):
    log = []
    for beat, (choice, delay) in enumerate(zip("LRRLRLLR", offsets)):
        action = "left" if choice == "L" else "right"
        t = 60 + 45 * beat + delay
        log += [f"{t} 1 +{action}", f"{t+1} 1 -{action}"]
    (base / (name + ".log")).write_text("\n".join(log)+"\n")

play("perfect", [15, 16, 20, 15, 14, 17, 15, 16])
play("edges", [9, 25] * 4)
play("early", [8])
play("late", [15, 26])
(base / "wrong.log").write_text("75 1 +right\n76 1 -right\n")
