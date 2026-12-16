"""Verify native campaigns longer than a regular evidence case."""
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .delivery import build, event_difference
from .journey import LIMIT, compare_states, events, states, verify_journey
from .project import Project, ROOT, create, inventory
from .recording import parse_recording


class Journey(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.take = self.root/"full route.log"
        self.ref = self.root/"original.hashes"
        self.folder = self.root/"my game"
        self.script = self.folder/"rules/main.ts"
        create(self.folder,"empty")
        self.script.write_text('''rule("main",w=>{
  if(w.player(1).pressed("bell")) w.report("won",w.tick)
})
''')
        self.game = Project(self.folder)

    def package(self):
        out = self.root/"native game"
        build(self.game,out,"640x360",capture_output=True,timeout=120)
        return out/"windows/game.exe" if (out/"windows/game.exe").is_file() else out/"linux/game"

    def test_long_real_take(self):
        ticks = 36_001
        self.take.write_text(f"# played with a private title: {ticks} ticks\n35998 1 +bell\n")
        with self.assertRaisesRegex(ValueError,"36,000"):
            parse_recording(self.take.read_bytes())
        self.game.run("run",["--inputs",self.take,"--ticks",str(ticks),"--hashes",self.ref],
                      timeout=120,capture_output=True)
        runner = self.package()
        slot = runner.parent/"progress.save"
        slot.write_bytes(b"existing progress")
        before = inventory(self.folder),inventory(runner.parent,skip=())
        proc = subprocess.run([ROOT/"auteur","verify-journey",self.folder,runner,self.take,
                               "--expect","won","--hashes",self.ref,"--jobs","2"],
                              text=True,capture_output=True,timeout=180)
        self.assertEqual(proc.returncode,0,proc.stderr or proc.stdout)
        self.assertNotIn("private title",proc.stdout)
        report = json.loads(proc.stdout)
        self.assertTrue(report["passed"])
        self.assertEqual(report["states"],ticks+1)
        self.assertEqual(report["source_end"]["score"],35998)
        self.assertEqual(report["package_end"],report["source_end"])
        self.assertEqual(report["recorded_states_sha256"],report["states_sha256"])
        self.assertEqual(report["states_sha256"],report["package_states_sha256"])
        self.assertEqual(before,(inventory(self.folder),inventory(runner.parent,skip=())))

    def test_short_divergence_and_wrong_expectation(self):
        self.take.write_text("# played with Auteur: 8 ticks\n4 1 +bell\n")
        runner = self.package()
        result = verify_journey(self.game,runner,self.take,"lost")
        self.assertFalse(result["passed"])
        self.assertIsNone(result["first_mismatch"])
        self.assertEqual(result["source_end"]["result"],"won")
        self.script.write_text(self.script.read_text().replace('"won"','"lost"'))
        result = verify_journey(Project(self.folder),runner,self.take,"lost")
        self.assertFalse(result["passed"])
        self.assertEqual(result["first_mismatch"]["tick"],5)
        self.assertEqual(result["package_end"]["result"],"won")
        self.assertTrue(result["event_difference"])

    def test_reference_has_every_tick(self):
        valid = b"0 0000000000000000\n1 0000000000000001\n"
        self.ref.write_bytes(valid)
        mismatch,last = compare_states(self.ref,self.ref,1,valid.replace(b"1 0",b"1 a"))
        self.assertEqual(mismatch["tick"],1)
        self.assertNotEqual(mismatch["source"],mismatch["recorded"])
        self.assertEqual(last[0],last[1])
        for bad in (b"",valid[:19],valid+valid,valid.replace(b"1 0",b"2 0"),valid.upper()+b"\n",
                    valid.replace(b"1 0",b"1 ?"),valid.replace(b"\n1 ",b"\n01 ")):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                list(states(BytesIO(bad),1,"capture"))
        self.assertEqual(len(list(states(BytesIO(valid.replace(b"\n",b"\r\n")),1,"capture"))),2)

    def test_input_limits(self):
        for length,action in ((0,""),(LIMIT+1,""),(LIMIT,f"{LIMIT} 1 +bell"),(9,"-1 1 +bell")):
            with self.subTest(length=length),self.assertRaises(ValueError):
                parse_recording(f"# played with Auteur: {length} ticks\n{action}".encode(),limit=LIMIT)
        self.take.write_text("# played with Auteur: 4 ticks\n0 1 +bell\n")
        self.ref.write_text("0 0000000000000000\n")
        with self.assertRaisesRegex(ValueError,"recorded state at tick 1"):
            verify_journey(self.game,self.root/"missing",self.take,"won",hashes=self.ref)
        link = self.root/"linked"
        link.symlink_to(self.take)
        with self.assertRaisesRegex(ValueError,"regular recording"):
            verify_journey(self.game,self.root/"missing",link,"won")

    def test_events_include_sounds_and_checkpoint_order(self):
        lines = "checkpoint gate tick 2 local 2\nsound 2 rain\nexit gate tick 4 local 4\n"
        for changed in (lines.replace("rain","wind"),lines.split("\n",1)[1]):
            left,right = events(StringIO(lines)),events(StringIO(changed))
            self.assertIsNotNone(event_difference(left,right,"journey"))
