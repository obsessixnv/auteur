"""Generate Sunwake's little plucked waltz, sea noise and feedback locally."""
from math import cos, exp, sin, tau
from random import Random
from struct import pack
import wave

RATE = 24000


def render(folder):
    folder.mkdir()
    def clip(name,seconds,notes):
        buf = [0.0]*int(RATE*seconds)
        for start,midi,duration,gain,instrument in notes:
            f=440*2**((midi-69)/12)
            for i in range(int(duration*RATE)):
                t = i/RATE
                x = tau*f*t
                if instrument=="brass":
                    sample = .6*sin(x)+.3*sin(2*x)+.1*sin(3*x)
                    envelope = min(1,t*17,(duration-t)*10)
                else:
                    sample = sin(x)+.33*sin(2.003*x)+.16*sin(3.01*x)
                    envelope = min(1,t*190)*exp(-4.4*t/duration)*min(1,(duration-t)*30)
                buf[(int(start*RATE)+i)%len(buf)] += gain*sample*envelope
        write(name,buf)
    def write(name,buf):
        with wave.open(str(folder/(name+".wav")),"wb") as file:
            file.setparams((1,2,RATE,len(buf),"NONE",""))
            file.writeframes(b"".join(pack("<h",round(25000*max(-1,min(1,x)))) for x in buf))
    rng = Random(217)
    noise = 0
    surf=[]
    for i in range(8*RATE):
        noise=.93*noise+.07*rng.uniform(-1,1)
        surf.append(noise*(.42+.2*cos(tau*i/(4*RATE))+.18*sin(tau*i/(8*RATE))))
    write("ocean",surf)
    notes=[]
    for bar, chord in enumerate([(48,55,64,67,74,72),(45,52,60,67,69,72),(41,48,57,65,69,76),
                                 (43,50,59,62,67,71),(48,55,64,72,76,79),(45,52,60,69,72,76),
                                 (41,48,57,65,69,74),(43,50,59,62,71,67)]):
        for beat, idx in enumerate((0,2,4,1,3,5)):
            notes.append((2*bar+beat/3,chord[idx],1.33 if beat%3 else 1.8,.22 if beat%3 else .31,"pluck"))
    clip("tune",16,notes)
    for name,keys in (("gong",[48,55,60]),("chime",[72,79,84]),("snap",[54,48,42]),
                      ("horn",[43,50]),("sunrise",[60,64,67,72,76,79,84])):
        horn = name=="horn"
        clip(name,2.4,[(i*(.025 if horn else .108),k,.54 if horn else 1.22,
                        .4 if horn else .32,"brass" if horn else "pluck") for i,k in enumerate(keys)])
