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

from .evidence import frames, timeline_cues
from .project import Project, copy_source, destination, digest, inventory, require, write_json
from .trace import fingerprint, recorded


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


def measure(path, samples):
    return dict(**levels(samples),rails=samples.count(32767)+samples.count(-32768),sha256=digest(path))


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
        spec = game.cases[case]
        require(end<=spec["ticks"],"Requested interval exceeds the recording")
        tmp = Path(work)
        copy_source(game.root,tmp/"game")
        copy = Project(tmp/"game")
        require(fingerprint(inventory(copy.root))==info["stamp"]["source"],"Source changed while copying")
        stage = spec.get("stage")
        mix = tmp/"mix"
        args = ["--inputs",copy.local(spec["inputs"]),"--from",str(start),"--ticks",str(end-start),
                "--hashes",tmp/"states","--mix",mix]
        if stage:
            args += ["--levels",copy.local(stage+".levels")]
        if sound is not None:
            args += ["--without",sound]
        copy.run("run",args,stage,capture_output=True,text=True,timeout=300)
        hashes = (tmp/"states").read_text().splitlines()
        require(len(hashes)==end-start+1,"Incomplete soundtrack replay")
        events = []
        last = None
        seen = 0
        total = 0
        for row in frames(stream,timeline_cues(copy,spec)):
            picture = row["tick"]
            if picture<start:
                if sound is not None and any(s["name"]==sound for s in row["sounds"]):
                    last = picture
                continue
            require(hashes[seen].split()==[str(picture),row["hash"]],
                    f"Soundtrack replay diverged at picture {picture}")
            seen+=1
            for cue in row["sounds"]:
                total+=1
                if len(events)<64:
                    events.append(dict(picture=picture,**cue))
            if picture==end:
                break
        require(seen==len(hashes),"Incomplete reference recording")
        full_path = mix/"timeline.wav"
        full = pcm(full_path,count)
        muted_path = mix/"without/timeline.wav"
        muted = pcm(muted_path,count) if sound is not None else None
        report = dict(case=case,baseline=baseline,stamp=info["stamp"],sound=sound,start=start,end=end,
                      rate=RATE,frames=count,verified_states=seen,previous_onset=last,events=events,
                      event_count=total,truncated=total>len(events),full=measure(full_path,full),
                      without=measure(muted_path,muted) if muted is not None else None,
                      difference=difference(full,muted,start) if muted is not None else None)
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
