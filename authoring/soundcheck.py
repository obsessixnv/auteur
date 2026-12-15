"""Measure the actual stereo soundtrack and a controlled omission on the same replay."""
from array import array
from base64 import b64encode
from contextlib import nullcontext
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
import wave

from . import observations
from .project import destination, digest, require, write_json
from .trace import media_replay, recorded


RATE = 48000
BLOCK = RATE//60


def pcm(path, count):
    with wave.open(str(path),"rb") as wav:
        require(wav.getparams()[:4]==(2,2,RATE,count),"Unexpected soundtrack length or format")
        samples = array("h",wav.readframes(count))
    if sys.byteorder!="little":
        samples.byteswap()
    require(len(samples)==count*2,"Incomplete PCM data")
    return samples


def levels(samples):
    peak, rms = [],[]
    for channel in (samples[0::2],samples[1::2]):
        peak.append(max(abs(min(channel)),abs(max(channel))))
        rms.append(round(math.sqrt(sum(x*x for x in channel)/len(channel)),3))
    return dict(peak=peak,rms=rms)


def step_at(channel, start, i):
    """Report the later frame of a same-channel step, in absolute stereo frames."""
    # Compare against nearby steps within 50 ms either side, excluding this
    # pair. A strong attack can be deliberate. No audibility test is implied.
    require(0<i<len(channel),"A step needs two successive frames")
    radius = RATE//20
    nearby = sorted(abs(channel[j]-channel[j-1])
                    for j in range(max(1,i-radius),min(len(channel),i+radius+1)) if j!=i)
    frame = start*BLOCK+i
    return dict(frame=frame,picture=frame//BLOCK,before=channel[i-1],after=channel[i],
                magnitude=abs(channel[i]-channel[i-1]),nearby_count=len(nearby),
                nearby_p99=nearby[(99*len(nearby)-1)//100] if nearby else None)


def steps(samples, start):
    """Strongest adjacent steps in L,R order. Never assume a sample before the selection."""
    def strongest(channel, stride):
        i = max(range(stride,len(channel),stride),key=lambda j:abs(channel[j]-channel[j-1]),
                default=None)
        return step_at(channel,start,i) if i is not None and channel[i]!=channel[i-1] else None
    channels = samples[0::2],samples[1::2]
    return dict(largest=[strongest(c,1) for c in channels],
                picture_boundary=[strongest(c,BLOCK) for c in channels])


def measure(path, samples, start=0):
    return dict(**levels(samples),rails=samples.count(32767)+samples.count(-32768),
                sha256=digest(path),steps=steps(samples,start))


def difference(full, without, start):
    # A saturated mix is nonlinear. The subtraction is the contribution to
    # these particular output samples, not a reconstruction of the source.
    delta = array("i",(a-b for a,b in zip(full,without,strict=True)))
    first = last = None
    changed = 0
    for i in range(0,len(delta),2):
        if delta[i] or delta[i+1]:
            changed+=1
            last = start*BLOCK+i//2
            if first is None:
                first = last
    return dict(**levels(delta),first_frame=first,last_frame=last,changed_frames=changed,
                first_picture=first//BLOCK if first is not None else None,
                last_picture=last//BLOCK if last is not None else None)


def soundcheck(project,case,start,end,sound=None,baseline=None,out=None,track=None):
    require(0<=start<=end and end-start<600,"Select 1–600 consecutive pictures, inclusive")
    if sound is not None:
        require(sound and not sound.startswith("-") and not any(c.isspace() for c in sound),
                "Choose one named sound")
    if track is not None:
        require(track in ("full","without") and (track=="full" or sound is not None) and end-start<300,
                "Request full or without audio over 1–300 pictures. Without requires a sound.")
    if out is not None:
        require(not out.resolve().is_relative_to(project.root),"Export outside the project")
    count = (end-start+1)*BLOCK
    export = destination(out) if out is not None else nullcontext()
    with export as folder, tempfile.TemporaryDirectory() as work, recorded(project,case,baseline) as (game,stream,info):
        tmp = Path(work)
        mix = tmp/"mix"
        options = ["--mix",mix]
        if sound is not None:
            options += ["--without",sound]
        events = []
        last = None
        total = 0
        for row in media_replay(game,case,stream,info["stamp"],tmp,start,end,options):
            picture = row["tick"]
            if picture<start:
                if sound is not None and any(s["name"]==sound for s in row["sounds"]):
                    last = picture
                continue
            for cue in row["sounds"]:
                total+=1
                if len(events)<64:
                    events.append(dict(picture=picture,**cue))
        full_path = mix/"timeline.wav"
        full = pcm(full_path,count)
        muted_path = mix/"without/timeline.wav"
        muted = pcm(muted_path,count) if sound is not None else None
        report = dict(case=case,baseline=baseline,stamp=info["stamp"],sound=sound,start=start,end=end,
                      rate=RATE,frames=count,verified_states=end-start+1,previous_onset=last,events=events,
                      event_count=total,truncated=total>len(events),full=measure(full_path,full,start),
                      without=measure(muted_path,muted,start) if muted is not None else None,
                      difference=difference(full,muted,start) if muted is not None else None)
        report.update(observations.context(game,game.cases[case],info["stamp"],[],stream,
                                           mix=(start,end,report["full"]["sha256"])))
        def audio(path):
            return b64encode(path.read_bytes()).decode("ascii")
        if folder:
            shutil.copyfile(full_path,folder/"full.wav")
            if muted is not None:
                shutil.copyfile(muted_path,folder/"without.wav")
            write_json(folder/"report.json",report)
            payload = dict(report=report,full=audio(full_path),
                           without=audio(muted_path) if muted is not None else None)
            encoded = json.dumps(payload,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
            page = Path(__file__).with_suffix(".html").read_text()
            (folder/"index.html").write_text(page.replace("__DATA__",encoded),encoding="utf-8",newline="\n")
        if track:
            report["audio"] = dict(type="audio",mimeType="audio/wav",
                                   data=audio(full_path if track=="full" else muted_path))
        return report
