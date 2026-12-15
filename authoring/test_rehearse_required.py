"""Rehearsal must match a required observation by both tool and recording."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import toolkit
from .project import Project, create, inventory, read, write_json
from .rehearse import rehearse
from .templates import extension
from .trace import fingerprint


class RequiredObservations(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)/"game"
        self.out = root.parent/"revised"
        create(root,"empty")
        (root/"scene.world").write_text(
            "1.view 48\n1.position 0 0 8\n1.target 0 0 0\n"
            "2.body static\n2.shape ball .2\n2.position 0 0 0\nworld.complete\n")
        (root/"rules/main.ts").write_text("""rule("ui",w=>{
  const x = w.player(1).held("fixed") ? 318 : 315;
  w.button("left","L",{x:260,y:160,width:50,height:40});
  w.button("right","R",{x,y:160,width:40,height:40});
});""")
        def tool(check):
            return dict(case="smoke",stage="scene",description="Test layout",checks=[check])
        extension(root,"ui","Screen rules","",tools=dict(
            clear=tool(dict(event="overlap",max=0)), target=tool(dict(covered=2,min=5)),
            label=tool(dict(event="control:left",min=1))))
        cfg = read(root/"auteur.json")
        cfg["extensions"]["ui"] = 1
        case = cfg["cases"]["smoke"]
        case.update(ticks=5,checks={"ui.clear":"Separate buttons","ui.target":"Mark the center"})
        (root/"takes/fixed.log").write_text("0 1 +fixed\n")
        cfg["cases"]["fixed"] = dict(case,inputs="takes/fixed.log")
        write_json(root/"auteur.json",cfg)
        self.game = Project(root)
        self.proposal = dict(source=fingerprint(inventory(root)),edits=[
            dict(file="rules/main.ts",before=": 315;",after=": 265;")])

    def test_selected_checks_match_independent_runs(self):
        modes = []
        run = Project.run
        def count(game, action, args, *rest, **kwargs):
            modes.append(args[args.index("--details")+1])
            return run(game,action,args,*rest,**kwargs)
        names = ["ui.target","ui.label","ui.clear"]
        with patch.object(Project,"run",count):
            result = rehearse(self.game,self.proposal,"smoke",",".join(names),jobs=1,out=self.out)
        self.assertEqual(modes,["layout","coverage"]*2)
        self.assertEqual(result["failed"],["smoke","ui.target","ui.clear"])
        self.assertEqual([r["check"] for r in result["checks"]],names)
        self.assertEqual([r["verdict"] for r in result["checks"]],["regressed","stable","regressed"])
        for side,game in [("before",self.game),("after",Project(self.out))]:
            for check in result["checks"]:
                fresh = toolkit.run_tool(game,check["check"])
                self.assertEqual(check[side],dict(passed=fresh["passed"],observations=[
                    {k:c[k] for k in ("passed","observed","pictures")} for c in fresh["checks"]]))

    def test_unselected_default_case_keeps_its_own_input(self):
        result = rehearse(self.game,self.proposal,"fixed","ui.clear",jobs=1)
        self.assertEqual(result["cases"][0]["verdict"],"stable")
        self.assertEqual(result["untested"],["smoke"])
        self.assertEqual(result["failed"],["ui.clear"])
        check, = result["checks"]
        self.assertEqual(check["case"],"smoke")
        self.assertEqual(check["after"]["observations"][0]["pictures"],[1,2,3,4,5])
