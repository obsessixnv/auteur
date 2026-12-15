"""Generate the connected campaign through the public template interface."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from .project import Project, ROOT, digest, inventory


class Starter(unittest.TestCase):
    def test_missing_scenery_tools(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"Bells"
            result=subprocess.run([sys.executable,ROOT/"auteur","new",path],env=dict(os.environ,PATH=temp),
                                  capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,2)
            self.assertFalse(path.exists())
            self.assertIn("node",result.stderr)
            self.assertIn("ffmpeg",result.stderr)
            self.assertNotIn("Traceback",result.stderr)

    def test_missing_engine(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"Last tram"
            env=dict(os.environ,AUTEUR_ENGINE=str(path.parent/"missing eng"))
            def run(*args):
                return subprocess.run([ROOT/"auteur",*args],env=env,capture_output=True,text=True,timeout=10)
            failure=run("new",path,"--template","night-service")
            self.assertFalse(path.exists())
            self.assertEqual(run("new",path,"--template","empty").returncode,0)
            for result in (failure,run("check",path),run("save",path,"first")):
                self.assertEqual(result.returncode,2)
                self.assertIn("AUTEUR_ENGINE",result.stderr)
                self.assertIn("BUILD.md",result.stderr)
                self.assertNotIn("Traceback",result.stderr)

    def test_moved_launcher(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"outside"/"my game"
            subprocess.run([ROOT/"auteur","new",path,"--template","empty"],check=True,capture_output=True)
            folder=path.parent
            (folder/"dirname").symlink_to(shutil.which("dirname"))
            missing=subprocess.run([path/"game","inspect"],env={"PATH":str(folder)},capture_output=True,text=True)
            self.assertEqual(missing.returncode,127)
            self.assertIn("AUTEUR",missing.stderr)
            env=dict(os.environ,AUTEUR=str(ROOT/"auteur"))
            subprocess.run([path/"game","inspect"],env=env,capture_output=True,check=True)

    def test_crossing(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"Evening"
            subprocess.run([ROOT/"auteur","new",path,"--template","night-crossing"],
                           check=True,capture_output=True,timeout=120)
            game=Project(path)
            self.assertEqual(next(iter(game.cases)),"duo")
            self.assertEqual(game.cases["duo"]["expect"],"won")

    def test_service(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"Last tram"
            cmd=[ROOT/"auteur","new",path,"--template","night-service"]
            subprocess.run(cmd,check=True,capture_output=True,timeout=300)
            game=Project(path)
            self.assertEqual(list(path.parent.iterdir()),[path])
            self.assertFalse((path/".auteur").exists())
            self.assertEqual(digest(path/"AGENTS.md"),digest(ROOT/"authoring/AGENT.md"))
            self.assertEqual(digest(path/"PLAY.md"),digest(ROOT/"games/clocktower/NIGHT.md"))
            self.assertEqual(set(game.worlds),{"platform","yard","freight","gallery","crossing","tower"})
            self.assertEqual(next(iter(game.cases)),"hoist")
            self.assertEqual(game.cases["hoist"]["expect"],"won")
            self.assertEqual(game.cases["off-center"]["expect"],"dropped")
            self.assertIn("balance.perfect",game.required["hoist"])
            before=inventory(path)
            repeat=subprocess.run(cmd,capture_output=True,timeout=30)
            self.assertEqual(repeat.returncode,2)
            self.assertEqual(inventory(path),before)
