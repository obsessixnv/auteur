"""Offline instrument and room primitives for The Last Sounding.

The sample clock, noise streams and note onsets are local to the composition.
Every sound starts here. The runtime only needs the rendered PCM.
"""
from functools import lru_cache
import hashlib
from pathlib import Path
import wave

import numpy as np

RATE = 24_000
TAU = np.pi * 2
F = np.float32


def rng(tag):
    return np.random.default_rng(int.from_bytes(hashlib.sha256(str(tag).encode()).digest()[:8], "little"))


def samples(seconds):
    return int(round(seconds * RATE))


def clock(seconds):
    return np.arange(samples(seconds), dtype=np.float64) / RATE


def db(decibels):
    return 10 ** (decibels / 20)


def note(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def norm(x, peak=1):
    return (x * (peak / max(np.max(np.abs(x)), 1e-10))).astype(F)


def window(t, points):
    times, heights = zip(*points)
    return np.interp(t, times, heights).astype(F)


def envelope(t, rise, decay, release=0.026):
    """Strike an object. The exponential time is the time to lose 63%."""
    attack = np.minimum(1, t / max(rise, 1/RATE))
    end = np.minimum(1, (t[-1] - t) / max(release, 1/RATE))
    return (attack * np.exp(-np.maximum(0, t-rise) / decay) * end).astype(F)


def fade(x, rise=.002, fall=.02):
    n = min(len(x), max(1, samples(rise)))
    x[:n] *= np.sin(np.linspace(0, np.pi/2, n)) ** 2
    n = min(len(x), max(1, samples(fall)))
    x[-n:] *= np.sin(np.linspace(np.pi/2, 0, n)) ** 2
    return x


def colour(x, points):
    """Magnitude curve at arbitrary frequencies. Useful for resonant bodies."""
    hz, amps = zip(*points)
    buf = np.fft.rfft(x)
    buf *= np.interp(np.fft.rfftfreq(len(x), 1/RATE), hz, amps)
    return np.fft.irfft(buf, n=len(x)).astype(F)


def band(rand, t, low, high, roll=.55):
    """A continuous band-limited texture with no discontinuity at a loop seam."""
    x = rand.standard_normal(len(t), dtype=F)
    lf = max(0, low * (1 - roll))
    hf = min(RATE * .499, high * (1 + roll))
    return norm(colour(x, [(0,0), (lf,0), (low,1), (high,1), (max(hf,high+1),0)]))


def osc(freq, t, phase=0):
    if np.ndim(freq):
        p = np.cumsum(freq, dtype=np.float64) / RATE
    else:
        p = t * freq
    return np.sin(TAU * p + phase).astype(F)


def bend(t, f0, f1, settle=.04):
    return osc(f1+(f0-f1)*np.exp(-t/settle), t)


def spectrum(rand, t, hz, ratios, amps, decays, attack=.0016, spread=.002):
    """A bank of independently damped modes with a small impact pitch drift."""
    result = np.zeros(len(t), F)
    for partial, amp, decay in zip(ratios, amps, decays, strict=True):
        f = hz * partial * rand.uniform(1-spread, 1+spread)
        if f >= RATE * .47:
            continue
        p = TAU * f * (t + .00008*(1-np.exp(-58*t))) + rand.uniform(-.35,.35)
        result += np.sin(p).astype(F) * (amp * envelope(t, attack, decay))
    return norm(result)


def add(track, sound, at, level=1., loop=False):
    """Add a mono source. Let the natural decay wrap in a repeating scene."""
    i = samples(at)
    if loop:
        i %= len(track)
    elif i < 0:
        sound = sound[-i:]
        i = 0
    while i < len(track) and len(sound):
        n = min(len(track)-i, len(sound))
        track[i:i+n] += sound[:n] * level
        if not loop:
            return
        i = 0
        sound = sound[n:]


def stereo(track, sound, at, level, pan=0, loop=True):
    """Equal-power pan, with at most a head's width of interaural delay."""
    a = (pan + 1) * np.pi/4
    add(track[0], sound, at+max(0,pan)*.00057, np.cos(a)*level, loop)
    add(track[1], sound, at-min(0,pan)*.00057, np.sin(a)*level, loop)


@lru_cache(maxsize=24)
def impulse(room, side):
    # Early returns mark rough dimensions. The stone returns the low modes for longer.
    rt, gap = {
        "yard": (.74,.031), "nave": (3.4,.046), "gate": (1.87,.023),
        "vault": (5.18,.063), "ship": (.45,.009)
    }[room]
    rand = rng((room, side))
    t = clock(rt)
    r = np.maximum(0, t-gap)
    body = band(rand,t,135,1450) * np.exp(-r*6.8/rt)
    dark = band(rand,t,57,370) * np.exp(-r*5.4/rt)
    high = band(rand,t,1500,7350) * np.exp(-r*11/rt)
    ir = (body+.33*dark+.64*high) * np.clip((t-gap)/.043,0,1)
    ir *= .89 / np.linalg.norm(ir)
    for i, dt in enumerate([1., 1.53, 2.13, 2.61, 3.03, 3.81]):
        ir[samples(dt*gap+rand.uniform(.0001,.004))] += (-1)**i * .27 * .81**i
    return (ir / np.sqrt(np.dot(ir,ir))).astype(F)


def reverb(x, room, side=0, loop=False):
    ir = impulse(room, side)
    size = len(x) if loop else 1 << (len(x)+len(ir)-2).bit_length()
    product = np.fft.rfft(x, size) * np.fft.rfft(ir, size)
    return np.fft.irfft(product,n=size)[:len(x)].astype(F)


def tidy(x, peak, width=.0):
    """Remove rumble and restrict very high partials before a restrained soft knee."""
    def shape(y):
        return colour(y, [(0,0),(24,0),(42,.82),(75,1),(8350,1),(10900,.53),(11800,0)])
    if x.ndim == 1:
        x = shape(x)
    else:
        x = np.stack([shape(y) for y in x])
        if width:
            sides = (x[0]-x[1]) * (.5*width)
            x[0] += sides
            x[1] -= sides
    return norm(np.tanh(norm(x, 1.23)), peak)


def write(path: Path, signal):
    assert signal.ndim == 1 or (signal.ndim==2 and signal.shape[0]==2)
    assert np.isfinite(signal).all() and np.max(np.abs(signal)) <= 1
    pcm = np.rint(signal.T * 32767).astype("<i2")
    assert pcm.nbytes + 44 < 16 * 1024**2
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as file:
        file.setnchannels(signal.ndim)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(pcm.tobytes())
    return f"{path.stem:14} {len(pcm)/RATE:6.2f}s  peak {20*np.log10(abs(signal).max()):5.1f} dB  rms {10*np.log10(np.mean(signal**2)):5.1f} dB"
