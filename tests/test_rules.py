import math
import unittest

from review import keep


class SightChecks(unittest.TestCase):
    def make(self, distance=35.0, missing=False):
        rows = [
            dict(tick=t, keys=[], read={"state": "rise" if 3 <= t < 9 else "free"}, pose={})
            for t in range(10)
        ]
        for t in range(3, 9):
            rows[t]["sight"] = {
                "flag": {"within": True, "gap_cm": float(t) if t != 7 else distance}
            }
        if missing:
            del rows[5]["sight"]
        return rows

    def rule(self):
        return keep.specs([["flag@state=rise", "clear", "64"]])[0]

    def test_limit_is_absolute(self):
        a, b = (None, {}, self.make()), (None, {}, self.make(60))
        result, _ = keep.compare(a, b, [self.rule()])
        self.assertNotIn("issue", result[0])
        self.assertEqual(result[0]["expected"], [35])
        self.assertEqual(result[0]["observed"], [60])

    def test_one_frame_hides_anchor(self):
        a, b = (None, {}, self.make(40)), (None, {}, self.make(72))
        result, _ = keep.compare(a, b, [self.rule()])
        self.assertEqual(result[0]["tick"], 7)
        self.assertIn("72.0 cm", result[0]["issue"])

    def test_missing_frame_does_not_pass(self):
        a, b = (None, {}, self.make()), (None, {}, self.make(missing=True))
        result, _ = keep.compare(a, b, [self.rule()])
        self.assertEqual(result[0]["tick"], 5)
        self.assertIn("--depth", result[0]["issue"])

    def test_outside_camera(self):
        rows = self.make()
        rows[6]["sight"]["flag"] = {"within": False}
        with self.assertRaisesRegex(keep.SightError, "outside"):
            keep.measure(keep.tracks(rows), self.rule())

    def test_invalid_signal(self):
        table = keep.tracks(self.make())
        for expr, limit in (
            ("bad_name", 1),
            ("flag@state", 2),
            ("flag@state=unknown", 2),
            ("flag@state=rise", -1),
            ("flag@state=rise", math.nan),
        ):
            with self.assertRaises(ValueError):
                keep.evidence(table, expr, limit)
        del table["state"][1:3]
        table["state"][0] = None
        with self.assertRaisesRegex(keep.SightError, "unknown"):
            keep.measure(table, self.rule())

    def test_missing_depth(self):
        table = keep.tracks(self.make())
        table["flag.sight.gap_cm"][7] = None
        with self.assertRaisesRegex(keep.SightError, "no solid depth"):
            keep.measure(table, self.rule())


if __name__ == "__main__":
    unittest.main()
