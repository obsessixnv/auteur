"""Original Saltline cues. Build local PCM from oscillators and seeded noise."""
from array import array
from functools import cache, partial
from math import cos, exp, sin, sqrt, tanh, tau
from random import Random
import sys
import wave


RATE = 16000
MUSIC = 8000  # all pitched parts stay below 3 kHz
HOP = RATE // 10  # six simulation ticks


def track(seconds, rate=RATE):
    return [0.] * round(seconds * rate)


def put(dest, when, voice, gain=1., rate=RATE):
    """Wrap the tail of a note onto the beginning of a looping track."""
    start = round(when * rate) % len(dest)
    for i, x in enumerate(voice, start):
        dest[i % len(dest)] += x * gain


def band(rng, seconds, lo, hi):
    """Turbulence through two one-pole filters, with the low band removed."""
    a = 1 - exp(-tau * lo / RATE)
    b = 1 - exp(-tau * hi / RATE)
    x = y = 0.
    noise = track(seconds)
    for i in range(len(noise)):
        x += b * (rng.random() * 2 - 1 - x)
        y += a * (x - y)
        noise[i] = x - y
    return noise


def burst(rng, seconds, lo, hi, decay, rise=.002):
    noise = band(rng, seconds, lo, hi)
    for i, x in enumerate(noise):
        t = i / RATE
        noise[i] = x * min(1., t/rise, (seconds-t)*15) * exp(-decay*t)
    return noise


def ring(hz, seconds, decay, bend=0):
    """A damped mode with an initial pitch drop of 'bend' Hz."""
    wavelet = track(seconds)
    for i in range(len(wavelet)):
        t = i / RATE
        phase = tau * (hz*t + bend*(1-exp(-33*t))/33)
        wavelet[i] = sin(phase) * exp(-t*decay) * min(1., 900*t, 24*(seconds-t))
    return wavelet


play = partial(put, rate=MUSIC)


def bow(key, seconds, attack):
    """Slow bow pressure, two slightly different pitches and a breathy octave."""
    data = track(seconds, MUSIC)
    hz = 440 * 2 ** ((key - 69) / 12)
    for i in range(len(data)):
        t = i / MUSIC
        pressure = min(1., t/attack, (seconds-t)/(seconds*.51))
        phase = tau*hz*t + .055*sin(30*t) + .21*sin(2*t)
        data[i] = pressure * (.64*sin(phase) + .36*sin(1.0028*phase+.3)
                              + .27*sin(2*phase-.6) + .13*sin(3*phase+.3))
    return data


def keys(key, seconds):
    """Damped, slightly inharmonic piano strings."""
    hz = 440 * 2 ** ((key-69)/12)
    voice = track(seconds, MUSIC)
    for i in range(len(voice)):
        t = i / MUSIC
        p = tau*hz*t
        decay = exp(-1.28*t)
        voice[i] = (sin(p) + .34*sin(1.003*p) + decay*(.43*sin(2.005*p)
                     + .21*sin(3.017*p) + .13*sin(5.056*p))) * decay * min(1., t*150)
    return voice


def space(dry, loop):
    """Short early reflections and two different decaying stereo tails."""
    sides = []
    for near, far in ((263, 1423), (397, 1811)):
        wet = dry.copy()
        for i, x in enumerate(dry):
            a = wet[i-near] if loop or i >= near else 0
            b = wet[i-far] if loop or i >= far else 0
            wet[i] = x + .24*a + .47*b
        if loop:
            # Prime the taps across the splice with the previous pass.
            for i in range(min(len(dry), 12*far)):
                wet[i] = dry[i] + .24*wet[i-near] + .47*wet[i-far]
        sides.append(wet)
    return sides


def crossing():
    # 8 bars at 50 bpm. Leave a rest after the first call. Its last three
    # notes recur, displaced by a beat, as the low strings climb out of D.
    music = track(8 * 4.8, MUSIC)
    chords = ((38, 45, 52), (34, 41, 50), (33, 48, 53), (36, 43, 52),
              (31, 46, 53), (34, 41, 57), (33, 50, 52), (33, 43, 50))
    drum = ring(48, 1.2, 5.7, 74)
    put(drum, .008, ring(85, .58, 11., 125), .33)
    put(drum, 0, burst(Random(87), .58, 62, 900, 12), .6)
    drum = drum[::2]
    sustain, strike = cache(bow), cache(keys)
    for bar, (bass, fifth, top) in enumerate(chords):
        at = 4.8*bar
        play(music, at-.29, sustain(bass, 6.05, .96), .59)
        play(music, at+.14, sustain(fifth, 5.26, 1.31), .29)
        play(music, at+.87, sustain(top, 4.94, 1.92), .28)
        play(music, at, drum, .54)
        if 1 <= bar <= 6:
            play(music, at+1.79, drum, .29)
            play(music, at+2.42, drum, .38)
        if 3 <= bar <= 5:
            play(music, at+3.9, drum, .23)
    for beat, key in ((.33, 69), (1.45, 64), (2., 65), (3.5, 62), (7.5, 57),
                      (8.5, 65), (9., 67), (11.54, 60), (12., 64), (13.5, 62),
                      (16.5, 70), (17., 69), (18., 65), (19.5, 62), (21., 60),
                      (22.5, 57), (24., 64), (25., 65), (26.5, 62), (29., 57)):
        play(music, beat*1.2, strike(key, 3.8), .41 if key < 68 else .32)
    return space(music, True)


