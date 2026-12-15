"""Generate the connected campaign through the public template interface."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import Project, ROOT, digest, inventory


class Starter(unittest.TestCase):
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
            self.assertEqual(game.cases["hoist"]["expect"],"won")
            self.assertEqual(game.cases["off-center"]["expect"],"dropped")
            self.assertIn("balance.perfect",game.required["hoist"])
            before=inventory(path)
            repeat=subprocess.run(cmd,capture_output=True,timeout=30)
            self.assertEqual(repeat.returncode,2)
            self.assertEqual(inventory(path),before)
