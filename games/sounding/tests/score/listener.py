"""Locate an independently recorded playback in the same take's engine mix.

A real audio device starts at its own time. Search once for a coarse offset.
Then measure lag in each half-second without concatenating across outages.
Both inputs must be uncompressed stereo 48 kHz signed 16-bit. No resampling.
"""
import argparse
import json
from pathlib import Path
import wave
import numpy as np

RATE=48000


def pcm(path,seconds=None):
    with wave.open(str(path),'rb') as src:
        assert (src.getnchannels(),src.getframerate(),src.getsampwidth())==(2,RATE,2)
        n=src.getnframes()
        data=src.readframes(n if seconds is None else min(n,int(RATE*seconds)))
    return np.frombuffer(data,dtype='<i2').reshape(-1,2).astype(np.float32)/32768


def corr(x,y):
    # Dot product of a complete x at each possible offset into y.
    assert 0<len(x)<=len(y)
    n=1<<(len(y)-1).bit_length()
    f=np.conjugate(np.fft.rfft(x,n=n))*np.fft.rfft(y,n=n)
    return np.fft.irfft(f,n=n)[:len(y)-len(x)+1]


def lag(x,y):
    dots=corr(x,y)
    squares=np.concatenate(([0.],np.cumsum(y*y,dtype=np.float64)))
    power=np.maximum(0,(squares[len(x):]-squares[:-len(x)]))
    coefficients=dots/np.sqrt(np.maximum(1e-10,np.sum(x*x)*power))
    peak=np.argmax(coefficients)
    return int(peak),float(coefficients[peak])


def measure(source,device,ticks):
    ref=pcm(source,ticks/60)
    heard=pcm(device)
    assert len(ref)==800*ticks and len(ref)<=len(heard)
    x=ref.mean(axis=1)
    y=heard.mean(axis=1)
    def skim(a):
        return a[:len(a)//6*6].reshape(-1,6).mean(axis=1)
    # A short loud phrase establishes time zero, even across a layer fade.
    i,score=lag(skim(x[:4*RATE]),skim(y))
    start=i*6
    probes=[]
    n=RATE//2
    radius=round(.3*RATE)
    for pos in range(0,len(ref)-n+1,n):
        at=start+pos
        a=max(0,at-radius)
        b=min(len(y),at+radius+n)
        if b-a<n:
            break
        offset,similarity=lag(x[pos:pos+n],y[a:b])
        delta=a+offset-pos
        probes.append(dict(sec=pos/RATE,lag=delta,correlation=round(similarity,6)))
        if similarity>.65:
            start=delta
    first=probes[0]['lag']
    last=probes[-1]['lag']
    levels=np.abs(heard).max(axis=1)
    first_sound=np.flatnonzero(levels>.001)
    assert len(first_sound)
    active=levels[first_sound[0]:first_sound[-1]+1]
    detected=np.flatnonzero(active>.00015)
    holes=np.diff(detected)-1
    return dict(reference_samples=len(ref),device_samples=len(heard),
                device_peak=round(float(levels.max()),6),
                initial_score=round(score,6),origin_ms=round(first*1000/RATE,3),
                drift_ms=round((last-first)*1000/RATE,3),
                largest_gap_ms=round(float(holes.max())*1000/RATE,3),
                under_90=sum(p['correlation']<.90 for p in probes),
                median_correlation=round(float(np.median([p['correlation'] for p in probes])),6),
                probes=probes)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('reference',type=Path)
    ap.add_argument('monitor',type=Path)
    ap.add_argument('ticks',type=int)
    args=ap.parse_args()
    print(json.dumps(measure(args.reference,args.monitor,args.ticks),indent=2))
