"""Reproduce the whole game window take, including quiet tails and checkpoints."""
from argparse import Namespace
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import Project, ROOT, create, inventory, read, version
from .recording import parse_recording, window_files, window_status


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

    def test_brief_finds_the_imported_recording_on_a_later_page(self):
        from .cli import operate
        data = self.run_import()
        moved = self.root/"relocated"
        self.out.rename(moved)
        def brief():
            return operate(moved,"inspect",view="brief",limit=1)
        result = brief()
        self.assertEqual(list(result["cases"]),["smoke"])
        self.assertEqual(result["default"],"smoke")
        self.assertEqual(result["imported_case"],"visitor")
        self.assertEqual(result,json.loads(subprocess.check_output(
            [ROOT/"auteur","inspect",moved,"--view","brief","--limit","1"],text=True,timeout=10)))
        receipt = moved/".auteur/recording.json"
        original = receipt.read_bytes()
        manifest = moved/"auteur.json"
        saved = manifest.read_bytes()
        changed = read(manifest)
        changed["cases"]["visitor"]["ticks"] += 1
        manifest.write_text(json.dumps(changed))
        self.assertNotIn("imported_case",brief())
        manifest.write_bytes(saved)
        receipt.write_text(json.dumps(dict(data,case="smoke")))
        self.assertNotIn("imported_case",brief())
        receipt.write_text("invalid")
        self.assertNotIn("imported_case",brief())
        receipt.unlink()
        self.assertNotIn("imported_case",brief())
        receipt.write_bytes(original)
        self.assertEqual(brief()["imported_case"],"visitor")
        (moved/"takes/visitor.log").write_text("0 1 +left\n")
        self.assertNotIn("imported_case",brief())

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

    def test_capture_can_retry_before_play_without_losing_partial_output(self):
        # Both invocations must reach validation, including the corrected seat.
        cmd = [ROOT/"auteur","takeover",self.game,"--case","smoke","--capture",self.out]
        for seat, tick, reason in [("4","0","No keys bound"),("all","60","before the end")]:
            result = subprocess.run([*cmd,"--player",seat,"--at",tick],
                                    text=True,capture_output=True,timeout=10)
            self.assertEqual(result.returncode,2)
            self.assertIn(reason,result.stderr)
            self.assertFalse(self.out.exists())
        args = Namespace(capture=self.out,record=None,hashes=None)
        with self.assertRaisesRegex(RuntimeError,"interrupted"):
            with window_files(Project(self.game),args) as (log,_,_):
                log.write_text("partial")
                raise RuntimeError("interrupted")
        self.assertEqual(log.read_text(),"partial")

    def test_reject_invalid_live_intervals_before_play(self):
        ticks=Project(self.game).cases["smoke"]["ticks"]
        cmd=[ROOT/"auteur","takeover",self.game,"--case","smoke","--capture",self.out,
             "--player","all","--at",str(ticks-3)]
        for args in (["0"],["4"],["2","--for","1"],["1","--for","4"]):
            result=subprocess.run([*cmd,"--live-ticks",*args],text=True,capture_output=True,timeout=10)
            self.assertEqual(result.returncode,2)
            self.assertIn("3 remaining ticks",result.stderr)
            self.assertFalse(self.out.exists())
        cmd=[ROOT/"auteur","jump",self.game,self.out,"--frame","1","--live-ticks","1"]
        result=subprocess.run(cmd,text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,2)
        self.assertIn("Use --play",result.stderr)

    def test_wait_for_is_bound_to_live_play(self):
        cmd = [ROOT/"auteur","takeover",self.game,"--case","smoke","--capture",self.out,
               "--player","all","--at","0","--wait-for","1:unbound"]
        result = subprocess.run(cmd,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,2)
        self.assertIn("no binding for --wait-for",result.stderr)
        self.assertFalse(self.out.exists())
        cmd = [ROOT/"auteur","jump",self.game,self.out,"--frame","1","--wait-for","1:unbound"]
        result = subprocess.run(cmd,text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,2)
        self.assertIn("Use --play",result.stderr)

    def test_capture_preserves_failed_visit(self):
        args = Namespace(capture=self.out,record=None,hashes=None)
        with self.assertRaisesRegex(ValueError,"Source or engine changed"):
            with window_files(Project(self.game),args) as (log,hashes,output):
                log.write_bytes(self.log.read_bytes())
                hashes.write_text("0 invalid\n")
                (self.game/"PLAY.md").write_text("Updated during play")
        self.assertEqual(log.read_bytes(),self.log.read_bytes())
        self.assertTrue(hashes.exists())
        self.assertFalse((self.out/"project").exists())
        with self.assertRaises(FileExistsError):
            with window_files(Project(self.game),args):
                self.fail("Opened a window over existing evidence")
        args.capture = self.game/"recordings"
        with self.assertRaisesRegex(ValueError,"outside"):
            with window_files(Project(self.game),args):
                self.fail("Capturing into source")
        args.record = self.log
        with self.assertRaisesRegex(ValueError,"alone"):
            with window_files(Project(self.game),args):
                self.fail("Mixed output modes")

    def test_live_ending(self):
        text = "outcome lost -9\r\nlevel scene local 33\r\nok tick 33 hash 0000abcde1234567\r\n"
        self.assertEqual(window_status(text),dict(ticks=33,hash="0000abcde1234567",result="lost",score=-9))
        for bad in ["","ok tick 13 hash 00","outcome won 9\n"+text,text+"other"]:
            with self.assertRaises(ValueError):
                window_status(bad)
        args = Namespace(capture=self.out,record=None,hashes=None)
        with self.assertRaisesRegex(ValueError,"window ending"):
            with window_files(Project(self.game),args) as (log,hashes,output):
                log.write_bytes(self.log.read_bytes())
                Project(self.game).run("run",["--inputs",log,"--ticks","33","--hashes",hashes],capture_output=True)
                output.write(text.encode())
        self.assertFalse((self.out/"project").exists())

    def test_output_conflicts(self):
        from .takeover import record_args
        hashes = self.root/"hashes"
        for log,states in [(None,hashes),(hashes,hashes),(self.log,hashes),(hashes,self.log)]:
            with self.assertRaises(ValueError):
                record_args(log,states)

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
