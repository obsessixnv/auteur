"""Generate and play from scratch with python3 -B games/rift/test_game.py."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1]/"auteur"


class Courier(unittest.TestCase):
    def test_from_empty(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"black tide"
            subprocess.run([sys.executable,"-B",HERE/"make.py",path],check=True,timeout=150)
            batch = subprocess.run([CLI,"batch",path,"--jobs","2"],text=True,
                                   capture_output=True,timeout=220)
            self.assertEqual(batch.returncode,0,batch.stderr+batch.stdout[:1000])
            summary = json.loads(batch.stdout)
            self.assertTrue(summary["passed"])
            results = {r["case"]:r for r in summary["reports"]}
            self.assertEqual(set(results),{"pumps","medic","held","late","empty","wreck","retry","burnout"})
            for name,end,crew in [
                ("pumps",1,1), ("medic",1,2), ("held",0,0), ("late",4,1),
                ("empty",3,0), ("wreck",2,0), ("retry",1,1), ("burnout",4,1)
            ]:
                peaks = results[name]["peaks"]
                self.assertEqual((peaks["end"],peaks["crew"]),(end,crew),name)
            for name,count in [("pumps",0),("medic",1),("wreck",3)]:
                self.assertEqual(results[name]["peaks"]["fractures"],count,name)
            self.assertEqual(results["retry"]["score"],results["pumps"]["score"])
            self.assertGreater(results["pumps"]["score"],results["medic"]["score"])
            self.assertEqual(results["held"]["events"],["exit scene reset scene tick 61 local 0"])
            self.assertEqual(results["held"]["peaks"]["elapsed"],55)
            self.assertEqual(results["burnout"]["peaks"]["heat"],100)
            self.assertLess(results["pumps"]["peaks"]["heat"],70)
            self.assertEqual(results["pumps"]["peaks"]["elapsed"],4122)
            self.assertEqual(results["medic"]["peaks"]["elapsed"],4134)


if __name__=="__main__":
    unittest.main()
