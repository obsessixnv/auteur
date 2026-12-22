import json
import tempfile
import unittest
from pathlib import Path

from review import keep


class Evidence(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.orig = keep.BOOK
        keep.BOOK = self.base / "Direction"
        self.ref = self.session("prior")
        self.rule = ["lit=1", "durations", 1]

    def tearDown(self):
        keep.BOOK = self.orig
        self.temp.cleanup()

    def session(self, name, start=2, finish=7, button=3):
        path = self.base / name
        path.mkdir()
        data = []
        for i in range(10):
            data.append(
                dict(
                    tick=i,
                    read=dict(
                        lit=int(start <= i < finish),
                        phase="On" if start <= i < finish else "Off",
                        score=i,
                    ),
                    pose={"eye": {"x": 0, "y": 0, "z": 0}, "coin": {"x": i, "y": 0, "z": 0}},
                    keys=[["Q", 1, 0]] if i == button else [],
                )
            )
        for filename in keep.STANDARD:
            (path / filename).write_text("test")
        (path / "samples.jsonl").write_text("".join(json.dumps(r) + "\n" for r in data))
        keep.write(
            path / "receipt.json",
            dict(
                format=1,
                hz=60,
                steps=10,
                frames=[],
                files={f: keep.sha(path / f) for f in keep.STANDARD},
            ),
        )
        return keep.receipt(path)

    def test_refuses_edited_evidence(self):
        (self.ref[0] / "samples.jsonl").write_text("tampered")
        with self.assertRaisesRegex(ValueError, "changed"):
            keep.receipt(self.ref[0])

    def test_incomplete(self):
        for spec in (
            ["other", "max", 0],
            ["lit=5", "count", 0],
            ["phase", "order", 1],
            ["lit=1", "durations", -1],
            ["lit=1", "starts", float("nan")],
        ):
            with self.assertRaises(ValueError):
                keep.measure(keep.tracks(self.ref[2]), spec)
        with self.assertRaisesRegex(ValueError, "Extend"):
            keep.measure(keep.tracks(self.session("open", finish=10)[2]), self.rule)

    def test_same_control_and_sample_limits(self):
        with self.assertRaisesRegex(ValueError, "Controls"):
            keep.compare(self.ref, self.session("new", button=5), [self.rule])
        c, changes = keep.compare(self.ref, self.session("short", finish=6), [self.rule])
        self.assertNotIn("issue", c[0])
        self.assertEqual(changes[0][0], 6)
        c, _ = keep.compare(self.ref, self.session("bad", finish=5), [self.rule])
        self.assertIn("issue", c[0])
        self.assertEqual(c[0]["expected"], [5])

    def test_missing(self):
        take = self.session("other")
        del take[2][4]["read"]["lit"]
        c, _ = keep.compare(self.ref, take, [self.rule])
        self.assertIn("missing", c[0]["issue"])

    def test_camera_and_order(self):
        tracks = keep.tracks(self.ref[2])
        self.assertEqual(keep.measure(tracks, ["coin.distance", "range", 0.3]), [0.0, 9.0])
        self.assertEqual(keep.measure(tracks, ["phase", "order", 0]), ["Off", "On", "Off"])
        self.assertEqual(keep.measure(tracks, ["phase=On", "ends", 0]), [7])

    def test_required_media(self):
        full = dict(frames=[1, 2, 3], audio=True, depth=True)
        for missing in (dict(frames=[1, 3]), dict(audio=False), dict(depth=False)):
            with self.assertRaisesRegex(ValueError, "Missing pinned"):
                keep.require_coverage(full, full | missing)
        keep.require_coverage(full, full | dict(frames=[0, 1, 2, 3]))

    def test_explicit_revision(self):
        keep.save_pin("beacon", self.ref, "a < b", [self.rule], None)
        prior = keep.latest("beacon")[1]
        second = self.session("new", finish=5)
        with self.assertRaises(ValueError):
            keep.save_pin("beacon", second, "change", [self.rule], None)
        keep.save_pin("beacon", second, "change", [self.rule], "timing shortened")
        self.assertEqual(len(keep.revisions("beacon")), 2)
        self.assertEqual(keep.report(self.base / "report", "a < b", prior, second, [self.rule]), 1)
        self.assertIn("a &lt; b", (self.base / "report" / "index.html").read_text())
        self.assertEqual(keep.latest("beacon")[0]["intent"], "change")


if __name__ == "__main__":
    unittest.main()
