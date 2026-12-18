"""An imaginary instrument loft. Additive synthesis, noise resonators and a stone-room IR.

All audio and music are made here and in score.py. Durations are in seconds,
pitch in hertz except where a MIDI note number is explicitly requested.
"""
from pathlib import Path
import math
import os
import wave
import numpy as np
from math import pi,log,sqrt
SR=32000
TAU=2*pi
def seed(s):
    global rng
    rng=np.random.default_rng(s)
seed(118)
def hz(midi):return 440*2**((midi-69)/12)
def samples(duration):return max(1,round(duration*SR))
def timebase(duration):return np.arange(samples(duration),dtype=np.float64)/SR
def seconds(x):return len(x)/SR
def db(x):return 20*np.log10(max(.0000001,x))
def rms(x):return np.sqrt((x*x).mean())
def norm(x):return x/max(1e-8,rms(x))
def sine(f,t,phase=0):return np.sin(TAU*f*t+phase)
def ramp(t,d):return np.clip(t/max(.00001,d),0,1)
def curve(t,d):return .5-.5*np.cos(pi*ramp(t,d))
def edge(t,attack,tail):return curve(t,attack)*curve(t[-1]-t,tail)
def fade(t,attack,length,tail=.13):return edge(t,attack,min(t[-1]*.27,tail))*np.exp(-t/length)
def silence(duration,n=1):return np.zeros((samples(duration),n)) if n!=1 else np.zeros(samples(duration))
def noise(t,f=1000,width=1100,slope=1):
    """Band-limited stochastic source with predictable power and loopable endpoints."""
    n=len(t)
    spec=np.fft.rfftfreq(n,1/SR)
    q=rng.normal(size=len(spec))+1j*rng.normal(size=len(spec))
    env=np.exp(-.5*((spec-f)/width)**2)
    if slope!=1:env*=((spec+80)/(f+80))**(1-slope)
    env*=np.clip((spec-10)/40,0,1)
    return norm(np.fft.irfft(q*env,n))
def sweep(t,f0,f1,d=.04):
    phase=f1*t+(f0-f1)*d*(1-np.exp(-t/d))
    return np.sin(TAU*phase)
def pitchcurve(t,fs):
    times=np.linspace(0,t[-1],len(fs))
    return np.sin(TAU/SR*np.cumsum(np.interp(t,times,fs)))
def place(dst,at,x,gain=1,pan=0,wrap=False):
    """Add a mono note with equal-power pan, or a stereo performance unchanged."""
    if dst.ndim>1 and x.ndim==1:
        x=x[:,None]*np.sqrt([1-np.clip(pan,-1,1),1+np.clip(pan,-1,1)])
    elif dst.ndim==1 and x.ndim==2:x=x.mean(axis=1)
    a=round(at*SR)
    src=0
    if wrap:a%=len(dst)
    if a<0:src=-a;a=0
    if a>=len(dst):return
    while src<len(x):
        n=min(len(x)-src,len(dst)-a)
        if n>0:dst[a:a+n]+=x[src:src+n]*gain
        src+=n;a=0
        if not wrap:break
def soft(x,amount=1):return np.tanh(x*amount)
def ir(duration):
    """A synthetic acoustic response. Bright stone at the front, then dark diffuse air."""
    t=timebase(duration)
    body=noise(t,310,1250)*np.exp(-t*5.7/duration)
    air=noise(t,4710,3410)*np.exp(-t*12/duration)
    wet=(body+.5*air)*ramp(t,.101)
    wet=wet/max(.001,np.linalg.norm(wet))
    for pos,level in [(.0312,.34),(.0641,.23),(.0712,-.18),(.1311,.147),(.1641,-.093),(.2341,.073)]:
        k=int((pos+rng.uniform(-.002,.002))*SR)
        if k<len(wet):wet[k]+=level
    return wet
def reverberate(x,wet=.29,tail=1.6,loop=False):
    n=len(x)
    full=len(x)+samples(tail)-1
    fft_size=1<<(full-1).bit_length()
    if x.ndim==2:return np.stack([reverberate(x[:,i],wet,tail,loop) for i in [0,1]],axis=1)
    response=ir(tail)
    e=np.fft.irfft(np.fft.rfft(x,fft_size)*np.fft.rfft(response,fft_size),fft_size)[:full]
    if loop:
        for i in range(n,full,n):
            v=e[i:i+n]
            e[:len(v)]+=v
        e=e[:n]
    output=wet*e
    output[:n]+=x
    return output
def save(name,x,peak=.48,wet=.27,tail=1.16,loop=False,level=None,drive=0):
    if wet:x=reverberate(x,wet,tail,loop)
    x=x-x.mean(axis=0)
    if drive:x=soft(x*drive/max(np.max(np.abs(x)),1e-9))
    amp=peak/max(np.max(np.abs(x)),.00001)
    if level is not None:amp=min(amp,level/max(rms(x),1e-9))
    x*=amp*.868   # leave transient headroom when several strikes coincide
    if not loop:x[-min(len(x),512):]*=np.linspace(1,0,min(len(x),512)).reshape((-1,1) if x.ndim==2 else (-1,))
    data=(x*32766).astype('<i2')
    assert data.nbytes<16*1024*1024
    with wave.open(str(Path('audio')/(name+'.wav')),'wb') as f:
        f.setnchannels(1 if data.ndim==1 else 2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())
    if os.getenv('STATS'):print(f'{name:10s} {seconds(x):6.2f}s {db(np.max(np.abs(x))):5.1f} peak {db(rms(x)):5.1f} rms')

