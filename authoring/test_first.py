"""Run the shell examples in the empty project's own walkthrough."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from .project import ROOT, read


class FirstGame(unittest.TestCase):
    def test_walkthrough(self):
        guide = (ROOT/"authoring/FIRST.md").read_text()
        start, *edits = re.findall(r"^```sh\n(.*?)^```$",guide,re.M|re.S)
        env = os.environ.copy()
        env.pop("AUTEUR",None)  # Exercise the generated launcher's checkout lookup.

        def run(folder, script):
            trial = subprocess.run(["sh","-eu"],cwd=folder,env=env,input=script,
                                   capture_output=True,text=True,timeout=120)
            self.assertEqual(trial.returncode,0,trial.stderr or trial.stdout)
            return trial.stdout

        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root/"auteur").symlink_to(ROOT/"auteur")
            run(root,start)
            game = root/"projects/mint"
            self.assertTrue((game/"PLAY.md").read_text().endswith(guide))
            self.assertFalse((game/"FIRST.md").exists())
            self.assertNotIn(".body ",(game/"scene.world").read_text())
            starter = read(game/"auteur.json")["cases"]
            self.assertEqual(list(starter),["smoke"])
            report = json.loads(run(game,"\n".join(edits)))
            self.assertEqual(read(game/"auteur.json")["cases"]["smoke"],starter["smoke"])
            self.assertTrue(report["passed"])
            self.assertEqual({r["case"]:(r["ticks"],r["result"]) for r in report["reports"]},
                             {"smoke":(60,"unfinished"),"early":(200,"lost"),"center":(200,"won")})
