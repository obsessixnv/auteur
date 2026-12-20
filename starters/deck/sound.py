"""Generate an original looping instrumental and pitched engine sounds locally."""
from math import cos, exp, sin, tau
from random import Random
from struct import pack
import wave

RATE=24000


def render(folder):
    folder.mkdir()
    def save(name,data):
        with wave.open(str(folder/(name+".wav")),"wb") as target:
            target.setparams((1,2,RATE,len(data),"NONE",""))
            target.writeframes(b"".join(pack("<h",int(28500*max(-1,min(1,x)))) for x in data))

    def notes(name,seconds,score):
        samples=[0.] * round(seconds*RATE)
        for start,midi,gain,duration in score:
            pitch=tau*440*2**((midi-69)/12)
            for i in range(round(duration*RATE)):
                t=i/RATE
                x=t*pitch
                tone=sin(x)+.3*sin(x*2)+.18*sin(x*3)*exp(-9*t)
                env=min(1,t*120,(duration-t)*45)*exp(-3*t/duration)
                samples[(round(start*RATE)+i)%len(samples)] += gain*env*tone
        save(name,samples)
    score=[]
    for bar,root in enumerate((40,43,45,47,40,43,38,35)):
        for beat,interval in enumerate((0,12,7,12,0,7,10,12)):
            start=2*bar+beat*.25
            score.append((start,root+interval,.30,.29))
            if beat%2:
                score.append((start,root+interval+19,.123,.45))
                score.append((start+.125,root+interval+12,.084,.20))
            if beat in (0,3,6):
                score.append((start,root+[31,29,28,26][bar%4],.17,.82))
    notes("run",16,score)
    for name,pitches in dict(jack=[43,55,43],fit=[63,70,75],crown=[64,71,76,80,83,88],
                             late=[62,55,52,47],passby=[71,76]).items():
        notes(name,1.8,[(i*.099,midi,.24,1.09) for i,midi in enumerate(pitches)])
    # Integrate the instantaneous pitch through a simulated upshift.
    rng=Random(76)
    phase=0.
    idle=[]
    for j in range(RATE):
        t=j/RATE
        x=tau*67*t+.29*sin(tau*5*t)
        idle.append(.19*(sin(x)+.44*sin(2*x)+.21*sin(5*x)))
    save("engine",idle)
    for name,accel,wind in [("rev",110,.04),("turbo",190,.14),("whoosh",75,.27),("boil",-73,.17)]:
        data=[]
        hiss=0
        for j in range(RATE):
            t=j/RATE
            phase+=tau*(100+accel*(t-.33*max(0,min(1,(t-.44)*11))))/RATE
            hiss=.81*hiss+.19*rng.uniform(-1,1)
            engine=sin(phase)+.44*sin(2*phase)+.26*sin(5*phase)
            data.append((.19*engine+wind*hiss)*min(1,t*18,(1-t)*4))
        save(name,data)
