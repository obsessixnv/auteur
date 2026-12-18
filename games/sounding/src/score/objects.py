"""Exciters shared by objects in the world and instruments in the score."""
import numpy as np

from acoustics import (RATE, TAU, F, norm, clock, spectrum, envelope, colour,
                       osc, bend, add, fade, band, window)


def strike(r, material, hz, length=1, decay=1, weight=1):
    """Ratios, relative transfer to air, and damping of the dominant modes."""
    t = clock(length)
    modes, amps, falls, bright = {
        "rock": ([1,1.58,2.1,2.92,4.52,6.18,7.23], [1,.64,.59,.22,.29,.12,.08],
                 [.064,.036,.027,.039,.018,.025,.007], 2400),
        "oak": ([1,1.22,2.62,3.54,5.23,7.31], [1,.66,.42,.48,.32,.11],
                [.092,.084,.052,.044,.032,.016], 3020),
        "cup": ([.49,1,1.021,1.58,2.39,3.21,4.73], [.15,1,.51,.38,.53,.27,.15],
                [.14,.27,.34,.19,.12,.08,.063], 4740),
        "iron": ([.41,.63,1,1.014,1.92,2.73,3.89,5.38], [.14,.32,.78,.42,.43,.33,.23,.13],
                 [.058,.17,.23,.18,.11,.098,.059,.046], 7200),
        "sword": ([.29,.48,.76,1,1.008,1.65,2.31,2.93,4.1], [.28,.38,.58,.85,.39,.33,.26,.23,.18],
                  [.074,.14,.29,.45,.36,.25,.16,.13,.087], 8320),
        "shell": ([1,1.71,2.95,4.77,7.28,10.32,16.9], [.77,.82,.59,.32,.33,.22,.13],
                  [.18,.28,.134,.106,.08,.073,.04], 6500),
        "skin": ([1,1.52,2.02,2.34,2.60,3.11], [1,.36,.60,.21,.23,.18],
                 [.28,.22,.31,.167,.119,.07], 630),
    }[material]
    body = spectrum(r,t,hz,modes,amps,np.multiply(falls,decay),.0008*weight,.007)
    a = min(.0012*weight, .003)
    drive = band(r,t,min(620,bright*.21),bright) * envelope(t,a,.014*weight)
    if material in ('rock','oak','iron','shell'):
        # A rough contact excites a spread of nearby modes, not a pure note.
        crunch = band(r,t,hz*.28,min(7530,hz*2.7)) * envelope(t,a,falls[0]*decay*.76)
        ratio = .47 if material in ('rock','oak') else .73
        return norm(body*ratio + drive*1.03 + crunch*1.41)
    return norm(body * .91 + drive * .73)


def bell(r, hz, length=5.5, dark=0):
    """Lip and crown ring independently. Offset a pair of the nominal modes."""
    t = clock(length)
    bronze = spectrum(r,t,hz, [.502,1,1.002,1.196,1.496,2.004,2.022,2.51,2.989,3.35,4.13,5.37,7.1],
                      [.88,.76,.35,.34,.21,.53,.21,.15,.13,.24,.13,.14,.079],
                      [2.41,1.48,1.7,1.34,.73,.96,.8,.67,.43,.56,.47,.25,.16],
                      .006,.00081)
    add(bronze, strike(r,"shell",hz*.68,.48,1.1,1.5), 0, .34)
    if dark:
        bronze = colour(bronze,[(0,.8),(hz,1),(hz*2.35,.67),(hz*5,.22),(hz*8,.04)])
    return norm(fade(bronze,.001,.21))


def knock(r, hz=72, weight=1, length=.72):
    t = clock(length)
    body = (bend(t,hz*2.3,hz,.016*weight)*envelope(t,.003,.075*weight)
            + .66*bend(t,hz*4.2,hz*1.52,.012*weight)*envelope(t,.002,.033*weight))
    scrunch = band(r,t,65,880) * envelope(t,.0014,.046*weight)
    flap = band(r,t,1350,3900) * envelope(t,.001,.021*weight)
    board = band(r,t,hz*.57,hz*1.72) * envelope(t,.003,.085*weight)
    return norm(body*.38 + scrunch*1.4 + flap*.71 + board*1.33)


def rasp(r, start, end, seconds, coarse=0, broad=.74):
    """Granular friction. Shift overlapping bands as a fold or edge goes past."""
    t = clock(seconds)
    out = np.zeros(len(t),F)
    for i, f in enumerate(np.geomspace(start,end,5)):
        k = i*.25
        grain = band(r,t,max(32,f*(1-broad)),min(8500,f*(1+broad)),.35)
        out += grain*np.maximum(0,1-np.abs(t/seconds-k)*4)
    if coarse:
        out *= np.interp(t, np.linspace(0,seconds,int(2+seconds*coarse)),
                         r.uniform(.08,1.32,int(2+seconds*coarse)))
    return norm(fade(out,seconds*.12,seconds*.45))


