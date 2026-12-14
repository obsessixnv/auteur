"""Public interface tests. Run python3 -B games/sunwake/test_game.py."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1]/"auteur"


class Sunwake(unittest.TestCase):
    def test_from_empty(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"my game"
            subprocess.run([sys.executable,"-B",HERE/"make.py",path],check=True)
            def run(action,*args,status=0):
                p=subprocess.run([CLI,action,path,*args],text=True,capture_output=True,timeout=140)
                self.assertEqual(p.returncode,status,p.stderr+p.stdout[:900])
                return json.loads(p.stdout)
            cases=run("batch")
            self.assertTrue(cases["passed"])
            results={r["case"]:r for r in cases["reports"]}
            self.assertEqual(set(results),{"crossing","duo","retry","rescue","timeout"})
            self.assertEqual(results["timeout"]["result"],"lost")
            self.assertEqual(results["crossing"]["peaks"]["joined"],0)
            self.assertEqual(results["duo"]["peaks"]["joined"],1)
            self.assertGreater(results["duo"]["score"],results["rescue"]["score"])
            self.assertEqual(results["rescue"]["peaks"]["breaks"],1)
            self.assertEqual(results["retry"]["peaks"]["breaks"],1)
            self.assertTrue(run("tool","tow.crossing")["passed"])
            rescue=run("trace","--event","value:linked","--case","rescue")
            self.assertEqual([(p["level"],p["values"]["linked"]) for p in rescue["pictures"]],
                             [("key","2"),("key","1"),("key","2"),("narrows","2"),("crosswind","2")])
            broken=run("tool","tow.crossing","--case","rescue",status=1)
            self.assertEqual(broken["result"],"won")
            self.assertFalse(broken["passed"])
            self.assertTrue(broken["cached"])


if __name__=="__main__":
    unittest.main()
