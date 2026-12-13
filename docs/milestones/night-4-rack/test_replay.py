"""Run from the repository root after building target/debug/eng."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, "scenes/body")
import rack

TRIAL = Path(__file__).with_name("trial.txt")
ENG = Path("target/debug/eng")


class Replay(unittest.TestCase):
    def test_require_the_whole_trial(self):
        raw = TRIAL.read_text()
        start = raw.index("parcel, 5 kg, box shift +11 mm")
        end = raw.index("tandem, 20 kg, box shift +20 mm")
        missing = "".join(
            row for row in raw.splitlines(keepends=True)
            if not row.startswith(("2910 box", "first table", "other contacts", "peak motor",
                                   "pelvis ", "load ", "22 steps,", "23 steps,"))
        )
        self.assertEqual(len(raw.splitlines()) - len(missing.splitlines()), 960)
        changes = {
            "critic's missing 960 readings": missing,
            "missing case": raw[:start] + raw[end:],
            "duplicate label": raw.replace("box shift +20 mm", "box shift +11 mm", 1),
            "different start": raw.replace("1.1900 0.3330", "1.1900 0.3310", 1),
            "failed suite": raw.replace("3 passed; 0 failed", "2 passed; 1 failed"),
            "cut in half": raw[:len(raw)//2],
            "missing control": raw.replace("carrier 100 arms neutral", "carrier 0 arms neutral"),
            "no support": raw.replace("load 49.05 N", "load 0.00 N", 1),
            "short walk": raw.replace("advance 10.5385 m", "advance 1.2345 m", 1),
            "sliding": raw.replace("contact skid 0.898 m", "contact skid 9.898 m", 1),
            "early support": raw.replace("first table impulse 2423", "first table impulse 1423", 1),
            "lost foot reading": raw.replace("22 steps, carried", "0 steps, carried", 1),
            "extra result": raw + "unreported failure\n",
        }
        with tempfile.TemporaryDirectory(dir="target") as folder:
            p = Path(folder) / "trial.txt"
            for name, text in changes.items():
                with self.subTest(case=name):
                    self.assertNotEqual(raw, text)
                    p.write_text(text)
                    with self.assertRaises(ValueError):
                        rack.read_trials(p)

    def test_wrong_trajectory_or_wrong_label(self):
        data = rack.read_trials(TRIAL)
        self.assertEqual(len(data), 96)
        key = ("tandem", "box", 20)
        expected = data[key]
        with tempfile.TemporaryDirectory(dir="target") as folder:
            root = Path(folder)
            actual = rack.replay(ENG, key, expected, root)
            self.assertIn(" ".join(expected), actual)
            for wrong in (data["tandem", "box", 11], (expected[0], "0" * 16)):
                with self.subTest(case=wrong):
                    with self.assertRaisesRegex(ValueError, "differs from the judged run"):
                        rack.replay(ENG, key, wrong, root)


if __name__ == "__main__":
    unittest.main()
