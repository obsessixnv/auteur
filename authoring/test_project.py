"""Public command tests. Run with python3 -B -m unittest authoring.test_project."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import ROOT, Project, read, write_json


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name)/"my game"
        self.run_cli("new","--template","switchback")

    def run_cli(self, action, *args, status=0, stdin=None):
        proc = subprocess.run([ROOT/"auteur", action, self.game, *args], input=stdin,
                              capture_output=True, text=True, timeout=100)
        self.assertEqual(proc.returncode, status, proc.stderr)
        return proc.stdout

    def test_extensions(self):
        self.run_cli("new","--template","switchback",status=2)
        for key in ["motion","score"]:
            self.run_cli("extend",key)
        self.run_cli("extend","score",status=2)
        self.run_cli("extend","../escape",status=2)
        def pin(key, other, number):
            path = self.game/f"extensions/{key}/extension.json"
            write_json(path,dict(read(path),requires={other:number}))
        pin("motion","score",1)
        self.assertEqual(list(Project(self.game).components),["score","motion"])
        pin("score","motion",1)
        with self.assertRaisesRegex(ValueError,"cycle"):
            Project(self.game)
        pin("score","other",1)
        with self.assertRaisesRegex(ValueError,"Missing"):
            Project(self.game)
        pin("motion","score",2)
        with self.assertRaisesRegex(ValueError,"version"):
            Project(self.game)

    def test_recover_even_with_broken_working_manifest(self):
        self.run_cli("save","initial")
        self.run_cli("save","initial",status=2)
        self.run_cli("restore","initial",self.game,status=2)
        self.run_cli("restore","initial",self.game/"child",status=2)
        (self.game/"auteur.json").write_text("broken")
        restored = self.game.parent/"backup"
        self.run_cli("restore","initial",restored)
        self.assertEqual(Project(restored).data["title"],"Switchback")
        (self.game/".auteur/versions/initial/game/play.keys").write_text("corrupt")
        self.run_cli("restore","initial",self.game.parent/"another",status=2)

    def test_live_and_mcp(self):
        self.assertIn("ok",self.run_cli("live","--stage","pines",stdin="step 5\nquit\n"))
        requests = [("initialize",{}),("tools/list",{}),("tools/call",{"name":"inspect"}),
                    ("tools/call",{"name":"check","arguments":{"case":"fail"}}),
                    ("tools/call",{"name":"compare","arguments":{"case":"win","baseline":"initial"}})]
        self.run_cli("save","initial")
        stdin = "".join(json.dumps(dict(id=i,jsonrpc="2.0",method=m,params=p))+"\n"
                        for i,(m,p) in enumerate(requests))
        replies = [json.loads(row)["result"] for row in self.run_cli("mcp",stdin=stdin).splitlines()]
        self.assertEqual(len(replies[1]["tools"]),3)
        info, check, compare = [json.loads(r["content"][0]["text"]) for r in replies[2:]]
        self.assertEqual(info,json.loads(self.run_cli("inspect")))
        self.assertTrue(check["passed"])
        self.assertEqual(check["result"],"lost")
        self.assertEqual(compare["different_states"],0)
        self.assertEqual(compare["before"]["score"],400)

    def test_edit_and_replay(self):
        self.run_cli("extend","counter")
        self.run_cli("save","initial")
        self.assertTrue(json.loads(self.run_cli("check"))["passed"])
        # A change in the clip is visible even if no state hashes change.
        sounds = sorted((self.game/"sounds").glob("*.wav"))
        sounds[0].write_bytes(sounds[1].read_bytes())
        result = json.loads(self.run_cli("compare","initial"))
        self.assertEqual(result["changed_files"],["sounds/"+sounds[0].name])
        self.assertEqual(result["different_states"],0)
        (self.game/"takes/win.log").write_text("1 1 +up\n")
        self.run_cli("compare","initial",status=2)
