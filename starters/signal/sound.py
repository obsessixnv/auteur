"""Small clockwork sounds for the tabletop."""
from math import sin,exp,tau
from struct import pack
import wave

def build(dest):
    dest.mkdir()
    out=[]
    for name,length,notes in [
        ("switch",.12,[370,230]),("click",.17,[990,1240]),("roll",.47,[290,494,660]),
        ("sun",.62,[523,659,783]),("moon",.62,[880,659,587]),("oops",.67,[440,370,277]),
        ("finale",1.82,[523,659,783,1046,1174,1319,1568])]:
        samples=[]
        for i in range(round(24000*length)):
            t=i/24000
            tone=0.
            for k,f in enumerate(notes):
                age=t-k*length*.58/len(notes)
                if age<0:break
                phi=tau*f*age
                tone+=(sin(phi)+.3*sin(2.01*phi)+.115*sin(3.002*phi))*min(1,age*500)*exp(-9*age/length)
            samples.append(pack('<h',round(8200*tone*min(1,150*(length-t)))))
        with wave.open(str(dest/(name+'.wav')),'wb') as audio:
            audio.setparams((1,2,24000,0,'NONE','not compressed'))
            audio.writeframes(b''.join(samples))
        out.append(f"sound.{name} soundbox/{name}.wav")
    return out
