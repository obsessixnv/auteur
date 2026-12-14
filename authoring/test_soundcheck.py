"""Public listening tools, including real mixes without a renderer."""
from base64 import b64decode
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from .cli import project_call
from .project import ROOT, Project, create, read, save
from .soundcheck import BLOCK, difference, pcm, soundcheck


class Listening(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        create(self.root/"game","switchback")
        self.game = Project(self.root/"game")

    def test_tail_and_mcp(self):
        out = self.root/"listen"
        def listen(*args):
            return json.loads(subprocess.check_output([ROOT/"auteur","soundcheck",self.game.root,
                "--case","win","--sound","bell","--start","188","--end","228",*args],text=True))
        result = listen("--out",out)
        self.assertEqual(result,read(out/"report.json"))
        self.assertNotIn("__DATA__",(out/"index.html").read_text())
        self.assertEqual(result["verified_states"],41)
        self.assertEqual(result["events"],[dict(picture=208,decision_tick=207,name="bell",params=[])])
        self.assertEqual(result["difference"]["first_picture"],208)
        self.assertGreater(result["difference"]["changed_frames"],0)
        self.assertEqual(result["without"]["peak"],[0,0])
        request = dict(case="win",start=188,end=228,sound="bell")
        for track in ("full","without"):
            info,audio = project_call(self.game.root,"soundcheck",dict(request,track=track))
            self.assertEqual(json.loads(info["text"]),result)
            self.assertEqual((audio["type"],audio["mimeType"]),("audio","audio/wav"))
            self.assertEqual(b64decode(audio["data"],validate=True),(out/(track+".wav")).read_bytes())
        cut = self.root/"tail"
        part = soundcheck(self.game,"win",209,214,"bell",out=cut)
        self.assertEqual((part["events"],part["previous_onset"]),([],208))
        self.assertGreater(part["difference"]["changed_frames"],0)
        self.assertEqual(pcm(cut/"full.wav",6*BLOCK),pcm(out/"full.wav",41*BLOCK)[21*2*BLOCK:27*2*BLOCK])

    def test_rehearsal_cues(self):
        from .project import inventory
        from .trace import fingerprint
        edit = dict(file="rules/post.ts", before='w.sound("bell");', after='w.sound("stamp");')
        proposal = dict(source=fingerprint(inventory(self.game.root)), edits=[edit])
        result, = project_call(self.game.root,"rehearse",dict(proposal=proposal,cases="win"))
        row, = json.loads(result["text"])["cases"]
        self.assertEqual(row["verdict"],"stable")
        self.assertEqual(row["different_states"],0)
        change = row["first_sound_change"]
        self.assertEqual(change["picture"],208)
        for side,key,action in [("before","bell","removed"),("after","stamp","added")]:
            self.assertEqual(change[side],dict(cues=[dict(name=key,params=[])],truncated=False))
            self.assertIn(dict(picture=208,decision_tick=207,cue=key,params=[]),change[action+"_examples"])

    def test_mutation_and_silence(self):
        save(self.game,"old")
        shutil.copyfile(self.game.root/"sounds/stamp.wav",self.game.root/"sounds/bell.wav")
        before = soundcheck(self.game,"win",208,209,baseline="old")
        after = soundcheck(self.game,"win",208,209)
        self.assertIsNone(after["without"])
        self.assertNotEqual(before["full"]["sha256"],after["full"]["sha256"])
        self.assertNotEqual(before["stamp"]["source"],after["stamp"]["source"])
        self.assertEqual(before["events"],after["events"])
        silent = soundcheck(self.game,"win",0,0,"bell")
        self.assertEqual(silent["full"],silent["without"])
        self.assertEqual(silent["frames"],BLOCK)
        self.assertIsNone(silent["difference"]["first_picture"])
        self.assertEqual(silent["difference"]["changed_frames"],0)
        delta = difference([-32768,32767],[32767,-32768],0)
        self.assertEqual((delta["first_picture"],delta["peak"]),(0,[65535,65535]))

    def test_limits_and_failed_export(self):
        for a,b,extra in [(-1,0,{}),(0,600,{}),(2,1,{}),(1800,1801,{}),
                          (0,0,dict(track="without")),(0,300,dict(track="full")),
                          (0,0,dict(sound="--mix")),(0,0,dict(out=self.game.root/"exports"))]:
            with self.assertRaises(ValueError):
                soundcheck(self.game,"win",a,b,**extra)
        out = self.root/"absent"
        with self.assertRaises(subprocess.CalledProcessError):
            soundcheck(self.game,"win",0,0,"unknown",out=out)
        self.assertFalse(out.exists())
