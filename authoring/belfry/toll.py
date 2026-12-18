"""Original mono bell strike. The game positions each blow at the contact."""
from array import array
from math import exp, sin, tau
from random import Random
import sys
import wave


def sound(path, seed):
    rate = 32000
    rng = Random(seed)
    # Frequency ratio, excitation, decay in seconds and doublet separation.
    # A slow beat on the low modes continues after the bright rim dies out.
    modes = [
        (.498, .52, 1.82, .46), (1., .86, 1.36, .86), (1.192, .51, 1.05, 2.71),
        (1.504, .279, .79, 1.32), (2.017, .72, .62, 1.89), (2.725, .23, .55, 3.08),
        (3.034, .37, .392, 6.55), (3.952, .26, .317, 2.39), (5.498, .28, .217, 8.28),
        (6.914, .225, .171, 13.42), (8.19, .145, .153, 4.77), (11.733,.114,.117,23.84),
        (13.38,.146,.069,37.93), (19.16,.061,.057,16.28), (25.28,.074,.024,27.92),
    ]
    n = int(rate*6.8)
    signal = [0.]*n
    for ratio, gain, decay, split in modes:
        speed = exp(-1/(rate*decay))
        angle = rng.random()*tau
        phase = rng.random()*tau
        f = tau*147.32*ratio/rate
        g = f+tau*split/rate
        for i in range(min(n, int(8.7*decay*rate))):
            signal[i] += gain*(sin(angle+f*i)+.57*sin(phase+g*i))
            gain *= speed
    for i in range(n):
        if i < rate//8:
            signal[i] += .89*(rng.random()-.5)*exp(-125*i/rate)
        signal[i] *= min(1., i/28, (n-i-1)/(.28*rate))
    # Reflections from the stone returns are low-pass filtered and staggered.
    for delay, gain in ((.037,.123),(.083,-.087),(.129,.066),(.203,.039)):
        first = int(delay*rate)
        history = 0.
        for i in range(first,n):
            history += .29*(signal[i-first]-history)
            signal[i] += gain*history
    level = 26300/max(map(abs, signal))
    samples = array("h", (round(level*x) for x in signal))
    if sys.byteorder != "little":
        samples.byteswap()
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1,2,rate,0,"NONE","not compressed"))
        stream.writeframes(samples.tobytes())
