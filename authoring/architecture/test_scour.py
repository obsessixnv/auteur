"""An eroded stair still sits flat and uses the original collision volume."""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import build
from .test_paving import path
from ..test_architecture import indexed


class Tread(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.doc = path()
        self.lane = self.doc["assemblies"][0]["items"][0]

    def vertices(self, name):
        out = self.root/name
        build(self.doc, out)
        return indexed(out/"yard"/"mesh_100.gltf")

    def test_scour_follows_strips_and_keeps_the_rigid_deck(self):
        self.lane.update(traffic=[[-.78, -2.6, -.78, 2.6, .67]])
        base, _ = self.vertices("base")
        self.lane["scour"] = .006
        worn, _ = self.vertices("used")
        self.assertEqual((self.root/"base/navigation.ts").read_bytes(),
                         (self.root/"used/navigation.ts").read_bytes())
        self.assertEqual(len(base), len(worn))
        dips = []
        turns = []
        for a, b in zip(base, worn, strict=True):
            self.assertEqual((a[0], a[2], a[6:]), (b[0], b[2], b[6:]))
            if a[2] <= 2.26 or abs(a[0]+.78) >= .67 or a[1] < -.159:
                self.assertEqual(a[:3], b[:3])
            if a[1] > .14:
                dips.append(a[1]-b[1])
                turns.append(abs(a[5]-b[5]))
        self.assertLessEqual(max(dips), .00601)
        self.assertGreater(max(dips), .004)
        self.assertGreaterEqual(min(dips), 0.)
        self.assertGreater(max(turns), .001)

    def test_split_and_polygonal_treads_close(self):
        del self.doc["navigation"]
        self.lane.update(size=[6, .46, .05], rows=1, columns=8, fracture=1.,
                         scour=.009, bevel=.017, recess=.002, wear=1., variation=.41)
        for irregular in (False, True):
            with self.subTest(irregular=irregular):
                self.lane["irregular"] = irregular
                vertices, tri = self.vertices(str(irregular))
                sides = Counter()
                for face in tri:
                    a, b, c = (vertices[j][:3] for j in face)
                    sides.update(((a,b), (b,c), (c,a)))
                self.assertTrue(all(n == 1 and sides[b,a] == 1 for (a,b), n in sides.items()))
                self.assertGreaterEqual(min(p[1] for p in vertices), -.025001)
                self.assertLessEqual(max(p[1] for p in vertices), .025001)

    def test_explicit_zero_or_empty_traffic_has_no_shape_change(self):
        self.lane["traffic"] = []
        def mesh(tag):
            self.vertices(tag)
            return (self.root/tag/"yard"/"mesh_100.bin").read_bytes()
        original = mesh("base")
        for value in (0, .006):
            self.lane["scour"] = value
            self.assertEqual(original, mesh(str(value)))

    def test_limit_is_taken_from_one_paving_pitch(self):
        del self.doc["navigation"]
        h = .7956615174961372
        self.lane.update(size=[1.21, h, .133], rows=3, scour=.08*(h/3))
        self.vertices("limit")

    def test_limits_apply_before_blockout(self):
        del self.doc["navigation"]
        self.lane.update(size=[4, .45, .05], rows=1)
        for value in (True, -.00001, .0101, "0.001", float("nan")):
            self.lane["scour"] = value
            with self.assertRaises(ValueError):
                build(self.doc, self.root/"invalid", blockout=True)
        self.lane["scour"] = .005
        self.doc["materials"]["flags"]["kind"] = "stone"
        with self.assertRaisesRegex(ValueError, "scour needs a flagstone"):
            build(self.doc, self.root/"invalid")
