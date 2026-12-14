"""Cross-revision map checks using a campaign with two visits to one stage."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import overlay
from .project import ROOT, Project, read, write_json


class ReplayMap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"island"
        for command,args in [("new",["--template","empty"]),("extend",["roads"])]:
            subprocess.run([ROOT/"auteur",command,self.root,*args],check=True,capture_output=True,timeout=60)
        meta = self.root/"extensions/roads/extension.json"
        spec = dict(title="Landing",case="smoke",stage="scene",states=["Closed","Open"],
                    nodes={"jetty":dict(body=2,label="Jetty",value="open")})
        write_json(meta,dict(read(meta),overlays={"map":spec}))
        world = self.root/"scene.world"
        world.write_text("value.open 1\nvalue.leave 0\nvalue.delay 3\n"
                         "2.body static\n2.shape ball 1\n2.position 0 0 0\n"+world.read_text())
        (self.root/"sea.world").write_text("1.view 48\n1.position 0 4 8\n1.target 0 0 0\n"
                                           "value.leave 0\nvalue.delay 3\nworld.complete\n")
        (self.root/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevel sea sea.world\n"
                                              "exit scene leave sea\nexit sea leave scene\nlevels.complete\n")
        (self.root/"rules/main.ts").write_text('''rule("depart",w=>{
  if(w.tick===w.value("delay") && w.player(1).held("go"))w.set("leave",1);
});\n''')
        (self.root/"takes/smoke.log").write_text("0 1 +go\n10 1 -go\n")
        subprocess.run([ROOT/"auteur","save",self.root,"early"],check=True,capture_output=True,timeout=60)
        world.write_text(world.read_text().replace("delay 3","delay 5"))

    def compare(self,**kwargs):
        return overlay.overlay(Project(self.root),"roads.map",baseline="early",**kwargs)

    def test_return_and_gaps(self):
        out = self.root.parent/"map.html"
        result = self.compare(at=4,out=out)
        self.assertIsNone(result["before"])
        self.assertEqual(result["current"]["states"],{"jetty":"Open"})
        self.assertEqual(result["first_difference"],{"presence":4,"entry":10})
        self.assertEqual(result["different_pictures"],5)
        data = json.loads(out.read_text().split('id="recording">',1)[1].split('</script>',1)[0])
        self.assertIsNone(data["prior"]["4"])
        self.assertIsNone(data["current"]["6"])
        self.assertTrue(data["prior"]["8"]["entry"])
        self.assertTrue(data["current"]["10"]["entry"])
        self.assertNotIn(6,data["ticks"])
        self.assertNotIn(7,data["ticks"])
        # Previous/next event must find the departure and both returns.
        self.assertEqual(data["events"],[0,4,8,10])
        self.assertEqual(result["event_pictures"],data["events"])

    def test_shorter_recording_is_not_a_stage_exit(self):
        cfg = self.root/"auteur.json"
        data = read(cfg)
        data["cases"]["smoke"]["ticks"] = 20
        write_json(cfg,data)
        with self.assertRaisesRegex(ValueError,"[Tt]ick|[Dd]uration"):
            self.compare(at=30)

    def test_source_change_between_runs(self):
        out = self.root.parent/"stale.html"
        original = overlay.observe
        def concurrent_edit(game,case,spec,baseline):
            report = original(game,case,spec,baseline)
            if baseline is None:
                world = self.root/"scene.world"
                world.write_text(world.read_text().replace("open 1","open 0"))
            return report
        with patch.object(overlay,"observe",concurrent_edit):
            with self.assertRaisesRegex(ValueError,"[Ss]ource"):
                self.compare(out=out)
        self.assertFalse(out.exists())
