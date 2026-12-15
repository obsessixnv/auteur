"""Rift Courier audio. Render once when authoring, no synthesizer at runtime."""

from array import array
from functools import lru_cache
from math import exp, sin, sqrt, tanh, tau
from pathlib import Path
from random import Random
import sys
import wave


RATE = 24_000
BEAT = 60 / 96


def silence(seconds):
    return [0.] * round(seconds * RATE)


def place(track, at, source, gain=1.):
    # Carry the tails of notes at the end of the score over its downbeat.
    start = round(at * RATE)
    length = len(track)
    for i, sample in enumerate(source):
        track[(start + i) % length] += gain * sample


def chamber(track, wet, loop=False):
    """Diffuse the sound of the steel enclosure with three all-pass delays."""
    lead = RATE if loop else 0
    tail = track[-lead:] + track if lead else track.copy()
    for delay in (1471, 2029, 2593):
        taps = [0.] * delay
        for i, sample in enumerate(tail):
            j = i % delay
            out = taps[j] - .67 * sample
            taps[j] = sample + .67 * out
            tail[i] = out
    for i in range(len(track)):
        track[i] += wet * tail[i + lead]


def air(seconds, seed, low, high, attack, decay):
    """Wind, exhaust or static, with the pass band given in Hz."""
    output = silence(seconds)
    rand = Random(seed).random
    a, b = 1 - exp(-tau * low / RATE), 1 - exp(-tau * high / RATE)
    body = pressure = 0.
    for i in range(len(output)):
        t = i / RATE
        body += (2 * rand() - 1 - body) * b
        pressure += (body - pressure) * a
        output[i] = (body - pressure) * min(1., t / attack, (seconds - t) * 12) * exp(-decay * t)
    return output


def strike(hz, seconds, bend, decay):
    """A stretched membrane with a high, fast initial pitch drop."""
    output = silence(seconds)
    for i in range(len(output)):
        t = i / RATE
        p = tau * (hz * t + bend * (1 - exp(-43 * t)))
        x = sin(p + .75 * exp(-6 * t) * sin(p)) + .24 * sin(1.59 * p)
        output[i] = x * min(1., t * 850, (seconds - t) * 20) * exp(-decay * t)
    return output


def plate(hz, seconds):
    """Inharmonic after-ring of a metal strike."""
    output = silence(seconds)
    modes = ((1., 1.), (1.43, .65), (2.76, .52), (4.11, .38), (5.83, .21))
    for ratio, level in modes:
        w = tau * hz * ratio / RATE
        fall = exp(-(3 + ratio) / len(output))
        for i in range(len(output)):
            output[i] += level * sin(w * i)
            level *= fall
    for i in range(len(output)):
        output[i] *= min(1., i / 55, (len(output) - i) / 900)
    return output


def string(key, seconds):
    """Two bows with independent drift, increasing pressure and vibrato."""
    output = silence(seconds)
    w = tau * 440 * 2 ** ((key - 69) / 12)
    for i in range(len(output)):
        t = i / RATE
        envelope = min(1., 4 * t / seconds, 3 * (seconds - t) / seconds)
        a = w * t + .13 * sin(31 * t) + .87 * sin(2 * t)
        b = w * t * 1.003 + .16 * sin(29 * t) - .58 * sin(3 * t)
        pressure = .42 + .52 * envelope
        output[i] = envelope * (sin(a + pressure * sin(a)) + .67 * sin(b + .7 * sin(b)))
    return output


def bass(key):
    """A bowed low synth under a gated octave in groups of 3, 3 and 2."""
    output = silence(4 * BEAT + .18)
    w = tau * 440 * 2 ** ((key - 69) / 12)
    for i in range(len(output)):
        t = i / RATE
        eighth = t * 2 / BEAT
        phase = w * t
        accent = 1. if int(eighth) in (0, 3, 6) else .55
        gate = accent * min(1., 15 * (eighth % 1)) * exp(-3.2 * (eighth % 1))
        saw = sin(2 * phase + (1 + gate) * sin(2.004 * phase))
        voice = sin(phase + .58 * sin(phase + .37 * sin(5 * t)))
        amplitude = min(1., 45 * t, (4 * BEAT + .18 - t) / .18)
        output[i] = (.45 * voice + (.13 + 1.25 * gate) * saw) * amplitude
    return output


