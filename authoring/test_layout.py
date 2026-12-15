"""Find the controls a player saw without a graphics adapter."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .layout import layout
from .project import ROOT, Project, create, digest, save, write_json


class Layout(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)/"project"
        create(self.root,"empty")
        self.rule = self.root/"rules/main.ts"
        self.rule.write_text("""rule("play",w=>{
  w.button("price",w.tick<5?"Pay £2":"Paid",{x:10,y:12,width:68,height:24});
  if(w.tick>=2 && w.tick<4) w.button("badge","!",{x:70,y:20,width:32,height:24},2);
  w.textField("user","Private",{x:78,y:12,width:140,height:24});
});""")
        (self.root/"takes/smoke.log").write_text(
            "1 1 +pointer_click +pointer_x=120 +pointer_y=20 +text_0=8721\n"
            "2 1 -pointer_click -text_0\n")
        self.project = Project(self.root)

    def cli(self,action,*args,stdin=None):
        result = subprocess.run([ROOT/"auteur",action,self.root,*map(str,args)],
            text=True,capture_output=True,timeout=90,input=stdin)
        self.assertEqual(result.returncode,0,result.stderr)
        return json.loads(result.stdout)

    def test_caption_and_coordinates(self):
        data = self.cli("layout","--case","smoke","--at",3,"--x",116,"--y",30)
        self.assertEqual(data["point"],[77,20])
        self.assertEqual(data["verified_states"],4)
        self.assertEqual(data["matches"],2)
        badge,price = data["intervals"]
        self.assertEqual(badge["player"],2)
        self.assertEqual(price["caption"],"Pay £2")
        self.assertEqual(price["clipped"],dict(length=6,capacity=5))
        self.assertEqual(price["overlaps"],["badge"])
        req = dict(jsonrpc="2.0",id=1,method="tools/call",
                   params=dict(name="layout",arguments=dict(case="smoke",at=3,x=116,y=30)))
        reply = self.cli("mcp",stdin=json.dumps(req)+"\n")
        self.assertEqual(data,json.loads(reply["result"]["content"][0]["text"]))
        fields = layout(self.project,"smoke",at=3,x=117,y=30)
        badge,field = fields["intervals"]
        self.assertEqual(field["kind"],"field")
        self.assertTrue(field["active"])
        self.assertIsNone(field["caption"])
        self.assertNotIn("Private",str(fields))
        self.assertNotIn("∑",str(fields))

    def test_intervals(self):
        save(self.project,"before")
        self.rule.write_text(self.rule.read_text().replace("Pay £2","OK"))
        def run(**kwargs):
            return layout(self.project,"smoke",**kwargs)
        self.assertEqual(run(issue="clipped")["matches"],0)
        data = run(baseline="before",query="pay",issue="clipped")
        self.assertEqual([(i["first"],i["last"]) for i in data["intervals"]],[(1,2),(3,4),(5,5)])
        self.assertEqual(data["matched_pictures"],5)
        self.assertEqual(run(at=0)["matches"],0)
        hits = run(start=2,end=4,issue="overlap",limit=1)
        self.assertTrue(hits["truncated"])
        self.assertEqual(hits["matches"],3)
        self.assertEqual(hits["matched_pictures"],2)
        self.assertEqual(len(hits["intervals"]),1)

    def test_shown_in_playtest(self):
        record = self.root/"takes/views.json"
        write_json(record,dict(ticks=60,inputs=digest(self.root/"takes/smoke.log"),
            engine=digest(self.project.engine),hashes="0"*64,
            actions=[dict(action="wait",ticks=t,picture=p,png="1"*64)
                     for t,p in [(2,2),(2,4),(1,5),(55,60)]]))
        self.project.cases["smoke"]["observations"] = dict(file="takes/views.json",sha256=digest(record))
        write_json(self.root/"auteur.json",self.project.data)
        report = layout(self.project,"smoke",query="price")
        self.assertEqual([i["observations"] for i in report["intervals"]],[[2],[4],[5],[60]])
        self.assertFalse(report["playtest"]["same_states"])
        (self.root/"takes/smoke.log").write_text("# Changed input\n")
        changed = layout(self.project,"smoke",query="price")
        self.assertFalse(changed["playtest"]["same_inputs"])
        self.assertTrue(all("observations" not in i for i in changed["intervals"]))

    def test_arguments(self):
        for args in [dict(at=0,end=0),dict(at=-1),dict(end=61),dict(start=4,end=1),
                     dict(x=0),dict(x=960,y=5),dict(x=2,y=540),dict(query=" "),
                     dict(issue="missing"),dict(limit=0)]:
            with self.subTest(**args), self.assertRaises(ValueError):
                layout(self.project,"smoke",**args)