def shore():
    """Different surf in each ear, with a slower crosswind between swells."""
    rng = Random(4107)
    sides = []
    common = band(rng, 17, 47, 270)
    for side in (-1, 1):
        sea = band(rng, 17, 108, 1280)
        spray = band(rng, 17, 690, 5400)
        for i in range(len(sea)):
            t = tau*i/len(sea)
            swell = .5 + .31*sin(3*t+.47*side) + .19*sin(5*t-.3*side)
            gust = .7 + .28*sin(2*t-.7)
            sea[i] = (.94*gust*common[i] + (.21+.38*swell)*sea[i]
                      + (.028+.109*swell*swell)*spray[i])
        sides.append(sea)
    return sides


def taper(data, hop):
    """Equal-gain fades at the two ends of an overlapping engine cycle."""
    overlap = len(data)-hop
    for i in range(overlap):
        fade = .5-.5*cos(tau*.5*i/overlap)
        data[i] *= fade
        data[i+hop] *= 1-fade
    return data


def diesel(order, half):
    # Inline six, three firing strokes per revolution. In six ticks this
    # pitch advances by 'order' half turns of the exhaust pressure wave.
    rng = Random(621*order+half)
    growl = band(rng, .15, 72, 540)
    knock = band(rng, .15, 540, 2650)
    for i, x in enumerate(growl):
        t = i / RATE - .025
        p = tau * (order*5*t + half*.5)
        cycle = p + .039*sin(p/3) + .022*sin(57*t)
        port = (.5+.5*cos(cycle))**4
        exhaust = (.83*sin(cycle)+.48*sin(2*cycle-.4)+.27*sin(3*cycle-1)
                   + .16*sin(4*cycle+.15))
        growl[i] = (exhaust*(1+.11*sin(cycle/2)) + x*(.54+port)
                    + knock[i]*(.043+.52*port))
    return growl


def tyres(seed):
    rng = Random(seed)
    road = band(rng, .4, 82, 750)
    wet = band(rng, .4, 580, 4500)
    for i, x in enumerate(road):
        t = i / RATE
        road[i] = x + .27*wet[i] + .055*sin(521*t+1.6*sin(55*t))
    for _ in range(5):
        put(road, rng.random()*.32, burst(rng, .073, 540, 3200, 68), .18)
    return road


def drum(pitch, payout=False):
    """Meshing gears through the winch casing, plus the pawl on payout."""
    rng = Random(323 + pitch)
    metal = band(rng, .26, 170, 1400)
    for i, x in enumerate(metal):
        t = i/RATE-.03
        p = tau*pitch*t + .31*sin(tau*15*t)
        metal[i] = (.63*x + .17*sin(p) + .1*sin(1.99*p) + .066*sin(3*p)
                    + .24*sin(tau*95*t)) * (1+.16*cos(tau*25*t))
    if payout:
        for i in range(4):
            put(metal, .006+.05*i, ring(923, .043, 139, 344), .49)
    return metal


def iron(hz, seconds):
    data = track(seconds)
    for ratio, gain, decay in ((1, 1., 6), (2.38, .52, 8), (4.11, .38, 13),
                               (6.14, .23, 16), (8.5, .15, 23)):
        put(data, 0, ring(hz*ratio, seconds, decay, 14), gain)
    return data


