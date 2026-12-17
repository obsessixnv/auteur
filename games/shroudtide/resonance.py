"""An offline sampler, wind model and stereo room. Python standard library only."""
from array import array
from functools import lru_cache
from math import cos, exp, pi, sin, sqrt, tau, tanh
from pathlib import Path
from random import Random
import sys
import wave


RATE=32000
ROOT=Path(__file__).with_name("samples")
NOTES={
    "bow":[36,43,50,57,64], "sp":[36,43,50,57],
    "ens":[57,59,69], "fiddle":[64,69], "shake":[28,36],
    "trem":[48,59,69], "horn":[36,46,50], "pedal":[39],
    "organ":[60], "harp":[35,48,69], "skin":[41,49]
}


def zeros(n):
    return array("f",[0])*n


@lru_cache(maxsize=54)
def take(name):
    with wave.open(str(ROOT/(name+".wav")),"rb")as f:
        assert (f.getframerate(),f.getsampwidth(),f.getnchannels())==(RATE,2,1)
        raw=array("h",f.readframes(f.getnframes()))
    if sys.byteorder!="little":raw.byteswap()
    # Mic motion, valve noise and the natural leading breath remain audible.
    # A gentle high pass removes DC before transposition or time reversal.
    high=zeros(len(raw))
    last=0
    for i,x in enumerate(raw):
        last+=.0031*(x-last)
        high[i]=x-last
    peak=max(abs(min(high)),max(high))
    rms=sqrt(sum(v*v for v in high)/len(high))
    gain=min(1/peak,.19/rms)
    return array("f",(v*gain for v in high))


@lru_cache(maxsize=96)
def pitch(name,ratio,offset=0.,backwards=False):
    a=take(name)
    if backwards:a=a[::-1]
    end=len(a)-1
    if ratio==1:return a[round(RATE*offset):]
    k=RATE*offset
    n=max(0,int((end-k)/ratio))
    out=zeros(n)
    for i in range(n):
        pos=k+i*ratio
        j=int(pos)
        out[i]=a[j]+(a[j+1]-a[j])*(pos-j)
    return out


def envelope(n,attack,tail):
    a=min(n,max(2,int(attack*RATE)))
    b=min(n,max(2,int(tail*RATE)))
    return a,b


def damp(signal,amount):
    out=zeros(len(signal))
    at=0.
    for i,s in enumerate(signal):
        at+=amount*(s-at)
        out[i]=at
    return out


