"""Re-cut a real headless replay and its PCM with small synthetic pictures."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave
import zlib

from .project import ROOT, Project, create, digest, read, save, write_json
from .reel import reel
from .soundcheck import BLOCK, RATE


def samples(path):
    with wave.open(str(path),"rb") as track:
        return track.readframes(track.getnframes())


def headless_frames(game,case,start,end,size,work):
    """Only replace rendering. Keep the native hashes and soundtrack for every picture."""
    game.run("run",["--inputs",game.local(game.cases[case]["inputs"]),"--from",str(start),
                    "--ticks",str(end-start),"--hashes",work/"states","--mix",work/"mix"],
             capture_output=True,text=True,timeout=30)
    states={int(t):h for t,h in (row.split() for row in (work/"states").read_text().splitlines())}
    width,height=map(int,size.split("x"))
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    header=struct.pack(">IIBBBBB",width,height,8,2,0,0,0)
    for t in states:
        row=b"\0"+bytes((t,80,170))*width
        image=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(row*height))+chunk(b"IEND",b"")
        (work/f"tick_{t:06}.png").write_bytes(image)
    return states,samples(work/"mix/timeline.wav"),work


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"Requires ffmpeg and ffprobe")
class Reply(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.master,self.trailer=self.root/"master",self.root/"trailer"
        self.note=self.root/"comment.json"
        self.question="Where did the fourth lamp come from?"
        self.game=self.root/"game"
        create(self.game,"empty")
        world=self.game/"scene.world"
        world.write_text(world.read_text().replace("world.complete","value.lamps 2\nsound.bell bell.wav\nworld.complete"))
        with wave.open(str(self.game/"bell.wav"),"wb") as track:
            track.setparams((1,2,RATE,BLOCK,"NONE","not compressed"))
            track.writeframes(struct.pack("<h",1000)*BLOCK)
        self.rule=self.game/"rules/main.ts"
        self.rule.write_text("""rule("award",w=>{
  if(w.tick===1 || w.tick===58){
    w.set("lamps",w.value("lamps")+1);
    w.sound("bell");
  }
});
""")
        project=Project(self.game)
        save(project,"base")
        with patch("authoring.reel.render_part",headless_frames):
            reel(project,[dict(case="smoke",start=0,end=60)],self.master,"64x36",keep_frames=True)
        shots=[dict(case="smoke",start=2,end=3),dict(case="smoke",start=60,end=60)]
        trailer=reel(project,shots,self.trailer,"64x36",reuse=self.master)
        write_json(self.note,dict(kind="reel",format=1,frame=2,shot=2,picture=60,case="smoke",text=self.question,
                                  source=trailer["source"],engine=trailer["engine"],receipt=digest(self.trailer/"report.json")))

    def reply(self,out,*args):
        return subprocess.run([ROOT/"auteur","reply",self.game,self.note,out,"--reel",self.trailer,
                               "--reuse",self.master,"--history","lamps","--radius","4",*args],
                              text=True,capture_output=True,timeout=30)

    def check_clip(self,out,start,end,picture,before,after,shown,*args):
        proc=self.reply(out,*args)
        self.assertEqual(proc.returncode,0,proc.stderr)
        report=read(out/"report.json")
        self.assertEqual(json.loads(proc.stdout),report)
        expected=dict(question=self.question,original_frame=2,original_picture=60,
                      original_receipt=digest(self.trailer/"report.json"),key="lamps",
                      before=before,after=after,picture=picture,frame=picture-start,in_original_reel=shown)
        self.assertEqual({k:report["reply"][k] for k in expected},expected)
        self.assertEqual(read(out/"shots.json"),[dict(case="smoke",start=start,end=end)])
        self.assertEqual(report["pictures"],end-start+1)
        self.assertEqual(report["reused_report"],digest(self.master/"report.json"))
        def rows(folder):
            return [line.split("\t")[2:] for line in (folder/"frames.tsv").read_text().splitlines()[1:]]
        self.assertEqual(rows(out),rows(self.master)[start:end+1])
        audio=samples(out/"timeline.wav")
        self.assertTrue(any(audio))
        self.assertEqual(audio,samples(self.master/"timeline.wav")[start*BLOCK*4:(end+1)*BLOCK*4])

    def test_latest_omitted_and_explicit_filmed_change(self):
        out=self.root/"latest"
        self.check_clip(out,55,60,59,"3","4",False)
        proof=digest(out/"report.json")
        self.assertNotEqual(self.reply(out,"--at","2").returncode,0)
        self.assertEqual(digest(out/"report.json"),proof)
        self.check_clip(self.root/"first",0,6,2,"2","3",True,"--at","2")
        self.rule.write_text(self.rule.read_text().replace("+1","+2"))
        self.check_clip(self.root/"original",55,60,59,"3","4",False,"--against","base")

    def test_reject_unchanged_picture_initial_value_and_bad_pin(self):
        out=self.root/"invalid"
        for at in ("60","0"):
            with self.subTest(at=at):
                proc=self.reply(out,"--at",at)
                self.assertNotEqual(proc.returncode,0)
                self.assertIn("changed picture",proc.stderr)
                self.assertFalse(out.exists())
        # The receipt is genuine but frame 2 of this cut is picture 60.
        write_json(self.note,dict(read(self.note),picture=59))
        proc=self.reply(out)
        self.assertNotEqual(proc.returncode,0)
        self.assertIn("recorded frame",proc.stderr)
        self.assertFalse(out.exists())

    def test_reject_resealed_non_anchor_state_before_publication(self):
        # Picture 57 is neither the selected change nor a frame in the trailer.
        table=self.master/"frames.tsv"
        rows=table.read_text().splitlines()
        fields=rows[58].split("\t")
        self.assertEqual(fields[3],"57")
        fields[4]="0"*16
        rows[58]="\t".join(fields)
        table.write_text("\n".join(rows)+"\n")
        receipt=self.master/"report.json"
        report=read(receipt)
        report["files"]["frames.tsv"].update(bytes=table.stat().st_size,sha256=digest(table))
        write_json(receipt,report)
        out=self.root/"unverified"
        proc=self.reply(out)
        self.assertNotEqual(proc.returncode,0)
        self.assertIn("57",proc.stderr)
        self.assertFalse(out.exists())
