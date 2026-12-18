"""Spatial beds independent of the musical loops. All events cross their loop seam."""
import numpy as np

from acoustics import (F, clock, rng, osc, fade, envelope, colour, band, stereo,
                       reverb, tidy, norm, note, window)
from objects import spray, knock, strike, links, bell, rasp
from foley import recede, baulk

BEDS = {
    # seconds, sample ceiling, reflection model
    'sea':(48,.133,'yard'),
    'hall':(54,.104,'nave'),
    'storm':(42,.169,'gate'),
}


def gusts(r, t, count):
    # A periodic low-frequency modulator. Count is cycles per recording.
    v=t/(t[1]*len(t))
    return (.67 + .17*osc(count,v,r.uniform(0,6)) +
            .13*osc(count+2,v,r.uniform(0,6))+.064*osc(count*5,v,r.uniform(0,6)))


def creak(r, seconds, hz):
    """Stick-slip motion in a mast shoe or a loose hinge."""
    t=clock(seconds)
    n=round(seconds*113)
    grain=r.uniform(.73,1.34,n)
    hz=hz*(1+.024*np.sin(32*t)+.18*np.sin(t*r.uniform(2,5)))
    vel=np.interp(t,np.linspace(0,seconds,n),grain)
    friction=(band(r,t,120,474)*1.94 + band(r,t,480,2260))
    tone=osc(hz*vel,t)*.27 + osc(hz*2.52*vel,t)*.15
    bend=np.sin(np.linspace(0,np.pi,len(t)))**1.67
    shudder=gusts(r,t,r.integers(5,15))**2.7
    return norm((friction+tone)*bend*shudder)


def thunder(r,duration):
    t=clock(duration)
    p=t/duration
    dist=window(p,[(0,0),(.021,.6),(.038,1),(.1,.33),(.21,.49),(.55,.21),(.79,.13),(1,0)])
    body=band(r,t,43,123) + .47*band(r,t,119,266) + .23*band(r,t,185,541)
    crack=band(r,t,521,2580)*envelope(t,.063,.193)
    return norm(dist*(body*gusts(r,t,31)**1.37 + .48*crack))


def bed(key):
    seconds,peak,room=BEDS[key]
    r=rng(('place',key))
    t=clock(seconds)
    field=np.zeros((2,len(t)),F)
    def place(x,at,level,pan=None):
        stereo(field,x,at,level,r.uniform(-.86,.86) if pan is None else pan)
    # A shared wind line and two different close reflections survive a mono fold.
    core=band(r,t,53,191)*gusts(r,t,4)
    for side in range(2):
        tremor=gusts(r,t,6)
        air=band(r,t,180,838)+.37*band(r,t,716,3070)
        if key=='hall':
            field[side] = core*.354 + air*tremor*.093 + .18*band(r,t,72,226)*tremor
        elif key=='sea':
            field[side] = core*.41 + air*tremor*.211 + .2*band(r,t,870,5640)*gusts(r,t,13)
        else:
            field[side] = core*.49 + air*tremor*.368 + .39*band(r,t,610,5100)*gusts(r,t,11)
    if key=='hall':
        # Isolated water beads fall from the drain vaults, with catches further back.
        for at in (1.24,2.77,3.54,8.44,13.63,19.71,21.1,25.72,31.72,32.4,39.17,44.82,50.61):
            h=r.uniform(461,1173)
            pan=r.choice([-1,1])*r.uniform(.12,.77)
            gain=r.uniform(.071,.23)
            place(spray(r,5,.31,.053,h),at,gain,pan)
            place(spray(r,3,.18,.027,h*1.52),at+r.uniform(.15,.43),gain*.58,pan-.04)
        for at in (1.5,16.9,39.1,52.3):
            place(recede(r,clock(4.5),.27),at,.136)
            place(creak(r,2.88,126),at+.68,.114)
        for at in (9.1,29.3,46.6):
            place(links(r,.43,7,.14,2),at,.104)
            place(strike(r,'shell',187,1.44,1.5),at+.39,.122)
        for at in (6.2,38.67):
            place(bell(r,note(38),6.31,True),at,.063)
    else:
        at=-.78
        while at<seconds-.88:
            space=r.uniform(3.47,6.81) if key=='sea' else r.uniform(2.94,4.35)
            left=r.uniform(-.71,.71)
            wave=recede(r,clock(space+1.23),.491)
            place(wave,at,r.uniform(.36,.69),left)
            place(wave,at+r.uniform(.25,.58),.26,-left)
            place(recede(r,clock(space*.72),1.2),at+space*.24,.4,-left*.7)
            place(spray(r,158,1.78,.51,r.uniform(322,741)),at+.36*space,.146)
            at+=space
        if key=='sea':
            for at in (3.13,18.42,33.66,44.9):
                place(creak(r,r.uniform(.91,2.15),r.uniform(165,260)),at,.22)
                place(links(r,.51,6,0,1.73),at+1.02,.087)
                place(baulk(r,1.54),at+1.54,.103)
            # Wind singing through a loose shackle above the listener.
            for at,h in ((7,497),(24,733),(34,438),(44,348)):
                w=clock(6.7)
                howl=band(r,w,h*.947,h*1.064,.037)
                place(fade(howl,3,3)*gusts(r,w,3),at,.109)
        else:
            for at in (3.46,15.46,30.23):
                place(thunder(r,8.1),at,.96)
                place(thunder(r,6.84),at+.371,.63)
                place(knock(r,67,2.67,1.92),at+.26,.33)
            for _ in range(102):
                place(spray(r,6,.17,.043,r.uniform(670,1850)),r.uniform(0,seconds),r.uniform(.05,.13))
    wet=norm(np.stack([reverb(y,room,i,True) for i,y in enumerate(field)]))
    wash={'hall':.58,'sea':.19,'storm':.24}[key]
    return tidy(norm(field) + wash*wet,peak,.053)
