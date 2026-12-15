"""Public generation, passenger replacement and the last safe brake tick."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


class Crossing(unittest.TestCase):
    def test_from_empty(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            game=folder/"last crossing"
            subprocess.run([sys.executable,"-B",HERE/"make.py",game],check=True,timeout=240)
            def run(action,*args):
                return json.loads(subprocess.check_output([CLI,action,game,*args],text=True,timeout=300))
            data=run("batch","--jobs","2")
            self.assertTrue(data["passed"])
            rows={r["case"]:r for r in data["reports"]}
            for name in ("solo","duo","retry"):
                self.assertEqual((rows[name]["result"],rows[name]["score"]),("won",300))
            self.assertEqual(rows["solo"]["peaks"]["partner"],0)
            self.assertEqual(rows["duo"]["peaks"]["partner"],1)
            for name in ("miss","newcomer","limit"):
                self.assertEqual((rows[name]["result"],rows[name]["score"]),("won",200))
            self.assertEqual(rows["still"]["peaks"]["damage"],3)
            self.assertEqual(rows["fast"]["peaks"]["damage"],0)
            for name in ("still","fast","late","beyond"):
                self.assertEqual(rows[name]["result"],"lost")

            def take(name):
                return [line.split() for line in (game/f"takes/{name}.log").read_text().splitlines()[1:]]
            changes=[(a,b) for a,b in zip(take("limit"),take("beyond"),strict=True) if a!=b]
            self.assertEqual(changes,[(["2250","1","+brake=1"],["2251","1","+brake=1"]),
                                      (["2490","1","-brake"],["2491","1","-brake"])])
            path=folder/"lean.json"
            path.write_bytes(subprocess.check_output([sys.executable,"-B",HERE/"lean.py"]))
            report=run("gestures",path,"--case","duo","--player","2")
            self.assertTrue(report["passed"])
            self.assertEqual(report["seat"]["changed_ticks"],0)
            self.assertIsNone(report["seat"]["first_changed_picture"])
            self.assertEqual(report["result"]["hash"],rows["duo"]["hash"])
            self.assertEqual(report["source"],data["source"])

            # Someone who takes over after the warning can still see the
            # original gust number, including during the brake countdown.
            def captions(at):
                frame=run("layout","--case","late","--at",str(at))
                return {box["control"]:box["caption"] for box in frame["intervals"]}
            # The first command is correct even while momentum increases tilt.
            response=run("layout","--case","late","--start","545","--end","632","--query","TILT")
            for picture,expected in [(545,"NO LEAN   TILT RISING"),(608,"LEAN OK   TILT RISING"),
                                     (632,"LEAN OK   TILT EASING")]:
                box,=[row for row in response["intervals"] if row["control"]=="response"
                      and row["first"]<=picture<=row["last"]]
                self.assertEqual(box["caption"],expected)
                self.assertFalse(box["clipped"] or box["overlaps"])
            warning=captions(808)
            self.assertIn("GUST 1",warning["warning"])
            self.assertNotIn("lamp_loss",warning)
            reminder=captions(809)["lamp_loss"]
            self.assertIn("GUST 1",reminder)
            handoff=captions(1935)
            self.assertIn("GUST 4",handoff["crew"])
            self.assertEqual(handoff["lamp_loss"],reminder)
            braking=captions(2220)
            self.assertEqual(braking["lamp_loss"],reminder)
            self.assertIn("BRAKE NOW",braking["brake_hold"])