def score():
    # Twelve bars in D minor. The falling half-step returns above the
    # double-time drums, then the kick drops away before the loop.
    track = silence(48 * BEAT)
    bow = lru_cache(None)(string)
    synth = lru_cache(None)(bass)
    kick = strike(48, .77, 3.2, 6)
    tom = strike(84, .6, 1.1, 7)
    steel = plate(161, .8)
    hiss = air(.36, 41, 490, 5300, .002, 13)
    ratchet = air(.11, 34, 1900, 6800, .001, 44)
    rise = air(2.5, 116, 140, 1800, 2.45, 0)
    # Bass, inner voice, top voice. Sustained notes overlap the changes.
    changes = [(38, 57, 62), (34, 53, 60), (31, 50, 58), (33, 52, 57)]
    for bar in range(12):
        at = bar * 4 * BEAT
        low, middle, high = changes[bar % 4]
        place(track, at, synth(low), .95)
        place(track, at - .2, bow(middle, 3.05), .20)
        place(track, at + .07, bow(high, 3.05), .13 + .006 * bar)
        if bar in (3, 7, 11):
            place(track, at, rise, .64)
        for step in (0, 3, 6):
            if bar == 11 and step > 0:
                break
            place(track, at + step * BEAT / 2, kick, 1.24 if step == 0 else .7)
        if bar >= 2:
            place(track, at + 2 * BEAT, tom, .65)
            place(track, at + 2 * BEAT + .008, steel, .24)
            place(track, at + 2 * BEAT + .013, hiss, .94)
        if 4 <= bar < 11:
            for j in range(1, 16, 2 if bar < 8 else 1):
                place(track, at + j * BEAT / 4, ratchet, .46 if j % 4 == 3 else .22)
            for step in (7, 13, 15):
                place(track, at + step * BEAT / 4, tom, .29)
    for beat, key, beats in ((1, 65, 4), (4, 64, 3), (6.5, 62, 4),
                             (15, 69, 4), (18, 70, 3), (20, 69, 4), (23, 64, 5),
                             (29, 65, 4), (32, 64, 3), (34, 62, 4), (37, 60, 4),
                             (40, 58, 4), (43, 57, 5)):
        line = bow(key, beats * BEAT)
        place(track, beat * BEAT, line, .27)
        place(track, (beat + 1.5) * BEAT, line, .08)
    chamber(track, .31, loop=True)
    return track


