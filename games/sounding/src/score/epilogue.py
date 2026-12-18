"""One church bell heard across the harbour, before and after the tide."""
import numpy as np
from acoustics import (F, clock, note, band, norm, colour, envelope, bend,
                       spectrum, fade, reverb, add, tidy, window, rng)
from objects import strike, spray


def harbour(flooded,seconds,peak,room):
    # The village clock picks up the opening fifth of the diver's call.
    r=rng('harbour bell')
    t=clock(seconds)
    peal=np.zeros(len(t),F)
    for frame,key,gain in ((17,74,1.),(82,81,.83)):
        hz=note(key)
        bell=spectrum(r,t,hz,[.501,1,1.003,1.196,1.503,2.003,2.016,2.506,3.012,3.34,4.2,5.91],
                      [.49,.85,.39,.218,.204,.54,.24,.14,.29,.12,.064,.043],
                      [1.71,1.28,1.36,.71,.64,.78,.62,.56,.45,.28,.21,.107],.004,.00068)
        add(bell,strike(r,'cup',hz*1.98,.241,.287,.65),.002,.177)
        add(peal,bell,frame/60,gain)
        add(peal,bell,frame/60+.096,gain*.151)
        add(peal,bell,frame/60+.174,gain*.088)
    peal+=norm(reverb(peal,room))*.217
    peal=tidy(peal,.308)
    # Small waves catch the harbour steps.
    quay=np.zeros(len(t),F)
    for at,duration,gain in ((.002,.98,.93),(1.137,1.49,.62),(2.633,.91,.73)):
        u=clock(duration)
        slap=band(r,u,132,615)+.37*band(r,u,790,4430)
        flow=np.interp(u,np.linspace(0,duration,11),r.uniform(.46,.93,11))
        add(quay,slap*flow*envelope(u,.071,duration*.38),at,gain)
        add(quay,spray(r,62,.438,.137,726),at+.162,.28*gain)
    peal=norm(peal+norm(quay)*.047,peak)
    if flooded:
        # The upper partials vanish by picture 125, then the hum by 137.
        low=colour(peal,[(0,1),(390,1),(810,.53),(1120,0)])
        peal-=(peal-low)*window(t,[(1.74,0),(1.98,.57),(2.078,1)])
        peal-=low*window(t,[(1.82,0),(2.069,.59),(2.283,1)])
        body=band(r,t,55,247)+.57*band(r,t,219,916)
        body*=window(t,[(.72,0),(1.27,.13),(1.67,.43),(2.04,1),
                        (2.24,.88),(2.46,.39),(2.96,.14),(seconds,0)])
        crest=band(r,t,441,2710)+.72*band(r,t,1713,6420)
        crest*=window(t,[(1.12,0),(1.628,.17),(1.93,.64),(2.13,1),
                         (2.244,.71),(2.41,.18),(2.63,0)])
        add(body,bend(t,129,47,.154)*envelope(t,.131,.257),1.887,.31)
        add(crest,spray(r,179,.697,.256,773),2.014,.547)
        peal+=tidy(body+crest*.85,peak*.709)*window(t,[(.741,0),(.937,1)])
    # Compensate DC after the wave has begun. Both choices share the first toll.
    gate=fade(np.ones(len(t),F),.004,.44)
    x=peal*gate
    later=gate*window(t,[(.91,0),(1.04,1)])
    x-=later*(np.sum(x,dtype=np.float64)/np.sum(later,dtype=np.float64))
    return x
