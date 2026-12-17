"""Exercise authored gates, district entries and the controls needed by both journeys."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class Campaign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.root = Path(scratch.name) / "keep"
        cls.make(cls.root)
        cls.areas = cls.read_areas(cls.root)

    @staticmethod
    def make(root, *args):
        subprocess.run(
            [sys.executable, "-B", HERE / "make.py", root, "--measure", *args],
            stdout=subprocess.DEVNULL, check=True,
        )

    @staticmethod
    def read_areas(root):
        first = (root / "rules/main.ts").read_text().splitlines()[0]
        return json.loads(first.split("=", 1)[1].removesuffix(";"))

    def test_six_districts_share_only_campaign_values(self):
        plan = (self.root / "game.levels").read_text().splitlines()
        districts = [r.split()[1] for r in plan if r.startswith("level ")]
        self.assertEqual(districts, ["road", "ward", "nave", "flood", "stair", "summit"])
        self.assertEqual(len(self.areas), len(districts))
        for district, successor in zip(districts, districts[1:]):
            self.assertIn(f"exit {district} next {successor}", plan)
        for district in districts:
            self.assertIn(f"checkpoint {district} stamp", plan)
        self.assertIn("carry bells", plan)
        for local in ("read", "bits", "lock", "lamp", "stamp", "next", "stage"):
            self.assertNotIn(f"carry {local}", plan)

    def test_simulation_checks_only_request_evidence_in_the_fixture(self):
        declarations = {row.split()[0] for row in (self.root / "scene.world").read_text().splitlines() if row}
        tools = json.loads((self.root / "extensions/road/extension.json").read_text())["tools"]
        required = {check.get("value") for check in tools["crossroads"]["checks"]}
        self.assertTrue({"read", "kills", "bells", "open0", "prompt", "z", "deaths"} <= required)
        for case, spec in tools.items():
            for check in spec["checks"]:
                for key in ("value", "on_increase"):
                    if key in check:
                        self.assertIn("value." + check[key], declarations, case)
                self.assertFalse(check.get("event", "").startswith("sound:"), case)

    def test_parry_windows_and_guard_conditions(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "duel"
            self.make(root, "--chapter", "road")
            with (root / "rules/main.ts").open("a") as rules:
                rules.write("\n" + (HERE / "check_duel.ts").read_text())
            output = subprocess.check_output(
                [HERE.parents[1] / "auteur", "check", root, "--case", "reply"], text=True
            )
            self.assertTrue(json.loads(output)["passed"])

    def test_every_gate_can_be_opened_and_bells_have_keepers(self):
        bells = 0
        for district in self.areas:
            with self.subTest(district=district["name"]):
                chosen = 0
                locks = set()
                keepers = {e["watch"] for e in district["enemies"] if e["watch"]}
                for item in district["memories"]:
                    if item["kind"] == "bell":
                        self.assertIn(item["watch"], keepers)
                        self.assertGreater(item["seal"], 0)
                        bells += 1
                    if item["seal"]:
                        self.assertEqual(item["seal"].bit_count(), 1)
                        self.assertNotIn(item["seal"], locks)
                        locks.add(item["seal"])
                # Find the closure, so cyclic prerequisites cannot pass.
                for _ in range(len(locks)):
                    for item in district["memories"]:
                        if not item["requires"] & ~chosen:
                            chosen |= item["seal"]
                self.assertEqual(chosen, sum(locks))
                for door in district["doors"]:
                    self.assertGreater(door["need"], 0)
                    self.assertFalse(door["need"] & ~chosen)
        self.assertEqual(bells, 10)

    def test_summit_fixture_preserves_its_campaign_index(self):
        fixture = self.root.parent / "summit"
        self.make(fixture, "--chapter", "summit")
        self.assertEqual(self.read_areas(fixture)[5], self.areas[5])
        scene = (fixture / "scene.world").read_text().splitlines()
        for row in ("value.stage 5", "value.started 1", "value.film 2"):
            self.assertIn(row, scene)
        self.assertEqual([e["kind"] for e in self.areas[5]["enemies"]], ["cantor"])

    def test_only_real_steps_have_a_tread_count(self):
        flights = []
        for area in self.areas:
            for floor in area["ground"]:
                self.assertIn(len(floor), (6, 7))
                if len(floor) == 7:
                    self.assertGreater(floor[4], floor[5])
                    flights.append(floor[6])
        self.assertEqual(flights, [35, 42, 33])

    def test_recordings_use_bound_actions_and_choose_different_endings(self):
        keys = (self.root / "play.keys").read_text().splitlines()
        actions = {r.split()[1] for r in keys}
        for name, choice in (("return", "+use"), ("keep", "+heal")):
            rows = (HERE / "journeys" / (name + ".log")).read_text().splitlines()
            duration = int(rows[0].split()[-2])
            self.assertTrue(15 * 3600 <= duration <= 30 * 3600)
            last = -1
            for row in rows[1:]:
                tick, who, *events = row.split()
                self.assertTrue(last < int(tick) < duration)
                self.assertEqual(who, "1")
                self.assertTrue(all(e[1:] in actions for e in events))
                last = int(tick)
            self.assertIn(choice, rows[-2].split())


if __name__ == "__main__":
    unittest.main()
