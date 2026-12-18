"""Small deterministic contact-sound synthesizer. Output is mono 48 kHz PCM."""
from array import array
from math import exp, sin, sqrt, tanh, tau
import random
import sys
import wave

RATE = 48_000

# Each source gets the same small, close set of reflections. Spatialization
# and gain belong to the native mixer at the actual point of impact.
DURATION = {
    "blood": .56, "water": .73, "chips": .65, "wood": .52,
    "hotmetal": .97, "block": .63, "parry": 1.21,
    "step": .39, "swing": .34,
}


class Voice:
    def __init__(self, material, variant):
        self.data = [0.] * round(RATE * DURATION[material])
        self.random = random.Random(f"impact/{material}/{variant}").random
        self.tune = .92 + .16 * self.random()

    def tone(self, at, frequency, volume, decay, sweep=0., attack=.0004):
        """One radiating mode, with an optional pitch glide after excitation."""
        start = round(at * RATE)
        stop = min(len(self.data), start + round(7.5 * decay * RATE))
        fade = exp(-1 / (RATE * decay))
        glide = exp(-1 / (RATE * min(.018, decay)))
        rise = exp(-1 / (RATE * attack))
        step = tau * frequency * self.tune / RATE
        drift = step * sweep
        phase, onset = 0., 1.
        for i in range(start, stop):
            self.data[i] += sin(phase) * volume * (1. - onset)
            phase += step + drift
            volume *= fade
            onset *= rise
            drift *= glide

    def grain(self, at, low, high, volume, decay, attack=.0002):
        """Transient friction sound between two one-pole filter cutoffs."""
        start = round(at * RATE)
        stop = min(len(self.data), start + round(7.5 * decay * RATE))
        a = 1 - exp(-tau * low * self.tune / RATE)
        b = 1 - exp(-tau * high * self.tune / RATE)
        fade = exp(-1 / (RATE * decay))
        rise = exp(-1 / (RATE * attack))
        onset, slow, fast = 1., 0., 0.
        volume /= sqrt(b - a)
        for i in range(start, stop):
            noise = self.random() * 2 - 1
            slow += a * (noise - slow)
            fast += b * (noise - fast)
            self.data[i] += (fast - slow) * volume * (1 - onset)
            volume *= fade
            onset *= rise

    def modal(self, at, modes, volume, life):
        for frequency, weight, duration in modes:
            self.tone(at + .0013 * self.random(), frequency * (.985 + .03*self.random()),
                      volume * weight, life * duration)

    def steel(self, material):
        # A strike on a plate strongly excites its low modes. Catching an edge
        # on another thin edge lets the high, narrowly split partials linger.
        block = material == "block"
        parry = material == "parry"
        life = .061 if block else .224 if parry else .144
        pitch = .68 if block else 1.26 if parry else 1.
        self.tone(0, 76 if block else 109, .76 if block else .43, .052, 1.65)
        self.grain(0, 230, 9900, 1.13, .0084)
        self.grain(.001, 54, 1400, 1.13, .034)
        self.grain(.008, 2400, 8350, .34, .028)
        modes = [(218, .29, .45), (518, .25, .71), (984, .23, .86),
                 (1430, .17, 1.06), (2014, .115, .94), (3295, .091, .67),
                 (4827, .07, .42), (6952, .042, .24)]
        for f, amplitude, decay in modes:
            f *= pitch * (.954 + .095 * self.random())
            self.tone(0, f, amplitude, life * decay)
            self.tone(.002, f*(1.003 + .008*self.random()), .52*amplitude, .88*life*decay)
        # A second contact and a travelling scrape after the attack.
        delay = .009 + .013*self.random()
        self.grain(delay, 650, 5400, .57, .014)
        self.modal(delay, modes[2:6], .87, .057)
        self.grain(.034, 530, 5650, .18, .076, .012)
        if block:
            self.tone(.014, 163, .5, .043, .84)
            self.grain(.044, 64, 826, .39, .061)

    def liquid(self, water):
        if not water:
            # Body, sharp edge and a short irregular separation of fibres.
            self.tone(0, 61, .8, .048, 1.96)
            self.tone(.004, 151, .35, .033, 1.52)
            self.grain(0, 46, 633, 1.17, .044)
            self.grain(.001, 190, 7600, .96, .011)
            for i in range(7):
                self.grain(i*.009, 790, 5280, .52/(1+.35*i), .008+.009*self.random())
        else:
            self.grain(0, 90, 1310, .85, .076)
            self.grain(.002, 1560, 10400, .57, .123, .005)
        # Air cavities and falling droplets. Small bubbles ring higher and
        # stop sooner. Delay and pitch vary independently.
        life = .395 if water else .21
        for _ in range(62 if water else 43):
            at = life * self.random() ** 1.8
            radius = .14 + .86*self.random()**2
            volume = (.29 if water else .24) * (1-at/life*.75) * sqrt(radius)
            pitch = (474 if water else 302) / radius
            decay = (.008+.011*radius) * (1. if water else .67)
            self.tone(at, pitch, volume, decay, -.35, .0007)
            self.grain(at, 560, 7480, .83*volume, .005+.005*radius)
        self.grain(.041, 280, 1900, .32, .073, .008)

    def solid(self, wood):
        modes = ([(147,.41,.8), (322,.27,1.), (633,.16,.63), (1230,.097,.4)] if wood
                 else [(316,.21,.6), (717,.19,1.), (1140,.095,.8), (2769,.075,.87)])
        self.modal(0, modes, 1., .055)
        self.tone(0, 96 if wood else 78, .56, .038, .91)
        self.grain(0, 165, 4900 if wood else 9600, 1.13, .017)
        self.grain(.003, 85, 920, .81, .052)
        for i in range(14):
            at = .016 + .285*self.random()**1.8
            amp = .26*(1.-at/.35)
            self.grain(at, 390, 6100, amp, .007)
            self.tone(at, (370 if wood else 790) + 1710*self.random(), amp*.49, .009)
        self.grain(.034, 940, 4700, .18, .081, .006)

    def step(self):
        # Heel, compressed sole and the later scrape of the toe.
        self.tone(.001, 76, .64, .037, .98)
        self.grain(0, 55, 620, 1.14, .041)
        self.grain(0, 830, 6750, .39, .014)
        toe = .028+.023*self.random()
        self.grain(toe, 83, 1630, .53, .028)
        self.grain(toe, 370, 4300, .27, .046)
        for _ in range(4):
            self.tone(toe+.05*self.random(), 1150+3040*self.random(), .032, .014)

    def swing(self):
        # Turbulence rises in pitch and weight up to mid-stroke.
        self.grain(0, 90, 875, .67, .058, .023)
        self.grain(.014, 560, 3600, .43, .046, .026)
        self.grain(.039, 1510, 8720, .29, .035, .018)
        self.grain(.064, 139, 1200, .37, .042, .026)
        self.tone(.024, 416, .058, .038, -.47, .017)
        self.tone(.055, 1245, .022, .059, .19, .013)

    def pcm(self):
        # Damped, sparse early returns and a diffuse tail. Keep the attack
        # dry, leave headroom for simultaneous cues, remove DC before PCM.
        samples = self.data
        tail = [0.] * len(samples)
        for delay, gain in [(.019,.15),(.031,-.112),(.053,.081),(.068,.056)]:
            lag = round(delay * RATE)
            feedback = [0.] * lag
            damped = 0.
            k = 0
            for i, sample in enumerate(samples):
                damped += .43 * (feedback[k] - damped)
                tail[i] += gain * damped
                feedback[k] = sample + .53 * damped
                k = (k+1)%lag
        dc = 0.
        for i, x in enumerate(tail):
            v = samples[i] + x
            dc += .004 * (v-dc)
            samples[i] = (v-dc)*min(1., (len(samples)-1-i)/480)
        attack = samples[:round(.09*RATE)]
        level = sqrt(sum(x*x for x in attack) / len(attack))
        scale = .268 / max(level,1e-8)
        out = array("h", (round(26900*tanh(x*scale)) for x in samples))
        if sys.byteorder != "little":
            out.byteswap()
        return out.tobytes()


def write(path, material, variant):
    voice = Voice(material, variant)
    if material in ("hotmetal", "block", "parry"):
        voice.steel(material)
    elif material in ("blood", "water"):
        voice.liquid(material == "water")
    elif material in ("chips", "wood"):
        voice.solid(material == "wood")
    elif material == "step":
        voice.step()
    elif material == "swing":
        voice.swing()
    else:
        raise ValueError(f"Unknown sound material {material!r}")
    with wave.open(str(path), "wb") as target:
        target.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        target.writeframes(voice.pcm())
