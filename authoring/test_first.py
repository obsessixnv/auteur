"""Run the shell examples in the empty project's own walkthrough."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from .project import ROOT, create, read


class FirstGame(unittest.TestCase):
    def test_launcher(self):
        with tempfile.TemporaryDirectory() as work:
            base = Path(work).resolve()
            root = base/"engine checkout"
            root.mkdir()
            (root/"authoring").symlink_to(ROOT/"authoring",target_is_directory=True)
            shutil.copy(ROOT/"auteur",root)
            game = root/"projects"/"first game"
            create(game,"empty")
            tools = base/"path tools"
            tools.mkdir()
            (tools/"dirname").symlink_to(shutil.which("dirname"))
            env = dict(os.environ,PATH=str(tools))
            env.pop("AUTEUR",None)

            def invoke(folder, **extra):
                return subprocess.run([folder/"game","inspect","--view","brief"],
                                      env={**env,**extra},text=True,capture_output=True,timeout=10)

            def stub(path, message):
                path.write_text(f"#!/bin/sh\necho {message}\n")
                path.chmod(0o755)
                return path

            outside = base/"downloads"/"projects"/"a visit"/"project"
            shutil.copytree(game,outside)
            linked = root/"projects/elsewhere"
            linked.symlink_to(outside,target_is_directory=True)
            stub(base/"downloads/auteur","unrelated")
            stub(base/"downloads/projects/auteur","unrelated")
            for dest in (outside,linked,root/"projects/visit/source",root/"copies/visit/project"):
                if not dest.exists():
                    shutil.copytree(game,dest)
                failure = invoke(dest)
                self.assertEqual(failure.returncode,127)
                self.assertIn("AUTEUR",failure.stderr)
            stub(tools/"auteur","path")
            self.assertEqual(invoke(outside).stdout,"path\n")
            explicit = stub(base/"selected cli","explicit")
            (tools/"python3").symlink_to(shutil.which("python3"))
            for dest in (game,root/"scratch/direct",root/"projects/a visit/project",root/"projects/a pair/game"):
                if dest!=game:
                    shutil.copytree(game,dest)
                trial = invoke(dest)
                self.assertEqual(trial.returncode,0,trial.stderr)
                self.assertEqual(json.loads(trial.stdout)["default"],"smoke")
                self.assertEqual(invoke(dest,AUTEUR=str(explicit)).stdout,"explicit\n")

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
            (root/"authoring").symlink_to(ROOT/"authoring",target_is_directory=True)
            shutil.copy(ROOT/"auteur",root)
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
