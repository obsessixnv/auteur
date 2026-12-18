"""Spatial beds independent of the musical loops. All events cross their loop seam."""
import numpy as np

from acoustics import (F, clock, rng, osc, fade, envelope, colour, band, stereo, add,
                       reverb, tidy, norm, note, window)
from objects import spray, bubble, knock, strike, links, bell, rasp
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


def rain(r,t):
    """Individual drops on standing water, with heavier ones ticking on iron."""
    patterns=[]
    u=clock(.124)
    for i in range(32):
        noise=band(r,u,740,8020)*envelope(u,.00083,r.uniform(.004,.012))
        if i%5:
            add(noise,bubble(r,r.uniform(670,2740)),.001,.41)
        else:
            add(noise,strike(r,'iron',r.uniform(1270,3850),.122,.136,.4),0,.74)
        patterns.append(norm(noise))
    out=np.zeros(len(t),F)
    for _ in range(round(t[-1]*79)):
        add(out,patterns[r.integers(len(patterns))],r.uniform(0,t[-1]),
            .072+.93*r.random()**4,True)
    return norm(out*gusts(r,t,7)**1.52)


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
            field[side] = core*.218 + air*tremor*.087 + .141*band(r,t,72,226)*tremor
        elif key=='sea':
            field[side] = core*.41 + air*tremor*.211 + .2*band(r,t,870,5640)*gusts(r,t,13)
        else:
            field[side] = core*.43 + air*tremor*.291 + .265*band(r,t,610,5100)*gusts(r,t,11)
            field[side] += .493*rain(rng(('squall',side)),t)
    if key=='hall':
        # Isolated water beads fall from the drain vaults, with catches further back.
        for at in (1.24,2.77,3.54,8.44,13.63,19.71,21.1,25.72,31.72,32.4,39.17,44.82,50.61):
            h=r.uniform(461,1173)
            pan=r.choice([-1,1])*r.uniform(.12,.77)
            gain=r.uniform(.071,.23)
            drop=spray(r,5,.31,.053,h)
            place(drop,at,gain,pan)
            place(spray(r,3,.18,.027,h*1.52),at+r.uniform(.15,.43),gain*.58,pan-.04)
            # First bounce from across the aisle, then the back of the vault.
            reflected=colour(drop,[(0,.34),(1040,.95),(2370,.51),(5960,0)])
            place(reflected,at+.086,gain*.393,-pan*.87)
            place(reflected,at+.196,gain*.247,pan*.36)
        for at in (1.5,16.9,39.1,52.3):
            place(recede(r,clock(4.5),.27),at,.136)
            place(creak(r,2.88,126),at+.68,.114)
        for at in (9.1,29.3,46.6):
            place(links(r,.43,7,.14,2),at,.104)
            place(strike(r,'shell',187,1.44,1.5),at+.39,.122)
        for at in (6.2,38.67):
            place(bell(r,note(38),6.31,True),at,.063)
        # A few threads of runoff find the steps and drain away into the dark.
        for at,side in ((3.62,-.54),(17.2,.73),(33.8,-.81),(45.47,.38)):
            u=clock(r.uniform(2.4,4.7))
            sheet=band(r,u,391,2270)+.55*band(r,u,1771,6640)
            flow=np.interp(u,np.linspace(0,u[-1],18),r.uniform(.43,.91,18))
            place(fade(sheet*flow,.39,1.71),at,.066,side)
            for _ in range(38):
                dt=r.uniform(.09,u[-1])
                place(bubble(r,r.uniform(310,1810)),at+dt,
                      r.uniform(.027,.109)*(1-dt/u[-1]),side+r.uniform(-.13,.13))
    else:
        at=-.78
        distance=.73 if key=='storm' else 1
        while at<seconds-.88:
            space=r.uniform(3.47,6.81) if key=='sea' else r.uniform(2.94,4.35)
            left=r.uniform(-.71,.71)
            wave=recede(r,clock(space+1.23),.491)
            place(wave,at,r.uniform(.36,.69)*distance,left)
            place(wave,at+r.uniform(.25,.58),.26*distance,-left)
            place(recede(r,clock(space*.72),1.2),at+space*.24,.4*distance,-left*.7)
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
