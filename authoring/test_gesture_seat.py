"""One person's gestures with a recorded partner. Verify every input sample."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .gestures import gestures
from .project import ROOT, Project, create, digest, inventory, read, write_json
from .test_gestures import frame, poses, review


class GestureSeat(unittest.TestCase):
    def test_partner(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            game=folder/"game"
            create(game,"empty")
            (game/"play.keys").write_text("w drive\nleft jump 2\nright dodge 2\n")
            log=game/"takes/smoke.log"
            log.write_text("0 1 +drive\n3 2 +dodge\n5 2 -dodge\n6 1 -drive\n")
            (game/"rules/main.ts").write_text("""rule("pair",w=>{
  if(w.tick===3 && w.player(1).held("drive") && w.player(2).held("jump")
      && !w.player(2).held("dodge")) w.report("won",42);
});""")
            config=read(game/"auteur.json")
            config["cases"]["smoke"]["expect"]="won"
            write_json(game/"auteur.json",config)
            before=inventory(game)
            path=folder/"poses.json"
            write_json(path,poses(frame(50,.1),frame(83,.4)))
            out=folder/"pair"
            command=[ROOT/"auteur","gestures",game,path,"--case","smoke","--player","2","--out",out]
            data=json.loads(subprocess.check_output(command,text=True,timeout=90))
            self.assertEqual(data,review(out)["report"])
            self.assertTrue(data["passed"])
            self.assertEqual(data["result"]["score"],42)
            self.assertEqual(data["seat"],dict(player=2,inputs=digest(log),changed_ticks=2,
                result="unfinished",score=None,first_changed_picture=4))
            self.assertEqual((out/"take.log").read_text(),
                             "0 1 +drive=1\n3 2 +jump=1\n5 2 -jump\n6 1 -drive\n")
            self.assertFalse(gestures(Project(game),"smoke",path)["passed"])
            with self.assertRaisesRegex(ValueError,"only to player"):
                gestures(Project(game),"smoke",path,folder/"reject",player=1)
            self.assertFalse((folder/"reject").exists())
            self.assertEqual(before,inventory(game))
            log.write_bytes((out/"take.log").read_bytes())
            same=gestures(Project(game),"smoke",path,player=2)
            self.assertEqual(same["seat"]["changed_ticks"],0)
            self.assertIsNone(same["seat"]["first_changed_picture"])
