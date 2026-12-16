"""Public physics limits must survive decisions based on the game's own score."""
from pathlib import Path
import json
import subprocess
import tempfile
import unittest

from .project import ROOT, Project, read, write_json
from .evidence import pair, replay


class Physics(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)/"yard"
        self.cli("new", "--template", "empty")
        self.path = self.root/"auteur.json"
        self.data = read(self.path)
        self.case = self.data["cases"]["smoke"]
        self.case.update(ticks=6, expect="won")
        (self.root/"rules/main.ts").write_text('rule("main", w => { if (w.tick === 2) w.report("won", 17); });\n')
        write_json(self.path, self.data)

    def cli(self, cmd, *args, status=0):
        proc = subprocess.run([ROOT/"auteur", cmd, self.root, *args], text=True,
                              capture_output=True, timeout=40)
        self.assertEqual(proc.returncode, status, proc.stderr+proc.stdout[:450])
        return proc.stdout

    def test_motion_can_reject_a_win_without_changing_the_replay(self):
        path = self.root/"scene.world"
        path.write_text("""2.body dynamic
2.shape ball .2
2.position 0 2 0
2.velocity 3 0 4
2.angular_velocity 0 6 8
3.body static
3.shape ball .2
3.position 0 0 0
4.joint distance 2 3
4.anchor1 0 -.5 0
4.anchor2 0 .25 0
4.limits .5 1
""" + path.read_text())
        def run():
            return replay(Project(self.root), "smoke", self.root.parent, layout=True)
        plain, states, _ = run()
        self.assertTrue(plain["passed"])
        self.assertNotIn("physics", plain)
        self.case["physics"] = dict(speed=4, spin=9, anchor_error=.24)
        write_json(self.path, self.data)
        checked, observed, _ = run()
        self.assertEqual(states, observed)
        self.assertEqual(checked["result"], "won")
        self.assertFalse(checked["passed"])
        report = json.loads(self.cli("batch",status=1))["reports"][0]
        self.assertEqual(checked["physics"],report["physics"])
        for name, value, subject in [("speed",5,2),("spin",10,2),("anchor_error",.25,4)]:
            row = report["physics"][name]
            self.assertEqual(row["samples"], 7)
            self.assertEqual(row["first_failure"],dict(subject=subject, tick=0, local=0,
                                                       level="scene", value=value))
        trace = json.loads(self.cli("trace","--case","smoke","--event","physics:anchor_error",
                                    "--radius","1","--limit","1"))
        self.assertEqual(trace["markers"], [0])
        self.assertEqual([r["picture"] for r in trace["pictures"]], [0,1])
        self.assertEqual(trace["pictures"][0]["physics"]["anchor_error"],
                         dict(subject=4, value=.25, exceeded=True, limit=.24, samples=1, unit="m"))
        context = trace["pictures"][0]["motion_context"]
        self.assertEqual(context["source_key"], "joint:scene:4")
        self.assertEqual(context["definitions"], [dict(file="scene.world",line=9,kind="distance")])
        self.assertEqual([body["id"] for body in context["bodies"]], [2,3])
        self.assertEqual(context["bodies"][0]["pose"]["position"], [0,2,0])
        self.assertIsNone(context["bodies"][1]["pose"])
        self.assertNotIn("motion_context",trace["pictures"][1])
        both = json.loads(self.cli("trace","--case","smoke","--event","physics:anchor_error",
                                  "--body","3","--limit","1"))
        self.assertEqual(both["pictures"][0]["motion_context"],context)
        self.assertEqual(both["body_hint"]["moment"],dict(case="smoke",at=0,query="3"))
        out=self.root.parent/"motion.html"
        self.cli("studio",out,"--view","colliders","--case","smoke","--at","0","--radius","1")
        data=json.loads(out.read_text().split('id="data">',1)[1].split('</script>',1)[0])
        self.assertTrue(data["preview"]["colliders_only"])
        self.assertEqual(data["preview"]["meshes"],[])
        self.assertEqual(data["replay"]["joints"],{"4":["2","3"]})
        self.assertEqual(data["replay"]["limits"],self.case["physics"])
        for row,frame in zip(trace["pictures"],data["replay"]["frames"],strict=True):
            self.assertEqual(frame["physics"],row["physics"])
            self.assertEqual(frame["hash"],row["hash"])
        self.case["physics"] = {name: row["peak"]["value"] for name,row in report["physics"].items()}
        write_json(self.path, self.data)
        self.assertTrue(json.loads(self.cli("check"))["passed"])
        self.assertEqual(json.loads(self.cli("trace","--case","smoke","--event","physics:spin"))["markers"],[])
        self.data["cases"]["other"] = {k:v for k,v in self.case.items() if k != "physics"}
        write_json(self.path, self.data)
        game = Project(self.root)
        brief = json.loads(self.cli("inspect", "--view", "brief"))
        self.assertEqual(brief["cases"]["smoke"]["physics"], self.case["physics"])
        comparison = pair(game, game, "other", other_case="smoke")
        self.assertIsNone(comparison["first"])
        self.assertNotIn("physics", comparison["before"])
        self.assertTrue(comparison["after"]["physics"]["spin"]["passed"])

    def test_crossings_distinguish_retries_and_repeated_breaches(self):
        from .physics import crossing
        previous = None
        found = []
        for tick,(local,spin) in enumerate([(0,3),(1,5),(2,6),(3,4),(4,7),(0,8),(1,8)]):
            row=dict(level="dock", local=local, physics=f"1:2:0 1:2:{spin} 0:0:0")
            if crossing(row,previous,"spin",dict(spin=4)):
                found.append(tick)
            previous=row
        self.assertEqual(found,[1,4,5])
        with self.assertRaisesRegex(ValueError,"physics limit"):
            crossing(row,previous,"anchor_error",dict(spin=4))

    def test_removed_physics_case_cannot_drop_out_of_a_baseline_batch(self):
        self.data["cases"]["guarded"] = dict(self.case,physics=dict(speed=10))
        write_json(self.path,self.data)
        self.cli("save","with-motion")
        del self.data["cases"]["guarded"]
        write_json(self.path,self.data)
        from .trials import batch
        with self.assertRaisesRegex(ValueError,"Required baseline case guarded"):
            batch(Project(self.root),baseline="with-motion")

    def test_no_samples_and_bad_budgets(self):
        self.case["physics"] = dict(anchor_error=0, speed=0)
        write_json(self.path, self.data)
        row = json.loads(self.cli("check",status=1))["physics"]["anchor_error"]
        self.assertEqual(row["samples"], 0)
        self.assertIsNone(row["peak"])
        self.assertFalse(row["passed"])
        for invalid in [[], {}, None, {"angular": 1}, {"speed": -1}, {"spin": True},
                        {"speed": "12"}, {"anchor_error": float("inf")}]:
            self.case["physics"] = invalid
            write_json(self.path, self.data)
            with self.assertRaisesRegex(ValueError, "physics"):
                Project(self.root)
