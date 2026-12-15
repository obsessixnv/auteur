"""Replay a short seat replacement and check both boundaries of its recording."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .gestures import gestures
from .project import ROOT, Project, create, digest, inventory, read, write_json
from .test_gestures import frame, poses, review


class GestureClip(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.game = self.folder/"game"
        create(self.game,"empty")
        (self.game/"play.keys").write_text("w drive\nleft jump 2\nright dodge 2\ns duck 2\n")
        self.log = self.game/"takes/smoke.log"
        self.path = self.folder/"poses.json"
        self.out = self.folder/"clip"
        write_json(self.path,poses(frame(0,.1)))

    def test_return_to_recording(self):
        # A recorded hold spans the clip. Another begins inside it. The
        # gesture is still held when the original player takes over again.
        self.log.write_text("0 2 +jump\n1 2 -jump +dodge\n3 1 +drive\n6 1 -drive\n"
                            "6 2 +duck\n12 2 -dodge -duck\n")
        (self.game/"rules/main.ts").write_text("""rule("pair",w=>{
  if(w.tick===4 && w.player(1).held("drive") && w.player(2).held("jump")
      && !w.player(2).held("dodge")) w.report("won",42);
});""")
        config = read(self.game/"auteur.json")
        config["cases"]["smoke"]["expect"] = "won"
        write_json(self.game/"auteur.json",config)
        before = inventory(self.game)
        command = [ROOT/"auteur","gestures",self.game,self.path,"--case","smoke",
                   "--player","2","--at","4","--for","4","--out",self.out]
        data = json.loads(subprocess.check_output(command,text=True,timeout=90))
        page = review(self.out)
        self.assertEqual(data,page["report"])
        self.assertTrue(data["passed"])
        self.assertEqual(data["seat"],dict(player=2,inputs=digest(self.log),changed_ticks=4,
            result="unfinished",score=None,first_changed_picture=5,clip=dict(at=4,ticks=4)))
        self.assertEqual((self.out/"take.log").read_text(),
                         "0 2 +jump=1\n1 2 +dodge=1\n1 2 -jump\n3 1 +drive=1\n"
                         "4 2 -dodge\n4 2 +jump=1\n6 1 -drive\n"
                         "8 2 +dodge=1\n8 2 +duck=1\n8 2 -jump\n12 2 -dodge\n12 2 -duck\n")
        self.assertEqual(page["held"],[0]*4+[1]*4+[0]*52)
        self.assertEqual(page["frames"]["4"]["ms"],0)
        self.assertEqual(inventory(self.game),before)

    def test_local_time_and_timeout_at_case_end(self):
        self.log.write_text("53 2 +jump\n59 2 -jump\n")
        write_json(self.path,poses(frame(1,.1)))
        data = gestures(Project(self.game),"smoke",self.path,self.out,player=2,at=52,duration=8)
        self.assertEqual(data["seat"]["changed_ticks"],0)
        self.assertIsNone(data["seat"]["first_changed_picture"])
        page = review(self.out)
        self.assertEqual(page["frames"]["53"]["ms"],1)
        self.assertEqual(page["timeouts"],{"59":1})
        self.assertEqual(page["held"],[0]*53+[1]*6+[0])

    def test_invalid_clips_leave_no_export(self):
        game = Project(self.game)
        for player,at,duration in [(None,4,4),(2,None,4),(2,0,None),(2,-1,1),(2,0,0),
                                   (2,False,4),(2,4,True),(2,59,2),(2,59,1),(1,4,4)]:
            with self.subTest(player=player,at=at,duration=duration), self.assertRaises(ValueError):
                gestures(game,"smoke",self.path,self.out,player=player,at=at,duration=duration)
            self.assertFalse(self.out.exists())
        # A sample exactly on the first excluded tick cannot alter the suffix.
        write_json(self.path,poses(frame(0,.1),frame(50,.4)))
        with self.assertRaisesRegex(ValueError,"outside"):
            gestures(game,"smoke",self.path,self.out,player=2,at=4,duration=3)
        self.assertFalse(self.out.exists())
