"""Soft struck glass tones and a broken chord for finishing the game."""
import math,struct,wave
for name,notes,duration,delay in [
        ('ruby',[293.66],.57,0),('amber',[369.99],.57,0),
        ('jade',[440],.57,0),('iris',[587.32],.57,0),
        ('clear',[587.32,739.98],.62,.12),('miss',[207.65,155.56],.65,.18),
        ('finale',[293.66,369.99,440,587.32,880],1.45,.125)]:
    with wave.open(name+'.wav','wb') as f:
        f.setparams((1,2,22050,0,'NONE','not compressed'))
        def sample(t):
            val=0.
            for j,n in enumerate(notes):
                u=t-j*delay
                if u<0:continue
                a=math.tau*u*n
                hit=(math.sin(a)+.21*math.sin(2*a)+.14*math.sin(3.018*a)*math.exp(-9*u))
                val+=hit*min(1,u*190)*math.exp(-6.5*u)*min(1,30*(duration-t))
            return round(val*8600)
        f.writeframes(b''.join(struct.pack('<h',sample(i/22050)) for i in range(int(duration*22050))))