class Hall:
    """A looping bus wraps late releases into the head of the same bar."""
    def __init__(self,seconds,seed,*,stereo=True,loop=False):
        self.n=round(seconds*RATE)
        self.rng=Random(seed)
        self.l=zeros(self.n)
        self.r=zeros(self.n)if stereo else None
        self.loop=loop

    def lay(self,start,waveform,volume=.6,pan=0,duration=None,rise=.003,fall=.087):
        a,b=self.l,self.r
        k=round(start*RATE)
        n=len(waveform) if duration is None else min(len(waveform),round(RATE*duration))
        if not self.loop:n=min(n,self.n-k)
        attack,tail=envelope(n,rise,fall)
        left=volume if b is None else volume*sqrt(.5-.5*pan)
        right=volume*sqrt(.5+.5*pan)
        if self.loop:k%=self.n
        for i in range(max(0,-k),n):
            if k+i>=self.n:k-=self.n
            sample=waveform[i]
            if i<attack:
                v=i/attack
                sample*=v*v*(3-2*v)
            if i>n-tail:
                v=(n-i)/tail
                sample*=v*v
            a[k+i]+=left*sample
            if b is not None:b[k+i]+=right*sample

    def hit(self,time,name,level=1.,speed=1.,pan=0,*,offset=0,back=False,
            duration=None,rise=.0016,fall=.093,soft=0.):
        v=pitch(name,speed,offset,back)
        if soft:v=damp(v,soft)
        self.lay(time,v,level,pan,duration,rise,fall)

    def note(self,time,instrument,midi,level,length,pan,*,rise=None,tail=None,detune=0):
        nearest=min(NOTES[instrument],key=lambda p:abs(p-midi))
        rate=2**((midi-nearest+detune/100)/12)
        pluck=instrument in ("sp","skin","harp")
        if rise is None:rise=.001 if pluck else min(.16,length*.19)
        if tail is None:tail=min(.28 if pluck else .53,length*.39)
        self.hit(time,instrument+str(nearest),level,rate,pan,duration=length,rise=rise,fall=tail)

    def tone(self,time,freq,end,seconds,level,pan=0.,*,attack=.004,decay=3.,bend=1,grain=0):
        phase=0.
        n=round(seconds*RATE)
        out=zeros(n)
        rand=self.rng.random
        current=0
        for i in range(n):
            t=i/n
            current+=.039*(rand()-.5-current) if grain else 0
            phase+=tau*(end+(freq-end)*(1-t)**bend)*(1+grain*current)/RATE
            out[i]=sin(phase)*exp(-t*decay)
        self.lay(time,out,level,pan,rise=attack,fall=min(.086,seconds*.34))

    def air(self,time,seconds,level,pan=0.,*,low=.21,high=.018,
            rise=.023,fall=.081,swirl=0.,pressure=1.):
        """Two detuned filter bands. Keep a little high-frequency grit."""
        n=round(seconds*RATE)
        out=zeros(n)
        rand=self.rng.random
        x=y=z=0.
        gain=.63/sqrt(low)
        drift=1.
        rate=tau/n
        for i in range(n):
            if i%128==0 and swirl:
                phase=i*rate
                drift=1+swirl*(.61*sin(3*phase+.54)+.29*sin(7*phase)+.1*sin(19*phase+2.7))
            x+=(rand()-.5-x)*low*drift
            y+=(x-y)*high
            z+=(x-y-z)*min(1,low*drift*2)
            out[i]=gain*(.88*z+.12*(x-y))*drift*pressure
        self.lay(time,out,level,pan,rise=rise,fall=fall)

    def room(self,wet,scale=1.):
        """Cross-coupled feedback delays and damped stone reflections."""
        a,b=self.l,self.r
        one=b is None
        if one:b=a
        alpha=min(.67,.292/scale)
        n=len(a)
        # Pre-roll only reflections for seamless beds. In the first beat
        # the previous chord is still decaying from the end of the phrase.
        delays=[max(3,round(RATE*k*scale))for k in (.04217,.06979,.08861,.10873)]
        p,q,r,s=delays
        x,y,z,t=[zeros(k)for k in delays]
        u=v=w=h=0.
        start=-min(round(RATE*1.593*scale),n) if self.loop else 0
        for i in range(start,n):
            j=i%p;k=i%q;f=i%r;g=i%s
            u+=(x[j]-u)*alpha
            v+=(y[k]-v)*alpha
            w+=(z[f]-w)*alpha
            h+=(t[g]-h)*alpha
            mono=.381*(u+v+w+h)
            x[j]=a[i]+mono-.762*u
            y[k]=b[i]+mono-.762*v
            z[f]=a[i]*.803-b[i]*.322+mono-.762*w
            t[g]=b[i]*.85-a[i]*.281+mono-.762*h
            if i>=0:
                a[i]+=wet*(u+.61*w-.39*v)
                if not one:b[i]+=wet*(v+.63*h-.42*w)

    def save(self,path,peak,rms):
        a,b=self.l,self.r
        stereo=b is not None
        if stereo:
            mix=zeros(self.n*2)
            mix[0::2]=a;mix[1::2]=b
        else:mix=a
        sq=sum(v*v for v in mix)
        if not sq:raise ValueError(f"{path} is silent")
        gain=min(rms/sqrt(sq/len(mix)),1.28*peak/max(abs(min(mix)),max(mix)))
        top=32760*peak
        curve=gain/peak
        out=array("h",(round(tanh(sample*curve)*top)for sample in mix))
        if not self.loop:
            tail=min(self.n,round(.023*RATE))
            for j in range(1,tail+1):
                for i in range(1+stereo):
                    k=-j*(1+stereo)+i
                    out[k]=int(out[k]*(j-1)/tail)
        if sys.byteorder!="little":out.byteswap()
        with wave.open(str(path),"wb")as f:
            f.setparams((1+int(stereo),2,RATE,self.n,"NONE","not compressed"))
            f.writeframes(out.tobytes())
