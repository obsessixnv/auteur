"""A short rehearsal must still explain every failure and changed measurement."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .cli import project_call, schema
from .project import Project, create, inventory, read, write_json
from .rehearsal_view import brief_report
from .rehearse import rehearse
from .templates import extension
from .trace import fingerprint


def measurement(name,observed=1,passed=True):
    return dict(tool=name,reason="Count arrivals",passed=passed,
                checks=[dict(passed=passed,observed=observed,pictures=[12])])


class RehearsalView(unittest.TestCase):
    def test_only_summarize_complete_passing_pairs(self):
        before=[measurement("stable"),measurement("also"),measurement("failed",0,False),
                measurement("changed"),measurement("different_reason"),measurement("removed")]
        after=deepcopy(before[:-1])
        after[3]["checks"][0]["observed"]=2
        after[4]["reason"]="Inspect arrivals"
        after.append(measurement("added"))
        report=dict(cases=[dict(case="run",before=dict(required=before,score=0),
                                after=dict(required=after,score=100)),dict(case="bad",error="failed")],
                    history=dict(key="lamps"),checks=[measurement("stable")])
        original=deepcopy(report)
        result=brief_report(report)
        self.assertEqual(report,original)
        first,last=result["cases"]
        self.assertEqual(first["unchanged_passing_checks"],dict(stable=1,also=1))
        self.assertEqual(first["before"],dict(required=before[2:],score=0))
        self.assertEqual(first["after"],dict(required=after[2:],score=100))
        self.assertEqual(last,report["cases"][1])
        self.assertEqual((result["checks"],result["history"]),(report["checks"],report["history"]))

    def test_mcp_auto_summary_and_explicit_full(self):
        self.assertEqual(schema("rehearse")["inputSchema"]["properties"]["view"]["enum"],["brief","full"])
        def call(data,**args):
            with patch("authoring.cli.operate",return_value=data):
                item,=project_call(Path("."),"rehearse",args)
                return json.loads(item["text"])
        passed=measurement("stable")
        side=dict(required=[passed])
        report=dict(cases=[dict(case="run",before=side,after=side)])
        self.assertEqual(call(report),report)
        passed["checks"]*=240
        self.assertEqual(call(report),brief_report(report))
        self.assertEqual(call(report,view="full"),report)
        passed["passed"]=False
        self.assertEqual(call(report),report)

    def test_brief_export_keeps_full_measurements(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)/"game"
            out=Path(work)/"attempt"
            create(root,"empty")
            rule=root/"rules/main.ts"
            rule.write_text(rule.read_text().replace("// One tick at 60 Hz.",
                'w.button("lamp","OK",{x:5,y:5,width:90,height:30}); // One tick at 60 Hz.'))
            extension(root,"ui","Screen rules","",tools=dict(quiet=dict(
                case="smoke",stage="scene",description="Test layout",checks=[dict(event="clipped",max=0)])))
            cfg=read(root/"auteur.json")
            cfg["extensions"]["ui"]=1
            cfg["cases"]["smoke"].update(ticks=5,checks={"ui.quiet":"No clipped controls"})
            write_json(root/"auteur.json",cfg)
            project=Project(root)
            proposal=dict(source=fingerprint(inventory(root)),edits=[
                dict(file="rules/main.ts",before="// One tick at 60 Hz.",after="// Tick.")])
            with self.assertRaisesRegex(ValueError,"view brief or full"):
                rehearse(project,proposal,view="invalid")
            result=rehearse(project,proposal,"smoke",view="brief",out=out)
            self.assertNotEqual(result["cases"][0]["verdict"],"error",result)
            full=read(out/".auteur/rehearsal.json")
            self.assertEqual(result["cases"][0]["unchanged_passing_checks"],{"ui.quiet":1})
            self.assertTrue(full["cases"][0]["before"]["required"][0]["checks"])
            self.assertEqual(result,dict(brief_report(full),project=str(out)))
