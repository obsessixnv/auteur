import tempfile
import unittest
from pathlib import Path

from integrations.unreal.observation import capture, compile_keys, tape, trace


class Observation(unittest.TestCase):
    def sample(self, tmp, lines):
        p = Path(tmp) / "trace.tsv"
        p.write_text("\n".join(lines) + "\n")
        return trace(p, 3, range(1, 3), [(1, "SpaceBar", True), (2, "SpaceBar", False)])

    def rows(self):
        return [
            "step\t0\t0.016666668",
            "pose\t0\teye\t5.0\t6.0\t7.0\t0\t0\t0\t0\t-1\t-1",
            "read\t0\tstate\tactive",
            "key\t1\tSpaceBar\t1\t1",
            "step\t1\t0.016666668",
            "image\t1\t0\t1280\t720",
            "key\t2\tSpaceBar\t0\t1",
            "step\t2\t0.016666668",
            "read\t2\ttotal\t2",
            "image\t2\t1\t1280\t720",
            "end\t3\t2\t0",
        ]

    def test_exact(self):
        with tempfile.TemporaryDirectory() as d:
            rows, dims = self.sample(d, self.rows())
            self.assertEqual(dims, (1280, 720))
            self.assertEqual(rows[1]["keys"], [["SpaceBar", 1, 1]])
            self.assertEqual(rows[0]["read"], dict(state="active"))
            self.assertEqual(rows[-1]["read"], dict(total=2.0))
            self.assertEqual(rows[0]["pose"]["eye"]["x"], 5.0)

    def test_incomplete(self):
        lines = self.rows()
        with tempfile.TemporaryDirectory() as d:
            for i in [0, 3, 4, 5, 6, 7, 9, 10]:
                with self.assertRaises(ValueError):
                    self.sample(d, lines[:i] + lines[i + 1 :])

    def test_malformed(self):
        for old, new in (
            ("1280", "640"),
            ("0.016666668", "0.1"),
            ("total\t2", "total\tnan"),
            ("SpaceBar", "A"),
            ("state\tactive", "state\tNaN"),
            ("end\t3\t2\t0", "end\t3\t2\t1"),
        ):
            lines = "\n".join(self.rows()).replace(old, new, 1).splitlines()
            with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
                self.sample(d, lines)

    def test_inputs(self):
        self.assertEqual(
            compile_keys("0 +w\t+a # comment\n3 -a space\n6 -w", 9),
            [
                (0, "W", True),
                (0, "A", True),
                (3, "A", False),
                (3, "SpaceBar", True),
                (4, "SpaceBar", False),
                (6, "W", False),
            ],
        )
        for string in (
            "0 -w",
            "11 +w",
            "0 -w +w",
            "0 ++w",
            "1 j\n2 +j",
            "0 unknown",
            "1",
            "1 +a\n2 +a",
            "9 w",
        ):
            with self.assertRaises(ValueError):
                compile_keys(string, 10)
        self.assertEqual(tape("0 w", 3, capture("1:3", 3)), "3 1 3 1\n0 W +\n1 W -\n")

    def test_limit(self):
        self.assertEqual(len(capture(None, 300)), 0)
        self.assertEqual(len(capture("0:3600", 3600)), 3600)
        with self.assertRaises(ValueError):
            capture("0:3601", 3601)
        self.assertEqual(len(capture("0:1800:2", 2000)), 900)
        for text in ("1:3:0", "3:0", "7", "1:3:-3", "-1:60", "1:2001"):
            with self.assertRaises(ValueError):
                capture(text, 2000)


if __name__ == "__main__":
    unittest.main()
