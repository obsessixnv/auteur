"""Keep measurements on disk when returning a compact timing search."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .cli import project_call, schema
from .project import Project, create, read, write_json
from .sweep import brief_trials, page, sweep


class SweepView(unittest.TestCase):
    def test_plot_treats_report_as_data(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            report=dict(case="</script><img src=x>",history="<tag>",trials=[])
            page(folder,report)
            html=(folder/"index.html").read_text()
            self.assertNotIn(report["case"],html)
            payload=html.split('id="report">',1)[1].split('</script>',1)[0]
            self.assertEqual(json.loads(payload),report)

    def test_explicit_views_and_large_mcp_replies(self):
        def call(data,**args):
            with patch("authoring.cli.operate",return_value=data):
                item,=project_call(Path("."),"sweep",args)
                return json.loads(item["text"])
        self.assertEqual(schema("sweep")["inputSchema"]["properties"]["view"]["enum"],["brief","full"])
        original=dict(result="lost",passed=True,score=0,hash="0"*16)
        checks=[dict(tool="board",passed=True),dict(tool="miss",passed=False,checks=[])]
        row=dict(result="won",passed=False,required=checks,score=10,missing=["outcome lost 0"],hash="1"*16)
        row["physics"] = {"speed":{"passed":True}, "spin":{"passed":False}}
        trial=dict(start=5,changed_samples=3,first_input=5,first=6,matched=True,result=row)
        report=dict(original=original,trials=[trial],matches=[5])
        self.assertEqual(call(report),report)
        checks[1]["checks"]=[dict(observed=i) for i in range(1500)]
        brief=call(report)
        self.assertEqual(brief,brief_trials(report))
        short,=brief["trials"]
        self.assertTrue(short["matched"])
        self.assertFalse(short["result"]["passed"])
        self.assertEqual(short["result"]["failed_tools"],["miss"])
        self.assertEqual(short["result"]["failed_physics"],["spin"])
        self.assertEqual(short["result"]["missing"],row["missing"])
        self.assertEqual(call(report,view="full"),report)
        self.assertEqual(len(row["required"][1]["checks"]),1500)

    def test_history_in_brief_and_full_export(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)/"sample"
            out=root.parent/"timing"
            create(root,"empty")
            (root/"play.keys").write_text("w lift\n")
            world=root/"scene.world"
            world.write_text(world.read_text().replace("world.complete","value.height 0\nworld.complete"))
            (root/"rules/main.ts").write_text(
                'rule("lift",w=>{if(w.player(1).held("lift"))w.set("height",w.value("height")+1);});')
            data=read(root/"auteur.json")
            data["cases"]["smoke"].update(ticks=16)
            write_json(root/"auteur.json",data)
            project=Project(root)
            for bad in (dict(history="two keys"),dict(history=""),dict(view="detail")):
                with self.assertRaises(ValueError):
                    sweep(project,"smoke","1:lift",start=2,end=2,out=out,**bad)
                self.assertFalse(out.exists())
            short=sweep(project,"smoke","1:lift",start=2,duration=2,through_duration=10,
                        step=8,out=out,history="height",view="brief")
            full=read(out/"report.json")
            html=(out/"index.html").read_text()
            self.assertIn(full["trials"][-1]["states_sha256"],html)
            self.assertEqual(short,brief_trials(full))
            self.assertEqual(short["history"],"height")
            self.assertEqual(short["original"]["history"]["total"],0)
            first,last=short["trials"]
            self.assertEqual(first["result"]["history"]["changes"][0],dict(picture=3,before="0",after="1"))
            history=last["result"]["history"]
            self.assertTrue(history["truncated"])
            self.assertEqual((history["total"],history["final"]),(10,"10"))
            self.assertEqual([x["picture"] for x in history["changes"]],list(range(5,13)))
            self.assertNotIn("states_sha256",last)
            self.assertIn("states_sha256",full["trials"][-1])