def bubble(r,hz):
    """Air pinches off below the surface. The shrinking cavity rises in pitch."""
    t=clock(.104)
    pitch=hz*(1+r.uniform(.14,.43)*(1-np.exp(-t/.013)))
    bead=osc(pitch,t)+.18*osc(1.97*pitch,t)
    return bead*envelope(t,.0011,.012*(440/hz)**.42)


def spray(r, count, seconds, delay=.2, base=380):
    """A cloud of individual droplets with a brief rising cavity resonance."""
    t = clock(seconds)
    out = np.zeros(len(t),F)
    for _ in range(count):
        at = min(r.exponential(delay),seconds*.94)
        hz = base*r.lognormal(.17,.61)
        hz = np.clip(hz,95,6430)
        rise = min(8630,hz*r.uniform(1.09,1.43))
        b = clock(r.uniform(.022,.089))
        note = bend(b,hz,rise,.019)*envelope(b,.002,r.uniform(.004,.016))
        add(out,note,at,r.uniform(.4,1)*np.exp(-at/seconds))
    air = band(r,t,820,5040)*envelope(t,.009,delay*.85)
    return norm(fade(norm(out)+.82*air,.001,.052))


def links(r, seconds=.55, count=9, accel=-.38, size=1, tail=.6):
    """Collisions in pairs as links fetch up against one another."""
    out=np.zeros(len(clock(seconds+tail)),F)
    for i in range(count):
        at=seconds*((i+r.uniform(.03,.81))/count)**(1+accel)
        level=r.uniform(.31,1)
        hz=r.choice([1671,2245,3121])/size*r.uniform(.94,1.08)
        add(out,strike(r,"iron",hz,.128,.16,.41),at,level)
        add(out,strike(r,"cup",hz*.79,.15,.22,.34),at+r.uniform(.002,.021),level*.49)
    add(out,rasp(r,4218,1781,seconds+.032,87),0,.42)
    return norm(out)


# Formant centres and relative magnitudes. Interpolate the vocal tract during a syllable.
VOWELS = {
    "u": ([365,795,2300,3110,3840],[1,.54,.11,.08,.035]),
    "o": ([470,973,2420,3020,3850],[1,.72,.19,.12,.048]),
    "a": ([760,1230,2640,3180,4030],[1,.83,.31,.18,.08]),
    "eh":([574,1740,2520,3250,4240],[1,.63,.36,.19,.074]),
    "ee":([340,2110,2880,3550,4050],[1,.43,.35,.19,.08]),
    "m": ([252,1050,2150,2710,3420],[1,.11,.041,.018,.006]),
}


def mouth(x, vowel, size):
    hz, amps = VOWELS[vowel]
    f = np.fft.rfftfreq(len(x),1/RATE)
    response = .011 / (1 + (f/4200)**2)
    for h, amp, spread in zip(hz,amps,[83,124,187,209,311]):
        response += amp / (1 + ((f-h*size)/(spread*size))**2)
    return np.fft.irfft(np.fft.rfft(x)*response,n=len(x)).astype(F)


def voice(r, t, hz, vowel, other, size=1, grit=.06, breath=.16, change=.58):
    """A differentiated, rounded glottal pulse train through a moving formant filter."""
    slow = np.linspace(0,t[-1], max(3,round(t[-1]*34)))
    drift = np.interp(t,slow,r.standard_normal(len(slow))) * (.002+grit*.086)
    vib = osc(r.uniform(4.79,5.67),t,r.random()*TAU) * .0073*np.minimum(t/.51,1)
    cycles = np.cumsum(hz*(1+drift+vib))/RATE
    phase = cycles % 1
    pulse = np.sin(np.minimum(phase/.65,1)**1.85*TAU) * (1+.68*phase)
    pulse *= 1+grit*np.cos(cycles*np.pi)
    noisy = pulse + r.standard_normal(len(t),dtype=F)*breath*(.37+np.abs(pulse))
    noisy = colour(noisy, [(0,0),(95,.86),(900,1.3),(2280,1.55),(6140,.59),(7680,0)])
    blend = np.clip((t/t[-1]-change)*2.34+.5,0,1)
    one = norm(mouth(noisy,vowel,size))
    two = norm(mouth(noisy,other,size))
    return norm(one*(1-blend)+two*blend)
