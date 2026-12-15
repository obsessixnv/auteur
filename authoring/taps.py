"""Use isolated per-channel sounds as one-tick presses in a recorded game."""
from array import array
import hashlib
from io import BytesIO
import sys
import wave

from .challenge import variation
from .gestures import digital_keys
from .project import require


def detect(payload, controls, threshold, quiet):
    require(1<=threshold<=100,"Use a peak threshold of 1–100 percent")
    require(1<=quiet<=60,"Require 1–60 quiet ticks before the next tap")
    require(1<=len(controls)<=2 and len(set(controls))==len(controls),"Map one distinct action per audio channel")
    limit = (32767*threshold+99)//100
    try:
        with wave.open(BytesIO(payload),"rb") as wav:
            channels,width,rate,frames = wav.getparams()[:4]
            require(channels==len(controls) and width==2 and wav.getcomptype()=="NONE",
                    "Use 16-bit PCM with one control for mono or two for stereo")
            require(8000<=rate<=96000 and 0<frames<=60*rate,"Use 1 sample to 60 seconds at 8–96 kHz")
            samples = array("h",wav.readframes(frames))
            require(len(samples)==channels*frames,"Truncated audio")
    except (wave.Error,EOFError) as exc:
        raise ValueError("Invalid PCM WAV file") from exc
    if sys.byteorder=="big":
        samples.byteswap()
    ticks = (frames*60+rate-1)//rate
    ready = [quiet]*channels
    taps = []
    for tick in range(ticks):
        # Frame n belongs to floor(n * 60 / rate), even at fractional block sizes.
        lo = (tick*rate+59)//60
        hi = min(frames,((tick+1)*rate+59)//60)
        for i,key in enumerate(controls):
            block = samples[lo*channels+i:hi*channels:channels]
            peak = max(map(abs,block))
            if peak>=limit and ready[i]>=quiet:
                offset = next(j for j,v in enumerate(block) if abs(v)>=limit)
                taps.append(dict(control=key,offset=tick,sample=lo+offset,peak=peak))
                ready[i] = 0
            elif ready[i]<quiet:
                ready[i] = ready[i]+1 if 2*peak<limit else 0
    return dict(rate=rate,frames=frames,ticks=ticks,controls=controls,threshold=threshold,
                quiet=quiet,taps=taps,sha256=hashlib.sha256(payload).hexdigest())


def taps(game, case, audio, control, at=0, threshold=40, quiet=4, out=None, preview=False):
    controls = control.split(",")
    require(set(controls)<=digital_keys(game),"Choose digital PLAYER:ACTION controls in play.keys")
    require(audio.is_file() and not audio.is_symlink() and audio.stat().st_size<=24*1024*1024,
            "Choose a regular PCM WAV file of at most 24 MiB")
    clip = detect(audio.read_bytes(),controls,threshold,quiet)
    end = at+clip["ticks"]
    require(0<=at<end<=game.cases[case]["ticks"],"Fit the entire clip in the recording")
    clip.update(start=at,end_exclusive=end)
    if preview:
        require(out is None,"Omit --out for a preview")
        return clip
    require(clip["taps"],"No taps above the threshold. Adjust --threshold and check --preview.")

    def perform(samples):
        changed = samples.copy()
        for tick in range(at,end):
            changed[tick] = {k:v for k,v in samples[tick].items() if k not in controls}
        for tap in clip["taps"]:
            tick = at+tap["offset"]
            changed[tick][tap["control"]] = 1
        for tap in clip["taps"]:
            tick = at+tap["offset"]
            key = tap["control"]
            require((not tick or key not in changed[tick-1]) and
                    (tick+1==len(samples) or key not in changed[tick+1]),
                    f"Tap at {tick} merges with a held control outside the clip")
        clip["changed_ticks"] = sum(a!=b for a,b in zip(samples,changed,strict=True))
        return f"taps-{at}",clip,changed

    return variation(game,case,perform,out)
