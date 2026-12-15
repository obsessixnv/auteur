"""Rehearsal history should explain the same isolated replays that decided the verdict."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .project import ROOT, Project, create, inventory, read, write_json
from .rehearse import rehearse
from .templates import extension
from .trace import fingerprint


class RehearsalHistory(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.game=self.root/"game"
        create(self.game,"empty")
        world=self.game/"scene.world"
        world.write_text(world.read_text().replace("world.complete","value.lamps 0\nvalue.stage 0\nworld.complete"))

    def proposal(self,source,before,after):
        (self.game/"rules/main.ts").write_text(source)
        return dict(source=fingerprint(inventory(self.game)),edits=[dict(file="rules/main.ts",before=before,after=after)])

    def test_cli_and_mcp_report_only_observed_changes(self):
        config=read(self.game/"auteur.json")
        others=[f"outside{i:02}" for i in range(65)]
        for key in others:
            config["cases"][key]=dict(config["cases"]["smoke"],ticks=1)
        write_json(self.game/"auteur.json",config)
        proposal=self.proposal("""rule("award",w=>{
  if(w.tick===1) w.set("lamps",3);
  if(w.tick===58) w.set("lamps",4);
});
""",'"lamps",4','"lamps",3')
        path=self.root/"proposal.json"
        write_json(path,proposal)
        cmd=[ROOT/"auteur","rehearse",self.game,path,"--cases","smoke","--history","lamps","--jobs","1"]
        report=json.loads(subprocess.check_output(cmd,text=True,timeout=30))
        first=dict(picture=2,before="0",after="3")
        last=dict(picture=59,before="3",after="4")
        # The proposal still requests a write at picture 59, but the value stays at three.
        self.assertEqual(report["history"]["key"],"lamps")
        self.assertEqual(report["history"]["cases"],[dict(case="smoke",
            before=dict(initial="0",final="4",changes=[first,last],total=2,truncated=False),
            after=dict(initial="0",final="3",changes=[first],total=1,truncated=False))])
        self.assertEqual(report["cases"][0]["first"],59)
        self.assertEqual(report["unselected_cases"],dict(count=65,names=others[:64],truncated=True))
        self.assertEqual(report["untested"],[])

        params=dict(name="rehearse",arguments=dict(proposal=proposal,cases="smoke",history="lamps",jobs=1))
        requests=[dict(id=1,method="tools/list"),dict(id=2,method="tools/call",params=params)]
        output=subprocess.check_output([ROOT/"auteur","mcp",self.game],text=True,timeout=30,
                                       input="".join(json.dumps(r)+"\n" for r in requests))
        listing,answer=[json.loads(line)["result"] for line in output.splitlines()]
        schema=next(t["inputSchema"] for t in listing["tools"] if t["name"]=="rehearse")
        self.assertEqual(schema["properties"]["history"]["type"],"string")
        self.assertNotIn("history",schema["required"])
        self.assertEqual(json.loads(answer["content"][0]["text"]),report)
        del report["history"]
        self.assertEqual(rehearse(Project(self.game),proposal,cases="smoke",jobs=1),report)

    def test_last_eight_and_absent_case_share_the_private_check_replays(self):
        scene=(self.game/"scene.world").read_text()
        (self.game/"quiet.world").write_text(scene.replace("value.lamps 0\nvalue.stage 0","value.stage 1"))
        (self.game/"scene.world").write_text(scene.replace("world.complete","value.leave 0\nworld.complete"))
        (self.game/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevel quiet quiet.world\n"
                                             "exit scene leave quiet\nlevels.complete\n")
        (self.game/"quiet.levels").write_text("levels 1\nlevel quiet quiet.world\nlevels.complete\n")
        tool=dict(description="Count the lamps",case="smoke",checks=[dict(value="lamps",reduce="last",min=10)])
        extension(self.game,"lights","Lamp checks","",tools={"count":tool})
        config=read(self.game/"auteur.json")
        config["extensions"]["lights"]=1
        config["cases"]["quiet"]=dict(config["cases"]["smoke"],stage="quiet",ticks=5)
        write_json(self.game/"auteur.json",config)
        proposal=self.proposal("""rule("light",w=>{
  if(!w.value("stage") && w.tick<10) w.set("lamps",w.value("lamps")+1);
});
""","+1","+2")
        calls=[]
        run=Project.run
        def count(game,action,*args,**kwargs):
            calls.append((game.root,action))
            return run(game,action,*args,**kwargs)
        with patch.object(Project,"run",count):
            report=rehearse(Project(self.game),proposal,history="lamps",checks="lights.count",jobs=1)
        self.assertTrue(report["passed"],report)
        self.assertEqual([action for _,action in calls],["run"]*4)
        self.assertTrue(all(root!=self.game for root,_ in calls))
        self.assertEqual(fingerprint(inventory(self.game)),proposal["source"])
        self.assertEqual(report["unselected_cases"],dict(count=0,names=[],truncated=False))
        self.assertEqual(report["checks"][0]["verdict"],"stable")
        def history(step):
            changes=[dict(picture=t,before=str((t-1)*step),after=str(t*step)) for t in range(3,11)]
            return dict(initial="0",final=str(10*step),total=10,truncated=True,changes=changes)
        absent=dict(initial=None,final=None,total=0,truncated=False,changes=[])
        self.assertEqual(report["history"]["cases"],[
            dict(case="smoke",before=history(1),after=history(2)),
            dict(case="quiet",before=absent,after=absent)])
