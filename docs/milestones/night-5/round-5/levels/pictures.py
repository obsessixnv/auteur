"""A cold resume must show the same moving picture, particles and samples."""
from pathlib import Path
import sys
import wave

from restart import invoke, continuation, sequence, saved


def audio(folder):
    with wave.open(str(folder/'timeline.wav')) as stream:
        assert (stream.getframerate(),stream.getnchannels(),stream.getsampwidth())==(48000,2,2)
        return stream.readframes(stream.getnframes())


def check(folder,seed):
    stamp=folder/'step2'
    t=int(saved(stamp)['tick'])
    draw=['--size','640x360','--render','judge']
    full=folder/'reference'
    partial=folder/'recovered'
    start=9+seed
    duration=24+seed
    controls=sequence(seed)
    reference,_=invoke(folder,'reference',controls,start+duration,mode='film',
                       extra=draw+['--out',full,'--from',str(t-start)])
    resumed,_=invoke(folder,'recovered',continuation(controls,t),duration,stamp,
                     mode='film',extra=draw+['--out',partial])
    assert resumed == reference[start:]
    pictures=list(partial.glob('tick_*.png'))
    assert len(pictures) == duration+1
    for pic in pictures:
        assert pic.read_bytes()==(full/pic.name).read_bytes(),pic
    expected=audio(full)[start*3200:]
    assert audio(partial)==expected and len(expected)==len(pictures)*3200 and any(expected)
    assert 'stamp' in resumed[0]['sounds'] and resumed[0]['event']=='checkpoint stamped'
    print(seed,t,len(pictures),len(expected)//4,flush=True)
    return len(pictures)


if __name__=='__main__':
    print('seed restart pictures stereo_frames')
    n=sum(check(Path(sys.argv[1])/f'{i:02}',i) for i in range(20))
    print('20/20 cold starts matched the moving stamp, all',n,'PNGs and',800*n,'stereo frames')
