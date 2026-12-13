"""Generate two short chimes locally as 16-bit mono PCM."""
from math import sin, tau
from pathlib import Path
from struct import pack
import wave

rate = 24000
length = 4320
for name, frequency in (("low", 440), ("high", 880)):
    def at(i):
        # A gentle attack and a quadratic release avoid a click at the ends.
        env = min(1.0, i / 120) * (1 - i / (length-1))**2
        phase = tau * frequency * i / rate
        return round(4500 * env * (sin(phase) + 0.22 * sin(2 * phase)))
    with wave.open(str(Path(__file__).with_name(name + ".wav")), "wb") as w:
        w.setparams((1, 2, rate, length, "NONE", "PCM"))
        w.writeframes(b"".join(pack("<h", at(i)) for i in range(length)))
    print(name, frequency, "Hz", length, "samples")
