"""Small PCM instruments for the three party games. No sample files."""
from math import sin, tau
from struct import pack
import wave

RATE = 24000

def notes(game, name):
    key, overtone, slide = {"sundae": (523, .35, .03), "piggy": (330, .22, -.18),
                             "tub": (440, .1, .52)}[game]
    sequence = {"left": [1], "right": [1.5], "change": [1, 1.25, 1.5],
                "win": [1, 1.25, 1.5, 2], "lose": [1, .84, .667, .5]}[name]
    for n, note in enumerate(sequence):
        length = int(RATE * (.17 if n+1 == len(sequence) else .09))
        for i in range(length):
            phase = tau * key * note * i / RATE * (1 + slide*i/(2*length))
            env = min(1, i / 90) * (1 - i/(length-1))**1.5
            yield round(4700 * env * (sin(phase) + overtone*sin(2*phase)))

def build(directory):
    for name in ("left", "right", "change", "win", "lose"):
        with wave.open(str(directory / (name + ".wav")), "wb") as w:
            w.setparams((1, 2, RATE, 0, "NONE", "PCM"))
            w.writeframes(b"".join(pack("<h", i) for i in notes(directory.name, name)))
        yield f"sound.{name} {name}.wav"