def drum(duration=.5,note=82,size=.14,air=.5):
    t=timebase(duration)
    skin=1.04*sweep(t,note*2.7,note,.031)+.31*sweep(t,note*5.8,note*1.527,.023)
    snare=noise(t,760,1632)
    return edge(t,.0013,min(.1,duration*.29))*(skin*np.exp(-t/size)+snare*air*np.exp(-t/(size*.17)))
def bell(f,length=5,tone=1,heavy=False):
    """Twin close modes on the hum and prime produce a rolling beat."""
    t=timebase(length)
    partials=[(.5013,.68,.691),(.5041,.19,.542),(1,.81,.489),(1.0038,.371,.431),
              (1.193,.433,.343),(1.49,.198,.364),(2.003,.604,.293),(2.542,.316,.242),
              (2.688,.264,.14),(3.021,.239,.23),(3.188,.147,.207),(3.769,.221,.142),(4.276,.136,.17),
              (5.172,.132,.093),(6.042,.125,.11),(7.489,.083,.086),(8.023,.081,.082),(10.341,.069,.069)]
    out=np.zeros_like(t)
    for i,(r,a,decay) in enumerate(partials):
        if r*f>13900:continue
        L=decay*length*.726
        attack=.003+.023/(r+.57)
        out+=a*(tone if i>5 else 1)*np.exp(-t/L)*ramp(t,attack)*sine(f*r,t,rng.uniform(0,TAU))
    strike=noise(t[:min(len(t),int(SR*.19))],f*3,1250+f)
    place(out,0,strike*np.exp(-timebase(seconds(strike))/.016),.63*tone)
    if heavy:
        place(out,0,drum(.69,56,.174,.47),1.37)
        place(out,.013,drum(.33,111,.11,.73),.59)
    return edge(t,.0009,.47 if length>2 else length*.15)*out
def steel(f,duration=.62,bright=1):
    t=timebase(duration)
    out=np.zeros_like(t)
    for k,w in [(1,.67),(1.423,.38),(1.932,.46),(2.387,.18),(3.558,.354),(5.71,.137),(7.36,.097)]:
        if f*k<14200:out+=w*sine(k*f,t,rng.uniform(-pi,pi))*np.exp(-t*3*(k**.55)/duration)
    out+=.81*bright*noise(t,3841,2954)*np.exp(-t/.0156)
    return out*edge(t,.0012,.12)
def swish(duration,lo=416,hi=3271,weight=1):
    t=timebase(duration)
    e=t/(duration+1e-7)
    attack=.235*duration
    env=np.clip(1-np.abs(e-.41)*2.1,0,1)**1.374*edge(t,.065*duration,.16*duration)
    sweep=norm(noise(t,lo,lo*.69))*np.exp(-((e-.519)/.241)**2)*.883
    air=noise(t,hi,hi*.66)*np.exp(-((e-.318)/.131)**2)*.46
    tone=pitchcurve(t,[946,734,644,491,233,122])*.31
    return (sweep+air+tone)*env+noise(t,123,136)*env*weight*.627

