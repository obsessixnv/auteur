"""Exercise the half-millimetre grid checker with damaged evidence and real replays."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, "scenes/body")
import rack

ROOT = Path(__file__).parent
TRIAL = ROOT / "trial.txt"
ENG = Path("target/debug/eng")


class Grid(unittest.TestCase):
    def test_require_the_whole_rectangle(self):
        data = rack.read_trials(TRIAL, grid=True)
        self.assertEqual(len(data), 536)
        self.assertEqual(len(set(data.values())), 534)
        raw = TRIAL.read_text()
        start = raw.index("tandem, 20 kg, box shift -6.5 mm, floor shift +0 mm")
        end = raw.index("parcel, 5 kg, box shift -6.5 mm, floor shift +0 mm")
        substitutions = (
            ("-6.5 mm, floor shift +0 mm", "-6.5 mm, floor shift +1 mm"),
            ("-6.5 mm, floor shift +0 mm", "-6.25 mm, floor shift +0 mm"),
            ("-22.0 mm, floor shift -1 mm", "-22.0 mm, floor shift -2 mm"),
            ("0.3155", "0.3150"), ("carrier 100 arms neutral", "carrier 0 arms neutral"),
            ("load 98.68 N", "load 0.00 N"), ("advance 10.5228 m", "advance 1.5228 m"),
            ("peak shoe collision 0.0000000", "peak shoe collision 0.0000001"),
            ("peak shoe collision 0.0000000", "peak shoe collision 2.0000000"),
            ("lowest shoe corner -0.003999", "lowest shoe corner -0.030000"),
            ("4 passed; 0 failed", "3 passed; 1 failed"),
        )
        bad = [raw[:start]+raw[end:], raw[:end]+raw[start:], raw + "later failure\n",
               raw[:len(raw)//2], "".join(line for line in raw.splitlines(keepends=True)
                                         if not line.startswith("lowest shoe corner"))]
        bad.extend(raw.replace(a, b, 1) for a, b in substitutions)
        with tempfile.TemporaryDirectory(dir="target") as temp:
            path = Path(temp)/"report"
            for i, changed in enumerate(bad):
                with self.subTest(case=i):
                    self.assertNotEqual(changed, raw)
                    path.write_text(changed)
                    with self.assertRaises(ValueError):
                        rack.read_trials(path, grid=True)
            with self.assertRaises(ValueError):
                rack.read_trials(TRIAL)
            with self.assertRaises(ValueError):
                rack.read_trials(ROOT.parent/"night-4-rack"/"trial.txt", grid=True)

    def test_changing_either_coordinate_or_the_solver_is_detected(self):
        data = rack.read_trials(TRIAL, grid=True)
        half = ("tandem", "both", (-13, 0))
        pair = ("tandem", "both", (-44, -1))
        with tempfile.TemporaryDirectory(dir="target") as temp:
            root = Path(temp)
            archived = rack.archived_source(root)
            for key, alternative in ((half, ("tandem", "box", -6)), (pair, ("tandem", "box", -22))):
                good = rack.replay(ENG, key, data[key], root, source=rack.HERE)
                self.assertIn(" ".join(data[key]), good)
                for source, expected in ((rack.HERE, data[alternative]), (archived, data[key])):
                    with self.subTest(key=key, source=source):
                        with self.assertRaisesRegex(ValueError, "differs from the judged run"):
                            rack.replay(ENG, key, expected, root, source=source)


if __name__ == "__main__":
    unittest.main()
