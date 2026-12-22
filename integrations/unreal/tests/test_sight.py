from pathlib import Path

"""Model-free tests of the camera-depth evidence format."""
import math
import struct
import tempfile
import unittest

from integrations.unreal.sight import gap, witnesses


def anchor(x=1000, y=0, z=0, sx=320, sy=180):
    return dict(x=x, y=y, z=z, projected=True, sx=sx, sy=sy)


class TestSight(unittest.TestCase):
    def setUp(self):
        self.eye = {"x": 0, "y": 0, "z": 0, "pitch": 0.0, "yaw": 0.0}
        self.size = 640, 360
        self.dims = 16, 9
        self.raw = [700.0] * 144
        self.assertEqual(len(self.raw), math.prod(self.dims))

    def test_depth_along_camera(self):
        self.eye["yaw"] = 90
        a = gap(anchor(y=1100), self.eye, self.raw, self.dims, self.size)
        self.assertEqual(a["gap_cm"], 400)
        self.eye["pitch"] = -30
        b = gap(anchor(x=0, y=400 * math.sqrt(3), z=-400), self.eye, self.raw, self.dims, self.size)
        self.assertAlmostEqual(b["gap_cm"], 100)

    def test_silhouette_has_two_readings(self):
        self.raw[8 + 4 * 16] = 90
        q = gap(anchor(), self.eye, self.raw, self.dims, self.size)
        self.assertEqual(q["center_gap_cm"], 910)
        self.assertEqual(q["gap_cm"], 300)
        self.assertEqual(q["valid"], 9)

    def test_empty_depth_is_unknown(self):
        for v in (0.0, math.nan, math.inf, -8.0):
            a = gap(anchor(), self.eye, [v] * 144, self.dims, self.size)
            self.assertTrue(a["within"])
            self.assertNotIn("gap_cm", a)
            self.assertNotIn("center_gap_cm", a)

    def test_no_edge_clamping(self):
        for x, y in [(-1, 15), (640, 15), (400, 360)]:
            v = gap(anchor(sx=x, sy=y), self.eye, self.raw, self.dims, self.size)
            self.assertEqual(v, {"within": False})
        a = gap(anchor(sx=0, sy=0), self.eye, self.raw, self.dims, self.size)
        self.assertEqual(a["area"], 4)

    def test_file_framing(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "depth.f32"
            rows = [{"tick": i, "pose": {"eye": self.eye, "mark": anchor()}} for i in range(18)]
            rows[11]["image"] = 0
            payload = struct.pack("<iii144f", 16, 9, 11, *self.raw)
            for raw in (
                payload[:-1],
                payload + b"x",
                payload[:8],
                payload[:8] + struct.pack("<i", 10) + payload[12:],
                struct.pack("<ii", 8, 18) + payload[8:],
            ):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):
                    witnesses(p, rows, [11], self.size)
            p.write_bytes(payload)
            meta = witnesses(p, rows, [11], self.size)
            self.assertEqual(meta["frames"], 1)
            self.assertEqual(rows[11]["sight"]["mark"]["gap_cm"], 300.0)
            self.assertNotIn("sight", rows[10])


if __name__ == "__main__":
    unittest.main()
