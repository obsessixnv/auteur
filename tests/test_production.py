import json
import os
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core import jobs, project, start
from integrations import unreal
from integrations.unreal import provenance, scaffold
from review import board, keep, production


class Production(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = start.create(Path(tmp) / "New Game", "A movement study")
        self.enterContext(chdir(self.root))
        self.config = dict(
            min_seconds=0.1,
            actions={"jump": {"key": "SpaceBar", "event": "state=air", "within_ticks": 2}},
            required_marks=["foot"],
            max_jump_cm={"foot": 2},
            scenarios={"drill": {"AUTEUR_GAME_DUMMY": "1"}},
        )
        self.write_plan()
        self.rows = [
            dict(
                tick=t,
                keys=[["SpaceBar", 1, 0]] if t == 2 else [],
                read={"state": "floor" if t < 4 else "air"},
                pose={"foot": dict(x=t, y=0, z=5)},
                image=t,
            )
            for t in range(6)
        ]
        self.path = Path("Takes/first")
        self.path.mkdir(parents=True)
        for f in keep.STANDARD + ("mix.wav", "take.mp4"):
            (self.path / f).write_bytes(b"fixture")
        self.meta = dict(
            format=1,
            hz=60,
            steps=6,
            frames=list(range(6)),
            audio={"rate": 48000},
            builder="builder",
            runtime={"map": "test", "scalability": {"sg.ShadowQuality": "3"}},
            scenario=dict(name="normal", settings={}),
        )
        self.save()

    def write_plan(self):
        production.PLAN.write_text(json.dumps(self.config))

    def save(self):
        (self.path / "samples.jsonl").write_text("".join(json.dumps(r) + "\n" for r in self.rows))
        self.meta["files"] = {
            name: keep.sha(self.path / name) for name in keep.STANDARD + ("mix.wav", "take.mp4")
        }
        keep.write(self.path / "receipt.json", self.meta)

    def review(self, area, result="pass", by="peer", tick=4):
        production.verdict(
            SimpleNamespace(
                take=self.path, area=area, result=result, by=by, tick=tick, note="test fixture"
            )
        )

    def test_ue_host(self):
        path = self.root.parent / "Blank"
        start.create(path, "empty", lambda root: scaffold.generate(root, "Fresh"))
        self.assertTrue((path / "Source/FreshEditor.Target.cs").is_file())
        self.assertTrue((path / "Plugins/Auteur/Auteur.uplugin").is_file())
        self.assertEqual(
            json.loads((path / "Fresh.uproject").read_text())["Modules"][0]["Name"], "Fresh"
        )
        bad = self.root.parent / "Bad"
        with self.assertRaises(ValueError):
            start.create(bad, "empty", lambda root: scaffold.generate(root, "../bad"))
        self.assertFalse(bad.exists())

    def test_index_preserves_earlier_report_and_escapes_text(self):
        self.review("motion", by="</script><script>")
        page = board.build("Takes", Path("Reports/review.html"))
        html = page.read_text(encoding="utf-8")
        self.assertNotIn("</script><script>", html)
        self.assertIn("../Takes/first/take.mp4", html)
        with self.assertRaises(FileExistsError):
            board.build("Takes", page)

    def test_compare_different_setups(self):
        original = keep.receipt(self.path)
        self.meta["scenario"] = dict(name="drill", settings={})
        self.save()
        with self.assertRaisesRegex(ValueError, "Scenario"):
            keep.compare(original, keep.receipt(self.path), [])

    def test_scaffold_no_overwrite(self):
        with self.assertRaises(ValueError):
            start.create(self.root, "second")
        self.assertIn("movement study", project.context()["brief"])
        self.assertIn("AGENTS.md", Path("CLAUDE.md").read_text())

    def test_gate_requires_independent_reviews_bound_to_take_and_plan(self):
        self.assertFalse(production.gate(self.path)["ready_for_director"])
        for area in production.AREAS:
            self.review(area)
        self.assertTrue(production.gate(self.path)["ready_for_director"])
        self.review("sound", by="BUILDER")
        self.assertFalse(production.gate(self.path)["ready_for_director"])
        self.review("sound", result="fail")
        self.assertIn("sound review fail", production.gate(self.path)["issues"])
        self.config["min_seconds"] = 1
        self.write_plan()
        self.assertFalse(production.gate(self.path)["reviews"])
        self.config["min_seconds"] = 0.1
        self.write_plan()
        self.rows[4]["pose"]["foot"]["x"] = 90
        self.save()
        check = production.gate(self.path)
        self.assertFalse(check["reviews"])
        self.assertEqual(check["motion"]["foot"]["peak_tick"], 4)
        self.assertIn("exceeds", check["issues"][0])

    def test_no_phantom_action(self):
        self.assertEqual(production.coverage("Takes")["missing"], [])
        self.rows[3]["read"]["state"] = "air"
        self.rows[2]["keys"] = []
        self.save()
        self.assertEqual(production.coverage("Takes")["missing"], ["jump"])
        self.rows[2]["keys"] = [["SpaceBar", 1, 1]]
        for row in self.rows:
            row["read"]["state"] = "air"
        self.save()
        self.assertEqual(production.coverage("Takes")["missing"], ["jump"])

    def test_staged_and_legacy_excluded(self):
        self.meta["scenario"] = provenance.setup("drill")[0]
        self.save()
        self.assertEqual(production.coverage("Takes")["missing"], ["jump"])
        del self.meta["scenario"]
        self.save()
        self.assertEqual(production.coverage("Takes")["takes"]["legacy"], 1)
        self.assertFalse(production.gate(self.path)["ready_for_director"])

    def test_replay_settings(self):
        with patch.dict(os.environ, {"AUTEUR_GAME_DUMMY": "1"}):
            self.assertNotIn("AUTEUR_GAME_DUMMY", provenance.setup("normal")[1])
        self.meta.update(scenario=provenance.setup("drill")[0], rendered=True, size=[960, 540])
        with patch.object(unreal, "record") as runner:
            unreal.repeat((self.path, self.meta, self.rows), Path("other"))
            self.assertEqual(runner.call_args.args[0].scenario, "drill")
        self.config["scenarios"]["drill"] = {"AUTEUR_GAME_DUMMY": "2"}
        self.write_plan()
        with self.assertRaisesRegex(ValueError, "changed"):
            unreal.repeat((self.path, self.meta, self.rows), Path("other"))
        self.config["scenarios"]["drill"] = {"PATH": "malicious"}
        self.write_plan()
        with self.assertRaises(ValueError):
            provenance.setup("drill")

    def test_missing_media(self):
        with self.assertRaises(ValueError):
            self.review("play", tick=7)
        self.meta.pop("audio")
        self.save()
        with self.assertRaises(ValueError):
            self.review("sound")
        self.assertIn("Missing recorded mix", production.gate(self.path)["issues"])
        (self.path / "take.mp4").write_bytes(b"changed")
        self.assertTrue(production.coverage("Takes")["invalid"])

    def test_joint_window(self):
        m = production.motion(self.rows, "foot", 1, 5)
        self.assertEqual(m["horizontal_drift_cm"], 3)
        self.assertEqual(m["travel_cm"], 3)
        with self.assertRaisesRegex(ValueError, "tick 1"):
            production.motion(self.rows, "hand", 1, 5)

    @unittest.skipUnless(os.name == "posix", "POSIX lock")
    def test_exclusion(self):
        with patch.object(Path, "home", return_value=self.root):
            with jobs.lock("gpu"):
                with self.assertRaisesRegex(ValueError, "busy"):
                    with jobs.lock("gpu", 0):
                        pass
            with jobs.lock("gpu", 0):
                pass
