"""Parts for a small string section, chapel singers and the hollow iron organ."""
from functools import lru_cache

import numpy as np

from acoustics import (F, RATE, TAU, norm, fade, envelope, window, band, colour,
                       osc, clock, note, rng, spectrum, add, bend)
from objects import strike, knock, bell, voice, rasp


def phrasing(r, t, hz, bow=False):
    """The first few centimetres of string or pipe settle after the key goes down."""
    vibrato=.0049 if bow else .00051
    press=r.uniform(.0049,.017) if bow else .0021
    cycle=osc(r.uniform(4.41,5.94),t,r.random()*TAU)
    shake=np.interp(t,np.linspace(0,t[-1],max(3,round(t[-1]*13))),
                    r.uniform(-1,1,max(3,round(t[-1]*13))))
    err=vibrato*(np.minimum(t/.43,1)*cycle+.61*shake)-press*np.exp(-t/.063)
    return (np.cumsum(hz*(1+err))/RATE + r.random()) % 1


@lru_cache(maxsize=384)
def register(kind, pitch, rank):
    """One cycle of each pipe or string. Dampen partials above the playable range."""
    r=rng(('pipes',kind,pitch,rank))
    f=note(pitch)
    n=4096
    v=np.arange(n)*TAU/n
    table=np.zeros(n)
    if kind in ('viol','spiccato','gamba'):
        for i in range(1,min(55,int(10000/f))+1):
            # Two wood resonances, a nasal bridge band and a breathy set of upper partials.
            pos=i*f
            resonances=(
                ((263,.61,112),(465,1.31,176),(697,.84,114),(1080,.83,154),
                 (2440,.74,463),(3440,.54,246)) if kind!='gamba' else
                ((142,.81,68),(267,1.52,71),(459,1.08,96),(721,.91,218),
                 (1140,.49,254),(2119,.83,418)))
            g=.36+sum(a*np.exp(-((pos-c)/w)**2) for c,a,w in resonances)
            g*=np.exp(-pos/6160)*np.abs(.73+.32*np.cos(i*.86))
            g*=r.uniform(.82,1.18) / (i**(.81 if kind=='spiccato' else .94))
            if i==1:
                g+=.22
            table+=np.sin(v*i+r.uniform(-1.6,1.6))*g
    elif kind=='horn':
        for i,a in enumerate((.71,1,.74,.34,.32,.21,.17,.08,.063,.073,.042,.032),1):
            if f*i<9250:
                table+=np.sin(v*i+r.uniform(-.51,.51))*a
    else:
        ranks={
            'flute':((1,1),(2,.165),(3,.085),(4,.036),(6,.012)),
            'reed':((1,1),(2,.51),(3,.61),(4,.24),(5,.29),(6,.103),(7,.13),(8,.17),(10,.041)),
            'organ':((1,1),(2,.48),(3,.13),(4,.18),(5,.041),(6,.08),(8,.048),(12,.014))
        }
        for i,a in ranks[kind]:
            if f*i<9200:
                table+=np.sin(v*i+r.uniform(-1,1))*a
    a=norm(table)
    return np.concatenate([a,a[:1]])


def sustained(r,kind,pitch,duration):
    short=kind=='spiccato'
    bow=kind in ('gamba','viol','spiccato')
    t=clock(duration)
    shifts=([-6.1,-.84,5.42,9.12] if kind=='viol' else
            [-3.61,.62,3.8] if kind=='gamba' else
            [-3.27,4.1] if short else [-1.47,1.71] if kind in ('horn','organ') else [.4])
    attack = min(duration*.25,dict(horn=.29,gamba=.169,viol=.237,flute=.092,organ=.095,
                                    reed=.058,spiccato=.023)[kind])*r.uniform(.82,1.11)
    hz=note(pitch)
    sustain=np.zeros(len(t),F)
    for rank,cents in enumerate(shifts):
        p=phrasing(r,t,hz*2**((cents+r.uniform(-.9,.9))/1200),bow)
        table=register(kind,pitch,rank)
        phase=p*4096
        j=np.floor(phase).astype(np.int32)
        tone=table[j]+(table[j+1]-table[j])*(phase-j)
        swell=.88+.093*osc(r.uniform(.21,.55),t,r.uniform(0,6))
        sustain+=tone*swell
    sustain=norm(sustain)
    grain=band(r,t,500 if bow else 240,5780 if bow else 2390)
    chiff=grain*envelope(t,attack*.47,.091,.036)
    if bow:
        sustain+=grain*(.082 if short else .058)+chiff*(.32 if short else .21)
    else:
        sustain+=grain*.034+chiff*.13
    if short:
        return fade(norm(sustain)*envelope(t,attack,duration*.43,duration*.34),.006,duration*.16)
    swell=window(t/duration,[(0,.74),(.22,.86),(.45,.81),(.78,1),(1,.72)])
    return fade(norm(sustain)*swell,attack,min(duration*.31,.18 if not bow else .36))


