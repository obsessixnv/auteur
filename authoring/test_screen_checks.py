"""Regression checks on the actual inputs, including off-screen and retry cases."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import evidence, toolkit
from .project import Project, create, read, write_json
from .templates import extension


class ScreenChecks(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.tmp = Path(work.name)
        self.root = self.tmp/"game"
        create(self.root,"empty")
        (self.root/"scene.world").write_text(
            "1.view 48\n1.position 0 0 8\n1.target 0 0 0\n"
            "2.body static\n2.shape ball .2\n2.position 0 0 0\n"
            "3.body static\n3.shape ball .2\n3.position 0 0 10\nvalue.again 0\nworld.complete\n")
        levels = self.root/"game.levels"
        levels.write_text(levels.read_text().replace("levels.complete","exit scene again scene\nlevels.complete"))
        (self.root/"rules/main.ts").write_text("""rule("ui",w=>{
  w.button("left","L",{x:260,y:160,width:60,height:40});
  w.button("right","R",{x:320,y:160,width:64,height:40});
  if(w.player(1).pressed("crowd")) w.button("tag","!",{x:300,y:170,width:60,height:40});
  if(w.player(1).pressed("hide")) w.body(2)!.place(0,0,10);
  if(w.player(1).pressed("retry")) w.set("again",1);
});""")
        self.tools = {}
        self.add("clear",dict(event="overlap",max=0),dict(event="overlap:left",max=0))
        self.add("target",dict(covered=2,min=8,max=8))
        cfg = Project(self.root).data
        cfg["extensions"] = dict(ui=1)
        cfg["cases"]["smoke"].update(ticks=8,checks={"ui."+k:"Check the screen" for k in self.tools})
        write_json(self.root/"auteur.json",cfg)
        extension(self.root,"ui","Screen rules","",tools=self.tools)

    def add(self,key,*checks,**kwargs):
        self.tools[key] = dict(case="smoke",stage="scene",description="Test layout",checks=checks,**kwargs)

    def game(self):
        path = self.root/"extensions/ui/extension.json"
        write_json(path,dict(read(path),tools=self.tools))
        return Project(self.root)

    def test_shared_replay_and_substituted_inputs(self):
        game = self.game()
        with patch.object(game,"run",wraps=game.run) as run:
            report = evidence.check(game,"smoke")
        self.assertTrue(report["passed"],report)
        self.assertEqual(run.call_count,2)
        self.assertEqual(report["required"][1]["checks"][0]["samples"],9)
        alternate = self.tmp/"probe.log"
        alternate.write_text("1 1 +crowd\n2 1 -crowd\n3 1 +hide\n4 1 -hide\n5 1 +retry\n6 1 -retry\n")
        report,_,_ = evidence.replay(game,"smoke",self.tmp,inputs=alternate)
        self.assertFalse(report["passed"])
        pair,body = report["required"]
        for item in pair["checks"]:
            self.assertEqual((item["observed"],item["samples"],item["pictures"]),(1,7,[2]))
        self.assertEqual(body["checks"][0]["pictures"],[1,2,3,7,8])

    def test_no_samples_and_visits(self):
        self.add("absent",dict(event="overlap:typo",max=0),dict(covered=3,max=0))
        self.add("retry",dict(covered=2,max=0),visit=2)
        game = self.game()
        for key in ("absent","retry"):
            report = toolkit.run_tool(game,"ui."+key)
            self.assertFalse(report["passed"])
            for item in report["checks"]:
                self.assertEqual(item["samples"],0)
        (self.root/"takes/smoke.log").write_text("5 1 +retry\n6 1 -retry\n")
        report = toolkit.run_tool(game,"ui.retry")
        self.assertEqual(report["checks"][0]["pictures"],[7,8])

    def test_bad_checks(self):
        for check in [dict(covered=True,max=0),dict(covered=0,max=0),dict(covered=2),
                      dict(covered=1,max=0,event="overlap"),dict(event="overlap:",min=1),
                      dict(event="overlap",on_increase="score")]:
            with self.subTest(check=check),self.assertRaises(ValueError):
                toolkit.validate(check)
        self.add("invalid",dict(covered=999,max=0))
        with self.assertRaisesRegex(ValueError,"Undeclared symbol"):
            toolkit.run_tool(self.game(),"ui.invalid")
        del self.tools["invalid"]["stage"]
        with self.assertRaisesRegex(ValueError,"Choose a stage"):
            self.game()
