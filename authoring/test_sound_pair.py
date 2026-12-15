"""A local asset comparison must agree with the shared playback clock."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import wave

from .cli import project_call, schema
from .project import ROOT, create, digest, inventory


class SoundPair(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.left = Path(work.name)/"first"
        self.right = Path(work.name)/"other project"
        for root in (self.left,self.right):
            create(root,"empty")
        with wave.open(str(self.left/"air.wav"),"wb") as clip:
            clip.setparams((1,2,24000,1,"NONE",""))
            clip.writeframes(b"\x01\x00")
        self.world = self.right/"hill/next.world"
        self.world.parent.mkdir()
        (self.right/"game.levels").write_text("levels 1\nlevel scene scene.world\n"
            "level next hill/next.world\nexit scene go next\nlevels.complete\n")
        self.clip = self.world.parent/"wind  chime.wav"
        self.clip.write_bytes((self.left/"air.wav").read_bytes())
        scene = (self.left/"scene.world").read_text()
        (self.left/"scene.world").write_text("sound.air air.wav\n"+scene)
        (self.right/"scene.world").write_text("value.go 0\n"+scene)
        self.world.write_text("# sound.air ignored.wav\n\nsound.air wind  chime.wav # next\n"+scene)
        (self.right/"unused.world").write_text("sound.air missing.wav\nworld.complete\n")

    def compare(self,*args,status=0):
        proc = subprocess.run([ROOT/"auteur","assets",self.left,"--against",self.right,*args],
                              capture_output=True,text=True,timeout=30)
        self.assertEqual(proc.returncode,status,proc.stderr)
        return proc.stderr if status==2 else json.loads(proc.stdout)

    def test_whole_file_identity(self):
        assets = json.loads(subprocess.check_output([ROOT/"auteur","assets",self.right],timeout=30))
        self.assertEqual(assets["issue_count"],0)
        self.assertEqual([row["current"]["file"] for row in assets["assets"]],["hill/wind  chime.wav"])
        shared = self.compare()
        self.assertTrue(shared["passed"])
        self.assertEqual([r["id"] for r in shared["shared"]],["air"])
        # An ancillary RIFF chunk changes the revision even though the samples are identical.
        wav = self.clip.read_bytes()
        self.clip.write_bytes(wav[:4]+(len(wav)+4).to_bytes(4,"little")+wav[8:]+b"JUNK\x04\0\0\0test")
        before = inventory(self.left),inventory(self.right)
        report = self.compare(status=1)
        self.assertFalse(report["passed"])
        self.assertEqual(report["conflicts"],[dict(id="air",definitions=[
            dict(project="left",stage="scene",file="scene.world",line=1,
                 wav="air.wav",sha256=digest(self.left/"air.wav")),
            dict(project="right",stage="next",file="hill/next.world",line=3,
                 wav="hill/wind  chime.wav",sha256=digest(self.clip))])])
        self.assertEqual(before,(inventory(self.left),inventory(self.right)))
        self.world.write_text(self.world.read_text().replace("sound.air","sound.wind"))
        self.assertTrue(self.compare()["passed"])
        self.clip.unlink()
        self.assertIn("Missing",self.compare(status=2))

    def test_internal_conflict(self):
        # The second project already uses a different revision in another stage.
        scene = self.right/"scene.world"
        scene.write_text("sound.air air.wav\n"+scene.read_text())
        data = self.clip.read_bytes()
        (self.right/"air.wav").write_bytes(data[:-2]+b"\x02\x00")
        report = self.compare(status=1)
        self.assertEqual([r["stage"] for r in report["conflicts"][0]["definitions"]],
                         ["scene","scene","next"])
        self.clip.write_bytes(b"not audio")
        self.assertIn("unreadable WAV",self.compare(status=2))

    def test_local_only(self):
        for flag,value in (("--query",""),("--limit","1"),("--baseline","base")):
            self.assertIn("without",self.compare(flag,value,status=2))
        self.assertNotIn("against",schema("assets")["inputSchema"]["properties"])
        with self.assertRaisesRegex(ValueError,"Invalid arguments"):
            project_call(self.left,"assets",{"against":str(self.right)})
        for ref in ("../air.wav","/outside.wav",r"folder\name.wav","c:air.wav"):
            self.world.write_text("sound.air "+ref+"\nworld.complete\n")
            self.compare(status=2)
