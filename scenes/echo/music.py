#!/usr/bin/env python3
"""Rebuild the Alpine Waltz with the Python standard library.

provider fixture
prompt Plucked zither, bass and brushed drum in three. Alpine wind, finches
       and two tuned peals, a dark bronze bourdon and a small bright sister.
seed 50521
cost 0
"""
from math import cos, exp, sin, tau
from pathlib import Path
import random
import struct
import wave

ROOT = Path(__file__).resolve().parent
SEED = 50521
RATE = 24000
BEAT = RATE // 2

# D4 through F sharp 5. MIDI pitches are given without transposition.
NOTES = dict(d=62, e=64, fs=66, g=67, a=69, b=71, cs=73, high_d=74, high_e=76, high_fs=78)


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def save(name, channels, target):
    """Use one gain for both ears. Check the join on either side of the loop."""
    gain = target / max(max(map(abs, c)) for c in channels)
    assert all(abs(c[-1] - c[0]) * gain < .018 for c in channels)
    data = b''.join(struct.pack('<h', round(s * gain * 32767))
                    for pair in zip(*channels) for s in pair)
    with wave.open(str(ROOT / 'wav' / (name + '.wav')), 'wb') as out:
        out.setparams((len(channels), 2, RATE, 0, 'NONE', 'uncompressed'))
        out.writeframes(data)
    print(f'{name:10} {len(channels)} ch  {len(channels[0]) / RATE:.3f} s  peak {target:.2f}')


def strike(f, seconds, attack, modes):
    """Damped, slightly split resonances with independent decay rates."""
    out = [0.] * round(seconds * RATE)
    for partial, level, damping in modes:
        phase = tau * f * partial / RATE
        decay = exp(-damping / RATE)
        for i in range(len(out)):
            out[i] += level * sin(phase * i)
            level *= decay
    release = min(len(out) // 3, RATE // 10)
    for i in range(round(attack * RATE)):
        out[i] *= i / (attack * RATE)
    for i in range(release):
        out[-1-i] *= i / release
    return out


def add(out, src, start, gain):
    # Wrap every note tail at the end of the bar into the beginning.
    for i, sample in enumerate(src):
        out[(start + i) % len(out)] += sample * gain


def bells():
    # The low voice has a humming octave and more bronze in its attack.
    # The smaller bell emphasises its third partial.
    for name, note in NOTES.items():
        low = note <= 67
        modes = [(.5, .25 if low else .1, 2.8), (1, 1, 2.72), (1.004, .41, 3.2),
                 (2.002, .32, 4.1), (2.997, .14 if low else .27, 4.6),
                 (2.71, .31 if low else .16, 8), (4.175, .19, 13),
                 (5.43, .14, 25), (7.66, .14, 42), (10.31, .06, 65)]
        dry = strike(hz(note), 1.31, .002, modes)
        out = [0.] * round(1.7 * RATE)
        for delay, gain in [(0, 1), (.061, .082), (.173, .16), (.223, .069), (.377, .045)]:
            add(out, dry, round(delay * RATE), gain)
        save(name, [out], .56)


def waltz():
    """D6, G6, Em7, A7. The two players choose when to sound the top line."""
    ears = [[0.] * (12 * BEAT) for _ in range(2)]
    rng = random.Random(SEED)

    def seat(sound, beat, gain, pan):
        start = round(beat * BEAT)
        for c, channel in enumerate(ears):
            side = (2 * c - 1) * pan
            add(channel, sound, start, gain * (1 + side))
            add(channel, sound, start + (1577 if c else 2129), gain * .104 * (1 - side))
            add(channel, sound, start + (4661 if c else 3911), gain * .059)

    bass = [(1, 1, 3.25), (2, .57, 4.75), (3.002, .26, 6), (4, .08, 9)]
    gut = [(1, 1, 6.8), (1.004, .35, 7), (2.001, .36, 10), (3.004, .22, 12),
           (4.007, .14, 13), (5.005, .075, 24), (7.01, .088, 34)]
    for bar, (root, answer, chord) in enumerate([
        (38, 45, [54, 57, 62, 71]), (43, 38, [55, 59, 62, 64]),
        (40, 47, [55, 59, 62, 67]), (33, 38, [55, 57, 61, 64]),
    ]):
        origin = 3 * bar
        seat(strike(hz(root), .89, .008, bass), origin, .91, 0)
        seat(strike(hz(answer), .55, .013, bass), origin + 2.02, .59, 0)
        # On the last weak beat the zither answers A7 with the tonic.
        cadence = [54, 57, 62, 66] if bar == 3 else chord
        for beat, weight, pitches in [(1.012, .32, chord), (2.0, .254, cadence)]:
            for i, pitch in enumerate(pitches):
                seat(strike(hz(pitch), .52, .0025, gut), origin + beat + i * .017,
                     weight, -.29 + .14 * i)
        for time, i in [(.515, 1), (1.525, 3), (2.54, 2)]:
            pitch = cadence[i] if time >= 2 else chord[i]
            seat(strike(hz(pitch), .5, .004, gut), origin + time, .255, -.26)
        drum = []
        for i in range(RATE // 3):
            t = i / RATE
            drum.append(sin(tau * (63 * t + 2.8 * (1 - exp(-t * 44)))) * exp(-20 * t))
        seat(drum, origin, .63, 0)
        for j in range(6):
            brush = []
            prev = 0.
            for i in range(RATE // 7):
                t = i / RATE
                noise = rng.uniform(-1, 1)
                brush.append((noise - prev) * exp(-35 * t) * min(1, t * 170))
                prev = noise
            seat(brush, origin + j * .5 + .01 * (j % 2), .046 if j % 2 else .069, .26)
    save('waltz', ears, .239)


def valley():
    """Two independent, gently swept noise bands and a distant finch duet."""
    rng = random.Random(SEED + 1)
    ears = []
    for side in (-1, 1):
        noise = [rng.uniform(-1, 1) for _ in range(RATE * 8)]
        out = []
        lo = hi = air = 0.
        # Warm up on the end of this exact noise loop to avoid a discontinuity.
        for i in range(-RATE, len(noise)):
            a = tau * i / len(noise)
            hi += (.058 + .022 * cos(3 * a + side)) * (noise[i] - hi)
            lo += .016 * (hi - lo)
            air += .212 * (noise[i] - air)
            gust = .76 + .2 * sin(2 * a + .68 * side) + .21 * cos(3 * a - side)
            if i >= 0:
                out.append((hi - lo + .098 * (air - hi)) * gust)
        ears.append(out)
    for when, pan in [(.19, -.58), (3.46, .74), (6.88, -.34)]:
        for i, offset in enumerate([0, .154, .36]):
            chirp = []
            n = round(RATE * (.12 if i != 2 else .21))
            phase = 0
            for j in range(n):
                t = j / n
                f = 2170 + 279 * pan + 420 * i + 346 * sin(t * 4.8) - 735 * t * t
                phase += tau * f / RATE
                chirp.append(sin(phase) * sin(t * tau * .5) ** 2)
            for c, channel in enumerate(ears):
                add(channel, chirp, round(RATE * (when + offset)), .067 * (1 + (2*c-1)*pan))
    save('valley', ears, .089)


if __name__ == '__main__':
    (ROOT / 'wav').mkdir(exist_ok=True)
    bells()
    waltz()
    valley()
