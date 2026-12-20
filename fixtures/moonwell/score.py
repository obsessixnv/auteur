"""A small glass harmonica with a struck attack and sustained partials."""
from math import exp, sin, tau
from struct import pack
import wave

RATE=24000


def render(folder):
    folder.mkdir()
    def clip(name,seconds,score):
        samples=[0.] * int(seconds*RATE)
        for start,midi,level,length in score:
            pitch=tau*440*2**((midi-69)/12)
            for i in range(int(length*RATE)):
                t=i/RATE
                x=t*pitch
                tone=sin(x)+.24*sin(x*2.002)+.11*sin(x*3.97)*exp(-9*t)
                env=min(1,t*120,(length-t)*45)*exp(-4*t/length)
                samples[(round(start*RATE)+i)%len(samples)] += level*env*tone
        with wave.open(str(folder/(name+".wav")),"wb") as file:
            file.setparams((1,2,RATE,len(samples),"NONE",""))
            file.writeframes(b"".join(pack("<h",int(27000*max(-1,min(1,v)))) for v in samples))
    score=[]
    for i,(root,third,high) in enumerate([(45,60,76),(41,57,72),(48,64,79),(43,59,74)]):
        for beat,note in enumerate([root,third,high,third+7,root+12,third,high-5,third+7]):
            score.append((i*3+beat*.375,note,.26 if beat==0 else .13,2.4))
    clip("glass",12,score)
    for name,notes in dict(rain=[72,69],gold=[76,79],leaf=[72,76],bloom=[69,72,76,81],
                           draft=[79,83,86],morning=[60,64,67,72,76,79,84],night=[64,60,57,52]).items():
        clip(name,2.4,[(i*.099,n,.32,1.35) for i,n in enumerate(notes)])
