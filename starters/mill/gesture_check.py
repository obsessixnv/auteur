"""Run all three synthetic wrist performances through the public Lantern Line CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1]/"auteur"


class WristPerformance(unittest.TestCase):
    def test_three_lifts(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = folder/"Lantern Line"
            subprocess.run([CLI,"new",game,"--template","lantern-line"],check=True,timeout=180)
            clip = ["--case","win90","--at","3304","--for","565"]
            def run(action,*args,status=0):
                p = subprocess.run([CLI,action,game,*args],text=True,capture_output=True,timeout=300)
                self.assertEqual(p.returncode,status,p.stderr)
                return json.loads(p.stdout)

            original = run("check","--case","win90")
            self.assertTrue(original["passed"])
            for name,changed,first in [("steady",0,None),("late",4,3391),("dropout",32,3419)]:
                with self.subTest(name=name):
                    poses = folder/(name+".json")
                    subprocess.run([sys.executable,"-B",HERE/"gesture.py",poses,"--variant",name],
                                   check=True,timeout=30)
                    loss = name=="dropout"
                    rehearsal = run("calibrate",poses,*clip,status=int(loss))
                    sample = rehearsal["controls"]["2:grab"]
                    self.assertEqual(sample["issues"],["timeout"] if loss else [])
                    if loss:
                        self.assertEqual(sample["first_timeout"]["tick"],114)
                    trial = run("gestures",poses,*clip,"--player","2","--out",folder/name,status=int(loss))
                    seat,result = trial["seat"],trial["result"]
                    self.assertEqual((seat["changed_ticks"],seat["first_changed_picture"]),(changed,first))
                    self.assertEqual(result["hash"]==original["hash"],name=="steady")
                    self.assertEqual(result["result"],"unfinished" if loss else "won")
                    self.assertEqual(result["score"],None if loss else original["score"])
                    print(name,changed,"changed ticks, first picture",first,result["result"],result["score"])


if __name__=="__main__":
    unittest.main()
