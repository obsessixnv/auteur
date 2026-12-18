"""Audit one printing or compare independent printings byte for byte."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import wave
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'src/score'))
from game.systems import AUDIO
from acoustics import RATE, samples
from build import SOUNDS, CUES, SCORE, BEDS


def probe(path,key):
    size=path.stat().st_size
    assert 44<size<16*1024**2
    with wave.open(str(path),'rb') as src:
        assert src.getnchannels()==(1 if key in CUES else 2)
        assert src.getsampwidth()==2 and src.getframerate()==RATE
        count=src.getnframes()
        data=src.readframes(count)
        assert len(data)==count*2*src.getnchannels()
        y=np.frombuffer(data,dtype='<i2').reshape(count,src.getnchannels()).astype(np.float32)/32768
    expected=(SCORE[key][0]*SCORE[key][1] if key in SCORE else (BEDS|CUES)[key][0])
    assert count==samples(expected)
    peak=np.max(np.abs(y))
    rms=np.sqrt((y*y).mean())
    assert .03<peak<.72 and .003<rms<.151,(key,peak,rms)
    offset=float(np.abs(y.mean(axis=0,dtype=np.float64)).max())
    assert offset<.00015,(key,offset)
    meta={'file':str(path.name),'bytes':size,'samples':count,'peak':round(float(peak),5),
          'rms':round(float(rms),5),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    if key in CUES:
        assert np.all(y[[0,-1]]==0),key
        onset=np.flatnonzero(np.abs(y)>peak*.05)[0]
        meta['attack_ms']=round(onset*1000/RATE,2)
        assert onset<samples(.127),(key,onset)
    else:
        # An audible digital seam produces an atypically large single-sample step.
        wrap=np.abs(y[-1]-y[0])
        diffs=np.abs(y[1:]-y[:-1])
        quantile=np.quantile(diffs,.9999,axis=0)
        meta['wrap_step']=round(float(wrap.max()),6)
        meta['near_peak_step']=round(float(quantile.max()),6)
        assert np.all(wrap<=quantile),(key,wrap,quantile)
        pairs=np.corrcoef(y.T)[0,1]
        assert -.2<pairs<.997,(key,pairs)
        meta['stereo_correlation']=round(float(pairs),5)
        # One-second blocks catch empty bars. The final block may be a partial bar.
        spans=np.array_split(y,count//RATE)
        power=[float(np.mean(x*x)) for x in spans]
        assert min(power)>.0000001,(key,power)
    return meta


def audit(folder,other=None):
    rows=(folder/'audio.world').read_text(encoding='utf-8').splitlines()
    assert len(rows)==len(SOUNDS)==len(AUDIO)
    expect={f'sound.{k} sounds/{k}.wav' for k in AUDIO}
    assert set(rows)==expect
    assert {p.stem for p in (folder/'sounds').glob('*.wav')}==set(SOUNDS)==set(AUDIO)
    report=[]
    for key in SOUNDS:
        path=folder/'sounds'/(key+'.wav')
        report.append(probe(path,key))
        if other:
            assert path.read_bytes()==(other/'sounds'/path.name).read_bytes(),path
    if other:
        assert (folder/'audio.world').read_bytes()==(other/'audio.world').read_bytes()
    assert len({r['sha256'] for r in report})==len(report)
    return {'rate':RATE,'count':len(report),'bytes':sum(r['bytes'] for r in report),
            'music_seconds':sum(r[0]*r[1] for r in SCORE.values()),'cues':report}


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('folder',type=Path)
    args.add_argument('--compare',type=Path)
    opt=args.parse_args()
    print(json.dumps(audit(opt.folder,opt.compare),indent=2))
