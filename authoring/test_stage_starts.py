"""Discover direct window starts without launching the native game."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import Project, ROOT, create, read


class StageStarts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name)/"my game"
        create(self.game,"empty")
        scene = self.game/"scene.world"
        scene.write_text("value.done 0\n"+scene.read_text())
        (self.game/"loft.world").write_text(scene.read_text())
        self.levels = "levels 1\nlevel scene scene.world\nlevel loft loft.world\nexit scene done loft\nlevels.complete\n"
        (self.game/"game.levels").write_text(self.levels)
        self.start = self.game/"scene.levels"
        (self.game/"loft.levels").write_text("levels 1\nlevel loft loft.world\nlevels.complete\n")
        spec = read(self.game/"auteur.json")
        spec["cases"]["other"] = dict(spec["cases"]["smoke"],stage="scene")
        (self.game/"auteur.json").write_text(json.dumps(spec))

    def test_brief(self):
        env = dict(os.environ,AUTEUR=str(ROOT/"auteur"),AUTEUR_ENGINE=str(self.game/"missing"))
        def run(*args,stdin=None):
            return json.loads(subprocess.check_output([self.game/"game",*args],text=True,
                                                      input=stdin,env=env,timeout=10))
        (self.game/"orphan.levels").write_text(self.levels)
        brief = run("inspect","--view","brief","--limit","1")
        self.assertEqual(brief["stage_starts"],{"loft":"loft.levels"})
        # The native loader binds the first world by path, not its local name.
        self.start.write_text("# Another entry\n"+self.levels.replace("scene ","start ").replace("scene.world","./scene.world"))
        second = run("inspect","--view","brief","--start","1")
        self.assertEqual(second["stage_starts"],{"scene":"scene.levels","loft":"loft.levels"})
        params = dict(name="inspect",arguments=dict(view="brief",start=1))
        request = dict(id=1,method="tools/call",params=params)
        reply = run("mcp",stdin=json.dumps(request)+"\n")
        self.assertEqual(second,json.loads(reply["result"]["content"][0]["text"]))
        self.assertNotIn("stage_starts",run("inspect"))
        self.assertNotIn("stage_starts",run("inspect","--case","smoke"))
        self.assertFalse((self.game/".auteur").exists())

    def test_bad_optional_manifest_does_not_hide_other_starts(self):
        game = Project(self.game)
        for before,after in [("levels 1","levels 2"),("levels.complete",""),("scene.world","loft.world"),
                             ("scene.world","../scene.world"),("scene.world",str(self.game/"scene.world")),
                             ("loft.world","unknown.world"),("level loft","level scene"),
                             ("done loft","done nowhere"),("exit scene","bad scene"),("exit scene","exit")]:
            with self.subTest(before=before,after=after):
                self.start.write_text(self.levels.replace(before,after))
                self.assertEqual(game.describe("brief")["stage_starts"],{"loft":"loft.levels"})
        self.start.write_bytes(b"\xff")
        (self.game/"loft.levels").unlink()
        self.assertEqual(game.describe("brief")["stage_starts"],{})

    def test_no_links(self):
        try:
            self.start.symlink_to("game.levels")
        except OSError:
            self.skipTest("Cannot make symbolic links")
        game = Project(self.game)
        self.assertEqual(game.describe("brief")["stage_starts"],{"loft":"loft.levels"})
        self.start.unlink()
        (self.game/"alias.world").symlink_to("loft.world")
        self.start.write_text(self.levels.replace("loft.world","alias.world"))
        self.assertEqual(game.describe("brief")["stage_starts"],{"loft":"loft.levels"})
