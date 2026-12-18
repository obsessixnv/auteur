"""Finished paving must keep the original rigid supports and coherent channels."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
from statistics import mean
import tempfile
import unittest

from authoring.test_architecture import indexed, pixels
from . import Material, bake, build, read
from .paving import GRID, passages, use_at


def path():
    return dict(
        version=1, name="yard", seed=148,
        materials=dict(flags=dict(slot=0, kind="flagstone", span=3.56, depth=.0078, wet=.78,
                                  resolution=64, relief=True)),
        assemblies=[dict(id=100, name="court", at=[0, -.16, 0], material="flags", box=[4, .32, 5],
                         items=[dict(name="lane", op="courses", size=[4, 5, .32], rotate=[-90, 0, 0],
                                     rows=6, columns=4, wear=.81, joint=.009, bevel=.012,
                                     recess=.001, bed="flags", flush=True)])],
        views=[dict(id=1, at=[0, 1.3, 1.7], target=[0, 0, -1.7], fov=44)],
        navigation=dict(version=1, surfaces=[
            dict(name="court", body=100, kind="floor", material="flags", start=[0, 0, 2.5],
                 end=[0, 0, -2.5], width=4, depth=.32, existing=True),
            dict(name="deck", body=500, kind="floor", material="flags", start=[0, 0, -2.5],
                 end=[0, 0, -5.7], width=4, depth=.32, tiles=[4, 4], bevel=.012)],
            paths=[dict(name="walk", points=[[0, 0, 2], [0, 0, -5]], views=[1])]))


class Paving(unittest.TestCase):
    def test_usage_and_finish(self):
        lanes = passages([[0, -3, 0, 3, 1.5], [1., 1., 1., 1., .8]], 4, 6)
        self.assertEqual(use_at(0, 0, lanes), 1.)
        self.assertEqual(use_at(1, 1, lanes), 1.)
        self.assertEqual(use_at(2, 2, lanes), 0.)
        n = 128
        dry = Material(0, 3.56, kind="flagstone", resolution=n, depth=.0078, wear=.8, relief=True)
        a = bake(dry, 904)
        b = bake(replace(dry, wet=.92), 904)
        dry_height = pixels(a["height"], 1)
        wet_height = pixels(b["height"], 1)
        # A puddle can raise a low spot up to the waterline. The shoulders
        # and crowns above it retain their dry relief.
        rises = [y-x for x, y in zip(dry_height, wet_height)]
        self.assertGreater(max(rises), 5)
        self.assertEqual(min(rises), 0)
        self.assertGreater(rises.count(0), len(rises)//2)
        self.assertNotEqual(a["normal"], b["normal"])
        finish = pixels(b["finish"])
        self.assertEqual(finish[::3], bytes(255-v for v in wet_height))
        self.assertFalse(any(finish[2::3]))
        dry_rough = pixels(a["finish"])[1::3]
        wet_rough = finish[1::3]
        self.assertGreater(mean(dry_rough)-mean(wet_rough), 20)
        pitch = n//GRID

        def centre(y):
            return [wet_rough[i] for i in range(y*pitch*n, (y+1)*pitch*n)
                    if .2 < i%pitch/pitch < .8 and .2 < (i//n)%pitch/pitch < .8]

        self.assertGreater(mean(centre(0)), mean(centre(3))+8)
        self.assertGreater(mean(wet_rough[::pitch]), mean(centre(3))+70)
        self.assertEqual(b, bake(replace(dry, wet=.92), 904))

    def test_closed_stones_and_unchanged_support(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            drawing = path()
            first = build(drawing, folder/"first")
            build(drawing, folder/"simple", blockout=True)
            drawing["assemblies"][0]["items"][0]["traffic"] = []
            build(drawing, folder/"quiet")
            self.assertEqual([m["id"] for m in first["models"]], [100, 500])
            self.assertEqual(first["triangles"], (27+18)*96+24)
            for name in ("simple", "quiet"):
                self.assertEqual((folder/"first/navigation.ts").read_bytes(),
                                 (folder/name/"navigation.ts").read_bytes())
            proof = read(folder/"first/navigation.json")
            self.assertLess(proof["paths"][0]["max_error"], .01)

            def geometry(name):
                return indexed(folder/name/"yard/mesh_100.gltf")

            vertices, triangles = geometry("first")
            quiet, _ = geometry("quiet")
            # Usage redistributes finish only. Vertex indexing can split UVs.
            self.assertEqual({v[:6] for v in vertices}, {v[:6] for v in quiet})
            self.assertNotEqual({v for v in vertices}, {v for v in quiet})
            edges = Counter()
            for tri in triangles:
                a, b, c = (vertices[i][:3] for i in tri)
                edges.update([(a, b), (b, c), (c, a)])
            self.assertTrue(all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()))

    def test_fractured_rims_meet_the_bed_and_keep_their_own_chart(self):
        drawing = path()
        del drawing["navigation"]
        drawing["assemblies"][0]["items"][0].update(
            rows=2, columns=3, omit=[[0, 0], [1, 2]], variation=.45, wear=1)
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)/"yard"
            report = build(drawing, folder)
            self.assertEqual(report["triangles"], (3+4-2)*96+12)
            vertices, triangles = indexed(folder/"yard/mesh_100.gltf")
            # Bed top in the local frame. An exposed vertical face can turn
            # into a dotted line when its projected height is subpixel.
            bed = .16-.001-.012*.54
            for v in vertices:
                if v[1] > bed+.00001:
                    self.assertGreater(v[4], .96)
                    self.assertLessEqual(v[1], .160001)
            for tri in triangles:
                if max(vertices[k][1] for k in tri) <= bed+.00001:
                    continue
                for axis in (6, 7):
                    values = [GRID*vertices[k][axis] for k in tri]
                    self.assertEqual(len({int(t) for t in values}), 1)
                    self.assertTrue(all(.022 < t%1 < .978 for t in values))

    def test_packed_channels_and_existing_stone(self):
        flags = Material(0, 3.56, kind="flagstone", resolution=64)
        maps = bake(flags, 904)
        self.assertNotIn("occlusion", maps)
        self.assertLess(min(pixels(maps["finish"])[::3]), 255)
        self.assertNotEqual(maps["base"], bake(flags, 905)["base"])
        drawing = path()
        drawing["assemblies"][0]["items"][0]["traffic"] = []
        drawing["materials"]["flags"]["kind"] = "stone"
        with tempfile.TemporaryDirectory() as work:
            with self.assertRaisesRegex(ValueError, "traffic needs a flagstone"):
                build(drawing, Path(work)/"invalid")

    def test_bad_traffic_and_pitch(self):
        for lines in ([[0, 0, 1, 1]], [[0, 0, 1, 1, 0]], [[0, 0, 1, 1, .1]]*65):
            with self.assertRaises(ValueError):
                passages(lines, 4, 6)
        with tempfile.TemporaryDirectory() as work:
            drawing = path()
            drawing["assemblies"][0]["items"][0].update(columns=60, joint=.003)
            with self.assertRaisesRegex(ValueError, "pitch"):
                build(drawing, Path(work)/"invalid")
