"""Player sound is optional, continuous across moves and independently reproducible."""
from base64 import b64decode
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .player import Player, import_playtest
from .project import ROOT, Project, create, digest, read, write_json
from .soundcheck import BLOCK, pcm, soundcheck
from .trace import trace


class PlayerAudio(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.game = self.root/"switchback"
        self.out = self.root/"record"
        create(self.game,"switchback")

    def test_move_boundaries_and_handoff(self):
        game = Project(self.game)
        # Switchback rings a bell at 208. The next player hears its tail.
        player = Player(self.game,self.out,215,case="win",at=209,audio=True)
        self.addCleanup(player.close)
        self.assertEqual([r["type"] for r in player.call("observe",{})],["text","image"])
        for ticks,end in [(2,211),(4,215)]:
            timing,picture,audio = player.call("wait",dict(ticks=ticks))
            self.assertEqual((timing["type"],picture["type"]),("text","image"))
            self.assertNotIn("bell",timing["text"])
            self.assertEqual((audio["type"],audio["mimeType"]),("audio","audio/wav"))
            self.assertEqual(b64decode(audio["data"],validate=True),
                             (player.work/f"tick_{end:06}.wav").read_bytes())
        player.call("finish",{})
        soundcheck(game,"win",209,215,out=self.root/"mix")
        expected = pcm(self.root/"mix/full.wav",7*BLOCK)
        first = self.out/"tick_000211.wav"
        second = self.out/"tick_000215.wav"
        self.assertEqual(pcm(first,3*BLOCK)+pcm(second,4*BLOCK),expected)
        self.assertGreater(max(expected),0)
        report = read(self.out/"report.json")
        self.assertNotIn("wav",report["actions"][0])
        copy = self.root/"copy"
        result = import_playtest(game,self.out,copy,"listener","unfinished",after=2)
        self.assertTrue(result["passed"])
        view = trace(Project(copy),"listener",at=212)
        self.assertEqual(view["playtest"]["audio"],dict(first=209,last=215,clips=2))
        self.assertFalse(any(copy.rglob("tick_*.wav")))
        def history(start,end):
            return soundcheck(Project(copy),"listener",start,end)["playtest"]["audio_clips"]
        self.assertEqual(history(200,208),[])
        self.assertEqual(history(216,217),[])
        clips=history(211,212)
        self.assertEqual([(c["start"],c["end"]) for c in clips],[(209,211),(212,215)])
        self.assertNotIn("same_wav",clips[0])
        self.assertTrue(history(209,211)[0]["same_wav"])
        edit = copy/"rules/post.ts"
        edit.write_text(edit.read_text().replace('w.sound("bell");','w.sound("stamp");'))
        self.assertFalse(history(209,211)[0]["same_wav"])
        broken = self.root/"broken"
        second.write_bytes(second.read_bytes()[:-1]+bytes([second.read_bytes()[-1]^1]))
        with self.assertRaisesRegex(ValueError,"audio ending"):
            import_playtest(game,self.out,broken,"listener","unfinished")
        report["actions"][-1]["wav"] = digest(second)
        write_json(self.out/"report.json",report)
        with self.assertRaisesRegex(ValueError,"audio differs"):
            import_playtest(game,self.out,broken,"listener","unfinished")
        self.assertFalse(broken.exists())

    def test_opt_in_transport(self):
        req = [dict(jsonrpc="2.0",id=i,method="tools/call",params=dict(name=name,arguments=args))
               for i,(name,args) in enumerate([("wait",dict(ticks=1)),("finish",{})])]
        process = subprocess.run([ROOT/"auteur","player-mcp",self.game,self.out,"--audio","--ticks","1"],
                                 text=True,capture_output=True,timeout=140,
                                 input="".join(json.dumps(item)+"\n" for item in req))
        self.assertEqual(process.returncode,0,process.stderr)
        answer,done = [json.loads(row)["result"] for row in process.stdout.splitlines()]
        self.assertFalse(answer.get("isError"),process.stderr)
        self.assertFalse(done.get("isError"),process.stderr)
        self.assertEqual([item["type"] for item in answer["content"]],["text","image","audio"])
        audio = self.out/"tick_000001.wav"
        self.assertEqual(audio.read_bytes(),b64decode(answer["content"][-1]["data"],validate=True))
        self.assertEqual(len(pcm(audio,2*BLOCK)),4*BLOCK)
        self.assertTrue(read(self.out/"report.json")["audio"])

    def test_budget_and_verification(self):
        with self.assertRaisesRegex(ValueError,"35,999"):
            Player(self.game,self.out,36000,audio=True)
        player = Player(self.game,self.out,1,audio=True)
        self.addCleanup(player.close)
        player.call("wait",dict(ticks=1))
        (player.work/"tick_000001.wav").unlink()
        with self.assertRaisesRegex(ValueError,"recording could not be verified"):
            player.call("finish",{})
        self.assertFalse(self.out.exists())

    def test_journey_audio_keeps_the_handoff_tail_and_checks_the_delivered_bytes(self):
        for kwargs in [dict(),dict(journey=True,audio=True),dict(journey=True,watch="score")]:
            with self.assertRaises(ValueError):
                Player(self.game,self.out,400,stream_audio=True,**kwargs)
        self.assertEqual(Player(self.game,self.out,216000,journey=True,stream_audio=True).limit,216000)
        # A long reservation still publishes exactly the samples the visitor heard.
        player=Player(self.game,self.out,108000,journey=True,stream_audio=True,case="win",at=209)
        self.addCleanup(player.close)
        player.call("observe",{})
        for ticks in [2,4]:
            reply=player.call("wait",dict(ticks=ticks))
            self.assertEqual([item["type"] for item in reply],["text","image","audio"])
        player.call("finish",{})
        report=read(self.out/"report.json")
        self.assertTrue(report["audio"] and report["journey"])
        self.assertEqual((report["ticks"],report["states"]),(215,216))
        soundcheck(Project(self.game),"win",209,215,out=self.root/"mix")
        expected=pcm(self.root/"mix/full.wav",7*BLOCK)
        self.assertGreater(max(expected),0)
        self.assertEqual(pcm(self.out/"tick_000211.wav",3*BLOCK)+
                         pcm(self.out/"tick_000215.wav",4*BLOCK),expected)
        # A new digest on corrupted audio cannot pass the independent mix comparison.
        bad=self.root/"corrupt"
        other=Player(self.game,bad,72000,journey=True,stream_audio=True)
        self.addCleanup(other.close)
        other.call("wait",dict(ticks=5))
        path=other.work/"tick_000005.wav"
        raw=path.read_bytes()
        path.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        other.actions[-1]["wav"]=digest(path)
        with self.assertRaisesRegex(ValueError,"recording could not be verified"):
            other.call("finish",{})
        self.assertFalse(bad.exists())
