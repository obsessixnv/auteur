"""Kept reel checks without a renderer or video encoder."""
from contextlib import nullcontext
import hashlib
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

from .footage import Footage
from .project import Project, create, digest, write_json
from .reel import plan, reel
from .soundcheck import BLOCK, RATE


class KeptReel(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.old=self.root/"old"
        (self.old/"frames").mkdir(parents=True)
        create(self.root/"game","empty")
        engine=self.root/"pinned"
        engine.write_bytes(b"engine")
        self.game=Project(self.root/"game",engine=engine)
        self.shot=dict(case="smoke",start=1,end=1)
        self.request=plan(self.game,[self.shot],"320x180")
        self.request.update(source="source",engine=digest(engine))
        self.table=self.old/"frames.tsv"
        self.audio=self.old/"timeline.wav"
        self.receipt=self.old/"report.json"

    def record(self,change=None):
        report=plan(self.game,[self.shot]*2,"320x180")
        report.update(source="source",engine=digest(self.game.engine),kept_frames=True)
        rows=["frame\tshot\tcase\tpicture\tstate\tpng_sha256"]
        with wave.open(str(self.audio),"wb") as track:
            track.setparams((2,2,RATE,2*BLOCK,"NONE","not compressed"))
            for i,shot in enumerate(report["shots"]):
                state="f"*16 if i and change=="state" else "0"*16
                image=self.old/f"frames/{i:06}.png"
                image.write_bytes(b"changed" if i and change=="png" else b"retained")
                data=bytes([int(i and change=="pcm")])*(BLOCK*4)
                track.writeframesraw(data)
                shot["pcm_sha256"]=hashlib.sha256(data).hexdigest()
                rows.append(f"{i}\t{i+1}\tsmoke\t1\t{state}\t{digest(image)}")
        self.table.write_text("\n".join(rows)+"\n")
        report["files"]={p.name:dict(sha256=digest(p)) for p in (self.table,self.audio)}
        write_json(self.receipt,report)
        return report

    def open(self):
        return Footage(self.old,self.game,self.request)

    def test_duplicates(self):
        self.record()
        self.assertEqual(self.open().get("smoke",1),("0"*16,bytes(BLOCK*4),b"retained"))
        for change in ("state","png","pcm"):
            with self.subTest(change=change):
                self.record(change)
                with self.assertRaisesRegex(ValueError,"smoke picture 1"):
                    self.open()

    def test_malformed(self):
        for error in ("receipt","range","length","row","audio"):
            with self.subTest(error=error):
                report=self.record()
                if error=="receipt":
                    report=[]
                elif error=="range":
                    report["shots"][0]["start"]=True
                elif error=="length":
                    report["shots"][0]["pictures"]=17
                elif error=="row":
                    self.table.write_text(self.table.read_text().rstrip()+"\textra\n")
                    report["files"]["frames.tsv"]["sha256"]=digest(self.table)
                else:
                    self.audio.write_bytes(b"")
                    report["files"]["timeline.wav"]["sha256"]=digest(self.audio)
                write_json(self.receipt,report)
                with self.assertRaises(ValueError):
                    self.open()

    def test_render_uses_recorded_engine(self):
        with patch("authoring.reel.shutil.which",return_value="encoder"), patch(
                "authoring.reel.encoder",return_value=nullcontext(BytesIO())), patch(
                "authoring.reel.render_part",side_effect=ValueError("reached renderer")) as render:
            with self.assertRaisesRegex(ValueError,"reached renderer"):
                reel(self.game,[self.shot],self.root/"out")
            self.assertEqual(render.call_args.args[0].engine,self.game.engine)
