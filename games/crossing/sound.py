"""Night Crossing. Original 16-bar score, wind, cable wheels and station signals."""
from array import array
from functools import lru_cache
from math import exp, pi, sin, tau
from pathlib import Path
from random import Random
import sys
import wave

RATE = 24000
EIGHTH = 5/16  # 6/8 at 64 dotted quarters per minute. Sixteen bars in 30 seconds.

# Bass and four fretted notes, then (melody pitch, length in eighths).
# The opening A-D-F# call returns on the high strings before the turn to B minor.
BARS = (
    ((38,45,54,57,62), ((57,1),(62,1),(66,2),(64,1),(62,1))),
    ((47,50,55,59,62), ((59,3),(57,1),(62,2))),
    ((47,54,57,62,66), ((66,2),(64,1),(62,2),(57,1))),
    ((45,52,55,57,61), ((64,3),(61,2),(0,1))),
    ((42,50,54,57,62), ((57,1),(62,1),(66,2),(69,2))),
    ((43,50,55,59,62), ((71,2),(69,1),(66,1),(64,1),(62,1))),
    ((40,47,52,55,62), ((67,2),(64,1),(62,2),(59,1))),
    ((45,52,55,57,61), ((61,1),(64,2),(69,2),(0,1))),
    ((47,50,54,59,62), ((66,2),(62,1),(59,1),(61,1),(62,1))),
    ((45,50,54,57,62), ((69,3),(66,2),(64,1))),
    ((43,50,54,59,62), ((62,1),(67,1),(71,2),(69,1),(66,1))),
    ((42,50,54,57,62), ((64,1),(66,2),(62,2),(57,1))),
    ((40,47,52,55,62), ((64,2),(67,1),(66,2),(59,1))),
    ((43,50,55,59,62), ((59,1),(62,1),(64,1),(67,3))),
    ((45,52,55,57,61), ((69,2),(64,1),(61,2),(64,1))),
    ((38,45,54,57,62), ((62,4),(0,2))),
)


@lru_cache(maxsize=32)
def string_cycle(key, bowed):
    # The body boosts certain bands no matter which string plays. Keep the
    # bridge overtones below Nyquist and suppress nodes near the picking hand.
    frequency = 440 * 2**((key-69)/12)
    modes = ((280,85,1.3),(475,110,1.2),(950,150,.7),(2250,410,1.15)) if bowed else (
        (103,26,.95),(202,54,1.5),(396,88,.75),(880,115,.45))
    cycle = [0.]*2048
    for h in range(1,min(30,int(11000/frequency))+1):
        gain = .65+sum(level/(1+((frequency*h-center)/width)**2) for center,width,level in modes)
        gain *= (1/h if bowed else sin(h*.63)/h**1.25)
        for i in range(len(cycle)):
            cycle[i] += gain*sin(tau*i*h/len(cycle)+.48*h*h)
    scale = (.62*len(cycle)/sum(x*x for x in cycle))**.5
    return [x*scale for x in cycle]


def note(key, seconds, voice):
    pitch = tau * 440 * 2**((key-69)/12)
    cycle = string_cycle(key,voice=="bow") if voice in ("bow","pluck") else None
    out = array("f")
    random = Random(53*key).random
    rough = 0.
    for i in range(round(seconds*RATE)):
        t = i/RATE
        x = pitch*t
        if voice == "bow":
            # A second string is slightly sharp. Independent
            # vibrato and breath in the bow soften the fast changes of direction.
            a = x + pitch*(.00035*exp(-28*t)+.00021*sin(tau*5.2*t)*min(1,5*t))
            b = x*1.0031 + pitch*.00023*sin(tau*4.85*t+.4)
            rough += .35*(random()-.5-rough)
            tone = .77*cycle[round(2048*a/tau)%2048] + .56*cycle[round(2048*b/tau)%2048]
            tone += rough*(.6*exp(-18*t)+.18)
            env = min(1,t/.071,(seconds-t)/.125)*(.84+.16*sin(pi*t/seconds))
        elif voice == "pluck":
            # Pick noise, a brief pitch bend and quicker decay of the high modes.
            x += pitch*.00020*(1-exp(-31*t))
            bright = cycle[round(2048*x/tau)%2048]
            tone = bright*exp(-4.3*t) + .62*sin(x)*(1-exp(-9*t))
            rough += .43*(random()-.5-rough)
            tone += 1.05*rough*exp(-130*t)
            env = min(1,t*430,(seconds-t)*20)*exp(-3.3*t/seconds)
        elif voice == "horn":
            # The distress reed sags as the air runs out.
            x *= 1-.022*t/seconds
            tone = sin(x)+.36*sin(3*x)+.16*sin(5*x)+.23*sin(1.015*x)
            env = min(1,t*48,(seconds-t)*11)
        else:
            tone = sin(x)+.32*sin(2.69*x)*exp(-8*t)+.15*sin(4.08*x)*exp(-14*t)
            env = min(1,t*510,(seconds-t)*24)*exp(-5*t/seconds)
        out.append(tone*env)
    return out