def effects():
    rng = Random(1506)
    brake = burst(rng, .72, 470, 5600, 4.8, .03)
    put(brake, .015, ring(112, .37, 17, 191), .76)
    put(brake, .083, burst(rng, .53, 90, 660, 4.2, .07), 1.15)
    yield 'brake', brake, .081, .32

    clutch = iron(122, .34)
    put(clutch, .068, iron(91, .26), .61)
    put(clutch, .005, burst(rng, .3, 210, 2210, 16), 1.46)
    yield 'shift', clutch, .105, .39

    land = ring(44, 1.46, 5, 159)
    put(land, .018, ring(89, .78, 8.3, 151), .49)
    put(land, .002, burst(rng, .83, 91, 2200, 7.3), 1.47)
    put(land, .102, iron(174, .78), .32)
    put(land, .17, burst(rng, 1.17, 55, 180, 3.8, .09), 1.8)
    yield 'landing', land, .113, .45

    bump = ring(71, .76, 9.5, 132)
    put(bump, .007, burst(rng, .54, 72, 1300, 12.7), 1.81)
    put(bump, .053, iron(263, .68), .31)
    yield 'suspension', bump, .115, .46

    hook = iron(276, 1.18)
    put(hook, .038, iron(423, .78), .55)
    put(hook, .11, iron(161, .87), .92)
    put(hook, .112, burst(rng, .34, 840, 4700, 12), 1.36)
    yield 'hook', hook, .096, .37

    lock = iron(148, .56)
    put(lock, .048, iron(309, .49), .46)
    yield 'pawl', lock, .061, .23

    strain = band(rng, .84, 126, 1280)
    for i, x in enumerate(strain):
        t = i/RATE
        p = tau*(149*t + 54*t*t) + .6*sin(44*t)
        strain[i] = (.37*x + .32*sin(p) + .14*sin(2.42*p+.43*sin(72*t))) * (
            .58+.42*cos(93*t+16*t*t)) * min(1.,t*31,(.84-t)*6)
    yield 'strain', strain, .090, .285

    loose = track(.41)
    for when,hz in ((0,972),(.176,734)):
        put(loose, when, ring(hz,.157,7),.76)
        put(loose, when, ring(2*hz,.118,15),.19)
    yield 'loose', loose, .079, .24

    snap = burst(rng, 1.22, 234, 6700, 17)
    put(snap, .012, ring(59, .87, 7, 243), .7)
    put(snap, .026, ring(109, .83, 6, 483), .43)
    put(snap, .092, burst(rng, .57, 316, 2730, 9), .76)
    put(snap, .17, iron(313, .84), .2)
    yield 'snap', snap, .106, .42

    wash = burst(rng, 2.8, 39, 390, 1.5, .08)
    put(wash, .07, burst(rng, 2.5, 282, 4700, 1.42, .34), .34)
    put(wash, 0, ring(42, 1.46, 4, 87), .24)
    yield 'splash', wash, .087, .33


def resolve(safe):
    # The opening piano call finds F sharp on dry land. On failure it
    # sinks into the low strings, leaving the last interval unresolved.
    end = track(4.64, MUSIC)
    play(end, 0, ring(52 if safe else 39, 2., 2.6, 70)[::2], .76 if safe else .47)
    harmony = (38, 45, 54, 64) if safe else (31, 38, 46, 52)
    melody = (69, 64, 66, 74) if safe else (57, 52, 50, 45)
    for i, key in enumerate(harmony):
        play(end, .12*i, bow(key, 3.91, .54), .53-i*.078)
    for i, key in enumerate(melody):
        play(end, .03+.27*i, keys(key, 3.1), .46)
    return space(end, False)


def write(file, channels, rms, peak, loop, rate, hop):
    """Match levels before each cue is placed by the game's stereo mixer."""
    length = len(channels[0])
    for ch in channels:
        # Keep low-frequency energy from accumulating across layers.
        dc = 0.
        cutoff = 1-exp(-tau*20/rate)
        if loop:
            for x in ch[-rate//10:]:
                dc += (x-dc)*cutoff
        for i, x in enumerate(ch):
            dc += (x-dc)*cutoff
            ch[i] = x-dc
        if not loop and not hop:
            release = min(length//5, rate//15)
            for i in range(release):
                ch[-1-i] *= i / release
    power = sum(sum(x*x for x in ch) for ch in channels)/(length*len(channels))
    gain = rms / (sqrt(power)*peak)
    if hop:
        # Crossfade the finished samples. A limiter after the fades would
        # pump at the engine's six-tick update frequency.
        data = taper([peak*tanh(gain*x) for x in channels[0]], hop)
        pcm = array('h', (round(32767*x) for x in data))
    else:
        pcm = array('h', (round(32767*peak*tanh(gain*x)) for pair in zip(*channels) for x in pair))
    if sys.byteorder == 'big':
        pcm.byteswap()
    with wave.open(str(file), 'wb') as stream:
        stream.setparams((len(channels), 2, rate, length, 'NONE', ''))
        stream.writeframes(pcm.tobytes())


def build(path, lines):
    folder = path/'sounds'
    folder.mkdir(exist_ok=True)
    def save(name, samples, rms, peak, loop=False, rate=RATE, hop=0):
        write(folder/(name+'.wav'), samples, rms, peak, loop, rate, hop)
        lines.append(f'sound.{name} sounds/{name}.wav')

    save('crossing', crossing(), .092, .30, True, MUSIC)
    save('shore', shore(), .055, .20, True)
    save('safe', resolve(True), .101, .38, rate=MUSIC)
    save('lost', resolve(False), .078, .29, rate=MUSIC)
    for order in range(7, 26):
        for half in (0, 1):
            save(f'diesel{order}_{half}', [diesel(order, half)], .213, .59, hop=HOP)
    for i in range(3):
        save(f'tyres{i}', [tyres(747+i)], .153, .49, hop=2*HOP)
    save('reel', [drum(305)], .226, .65, hop=2*HOP)
    save('winch', [drum(235)], .243, .69, hop=2*HOP)
    save('haul', [drum(195)], .248, .69, hop=2*HOP)
    save('pay', [drum(420, True)], .204, .59, hop=2*HOP)
    for name, cue, rms, peak in effects():
        save(name, [cue], rms, peak)
    for key in ('rpm', 'phase', 'gear', 'contact', 'shock', 'touch', 'impact',
                'length', 'drum', 'next', 'strain', 'water', 'music', 'end', 'warn'):
        lines.append(f'value.audio_{key} 0')
