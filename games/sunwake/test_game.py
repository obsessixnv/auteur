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
            self.assertEqual(set(results),{"crossing","duo","retry","rescue","timeout","newcomer","deck"})
            deck = results["deck"]
            for field in ("events","result","score"):
                self.assertEqual(deck[field],results["crossing"][field])
            self.assertEqual((deck["peaks"]["close"],deck["peaks"]["focus"]),(1,1))
            # After the opening, both tugs and the lantern need room for the HUD.
            for body in (1,2,3):
                track = run("motion","--case","deck","--body",str(body),"--start","180","--end","520")
                self.assertEqual(track["framing"]["outside"],0)
                self.assertGreater(track["framing"]["nearest_edge"]["pixels"],60)
            self.assertEqual(results["timeout"]["result"],"lost")
            newcomer = results["newcomer"]
            self.assertEqual((newcomer["score"],newcomer["peaks"]["joined"],newcomer["peaks"]["breaks"]),
                             (432,0,0))
            self.assertEqual([e for e in newcomer["events"] if e.startswith("checkpoint")],
                             ["checkpoint lit tick 407 local 407","checkpoint lit tick 817 local 168",
                              "checkpoint lit tick 1247 local 218"])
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
            # Frame 530 enters the second ocean. Keep only the selected visit.
            for picture,stage,start,end in [(529,"key",526,529),(530,"narrows",530,533)]:
                out=Path(temp)/f"view-{picture}.html"
                run("studio",out,"--case","duo","--at",str(picture),"--radius","3")
                data=json.loads(out.read_text().split('id="data">',1)[1].split('</script>',1)[0])
                self.assertEqual(data["stage"],stage)
                rows=data["replay"]["frames"]
                self.assertEqual([x["picture"] for x in rows],list(range(start,end+1)))
                self.assertEqual(rows[0]["local"],0 if stage=="narrows" else start)
                self.assertGreater(len(rows[0]["updates"]),100)


if __name__=="__main__":
    unittest.main()
