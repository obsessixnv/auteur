"""Generate and validate the story using only the public authoring interface."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


class LineTwelve(unittest.TestCase):
    def test_midnight(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"Line Twelve"
            subprocess.run([sys.executable,"-B",HERE/"make.py",folder],check=True)
            def run(action,*args,status=0):
                p=subprocess.run([CLI,action,folder,*args],capture_output=True,text=True,timeout=140)
                self.assertEqual(p.returncode,status,p.stderr+p.stdout[:900])
                return json.loads(p.stdout)
            results={r["case"]:r for r in run("batch")["reports"]}
            self.assertEqual({k:r["score"] for k,r in results.items()},
                {"midnight":300,"empty":0,"stairs":100,"quiet":250,"return":300,"pointer":300})
            self.assertEqual(len([s for s in results["return"]["events"] if s.startswith("exit ")]),3)
            coverage=run("branches","--limit","100")
            self.assertEqual(coverage["covered"],21)
            self.assertEqual(coverage["unseen"],0)
            self.assertEqual(sum(r["answers"] for r in coverage["cases"]),51)
            partial=run("branches","--cases","midnight",status=1)
            self.assertGreater(partial["unseen"],0)
            self.assertTrue(run("tool","dispatch.duet")["passed"])
            self.assertFalse(run("tool","dispatch.duet","--case","pointer",status=1)["passed"])
            for key in results:
                self.assertTrue(run("tool","dispatch.readable","--case",key)["passed"])
            answers=run("trace","--event","answer","--case","midnight")
            self.assertEqual(answers["matches"],11)
            self.assertEqual(answers["pictures"][7]["level"],"points")
            self.assertTrue(answers["pictures"][7]["answer"].startswith("wire:"))
            self.assertEqual([s["name"] for s in answers["pictures"][-1]["sounds"]],["-","chorus"])


if __name__=="__main__":
    unittest.main()
