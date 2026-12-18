"""Check the two endings against the harbour animation, timed at 60 Hz."""
import argparse
import json
from pathlib import Path
import wave
import numpy as np


RATE=24000
HOP=RATE//60
TICKS=228


def read(path):
    with wave.open(str(path),'rb') as src:
        assert src.getnchannels()==1 and src.getframerate()==RATE
        assert src.getsampwidth()==2 and src.getnframes()==TICKS*HOP
        pcm=np.frombuffer(src.readframes(TICKS*HOP),dtype='<i2')
        assert len(pcm)==TICKS*HOP
        return pcm/32768.


def strength(x,start,stop,low,high):
    y=x[start*HOP:stop*HOP]
    hz=np.fft.rfftfreq(len(y),1/RATE)
    magnitude=np.abs(np.fft.rfft(y*np.hanning(len(y))))*2/len(y)
    return float(np.linalg.norm(magnitude[(hz>low)&(hz<high)]))


def audit(folder):
    lamps,drowned=[read(folder/'sounds'/name) for name in ('lamps.wav','drowned.wav')]
    # First toll and water at the steps are the same in both shots.
    assert np.array_equal(lamps[:44*HOP],drowned[:44*HOP])
    for x in (lamps,drowned):
        assert strength(x,17,46,572,602)>.04  # D5
        assert strength(x,82,102,867,893)>.024  # A5
    # In the flood, the wave crests as the church light dies. By the last
    # spire only the quiet ending should have a clearly audible A.
    wave=[strength(x,115,138,55,242) for x in (lamps,drowned)]
    toll=[strength(x,150,179,867,893) for x in (lamps,drowned)]
    assert wave[1]>max(.02,4*wave[0]),wave
    assert toll[0]>max(.012,4*toll[1]),toll
    return {'ticks':TICKS,'shared_ticks':44,
            'wave_advantage_db':round(float(20*np.log10(wave[1]/max(wave[0],1e-12))),1),
            'bell_advantage_db':round(float(20*np.log10(toll[0]/max(toll[1],1e-12))),1)}


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('folder',type=Path)
    print(json.dumps(audit(args.parse_args().folder),indent=2))