def score():
    length = 30*RATE
    left, right = [0.]*length, [0.]*length
    strings = lru_cache(maxsize=64)(note)

    def play(at, key, duration, level, pan, voice):
        first = round(at*RATE)
        l, r = level*(1-pan), level*(1+pan)
        for i, sample in enumerate(strings(key,duration,voice)):
            j = (first+i)%length
            left[j] += l*sample
            right[j] += r*sample

    for bar, (chord,line) in enumerate(BARS):
        start = bar*6*EIGHTH
        solo = 4 <= bar < 8
        # Slightly late offbeats. Leave space around the guitar solo.
        for beat, string in enumerate((0,2,3,1,4,2) if bar%2==0 else (0,1,4,2,3,1)):
            if solo and beat in (2,4,5):
                continue
            at = start + beat*EIGHTH + (0,.012,.006,.003,.014,.009)[beat]
            level = (.54,.24,.21,.38,.20,.17)[beat]
            play(at,chord[string],1.7 if beat%3==0 else 1.14,level,-.24,"pluck")
        if solo:
            play(start,chord[0]+12,1.78,.27,.15,"bow")
        at = start+.018
        for key, beats in line:
            if key:
                if solo:
                    play(at,key+12,1.15,.35,.18,"pluck")
                else:
                    play(at,key,beats*EIGHTH+.094,.33,.19,"bow")
            at += beats*EIGHTH
    # Short, unequal early reflections. Wrap the last bar's tails into bar one.
    def room(dry, far, lag):
        for i, sample in enumerate(dry):
            yield sample + .17*far[i-lag] + .10*dry[i-3201] + .07*far[i-6077]
    return zip(room(left,right,1083),room(right,left,1621))


def wind(count, seed):
    # Pre-roll the same tail so the low-pass filters are already in motion at zero.
    rng = Random(seed)
    noise = [rng.random()-.5 for _ in range(count)]
    low = high = 0.
    for i in range(-2400,count):
        high += .11*(noise[i]-high)
        low += .015*(high-low)
        if i >= 0:
            yield low*5 + (high-low)*.47


def air():
    # Integral cycles over eight seconds, with a soft thud at each wheel joint.
    n = 8*RATE
    for i,(l,r) in enumerate(zip(wind(n,173),wind(n,179))):
        x = tau*i/n
        phase = 587*x + .25*sin(5*x)
        roll = .064*sin(phase)+.022*sin(2*phase)+.043*sin(3*phase)*(1+.45*sin(12*x))
        roll += .079*sin(870*x)*(max(0,sin(12*x))**20)
        level = .79+.19*sin(2*x)+.12*sin(5*x)
        yield roll+l*level,roll+r*level


def signals():
    for name, duration, voice, strikes in (
        ("warning",.60,"bell",((0,76,.32,.88),(.19,76,.37,.76))),
        ("chime",1.56,"bell",((0,81,1.3,.80),(.085,86,1.45,.57))),
        ("distress",1.19,"horn",((0,69,.31,.9),(.32,66,.31,.83),(.66,61,.49,.8))),
        ("arrival",2.35,"bell",((0,74,1.3,.72),(.16,78,1.4,.74),(.31,81,1.5,.7),(.6,86,1.7,.76))),
    ):
        data = [0.]*round(duration*RATE)
        for at, key, seconds, level in strikes:
            for j, sample in enumerate(note(key,seconds,voice),round(at*RATE)):
                data[j] += level*sample
        yield name, data
    gust = []
    for i, sample in enumerate(wind(2*RATE,317)):
        t = i/RATE
        sweep = sin(tau*t/4)**2
        whistle = sin(tau*(310*t+60*t*t-20*t**3))
        gust.append((sample+.05*whistle)*sweep*(1+.18*sin(14*t)))
    yield "gust", gust
    brake = []
    for i, sample in enumerate(wind(RATE,59)):
        t = i/RATE
        rub = .09*sin(tau*(470*t-160*t*t)+.7*sin(90*t))
        clack = .53*sin(tau*106*t)*exp(-42*t)
        brake.append((sample+rub+clack)*min(1,t*300)*(1-t)**2)
    yield "brake", brake


def build(dest: Path) -> str:
    """Write PCM clips under the project root and return world declarations."""
    folder = dest/"audio"
    folder.mkdir(exist_ok=True,parents=True)
    lines = []

    def save(name, samples, peak, channels=1):
        values = array("f",(v for frame in samples for v in frame) if channels==2 else samples)
        scale = peak*32767/max(map(abs,values))
        pcm = array("h",(round(sample*scale) for sample in values))
        if sys.byteorder != "little":
            pcm.byteswap()
        with wave.open(str(folder/(name+".wav")),"wb") as target:
            target.setparams((channels,2,RATE,len(values)//channels,"NONE",""))
            target.writeframes(pcm.tobytes())
        lines.append(f"sound.{name} audio/{name}.wav\n")

    save("crossing",score(),.55,2)
    save("air",air(),.29,2)
    levels = {"gust":.45, "distress":.245}
    for name, data in signals():
        save(name,data,levels.get(name,.33))
    return "".join(lines)
