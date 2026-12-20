"""Generate and play Moonwell without an editor, renderer or model."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1]/"auteur"


class Moonwell(unittest.TestCase):
    def test_garden(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"garden project"
            subprocess.run([sys.executable,"-B",HERE/"make.py",folder],check=True)
            def run(action,*args,status=0):
                p=subprocess.run([CLI,action,folder,*args],capture_output=True,text=True,timeout=140)
                self.assertEqual(p.returncode,status,p.stderr+p.stdout[:900])
                return json.loads(p.stdout)
            result=run("batch")
            cases={row["case"]:row for row in result["reports"]}
            for key in ["orchid","slow","mouse","retry"]:
                game=cases[key]
                self.assertEqual(game["score"],302)
                self.assertEqual(game["peaks"]["size"],8)
                self.assertEqual(game["peaks"]["blooms"],3)
                self.assertEqual(game["peaks"]["decision"],13)
                self.assertEqual(game["peaks"]["turn"],11)
            self.assertIn("exit garden reset garden",cases["retry"]["events"][0])
            self.assertEqual(cases["wilt"]["peaks"]["blooms"],1)
            self.assertEqual(cases["flood"]["peaks"]["blooms"],2)
            self.assertTrue(run("tool","deck.garden")["passed"])
            self.assertFalse(run("tool","deck.garden","--case","flood",status=1)["passed"])
            for name in cases:
                self.assertTrue(run("tool","deck.readable","--case",name)["passed"])
            view=("--case","orchid","--event","value:decision","--values","turn,choice,played,dew,sun,blooms")
            for key,offset in [("mouse",0),("slow",576)]:
                alignment=run("align",*view,"--other",key)
                self.assertTrue(alignment["same_observations"])
                self.assertEqual(alignment["max_tick_offset"],offset)
            loss=run("align",*view,"--other","flood")
            self.assertEqual(loss["changes"][0]["ordinal"],10)
            # A balance edit on Flare should break this particular win.
            run("save","launch")
            source=folder/"scene.world"
            source.write_text(source.read_text().replace("value.yield4 4","value.yield4 1"))
            report=run("compare","launch","--case","orchid")
            self.assertEqual(report["before"]["result"],"won")
            self.assertEqual(report["after"]["result"],"lost")
            self.assertEqual(report["changed_files"],["scene.world"])
            change=run("align",*view,"--baseline","launch")["changes"][0]
            self.assertEqual(change["ordinal"],11)
            self.assertEqual(change["changed"],["sun"])
            self.assertEqual(change["after"]["picture"],589)


if __name__=="__main__":
    unittest.main()
