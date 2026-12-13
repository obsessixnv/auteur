"""First Lift audio recipe, synthesised locally.

provider fixture
prompt Alpine air, three pairs of struck strings and the answer of the lift bell
cost 0
"""
from math import exp, sin, tau
from pathlib import Path
import random
import struct
import wave

SEED = 5059
RATE = 24000
HERE = Path(__file__).resolve().parent


def save(name, samples):
    # Keep headroom for two overlapping bells and the sustained air.
    assert max(map(abs, samples)) <= .44
    data = b''.join(struct.pack('<h', round(s * 32767)) for s in samples)
    with wave.open(str(HERE / f'{name}.wav'), 'wb') as out:
        out.setparams((1, 2, RATE, 0, 'NONE', 'uncompressed'))
        out.writeframes(data)


def voice(track, start, duration, freq, gain, attack, partials):
    i = round(start * RATE)
    length = min(len(track)-i, round(duration * RATE))
    for j in range(length):
        t = j / RATE
        a = min(1, t / attack, (length-j-1) / (RATE*.18))
        s = sum(amp * exp(-decay*t) * sin(tau*freq*h*t) for h, amp, decay in partials)
        track[i+j] += gain*a*s


def record():
    # A distant wash of wind and three pairs of soft struck strings.
    rng = random.Random(SEED)
    air = []
    lo = hi = 0.
    for i in range(11 * RATE):
        t = i / RATE
        noise = rng.uniform(-1, 1)
        lo += .024*(noise-lo)
        hi += .13*(noise-hi)
        air.append((hi-lo) * (.050 + .021*sin(1.7*t)) * min(1, t, 11-t))
    strings = [(1, 1, 1.27), (2.002, .33, 2.43), (3.005, .14, 3.75), (4.009, .09, 7)]
    for start, key in [(.2, 50), (.57, 57), (2.36, 54), (2.73, 61), (4.52, 52), (4.89, 59)]:
        freq = 440 * 2**((key-69)/12)
        voice(air, start, 3., freq, .117, .011, strings)
        voice(air, start+.23, 3., freq*1.001, .021, .04, strings)
    save('air', air)

    # A pair of slightly split resonances with a short, bright hammer attack.
    bell = [0.] * (RATE*119//60)
    brass = [(1, 1, 1.62), (1.004, .41, 2.9), (2.003, .42, 3.6), (2.77, .31, 5.3),
             (4.15, .16, 8), (6.2, .09, 15), (9.5, .04, 25)]
    for delay, gain in [(0, .172), (.172, .028), (.326, .012)]:
        voice(bell, delay, 2., 587.33, gain, .003, brass)
    save('bell', bell)


if __name__ == '__main__':
    record()
