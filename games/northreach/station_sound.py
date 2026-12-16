"""North Reach. Synthesize the yard, its machinery and the sounds inside the cab."""
from math import cos, exp, sin, tau
from random import Random

from score import RATE, band, burst, put, ring, track, write


def soften(data, hz, loop=False):
    """High frequencies lost in the air or through the cab panels."""
    k = 1-exp(-tau*hz/RATE)
    value = 0.
    if loop:
        for x in data[-512:]:
            value += k*(x-value)
    for i, x in enumerate(data):
        value += k*(x-value)
        data[i] = value
    return data


def steel(out, at, size, gain):
    """Impact on a hollow casting. High modes lose energy first."""
    for hz, decay, level in ((179, 9, 1), (358, 14, .34), (537.6, 8, .26),
                             (783, 23, .29), (1284, 18, .16), (2374, 45, .09)):
        put(out, at, ring(hz*size, .51, decay*size), level*gain)


def squall():
    """Wind round the roof, with individual breakers moving past the sea wall."""
    rng = Random(15406)
    span = 23
    # Splice two ends of the same low gust beneath both channels.
    wind = band(rng, span+.25, 45, 193)
    n = span*RATE
    for i in range(RATE//4):
        wind[i] += (wind[n+i]-wind[i])*(1-4*i/RATE)
    # Air through the guardrail. A narrow, gust-driven resonance in the
    # lee of the building, strongest on the right ear.
    wire = track(span)
    a = b = 0.
    for i in range(-4096, n):
        phase = tau*i/n
        gust = .49+.23*cos(phase*4)+.19*sin(phase*7)
        hz = 301+82*gust
        a, b = 1.993*cos(tau*hz/RATE)*a - .99301225*b + .004*wind[i % n], a
        if i >= 0:
            wire[i] = a*gust*gust
    # A distant call returns twice off the cliff.
    horn = track(2.6)
    for i in range(len(horn)):
        t = i/RATE
        p = tau*(109.3*t + .035*sin(8*t) + .21*exp(-14*t))
        horn[i] = min(1, t*3, (2.6-t)*1.6)*(.58*sin(p)+sin(2*p)+.34*sin(3.008*p))
    sides = []
    for side in (-1, 1):
        sea = track(span)
        for i in range(n):
            t = tau*i/n
            sea[i] = wind[i]*(.85+.22*sin(t*3)+.16*cos(t*7+.35*side))
            sea[i] += wire[i]*(.7+.3*side)
        # Rolls, then foam and the thinner backwash. The coast to the left
        # is exposed while the building to the right catches the return.
        for at, level in ((-.4, .69), (3.2, 1), (8.96, .52), (11.4, .72), (17.7, .93)):
            crest = at + (.17 if side > 0 else 0)
            for delay, length, low, high, rise, decay, amount in (
                    (-.91, 4.7, 94, 525, 1.24, .45, 1.8),
                    (0, 3.8, 151, 1640, .39, .87, .73),
                    (.23, 3.6, 870, 4650, .55, 1.07, .27),
                    (1.3, 4.9, 360, 2400, 1.15, .61, .26)):
                wash = burst(rng, length, low, high, decay, rise)
                put(sea, crest+delay+rng.uniform(-.13, .13), wash, amount*level*(1-.09*side))
        for delay, level in ((0, .038), (.32, .012), (.73, .008)):
            put(sea, 6.7+delay+.0002*side, horn, level*(1-.14*side))
        # Loose shackle against a stanchion, with its lighter rebound.
        for at, size, gain in ((2.42, 2.47, .12), (14.93, 2.39, .16), (15.27, 2.46, .07)):
            steel(sea, at-.00022*side, size, gain*(1+.4*side))
            steel(sea, at+.085, 4.04, gain*.39)
        sides.append(soften(sea, 1990, True))
    # Start on a quiet pair of samples in both ears.
    seam = min(range(128), key=lambda i: sum(abs(c[i])+abs(c[i-1]) for c in sides))
    return [c[seam:]+c[:seam] for c in sides]


def boot(seed):
    """Rubber heel, forefoot, displaced water and a soft trouser scuff."""
    rng = Random(435+seed)
    out = track(.36)
    toe = rng.uniform(.033, .061)
    for at, gain in ((0, 1.), (toe, .62), (toe+.012, .22)):
        put(out, at, burst(rng, .205, 50, 442, 23), gain*2.7)
        put(out, at, ring(rng.uniform(76, 97), .207, 32, 54), gain*.58)
        put(out, at, burst(rng, .147, 730, 3170, 41), gain*.44)
    put(out, toe, burst(rng, .26, 310, 2260, 12, .036), .37)
    wet = rng.uniform(.15, .51)
    for _ in range(22):
        at = toe+.156*rng.random()**2
        put(out, at, burst(rng, .032, 1300, 5200, 82, .001), wet*rng.random())
        put(out, at, ring(rng.uniform(690, 2570), .043, 97, -320), .13*wet)
    put(out, .029, out[:-600], .13)
    return soften(out, 2140)


def shuffle(seed):
    """Leather creak and grit as a boot shifts in place at the handle."""
    rng = Random(823+seed)
    out = track(.24)
    put(out, 0, burst(rng, .205, 79, 418, 15, .012), 1.59)
    put(out, .013, burst(rng, .202, 510, 3040, 11, .049), .68)
    put(out, .021, ring(91+seed*3, .142, 24, 21), .18)
    return soften(out, 1820)


def cylinder(index, up):
    """The piston changing the resonant length of the liquid column."""
    rng = Random(710*index + up)
    length = .34 if up else .36
    low = band(rng, length, 41, 287)
    seal = band(rng, length, 330, 1930)
    # Drive a damped resonator with the flow. Its pitch depends on travel
    # and on the pressure already stored in the accumulator.
    a = b = 0.
    for i, noise in enumerate(low):
        t = i/len(low)
        hz = 122+17*index+(143*(1-t) if up else 76*t)
        a, b = 1.976*cos(tau*hz/RATE)*a - .976144*b + .006*noise, a
        effort = min(1, 19*t, 2.5*(1-t)) if up else min(1, 7*t, 5*(1-t))
        low[i] = effort*(noise + a + (.47 if up else .2)*seal[i])
    if up:
        put(low, .006, ring(178, .18, 19, 52), .18)
        put(low, .023, burst(rng, .24, 700, 3780, 12, .028), .26)
    else:
        put(low, .016, ring(78, .29, 11, 55), .22)
        put(low, .086, ring(63, .22, 18, 32), .14)
    for _ in range(8):
        put(low, rng.uniform(.025, .215), ring(rng.uniform(178, 460), .11, 42, -71), .065)
    return soften(low, 2940 if up else 1560)


def valve():
    rng = Random(153)
    stop = track(.65)
    steel(stop, .007, .76, .61)
    put(stop, 0, burst(rng, .22, 98, 1180, 26), 1.37)
    put(stop, .017, ring(63, .28, 14, 33), .64)
    put(stop, .035, burst(rng, .43, 850, 4430, 9, .019), .39)
    put(stop, .037, stop[:-680], .18)
    return soften(stop, 2670)


def alternator(start):
    """Electric transfer contactor and governor settling under load."""
    rng = Random(1057)
    length = 1.3 if start else 2.5
    motor = band(rng, length, 68, 650)
    rattle = band(rng, length, 412, 2760)
    for i, noise in enumerate(motor):
        t = i/RATE
        # The first grain starts at 48 ticks, as the motor settles. Then
        # each two-second hop advances exactly 50 turns across the fade.
        clock = t-.8 if start else t
        p = tau*25*clock + .095*sin(tau*.5*clock) - .047*sin(tau*3*clock)
        if clock < 0:
            p += tau*4.7*(-clock/.8)**3
        port = (.5+.5*cos(p))**4
        low = sin(2*p-.6)+.52*sin(3*p)+.37*sin(4*p-.9)+.18*sin(5*p)
        engine = (.41*low + noise*(.7+port)+rattle[i]*(.05+.47*port))*(1+.16*sin(.5*p))
        motor[i] = engine*min(1, 1.67*t, (length-t)*2.1) if start else engine
    if start:
        steel(motor, .008, 1.22, .62)
        put(motor, .041, burst(rng, .82, 490, 4340, 3.8, .057), .96)
        put(motor, .075, ring(49, .43, 9, 82), .62)
    return soften(motor, 1440)


def pager():
    """Handset opens on a broken two-tone call, then squelches shut."""
    rng = Random(1733)
    dry = track(1.48)
    put(dry, .006, burst(rng, .34, 400, 2900, 11), 1.01)
    put(dry, .014, burst(rng, 1.24, 710, 3140, .47, .044), .31)
    for at, hz, duration in ((.108, 762, .097), (.22, 1075, .164),
                             (.51, 762, .097), (.622, 1075, .25)):
        tone = track(duration)
        for i in range(len(tone)):
            t = i/RATE
            p = tau*hz*t + .1*sin(81*t)
            tone[i] = min(1, t*140, (duration-t)*70)*(sin(p)+.12*sin(2*p+.4))
        put(dry, at, tone, .245)
    put(dry, 1.09, burst(rng, .28, 560, 3120, 17), .85)
    soften(dry, 2370)
    wet = dry.copy()
    put(wet, .012, dry, .16)
    return [wet, dry]


def ignition():
    """Cab catch, relay, compression strokes, then six cylinders firing."""
    rng = Random(9214)
    out = track(2.96)
    steel(out, .003, 1.78, .35)
    put(out, .068, burst(rng, .45, 48, 620, 19), 2.7)
    put(out, .075, ring(61, .48, 11, 69), .79)
    steel(out, .094, .64, .37)
    steel(out, .397, 2.36, .25)
    hum = band(rng, 2.46, 60, 519)
    tap = band(rng, 2.46, 418, 2770)
    crank = phase = 0.
    for i, noise in enumerate(hum):
        t = i/RATE
        fire = max(0, t-.82)
        run = min(1, fire*5.2)
        hz = (1-run)*(9+3.1*t) + run*(36+18*exp(-2.6*fire))
        phase += tau*(hz + .76*sin(19*t) + .32*sin(67*t))/RATE
        crank += tau*(367+86*t+35*cos(phase))/RATE
        p = phase+.055*sin(phase/3)
        port = (.5+.5*cos(p))**5
        motor = .71*sin(p)+.51*sin(2*p-.4)+.42*sin(3*p-.92)+.24*sin(5*p)
        starter = .14*sin(crank)+.04*sin(2*crank+.4)
        pulse = noise*(.56+port) + tap[i]*(.04+.72*port)
        pulse *= 1+.17*sin(p/3)+.09*sin(p/6-.9)
        power = run*(.69+.38*exp(-3*fire))*motor
        hum[i] = min(1, t*28, (2.46-t)*3.1)*(pulse+power+(1-run)*starter)
    put(out, .46, hum)
    put(out, 1.284, ring(67, .39, 12, 59), .53)
    put(out, 1.31, burst(rng, .54, 41, 356, 7, .025), .72)
    soften(out, 1740)
    sides = []
    for delay, gain in ((.019, .19), (.026, .16)):
        ch = out.copy()
        put(ch, delay, out, gain)
        sides.append(ch)
    return sides


def build(root, lines):
    folder = root/'sounds'
    folder.mkdir(exist_ok=True)

    def save(name, channels, rms, peak, loop=False, hop=0):
        name = 'nr_'+name
        write(folder/(name+'.wav'), channels, rms, peak, loop, RATE, hop)
        lines.append(f'sound.{name} sounds/{name}.wav')

    save('weather', squall(), .043, .185, True)
    for i in range(6):
        save(f'boot{i}', [boot(i)], .093, .44)
    for i in range(3):
        save(f'shift{i}', [shuffle(i)], .062, .32)
        save(f'push{i}', [cylinder(i, False)], .123, .49)
        save(f'pull{i}', [cylinder(i, True)], .087, .39)
    save('valve', [valve()], .088, .44)
    save('charge', [alternator(True)], .116, .46)
    save('run', [alternator(False)], .072, .29, hop=2*RATE)
    save('pager', pager(), .055, .23)
    save('ignition', ignition(), .098, .42)
    for name in ('air22', 'air32', 'step', 'lever', 'ratchet', 'generator', 'cab', 'sea'):
        lines.append(f'value.nr_{name} 0')
