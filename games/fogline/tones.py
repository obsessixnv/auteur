"""Original stereo bells, signals and a slow glassy tide."""
from math import sin, exp, tau
import wave
from array import array
import sys

RATE = 24000


def render(path, notes, span):
    samples = [0.]*(2*round(span*RATE))
    for start, midi, amp, length, pan, material in notes:
        root = 440 * 2**((midi-69)/12)
        for t in range(round(length*RATE)):
            at = t/RATE
            x = tau*root*at
            gate = min(1., at*170, (length-at)*28)
            if material=="bell":
                wavelet = (sin(x)+.27*sin(2.004*x)+.22*exp(-12*at)*sin(3.92*x)+.08*sin(1.015*x))
                gate*=exp(-5*at/length)
            elif material=="tide":
                gate*=sin(tau*at/(2*length))**2
                wavelet = .65*sin(x)+.27*sin(1.013*x)+.08*sin(3*x)
            else:
                wavelet = .8*sin(x)+.2*sin(2*x)
                gate*=exp(-3*at/length)
            j = 2*((round(start*RATE)+t)%(len(samples)//2))
            value = gate*amp*wavelet
            samples[j]+=value*(1-max(0, pan))
            samples[j+1]+=value*(1+min(0, pan))
    assert max(map(abs, samples))<1
    data = array("h", (round(s*32767) for s in samples))
    if sys.byteorder!="little":
        data.byteswap()
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, RATE, len(samples)//2, "NONE", ""))
        w.writeframes(data.tobytes())


def make(folder):
    folder.mkdir()
    for name, pitch, pan in [("low", 62, -.82), ("high", 76, .82)]:
        render(folder/(name+".wav"), [(0, pitch, .57, .34, pan, "bell")], .34)
        render(folder/("tap_"+name+".wav"), [(0, pitch, .29, .135, pan, "soft")], .14)
    for name, melody in dict(cast = [50, 57], turn = [83], safe = [62, 69, 74],
                            miss = [55, 50], fog = [46, 45, 38], home = [62, 66, 69, 74, 78, 81]).items():
        span = 1.6 if name in ("fog", "home") else .44
        render(folder/(name+".wav"), [(i*(.12 if span>1 else .072), m, .23, .8 if span>1 else .22, 0, "soft")
                                     for i, m in enumerate(melody)], span)
    pads = [(0, 38), (0, 57), (2, 42), (3, 59), (4, 43), (5, 62), (6, 45), (7, 64)]
    render(folder/"water.wav", [(t, key, .018, 3.8, 0, "tide") for t, key in pads], 8)
    return "".join(f"sound.{x.stem} audio/{x.name}\n" for x in sorted(folder.glob('*.wav')))
