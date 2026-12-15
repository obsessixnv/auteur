"""Original reel attachments use the pinned output frame and stay inside one cut."""
from base64 import b64decode
from io import BytesIO
from pathlib import Path
import struct
import tempfile
import unittest
import wave
import zlib

from .note_media import evidence
from .project import digest, write_json
from .soundcheck import BLOCK, RATE


def picture():
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    header=struct.pack(">IIBBBBB",2,2,8,6,0,0,0)
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)
            +chunk(b"IDAT",zlib.compress((b"\0"+b"\xff"*8)*2))+chunk(b"IEND",b""))


class NoteMedia(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        (self.root/"frames").mkdir()
        self.png=self.root/"frames/000081.png"
        self.png.write_bytes(picture())
        self.track=self.root/"timeline.wav"
        self.pcm=b"".join(struct.pack("<hh",n,-n)*BLOCK for n in range(162))
        self.sound()
        self.report=dict(width=2,height=2,source="s",engine="e",kept_frames=True,pictures=162,
                         shots=[dict(offset=0,pictures=1,case="same",start=80),
                                dict(offset=1,pictures=160,case="same",start=0),
                                dict(offset=161,pictures=1,case="same",start=80)])
        self.note=dict(frame=81,picture=80,case="same",shot=2,source="s",engine="e",
                       png_sha256=digest(self.png))
        self.seal()

    def sound(self,channels=2,rate=RATE):
        with wave.open(str(self.track),"wb") as out:
            out.setparams((channels,2,rate,0,"NONE","not compressed"))
            out.writeframes(self.pcm)

    def seal(self):
        self.report["files"]={"timeline.wav":dict(bytes=self.track.stat().st_size,sha256=digest(self.track))}
        write_json(self.root/"report.json",self.report)
        self.note["receipt"]=digest(self.root/"report.json")

    def clip(self,block,note,first,last):
        self.assertEqual((block["type"],block["mimeType"]),("audio","audio/wav"))
        with wave.open(BytesIO(b64decode(block["data"]))) as track:
            self.assertEqual(track.getparams()[:4],(2,2,RATE,(last-first+1)*BLOCK))
            self.assertEqual(track.readframes(track.getnframes()),self.pcm[first*BLOCK*4:(last+1)*BLOCK*4])
        media=note["media"]
        self.assertEqual((media["audio_first_frame"],media["audio_last_frame"],media["audio_selected_sample"]),
                         (first,last,(note["frame"]-first)*BLOCK))

    def test_selected_original_media(self):
        self.assertEqual(evidence(self.root,self.note),[])
        self.assertNotIn("media",self.note)
        self.note["revision"]=dict(source="other",pixels_checked=False,audio_checked=False)
        image,audio=evidence(self.root,self.note,image=True,audio=True)
        self.assertEqual((image["type"],image["mimeType"]),("image","image/png"))
        self.assertEqual(b64decode(image["data"]),picture())
        self.assertEqual(self.note["media"]["image_width"],2)
        self.clip(audio,self.note,21,140)
        self.assertFalse(self.note["revision"]["pixels_checked"])

    def test_cut_boundaries_and_repeated_picture(self):
        self.png.unlink()
        del self.report["kept_frames"]
        self.seal()
        for frame,shot,tick,first,last in [(0,1,80,0,0),(1,2,0,1,60),
                                           (160,2,159,100,160),(161,3,80,161,161)]:
            note=dict(self.note,frame=frame,shot=shot,picture=tick)
            block,=evidence(self.root,note,audio=True)
            self.clip(block,note,first,last)
        with self.assertRaisesRegex(ValueError,"keep-frames"):
            evidence(self.root,self.note,image=True)

    def test_missing_changed_wrong_size_or_oversize_png(self):
        self.png.unlink()
        with self.assertRaisesRegex(ValueError,"Missing"):
            evidence(self.root,self.note,image=True)
        self.png.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"changed"):
            evidence(self.root,self.note,image=True)
        self.png.write_bytes(picture()[:-1])
        self.note["png_sha256"]=digest(self.png)
        with self.assertRaisesRegex(ValueError,"Invalid reel PNG"):
            evidence(self.root,self.note,image=True)
        self.png.write_bytes(picture())
        self.note["png_sha256"]=digest(self.png)
        self.report["width"]=4
        self.seal()
        with self.assertRaisesRegex(ValueError,"dimensions"):
            evidence(self.root,self.note,image=True)
        with self.png.open("ab") as out:
            out.truncate(4*1024*1024+1)
        self.note["png_sha256"]=digest(self.png)
        with self.assertRaisesRegex(ValueError,"4 MiB"):
            evidence(self.root,self.note,image=True)

    def test_reject_changed_wav_and_invalid_format(self):
        self.sound(rate=24000)
        with self.assertRaisesRegex(ValueError,"changed"):
            evidence(self.root,self.note,image=True,audio=True)
        self.assertNotIn("media",self.note)
        for channels,rate in [(1,RATE),(2,24000)]:
            self.sound(channels,rate)
            self.seal()
            with self.assertRaisesRegex(ValueError,"audio"):
                evidence(self.root,self.note,audio=True)
        self.sound()
        self.track.write_bytes(self.track.read_bytes()[:-1])
        self.seal()
        with self.assertRaisesRegex(ValueError,"Truncated"):
            evidence(self.root,self.note,audio=True)
        self.track.unlink()
        with self.assertRaisesRegex(ValueError,"Missing"):
            evidence(self.root,self.note,audio=True)

    def test_receipt_and_frame_are_bound(self):
        for change in (dict(shot=0),dict(shot=1),dict(picture=81),dict(frame=-1),dict(source="new")):
            with self.assertRaises(ValueError):
                evidence(self.root,dict(self.note,**change),audio=True)
        with (self.root/"report.json").open("a") as out:
            out.write(" ")
        with self.assertRaisesRegex(ValueError,"report changed"):
            evidence(self.root,self.note,image=True)

    def test_reject_linked_files_even_with_matching_hashes(self):
        for path in (self.png,self.track,self.root/"report.json"):
            saved=path.rename(path.with_suffix(".saved"))
            try:
                path.symlink_to(saved)
            except OSError as exc:
                self.skipTest(str(exc))
            with self.assertRaisesRegex(ValueError,"linked"):
                evidence(self.root,self.note,image=True,audio=True)
            path.unlink()
            saved.rename(path)

    def test_reject_linked_frames_directory(self):
        frames=self.root/"frames"
        saved=frames.rename(self.root/"elsewhere")
        try:
            frames.symlink_to(saved,target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        with self.assertRaisesRegex(ValueError,"linked"):
            evidence(self.root,self.note,image=True)
