"""Public CLI regression checks for the two connected Firefly chapters."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


class LanternLine(unittest.TestCase):
    def test_delivery_dawn_and_second_wheel(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"Lantern Line"
            create=[CLI,"new",folder,"--template","lantern-line"]
            subprocess.run(create,check=True,capture_output=True,timeout=180)
            self.assertEqual(list(folder.parent.iterdir()),[folder])
            self.assertFalse((folder/".auteur").exists())
            self.assertEqual(subprocess.run(create,capture_output=True,timeout=20).returncode,2)

            def run(action,*args):
                return json.loads(subprocess.check_output([CLI,action,folder,*args],text=True,timeout=300))

            self.assertEqual(run("inspect")["levels"],["box","mill"])
            report=run("batch","--jobs","1")
            self.assertTrue(report["passed"],report["failed"])
            cases={row["case"]:row for row in report["reports"]}
            self.assertEqual({name:(v["result"],v["score"]) for name,v in cases.items()},
                             {"win90":("won",90),"late":("lost",80),"reset":("won",90)})
            for row in cases.values():
                self.assertEqual(row["events"][:2],["checkpoint depart_at tick 3184 local 3184",
                                                   "exit box depart mill tick 3304 local 0"])
                checks={tool["tool"]:tool for tool in row["required"]}
                self.assertTrue({"turnout.board","turnout.lit","sluice.board","sluice.fare"}<=checks.keys())
                for check in checks["sluice.fare"]["checks"]:
                    self.assertEqual(check["observed"],60)
                    self.assertEqual(check["samples"],row["ticks"]-3304+1)

            handoff=run("layout","--case","win90","--query","next","--start","3184","--end","3304")
            self.assertEqual([(i["first"],i["last"],i["caption"]) for i in handoff["intervals"]],
                             [(3185,3243,"WILLOW MILL STARTS IN 2 S"),
                              (3244,3303,"WILLOW MILL STARTS IN 1 S")])
            self.assertTrue(all(not (i["overlaps"] or i["clipped"]) for i in handoff["intervals"]))

            visits=run("visits","--case","reset","--stage","mill","--values","rail_score,lights,dawn")
            first,second=visits["visits"]
            self.assertEqual(first["exit"],"exit mill restart mill")
            self.assertEqual(first["exit_picture"],6045)
            self.assertGreater(first["values"]["dawn"]["last"],0)
            self.assertEqual([v["values"]["lights"]["last"] for v in (first,second)],[2,3])
            for visit in (first,second):
                self.assertEqual(visit["values"]["rail_score"]["initial"],60)
                self.assertEqual(visit["values"]["lights"]["initial"],0)
                self.assertEqual(visit["values"]["dawn"]["initial"],0)