def singer(r,kind,pitch,duration):
    t=clock(duration)
    vowel,other,size={
        'chant':('o','a',.908),
        'soprano':('u','o',1.125),
        'alto':('a','eh',1.04),
        'hush':('m','u',1),
    }[kind]
    a=np.zeros(len(t),F)
    for i,cent in enumerate((-7.3,.52,6.17)):
        hz=note(pitch)*2**(cent/1200)*(1-r.uniform(.012,.036)*np.exp(-t/.089))
        y=voice(r,t,hz,vowel,other,size+r.uniform(-.03,.03),.029,.13,r.uniform(.36,.79))
        delay=int(r.uniform(.001,.036)*RATE)
        a[delay:]+=y[:-delay]
    return fade(norm(a),min(.343,duration*.24),min(.49,duration*.37))


def rim(r,pitch,duration):
    """A bow keeps two close modes of the bronze lip singing after the strike."""
    t=clock(duration)
    hz=note(pitch)
    touch=spectrum(r,t,hz,[.501,1,1.004,1.195,1.5,2.012,2.67,3.95,6.17],
                   [.31,.78,.26,.099,.149,.38,.15,.137,.083],
                   [.58,.47,.39,.33,.31,.26,.19,.09,.053],.019,.0009)
    shake=osc(r.uniform(4.58,5.61),t,r.random()*TAU)
    pressure=1-r.uniform(.007,.017)*np.exp(-t/.053)+.0032*shake*np.minimum(t/.369,1)
    singing=osc(hz*pressure,t)+.42*osc((hz+r.uniform(1.43,2.61))*pressure,t,.61)
    singing+=.244*osc(2.005*hz*pressure,t,1.3)+.112*osc(3.018*hz*pressure,t)
    singing+=.109*band(r,t,1320,6100)
    swell=window(t/duration,[(0,0),(.21,.79),(.34,.72),(.67,1),(.89,.82),(1,.68)])
    return fade(norm(.67*touch+.69*singing*swell),.024,min(duration*.31,.367))


def struck(r,kind,pitch,duration):
    hz=note(pitch)
    t=clock(duration)
    if kind=='glass':
        return bell(r,hz,duration,True)
    if kind=='anvil':
        result=strike(r,'iron',hz*2,duration,.99)
        add(result,strike(r,'rock',hz*.82,.23,.96),.009,.76)
        return norm(fade(result,.00084,.087))
    if kind=='drum':
        a=knock(r,hz,1.46,duration)*.77
        skin=strike(r,'skin',hz,duration,1.68,1.86)
        a+=skin*1.17+.38*bend(t,hz*1.33,hz,.041)*envelope(t,.017,.278)
        a+=band(r,t,53,308)*envelope(t,.022,.253)
        return norm(fade(a,.0023,.123))
    if kind=='swell':
        cymbals=band(r,t,4170,7110)+.38*band(r,t,720,2406)
        air=window(t/duration,[(0,0),(.38,.21),(.73,1),(.89,.22),(1,0)])
        return norm(cymbals*air)
    # A gut string with the pluck nearer the neck on the low notes.
    bright=kind=='harp'
    life=.82 if bright else .28
    results=np.zeros_like(t,dtype=F)
    for i in range(1,min(17,int(9250/hz))):
        decay=life/(1+(i-1)*.52)
        gain=(.81+.21*np.sin(i*1.91))/(i**.89)
        results+=osc(hz*i*(1+.000074*i*i),t,r.uniform(-.61,.61))*gain*envelope(t,.003,decay,.128)
    results+=band(r,t,617,3980)*envelope(t,.002,.053)*.67
    if not bright:
        add(results,strike(r,'oak',hz*2.7,.34,.72,.72),.003,.461)
    return norm(fade(results,.002,.112))


@lru_cache(maxsize=164)
def sample(kind,pitch,frames,variant):
    """Cache short rhythmic cells. Long, exposed notes get different players."""
    r=rng((kind,pitch,frames,variant))
    duration=frames/RATE
    if kind=='rim':
        return rim(r,pitch,duration)
    if kind in ('chant','soprano','alto','hush'):
        return singer(r,kind,pitch,duration)
    if kind in ('flute','reed','organ','horn','viol','gamba','spiccato'):
        return sustained(r,kind,pitch,duration)
    if kind in ('harp','pizz','glass','anvil','drum','swell'):
        return struck(r,kind,pitch,duration)
    raise ValueError(kind)
