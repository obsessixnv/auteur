"""Generate from the empty template and diagnose a late lid using the public CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1] / "auteur"

# Scores are final. Peaks include the abandoned shift on the retry route.
EXPECTED = {
    # route       outcome    points  stars  blocks  burns
    "perfect":   ("won",       115,     8,      7,     0),
    "burn":      ("lost",       20,     2,      0,     2),
    "shut":      ("lost",        5,     0,      1,     0),
    "sidestep":  ("won",        80,     8,      0,     0),
    "limit":     ("won",       110,     8,      6,     1),
    "late":      ("lost",       20,     2,      0,     2),
    "retry":     ("won",       115,     8,      7,     1),
}


class Comet(unittest.TestCase):
    def test_from_empty(self):
        with tempfile.TemporaryDirectory() as work:
            game = Path(work) / "comet cafe"
            subprocess.run([sys.executable, "-B", HERE/"make.py", game], check=True, timeout=180)

            def run(action, *args):
                return json.loads(subprocess.check_output(
                    [CLI, action, game, *args], text=True, timeout=240))

            def screen(row):
                return next(r for r in row["required"] if r["tool"] == "kitchen.screen")

            data = run("batch", "--jobs", "2")
            self.assertTrue(data["passed"], data["failed"])
            rows = {r["case"]: r for r in data["reports"]}
            self.assertEqual(rows.keys(), EXPECTED.keys())
            for name, row in rows.items():
                with self.subTest(case=name):
                    peaks = row["peaks"]
                    self.assertEqual((row["result"], row["score"], peaks["stars"],
                                      peaks["blocks"], peaks["burns"]), EXPECTED[name])
                    self.assertEqual([r["passed"] for r in row["required"]], [True, True])
                    overlap, covered = screen(row)["checks"]
                    self.assertEqual(overlap["check"], {"event": "overlap", "max": 0})
                    self.assertEqual(covered["check"], {"covered": 20, "max": 0})
                    for measurement in (overlap, covered):
                        self.assertGreater(measurement["samples"], 0)
                        self.assertEqual(measurement["observed"], 0)
            self.assertEqual(rows["retry"]["events"], [
                "checkpoint opened tick 31 local 31",
                "exit scene again scene tick 271 local 0",
                "checkpoint opened tick 301 local 30",
                "won tick 1351 local 1080",
            ])

            # A visible goal can still hide its falling ingredient behind a counter.
            for body, arrivals in [(20,8),(21,7)]:
                report = run("layout","--case","perfect","--body",str(body))
                self.assertEqual(report["matched_pictures"],0)
                self.assertGreaterEqual(report["projection"]["on_screen"],90*arrivals)

            def take(name):
                return (game/f"takes/{name}.log").read_text().splitlines()[1:]

            pairs = zip(take("limit"), take("late"), strict=True)
            self.assertEqual([(a, b) for a, b in pairs if a != b], [("386 1 +lid", "387 1 +lid")])
            late = run("trace", "--case", "late", "--event", "sound:burn",
                       "--values", "stars,burns,blocks")
            self.assertEqual(late["markers"], [257, 387])
            loss = late["pictures"][1]
            self.assertIn("result", loss["controls"])
            self.assertEqual(loss["input_tick"], 386)
            self.assertEqual(loss["next_input_edits"]["lines"][0]["text"], "387 1 +lid")

            # The receipt must include the last catch immediately and persist after closing.
            for case, first, caption in (("perfect", 1081, "8 STARS   7 BLOCKS"),
                                         ("burn", 387, "2 STARS   0 BLOCKS"),
                                         ("shut", 1081, "0 STARS   1 BLOCK")):
                with self.subTest(receipt=case):
                    report = run("layout", "--case", case, "--query", "title", "--start", str(first-1))
                    live, receipt = report["intervals"]
                    self.assertIn("LEFT", live["caption"])
                    self.assertEqual((receipt["first"], receipt["last"], receipt["caption"]),
                                     (first, rows[case]["ticks"], caption))

            trial = run("sweep", "1:lid", "--case", "late", "--start", "385", "--end", "387",
                        "--duration", "1", "--goal", "won", "--jobs", "1")
            self.assertFalse(trial["original_matched"])
            self.assertEqual(trial["matches"], [386])
            winner = trial["trials"][1]
            self.assertEqual(winner["first"], 387)
            self.assertEqual(winner["result"]["hash"], rows["limit"]["hash"])
            self.assertEqual(screen(winner["result"])["checks"], screen(rows["limit"])["checks"])
            # This alternate input wins, which violates the original case's loss requirement.
            self.assertFalse(winner["result"]["passed"])

            # A wider counter and a lower result card fit their text but obscure other elements.
            source = game/"rules/main.ts"
            crowded = source.read_text().replace("box(193, 7, 276)", "box(179, 7, 304)")
            source.write_text(crowded.replace("box(114, 60, 412)", "box(114, 104, 412)"))
            check = subprocess.run([CLI, "check", game, "--case", "burn"],
                                   text=True, stdout=subprocess.PIPE, timeout=240)
            self.assertEqual(check.returncode, 1)
            row = json.loads(check.stdout)
            self.assertEqual((row["result"], row["score"]), EXPECTED["burn"][:2])
            self.assertTrue(next(r["passed"] for r in row["required"] if r["tool"] == "kitchen.burn"))
            overlap, covered = screen(row)["checks"]
            self.assertGreater(overlap["observed"], 0)
            self.assertEqual((covered["pictures"][0], covered["observed"]), (387, 94))


if __name__ == "__main__":
    unittest.main()
