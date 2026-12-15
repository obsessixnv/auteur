"""Generate a fresh game and qualify the co-op routes with the public CLI."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"

# Final status, score, maximum lit sockets and the number of branches entered.
EXPECTED={
    "visitor":("won",60,6,7), "light":("won",60,6,6), "wrong":("lost",0,0,1), "retry":("won",60,6,6),
    "reverse":("won",60,6,7), "overshoot":("won",60,6,6),
    "late":("unfinished",None,0,1), "first":("unfinished",None,1,1),
    "keeper":("unfinished",None,0,0), "driver":("unfinished",None,0,0),
}

class Firefly(unittest.TestCase):
    def test_from_empty(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"Firefly Junction"
            subprocess.run([CLI,"new",folder,"--template","firefly-junction"],check=True,timeout=120)

            def run(action,*args):
                return json.loads(subprocess.check_output([CLI,action,folder,*args],text=True,timeout=360))
            results=run("batch","--jobs","1")
            self.assertTrue(results["passed"],results["failed"])
            cases={row["case"]:row for row in results["reports"]}
            self.assertEqual(cases.keys(),EXPECTED.keys())
            for key,expected in EXPECTED.items():
                with self.subTest(case=key):
                    row=cases[key]
                    self.assertEqual((row["result"],row["score"],row["peaks"]["lights"],row["peaks"]["turns"]),expected)
                    board=next(t for t in row["required"] if t["tool"]=="turnout.board")
                    for check in board["checks"]:
                        self.assertEqual(check["observed"],0)
                        self.assertGreater(check["samples"],0)
                        if "covered" in check["check"]:
                            self.assertEqual(check["samples"],row["ticks"]+1)
            self.assertEqual(cases["retry"]["events"],["exit box restart box tick 425 local 0",
                                                       "won tick 3609 local 3184"])
            self.assertEqual(cases["light"]["events"],["won tick 3184 local 3184"])

            self.assertEqual(cases["visitor"]["events"],["won tick 4507 local 4507"])
            self.assertEqual((folder/"takes/visitor.log").read_bytes(),(HERE/"visitor.log").read_bytes())

            # The late operator lets the driver reach the fork. No route is
            # committed until the actual lever settles under its own motor.
            late=run("trace","--case","late","--at","200","--radius","35",
                     "--body","10","--values","ready,side,pointer")
            sample={row["picture"]:row for row in late["pictures"]}
            for n in range(165,231):
                self.assertEqual(int(sample[n]["values"]["side"]),0)
                self.assertAlmostEqual(sample[n]["body"]["position"][2],-1.2,places=4)
            self.assertEqual(int(sample[231]["values"]["side"]),-1)
            self.assertAlmostEqual(float(sample[231]["values"]["pointer"]),1,delta=.05)
            self.assertEqual({s["name"] for s in sample[231]["sounds"]},{"roll","click"})
            # The cart wraps onto the stem at 657. Every countdown picture
            # around that transition should point to the same release input.
            lead=run("layout","--case","light","--query","driver","--start","640","--end","680","--limit","50")
            self.assertEqual(len(lead["intervals"]),41)
            for box in lead["intervals"]:
                self.assertTrue(box["caption"].startswith("2  UP   RELEASE IN "),box)
                seconds=float(box["caption"].split()[-2])
                self.assertEqual(box["first"]+round(60*seconds),889)
            repeat=run("layout","--case","light","--query","keeper","--at","938")
            self.assertEqual(repeat["intervals"][0]["caption"],"1  TAP D AGAIN FOR MOON")
            # Verify actual stop position, height and stillness at each handoff.
            for sound,x in [("sun",-5.4),("moon",5.4)]:
                stops=run("trace","--case","light","--event","sound:"+sound,"--body","10",
                          "--values","speed","--radius","1")
                self.assertEqual(len(stops["markers"]),3)
                for row in stops["pictures"]:
                    pos=row["body"]["position"]
                    self.assertAlmostEqual(pos[0],x,delta=.15)
                    self.assertAlmostEqual(pos[1],.289,delta=.001)
                    self.assertLess(abs(pos[2]),.84)
                    self.assertLess(abs(float(row["values"]["speed"])),.06)

if __name__=="__main__":
    unittest.main()
