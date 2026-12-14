"""A mechanical pulse, two signals and four arrangements of the station melody."""
from math import sin,exp,tau
import random
from struct import pack
import wave

RATE=24000


def render(folder):
    folder.mkdir()
    cues=[]
    rng=random.Random(12)
    def clip(name,seconds,notes):
        samples=[0.] * int(seconds*RATE)
        for start,midi,level,length,voice in notes:
            tone=tau*440*2**((midi-69)/12)
            for i in range(round(length*RATE)):
                t=i/RATE
                x=t*tone
                env=min(1,t*55,max(0,length-t)*16)
                if voice=="tick":
                    y=(rng.uniform(-1,1)*.7+sin(x))*exp(-60*t)
                elif voice=="bell":
                    y=(sin(x)+.56*sin(2.71*x)+.29*sin(4.01*x))*exp(-3*t)
                elif voice=="brass":
                    y=sin(x)+.61*sin(1.002*x*2)+.32*sin(x*3)+.2*sin(x*4)
                elif voice=="reed":
                    v=x+.13*sin(5*tau*t)
                    y=sin(v)+.23*sin(2*v)+.19*sin(3*v)
                    env*=min(1,t*6,max(0,length-t)*6)
                else:
                    y=(sin(x)+.26*sin(2.006*x)+.15*sin(3*x))*exp(-3*t/length)
                samples[(round(start*RATE)+i)%len(samples)] += level*env*y
        with wave.open(str(folder/(name+".wav")),"wb") as file:
            file.setparams((1,2,RATE,len(samples),"NONE",""))
            file.writeframes(b"".join(pack("<h",int(28400*max(-1,min(1,v)))) for v in samples))
        cues.append(name)
    score=[]
    for i,(bass,third,high) in enumerate([(38,53,69),(34,50,65),(36,52,67),(33,49,64)]):
        for j,key in enumerate([bass,bass+12,third,high,third+7,third]):
            score.append((i*3+j*.5,key,.36 if not j else .17,2,"key"))
            score.append((i*3+j*.5,78 if j%2==0 else 71,.09,.08,"tick"))
    clip("nocturne",12,score)
    clip("switch",.22,[(0,63,.32,.1,"tick"),(.08,71,.2,.1,"tick")])
    clip("bells",2.4,[(0,76,.32,1.4,"bell"),(.52,76,.32,1.7,"bell")])
    clip("horn",1.3,[(0,45,.28,1,"brass"),(.03,52,.16,.93,"brass")])
    clip("echo",3.3,[(i*.56,76,.31*(.65**i),1,"bell") for i in range(5)])
    clip("steps",3.2,[(i*.33,n,.3,.85,"key") for i,n in enumerate([62,65,68,67,61,57,50])])
    tune=[(i*.36,n,.31,.48 if i<5 else 1.2,"reed") for i,n in enumerate([62,65,69,67,65,62])]
    clip("solo",3.4,tune)
    clip("chorus",3.5,tune+[(i*.36,n,.22,.52 if i<5 else 1.25,"reed") for i,n in enumerate([57,62,65,64,60,57])])
    return cues
