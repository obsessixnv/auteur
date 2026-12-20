"""Generate two independent stereo tapping performances for The Night Service."""
from array import array
import math
from pathlib import Path
import sys
import wave


def perform(path, *, retry):
    # Each call is 1.5 s long. Tap one second into the call. The last chord
    # in the second performance arrives too early and repeats on the next bar.
    rate = 44_100
    notes = [1,2,3,2,1,3]
    if retry:
        notes.append(3)
    samples = array("h",[0])*(rate*23)
    for n,mask in enumerate(notes):
        start = (1+n*1.5)*rate
        if n==5 and retry:
            start -= rate//2
        for channel,hz in enumerate((660,990)):
            if not (mask & (1<<channel)):
                continue
            for i in range(rate//6):
                t = i/rate
                sound = math.exp(-36*t)*(math.cos(math.tau*hz*t)+.23*math.cos(math.tau*hz*2.7*t))
                samples[2*(int(start)+i)+channel] = round(21800*sound)
    if sys.byteorder=="big":
        samples.byteswap()
    with path.open("xb") as stream, wave.open(stream,"wb") as track:
        track.setparams((2,2,rate,0,"NONE","not compressed"))
        track.writeframes(samples.tobytes())


if __name__=="__main__":
    folder = Path(sys.argv[1])
    folder.mkdir()
    perform(folder/"duet.wav",retry=False)
    perform(folder/"retry.wav",retry=True)