def effects():
    seed(284)
    # Foot placement. Heel, leather, then the short jingle of the spurs.
    for j,key in enumerate(['stepa','stepb','boot']):
        big=j==2
        out=silence(.42 if big else .292)
        t=timebase(seconds(out))
        mid=174 if j==0 else 131 if j==1 else 66
        out+=noise(t,446 if not big else 246,293)*fade(t,.0024,.048)
        out+=noise(t,2890,1146)*fade(t,.0011,.041)*.217
        place(out,.001,drum(.268,mid,.054,.751),.96)
        place(out,.047,drum(.173,311,.021,.78),.52)
        place(out,.084 if not big else .154,steel(1831 if not big else 682,.141,.35),.147 if not big else .34)
        save(key,out,.203 if not big else .353,.178,.57,drive=.886)
    save('toll',bell(146.832,8.61,.91,True),.509,.432,2.38,drive=1.246)
    t=timebase(.752)
    out=swish(.344,631,4173,.32)
    place(out,.037,pitchcurve(t,[971,680,140,96])*fade(t,.081,.063),.314)
    save('swish',out,.229,.24,.498,drive=1.47)
    out=swish(.477,122,774,1.479)
    place(out,.03,swish(.366,551,2674,1.01),.68)
    save('hammer',out,.419,.27,.831,drive=1.576)
    out=swish(.56,257,3128,.661)
    place(out,.021,swish(.458,1976,4188,.376),.49)
    place(out,.124,steel(1038,.459,.06),.201)
    save('dash',out,.263,.272,.817,drive=1.29)
    # Hit, critical and armoured rejection have different inharmonic attacks.
    for name,f in [('strike',587),('critical',743),('clang',1563),('parry',1318)]:
        out=silence(1.11)
        place(out,0,steel(f,1.039),.96)
        place(out,.007,steel(f*.683,.684),.673)
        if name in ['strike','critical']:
            place(out,0,drum(.41,99,.09,1.17),1.83)
            place(out,.028,swish(.353,784,2351,.46),.627)
        if name in ['parry','critical']:
            place(out,.021,bell(1467,1.25,1.1),.581)
            place(out,.074,bell(2218,1.14,.86),.491)
            place(out,.019,sweep(t,452,1908,.013)*fade(t,.015,.066),.476)
        if name=='clang':place(out,.035,steel(298,.424,.31),.857)
        save(name,out,.472 if name!='clang' else .308,.294,1.23,drive=1.4)
    t=timebase(.761)
    out=drum(.761,78,.173,.714)*1.69
    # Short, falling effort noise with a breath formant.
    voice=soft(pitchcurve(t,[137,163,117,96,60])*2.4+pitchcurve(t,[281,324,238,178,109]))
    place(out,.032,(voice+.42*noise(t,518,181)+.19*noise(t,1146,327))*fade(t,.051,.15),1.32)
    place(out,.065,steel(427,.21),.563)
    save('hurt',out,.472,.27,1.246,drive=1.236)
    t=timebase(.845)
    out=noise(t,923,893)*fade(t,.004,.237)
    for j in range(13):
        place(out,.025*j,steel(rng.uniform(467,1924),.303,.193),.56/(1+j*.16))
    save('scrape',out,.308,.32,.869,drive=1.4)
    # Low preparatory groan, audible before the attack even when looking away.
    t=timebase(.914)
    out=noise(t,184,102)*edge(t,.039,.384)*.56
    out+=pitchcurve(t,[73,91,126,133,98])*edge(t,.217,.22)*.95
    for j in range(3):place(out,.112*j,steel(321+j*89,.457,.5),.413)
    save('raise',out,.324,.23,.862,drive=1.337)
    t=timebase(1.235)
    out=bell(293.663,1.235,.92)
    out+=bell(146.831,1.235,.37)[::-1]*edge(t,.019,.082)
    out+=pitchcurve(t,[147,175,196,215,220])*edge(t,.917,.086)*.786
    save('warning',out,.398,.306,1.119,drive=1.243)
    t=timebase(2.414)
    out=bell(146.832,2.414,.78,True)
    out+=noise(t,278,277)*fade(t,.047,.35)*.758
    out+=noise(t,2712,1842)*fade(t,.029,.245)*.329
    out+=sweep(t,176,49,.16)*fade(t,.058,.283)*1.147
    save('wave',out,.516,.306,1.431,drive=1.278)
    # Gate weight, metal links, snapped seals.
    for name in ['seal','lock','break','fall','snap','rope']:
        n=22 if name in ['break','lock'] else 13
        length=2.49 if name=='break' else 1.427
        out=silence(length)
        if name!='rope':
            place(out,0,drum(.783,64,.212,.686),1.63)
            place(out,.048,steel(931 if name=='snap' else 369,.69,.661),.937)
        for j in range(n):
            pos=(j/n)*length*.529+rng.uniform(0,.026)
            place(out,pos,steel(rng.uniform(531,2304),rng.uniform(.127,.572),.23),.33/(1+j*.086))
        if name=='seal':
            place(out,.002,bell(1174.66,1.223),.886)
            place(out,.266,drum(.672,86,.092,1.316),1.426)
        if name in ['break','fall','lock']:
            t=timebase(length)
            out+=noise(t,221,317)*fade(t,.023,.274)*.816
            place(out,.031,bell(82.402,length,.623,True),.653)
        if name=='snap':
            t=timebase(length)
            out+=noise(t,5517,2640)*fade(t,.002,.088)*1.054
        save(name,out,.437 if name!='rope' else .254,.294,1.396,drive=1.34)
    # Story chords and spectral breaths.
    for name,f in [('death',103.826),('phase',164.814),('breathe',293.665)]:
        t=timebase(4.136)
        a=bell(f,4.136,.398)
        out=silence(4.136,2)
        place(out,0,a,.8,-.25)
        place(out,.281,bell(f*(1.498 if name=='breathe' else 1.187),3.41,.63),.786,.246)
        for k in range(5):
            n=(noise(t,316+46*k,54)*.133+noise(t,1418-78*k,117)*.061)
            place(out,.15*k,n*edge(t,.51,2.773),1,rng.uniform(-.58,.58))
        if name=='phase':
            place(out,.39,swish(1.453,327,1386,1.344),.725)
        if name=='death':place(out,0,drum(.817,55,.23,.569),1.472)
        save(name,out,.258 if name=='breathe' else .384,.416,1.736,drive=1.219)
if __name__=='__main__':effects()