def turbines():
    # Two shafts beating against one another, blade noise and turbulent
    # low end. Crossfade a half-second of overrun into the loop head.
    wind = air(8.5, 631, 47, 370, .1, 0)
    jet = air(8.5, 27, 540, 4000, .1, 0)
    for i in range(len(wind)):
        t = i / RATE
        a = tau * 81 * t + 1.9 * sin(3.1 * t)
        b = tau * 84.2 * t + 2.2 * sin(3.9 * t)
        spool = sin(a) + .74 * sin(b) + .34 * sin(9 * a) + .21 * sin(10 * b)
        wind[i] = wind[i] * (1 + .21 * sin(7 * t)) + .145 * jet[i] + .061 * spool
    for i in range(RATE // 2):
        x = i / (RATE // 2)
        wind[i] = wind[i] * sqrt(x) + wind[i + 8 * RATE] * sqrt(1 - x)
    return wind[:8 * RATE]


def effects():
    boost = air(1.8, 661, 41, 680, .18, 1.4)
    place(boost, .06, air(1.6, 45, 380, 4400, .13, 2.6), .46)
    place(boost, 0, strike(49, .85, 2., 6), .19)
    for i in range(len(boost)):
        t = i / RATE
        phase = tau * (450 * t - 56 * (1 - exp(-5 * t)))
        boost[i] += .066 * sin(phase + .67 * sin(phase)) * sin(tau * t / 3.6) ** 3
    yield "boost", boost, .088, .33

    impact = air(1.4, 91, 60, 2300, .002, 6)
    place(impact, 0, strike(43, 1.2, 4.4, 5), .79)
    for at, pitch, strength in ((.007, 183, .44), (.048, 401, .22), (.184, 333, .14), (.29, 205, .08)):
        place(impact, at, plate(pitch, 1.), strength)
    chamber(impact, .43)
    yield "impact", impact, .104, .43

    lock = air(1.6, 36, 650, 3100, .035, 10)
    place(lock, .04, strike(127, .6, 1., 12), .74)
    place(lock, .11, strike(174, .3, .7, 24), .52)
    place(lock, .125, plate(440, 1.4), .28)
    place(lock, .26, plate(587.33, 1.31), .37)
    chamber(lock, .32)
    yield "lock", lock, .066, .36

    warning = silence(.5)
    for at in (0, .206):
        for i in range(3800):
            p = tau * 392 * i / RATE
            warning[round(at * RATE) + i] = min(1., i / 180, (3800 - i) / 420) * (
                sin(p + .73 * sin(2 * p)) + .44 * sin(1.064 * p))
    chamber(warning, .17)
    yield "warning", warning, .067, .28

    radio = air(.6, 47, 940, 3200, .002, 4.)
    for i in range(len(radio)):
        t = i / RATE
        radio[i] *= .13 + .87 * abs(sin(33 * t + sin(114 * t))) ** 5
    place(radio, .004, strike(367, .1, .47, 60), .74)
    place(radio, .42, air(.13, 20, 670, 2900, .001, 28), .66)
    yield "radio", radio, .053, .23

    fail = air(3.2, 93, 26, 680, .045, 1.66)
    place(fail, 0, strike(37, 2.78, 4.8, 2.4), .87)
    place(fail, 0, plate(109, 2.8), .19)
    for i in range(len(fail)):
        t = i / RATE
        phase = tau * (43 * t + 60 * (1 - exp(-1.6 * t)))
        fail[i] += .27 * sin(phase + 2 * sin(1.506 * phase)) * sin(tau * t / 6.4) ** 2
    chamber(fail, .54)
    yield "fail", fail, .105, .52

    extraction = silence(4.)
    place(extraction, 0, strike(44, 2., 3., 3.), .84)
    place(extraction, .07, plate(293.66, 3.6), .28)
    for i, key in enumerate((41, 48, 57, 62, 67, 69)):
        place(extraction, .12 * i, string(key, 3.25), .17)
    chamber(extraction, .49)
    yield "extraction", extraction, .119, .48


def write(path, samples, rms, ceiling, loop):
    # Strip subsonic drift from phase modulation before the soft limiter.
    # Prime the filter with the last 100 ms so the loop joins cleanly.
    dc = 0.
    cutoff = 1 - exp(-tau * 18 / RATE)
    if loop:
        for sample in samples[-RATE // 10:]:
            dc += cutoff * (sample - dc)
    for i, sample in enumerate(samples):
        dc += cutoff * (sample - dc)
        samples[i] -= dc
    if not loop:
        for i in range(1800):
            samples[-1 - i] *= i / 1800
    drive = rms / (ceiling * sqrt(sum(x * x for x in samples) / len(samples)))
    pcm = array("h", (round(32767 * ceiling * tanh(x * drive)) for x in samples))
    if sys.byteorder == "big":
        pcm.byteswap()
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, RATE, len(pcm), "NONE", ""))
        stream.writeframes(pcm.tobytes())


def build(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / "score.wav", score(), .135, .44, True)
    write(folder / "turbines.wav", turbines(), .085, .30, True)
    for name, samples, rms, ceiling in effects():
        write(folder / (name + ".wav"), samples, rms, ceiling, False)
