"""A policy reads the running game and writes an ordinary recording."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from .drive import drive
from .project import ROOT, Project, create, digest


POLICY = """
ACTIONS = ["slot1", "slot2"]
def policy(state):
    seen, tick = state["readings"], state["tick"]
    if seen["counter"] >= 12:
        return None if tick >= 40 else []
    held = ["forward", "steer=%d" % (7 if seen["body:2"]["position"][0] < .06 else -3)]
    if tick == 3:
        held += ["lean=-2", "trim=5", "2:grab", "slot2"]
    return held
"""


class Drive(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.game = self.root/"new vehicle"
        create(self.game, "empty")
        (self.game/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevels.complete\n")
        world = self.game/"scene.world"
        world.write_text("world.gravity 0 0 0\nvalue.counter 0\nvalue.yaw 0\nvalue.tilt 0\nvalue.grabs 0\n"
                         "value.slot 0\n2.body dynamic\n2.shape ball .2\n2.position 0 0 0\n"+world.read_text())
        (self.game/"rules/main.ts").write_text("""
            rule("test", w => {
                const p = w.player(1);
                if(p.held("forward")) {
                    w.body(2)!.push(.25,0,0);
                    w.set("counter",w.value("counter")+1);
                }
                w.set("yaw",w.value("yaw")+p.value("steer"));
                w.set("tilt",w.value("tilt")+p.value("lean")+10*p.value("trim"));
                if(w.player(2).held("grab")) w.set("grabs",w.value("grabs")+1);
                for(let i=1;i<=2;i++) if(p.pressed("slot"+i)) w.set("slot",i);
            });
        """)
        self.policy = self.root/"policy.py"
        self.policy.write_text(POLICY)
        self.project = Project(self.game)

    def write(self, text):
        self.policy.write_text(text)
        return self.policy

    def test_a_policy_authors_a_recording_that_replays_to_the_driven_states(self):
        out = self.game/"takes/route.log"
        report = drive(self.project, self.policy, 60, out, watch="counter,body:2")
        # The policy stopped by itself, 28 ticks after the twelfth push.
        self.assertEqual((report["ticks"], report["states"], report["result"]), (40, 41, "unfinished"))
        self.assertEqual(report["controls"], ["1:forward","1:lean","1:slot2","1:steer","1:trim","2:grab"])
        self.assertEqual(report["case"], dict(inputs="takes/route.log", ticks=40, expect="unfinished"))
        self.assertEqual(report["inputs"], digest(out))
        # Two valued controls ride the relative axes. A third takes its own key.
        self.assertEqual(report["restarts"], 2)
        text = out.read_text()
        self.assertRegex(text.splitlines()[0], r"^# driven by policy\.py sha256 [0-9a-f]{64} every 1$")
        self.assertIn("\n3 1 +lean=-2 +slot2 +trim=5\n3 2 +grab\n4 1 -lean -slot2 -trim\n4 2 -grab\n", text)
        self.assertIn("+steer=-3", text)

        # An ordinary replay of the published file, outside the tool.
        states = self.root/"states"
        self.project.run("run", ["--inputs",out,"--ticks","40","--hashes",states], capture_output=True, text=True)
        rows = states.read_text().splitlines()
        self.assertEqual(len(rows), 41)
        self.assertEqual(rows[-1], "40 "+report["hash"])
        self.assertEqual(sha256(states.read_bytes()).hexdigest(), report["hashes"])
        self.project.run("run", ["--inputs",out,"--ticks","40","--hashes",self.root/"again",
                                 "--trace",self.root/"trace","--details","full"], capture_output=True, text=True)
        self.assertEqual((self.root/"again").read_bytes(), states.read_bytes())
        values = dict(pair.split("=") for pair in (self.root/"trace").read_text().splitlines()[-1].split("\t")[9].split())
        self.assertEqual({k: float(values[k]) for k in ("counter","grabs","slot","tilt")},
                         dict(counter=12, grabs=1, slot=2, tilt=48))

        # The same policy gives the same bytes. A trial run writes nothing.
        again = drive(self.project, self.policy, 60, watch="counter,body:2")
        self.assertEqual((again["inputs"], again["hashes"]), (report["inputs"], report["hashes"]))
        self.assertNotIn("out", again)
        with self.assertRaisesRegex(ValueError, "Choose a new --out file"):
            drive(self.project, self.policy, 60, out)
        # Deciding less often holds each answer for the whole interval.
        coarse = drive(self.project, self.write("def policy(state):\n    return ['forward']\n"), 10, every=4)
        self.assertEqual((coarse["ticks"], coarse["decisions"], coarse["restarts"]), (10, 3, 0))

    def test_failures_name_the_tick_and_leave_no_recording(self):
        out = self.root/"bad.log"
        cases = [
            ("def policy(state):\n    return ['forward'] if state['tick'] < 2 else ['fowrard']\n", ValueError,
             r"Tick 2: no rule or key reads the action 'fowrard'\. Known actions: forward, grab, lean, steer, trim"),
            ("def policy(state):\n    return ['slot1']\n", ValueError, "add ACTIONS"),
            ("def policy(state):\n    return ['Forward=1.5']\n", ValueError, "Tick 0: 'Forward=1.5' is not ACTION"),
            ("def policy(state):\n    return ['steer=2', 'steer=3']\n", ValueError, "appears twice for player 1"),
            ("def policy(state):\n    return 'forward'\n", ValueError, "must return a list of controls"),
            ("def policy(state):\n    return [] if state['tick'] < 5 else 1/0\n", ValueError,
             r"(?s)The policy failed at tick 5\..*ZeroDivisionError"),
            ("def policy(state):\n    print('note')\n    return state['readings']['missing']\n", ValueError,
             r"(?s)The policy failed at tick 0\..*note.*KeyError"),
            ("import time\ndef policy(state):\n    time.sleep(0 if state['tick'] < 3 else 30)\n    return []\n",
             TimeoutError, r"The policy took more than 0\.5 seconds at tick 3"),
            ("def plan(state):\n    return []\n", ValueError, r"(?s)failed at tick 0\..*must define policy\(state\)"),
        ]
        for source, kind, message in cases:
            with self.subTest(source=source), self.assertRaisesRegex(kind, message):
                drive(self.project, self.write(source), 20, out, timeout=.5)
            self.assertFalse(out.exists())
        for options, message in [(dict(ticks=0), "Use 1–36000 ticks"), (dict(every=601), "Decide every 1–600 ticks"),
                                 (dict(watch="counter,counter"), "Choose 1–64 distinct values"),
                                 (dict(watch="Body:2"), "Choose 1–64 distinct values")]:
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, message):
                drive(self.project, self.write(POLICY), **dict(dict(ticks=20), **options))

    def test_the_project_command_reports_and_fails_clearly(self):
        def run(*args):
            return subprocess.run([sys.executable,"-B",ROOT/"auteur","drive",self.game,*args], capture_output=True,
                                  text=True, cwd=self.root, env=dict(os.environ, AUTEUR_ENGINE=str(self.project.engine)))
        done = run("--policy","policy.py","--ticks","60","--watch","counter,body:2","--out","take.log")
        self.assertEqual(done.returncode, 0, done.stderr)
        report = json.loads(done.stdout)
        self.assertNotIn("case", report)
        self.assertEqual((report["out"], report["inputs"]), (str(self.root/"take.log"), digest(self.root/"take.log")))
        self.assertGreater(report["ticks_per_second"], 0)
        # With no --watch the policy receives every value and no body.
        failed = run("--policy","policy.py","--ticks","60")
        self.assertEqual(failed.returncode, 2)
        self.assertEqual(failed.stdout, "")
        self.assertRegex(failed.stderr, r"(?s)^auteur: The policy failed at tick 0\..*KeyError: 'body:2'")


if __name__ == "__main__":
    unittest.main()
