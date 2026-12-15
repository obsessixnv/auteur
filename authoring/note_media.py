"""Attach original reel media to a verified note without rendering its revision."""
from base64 import b64encode
from contextlib import contextmanager
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import struct
import wave

from .project import require
from .soundcheck import BLOCK, RATE


@contextmanager
def _file(path):
    # The bound reel itself may be a gallery alias. Its contents must be local.
    require(path.resolve()==path and path.is_file(),f"Missing or linked reel file {path.name}")
    with path.open("rb") as stream:
        before=os.fstat(stream.fileno())
        require(before.st_nlink==1 and os.path.samestat(before,path.lstat()),
                f"Linked reel file {path.name}")
        yield stream
        after=path.lstat()
        require(path.resolve()==path and os.path.samestat(before,after)
                and before.st_ctime_ns==after.st_ctime_ns and before.st_mtime_ns==after.st_mtime_ns,
                f"Reel {path.name} changed while reading")


def _image(root,report,result,media):
    require(report.get("kept_frames") is True,"Choose a reel created with --keep-frames")
    with _file(root/"frames"/f"{result['frame']:06}.png") as stream:
        limit=4*1024*1024
        png=stream.read(limit+1)
    require(len(png)<=limit,"Reel PNG exceeds 4 MiB")
    require(hashlib.sha256(png).hexdigest()==result["png_sha256"],"Reel PNG changed")
    width,height=report["width"],report["height"]
    require(png.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR")
            and png.endswith(b"\0\0\0\0IEND\xaeB\x60\x82") and len(png)>=45
            and struct.unpack(">II",png[16:24])==(width,height),"Invalid reel PNG or dimensions")
    media.update(image_width=width,image_height=height)
    return dict(type="image",mimeType="image/png",data=b64encode(png).decode("ascii"))


def _audio(root,report,shot,frame,media):
    first=max(shot["offset"],frame-60)
    last=min(shot["offset"]+shot["pictures"]-1,frame+59)
    samples=(last-first+1)*BLOCK
    proof=report["files"]["timeline.wav"]
    with _file(root/"timeline.wav") as stream:
        require(os.fstat(stream.fileno()).st_size==proof["bytes"]
                and hashlib.file_digest(stream,"sha256").hexdigest()==proof["sha256"],
                "Reel timeline.wav changed")
        stream.seek(0)
        with wave.open(stream,"rb") as track:
            require(track.getparams()[:4]==(2,2,RATE,report["pictures"]*BLOCK),
                    "Invalid reel audio format or length")
            # A truncated WAV can still declare the expected number of samples.
            track.setpos(track.getnframes()-1)
            require(len(track.readframes(1))==4,"Truncated reel audio")
            track.setpos(first*BLOCK)
            pcm=track.readframes(samples)
            require(len(pcm)==samples*4,"Truncated reel audio")
    clip=BytesIO()
    with wave.open(clip,"wb") as track:
        track.setparams((2,2,RATE,samples,"NONE","not compressed"))
        track.writeframes(pcm)
    media.update(audio_first_frame=first,audio_last_frame=last,audio_rate=RATE,
                 audio_selected_sample=(frame-first)*BLOCK)
    return dict(type="audio",mimeType="audio/wav",data=b64encode(clip.getvalue()).decode("ascii"))


def evidence(folder,result,*,image=False,audio=False):
    """Call after reel_note. Only use the original frame and its own shot."""
    if not (image or audio):
        return []
    media={}
    blocks=[]
    try:
        root=Path(folder).resolve()
        with _file(root/"report.json") as stream:
            raw=stream.read()
        require(hashlib.sha256(raw).hexdigest()==result["receipt"],"Reel report changed")
        report=json.loads(raw)
        frame,number=result["frame"],result["shot"]
        require(type(number) is int and 1<=number<=len(report["shots"])
                and type(frame) is int and 0<=frame<report["pictures"]<=36000,
                "Invalid reel frame or shot")
        shot=report["shots"][number-1]
        offset=frame-shot["offset"]
        require(0<=offset<shot["pictures"] and shot["case"]==result["case"]
                and shot["start"]+offset==result["picture"]
                and report["source"]==result["source"] and report["engine"]==result["engine"],
                "Note does not match the reel shot")
        if image:
            blocks.append(_image(root,report,result,media))
        if audio:
            blocks.append(_audio(root,report,shot,frame,media))
    except (OSError,KeyError,TypeError,wave.Error,EOFError,struct.error) as exc:
        raise ValueError("Invalid or missing original reel media") from exc
    result["media"]=media
    return blocks
