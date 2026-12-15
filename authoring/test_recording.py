"""Reproduce the whole game window take, including quiet tails and checkpoints."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import Project, ROOT, create, inventory, read, version
from .recording import parse_recording


HEADER = "# played with `eng play /private/scene.world`: 33 ticks\n"


class WindowRecording(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.game = self.root/"my game"
        self.log = self.root/"take.log"
        self.out = self.root/"new game"
        create(self.game,"empty")
        self.log.write_text(HEADER+"3 1 +left # private\n8 1 -left\n")

    def run_import(self,*args,status=0):
        proc = subprocess.run([ROOT/"auteur","import-recording",self.game,self.log,self.out,
                               "--case","visitor",*args],capture_output=True,text=True,timeout=60)
        self.assertEqual(proc.returncode,status,proc.stderr)
        if status==2:
            self.assertFalse(self.out.exists())
            return proc.stderr
        return json.loads(proc.stdout)

    def test_quiet_tail_and_baseline(self):
        files = inventory(self.game)
        data = self.run_import()
        self.assertTrue(data["inferred"])
        self.assertEqual((data["matched_states"],data["replayed_states"]),(0,34))
        self.assertEqual(data.pop("project"),str(self.out))
        self.assertEqual(read(self.out/".auteur/recording.json"),data)
        old,_ = version(self.out,"base")
        self.assertEqual(old.cases["visitor"],dict(inputs="takes/visitor.log",ticks=33,expect="unfinished"))
        imported = old.local("takes/visitor.log").read_bytes()
        self.assertEqual(parse_recording(imported),(33,imported))
        self.assertNotIn(b"private",imported)
        self.assertEqual(inventory(self.game),files)
        self.assertEqual(inventory(old.root),inventory(self.out))
        self.assertIn("private",self.log.read_text())

    def test_independent_states(self):
        hashes = self.root/"run.states"
        Project(self.game).run("run",["--inputs",self.log,"--ticks","33","--hashes",hashes],capture_output=True)
        rows = hashes.read_text().splitlines()
        final = rows[-1].split()[1]
        hashes.write_text("\n".join(rows[:5]+[rows[6]]+rows[6:])+"\n")
        msg = self.run_import("--hashes",hashes,"--final-hash",final,status=2)
        self.assertIn("mismatch at tick 5",msg)
        hashes.write_text("\n".join(rows)+"\n")
        data = self.run_import("--hashes",hashes,"--final-hash",final)
        self.assertEqual(data["matched_states"],34)
        self.assertEqual(data["result"]["hash"],final)

    def test_expected_failure_is_editable(self):
        (self.game/"scene.levels").write_bytes((self.game/"game.levels").read_bytes())
        self.assertIn("final hash mismatch",self.run_import("--final-hash","0"*16,status=2))
        data = self.run_import("--stage","scene","--expect","won",status=1)
        self.assertFalse(data["passed"] or data["inferred"])
        self.assertEqual(data["result"]["result"],"unfinished")
        case = Project(self.out).cases["visitor"]
        self.assertEqual((case["stage"],case["expect"]),("scene","won"))

    def test_invalid_take(self):
        for log in ["",HEADER*2,HEADER.replace("33","0"),HEADER.replace("33","36001"),
                    HEADER+"33 1 +left",HEADER+"-2 1 +left",HEADER+"1 1 oops"]:
            self.log.write_text(log)
            self.run_import(status=2)
        self.log.write_text(HEADER)
        self.assertIn("new case",self.run_import("--case","smoke",status=2))
        self.assertIn("Unknown",self.run_import("--stage","missing",status=2))
        self.out = self.game/"inside"
        self.assertIn("outside",self.run_import(status=2))
