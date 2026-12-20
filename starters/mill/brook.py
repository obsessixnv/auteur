"""Looping water and wind chimes under the mill sounds."""
from math import exp,sin,tau
from random import Random
from struct import pack
import wave

def build(path):
    rng=Random(471)
    frames=bytearray()
    bass=hiss=0
    for i in range(24000*6):
        t=i/24000
        noise=rng.uniform(-1,1)
        bass=.981*bass+.019*noise
        hiss=.82*hiss+.18*noise
        water=(.71+.10*sin(t*tau/3)+.07*sin(t*tau*2.5))*(.8*bass+.24*hiss)
        chime=0
        for start,f in ((.8,392),(1.6,587),(3.8,493),(4.5,659)):
            age=(t-start)%6
            chime+=.05*min(1,age*62)*exp(-3.1*age)*sin(tau*f*age)
        frames.extend(pack("<h",round(18700*(water+chime)*min(1,t*33,(6-t)*33))))
    with wave.open(str(path),"wb") as clip:
        clip.setparams((1,2,24000,0,'NONE','not compressed'))
        clip.writeframes(frames)
