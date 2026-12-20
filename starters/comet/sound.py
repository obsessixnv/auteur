"""An F major celesta loop and counter bells."""
from math import exp, sin, tau
from struct import pack
import wave

RATE = 24000


def write(folder, name, duration, notes):
    out = [0.] * round(duration*RATE)
    for start, midi, gain, length in notes:
        hz = 440 * 2**((midi-69)/12)
        for t in range(round(length*RATE)):
            s = t/RATE
            x = tau*hz*s
            env = min(1, s*250, (length-s)*24)*exp(-4*s/length)
            # Wrap the last notes into the opening of the loop.
            out[(round(start*RATE)+t) % len(out)] += gain*env*(
                sin(x) + .29*sin(2.003*x) + .10*sin(3.008*x))
    assert max(map(abs, out)) < 1
    with wave.open(str(folder/(name+".wav")), "wb") as w:
        w.setparams((1, 2, RATE, len(out), "NONE", ""))
        w.writeframes(b"".join(pack("<h", round(v*29200)) for v in out))


def build(folder):
    folder.mkdir()
    notes = []
    score = [(41, [69,72,76,77]), (43, [70,74,79,77]),
             (45, [72,76,81,79]), (48, [76,79,76,70])]
    for bar, (root, line) in enumerate(score):
        for beat, key in enumerate(line):
            at = 2*bar + .5*beat
            notes.append((at, root+(0 if beat%2 == 0 else 12), .20, .7))
            notes.append((at+.093, key, .15, .65))
            if beat%2:
                notes.append((at+.36, key-12, .12, .43))
    write(folder, "counter", 8, notes)
    signals = {
        "open": [65,72], "star": [77,81,84], "shield": [84,72],
        "burn": [46,45,43,41], "miss": [67,64],
        "served": [65,69,72,77,81,84], "closed": [55,53,52,48],
    }
    for name, line in signals.items():
        write(folder, name, 1.35, [(i*.105, key, .29, .74) for i,key in enumerate(line)])
    return "".join(f"sound.{path.stem} audio/{path.name}\n" for path in sorted(folder.glob("*.wav")))
