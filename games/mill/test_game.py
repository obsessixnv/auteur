"""Generate Willow Mill through the public template, then test both seats."""
import json
from math import atan2
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


class WillowMill(unittest.TestCase):
    def test_routes(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"Willow Mill"
            subprocess.run([CLI,"new",folder,"--template","willow-mill"],check=True,timeout=120)

            def run(action,*args):
                return json.loads(subprocess.check_output([CLI,action,folder,*args],text=True,timeout=300))

            report=run("batch","--jobs","1")
            self.assertTrue(report["passed"],report["failed"])
            cases={row["case"]:row for row in report["reports"]}
            self.assertEqual({name:(v["result"],v["score"],v["peaks"]["lights"]) for name,v in cases.items()},
                             {"light":("won",30,3),"recover":("won",30,3),"reset":("won",30,3),
                              "late":("lost",20,2),"slip":("unfinished",None,0),"short":("unfinished",None,1),
                              "pilot":("unfinished",None,0),"keeper":("unfinished",None,0)})
            self.assertEqual(cases["slip"]["peaks"]["lock"],21)
            self.assertGreater(cases["pilot"]["peaks"]["speed"],1)
            self.assertEqual(cases["keeper"]["peaks"]["speed"],0)
            for case in cases.values():
                board=next(t for t in case["required"] if t["tool"]=="sluice.board")
                for check in board["checks"]:
                    self.assertGreater(check["samples"],0)
                    self.assertEqual(check["observed"],0)

            # A catch reads the angle on the previous picture. Every sample
            # of the full hold must be braked, settled and inside the bracket.
            trace=run("trace","--case","light","--event","value:lights","--radius","22",
                      "--values","brake,lock,gap,speed,angle","--body","12")
            frames={row["picture"]:row for row in trace["pictures"]}
            self.assertEqual(len(trace["markers"]),3)
            for end,goal in zip(trace["markers"],(1.31,-1.31,0),strict=True):
                for tick in range(end-21,end+1):
                    sample={k:float(v) for k,v in frames[tick]["values"].items()}
                    _,_,z,w=frames[tick-1]["body"]["rotation"]
                    angle=2*atan2(z,w)
                    self.assertAlmostEqual(sample["angle"],angle,places=5)
                    self.assertAlmostEqual(sample["gap"],goal-angle,places=5)
                    self.assertLessEqual(abs(angle-goal),.245)
                    self.assertLessEqual(abs(sample["speed"]),.065)
                    self.assertEqual(sample["brake"],1)
                    self.assertEqual(sample["lock"],(tick-end)%22)


if __name__=="__main__":
    unittest.main()
