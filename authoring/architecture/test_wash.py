"""A local wash affects vertex pigment, leaving the shared tile intact."""
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ..project import ENGINE, inventory
from ..test_architecture import drawing
from . import build
from .wash import brushes, coat


def wash(**changes):
    return {**dict(materials=["stone"], at=[-1.6, 0, 0], radii=[1., 1.8, 1.],
                   tint=[.187, .353, .148], grain=.6), **changes}


class Washes(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def test_validate(self):
        for bad in (None, {}, [wash()]*33, [None], [wash(unused=True)],
                    [wash(materials=[])], [wash(materials="stone")],
                    [wash(materials=["stone", "stone"])], [wash(materials=["sand"])],
                    [wash(at=[True, 1, 0])], [wash(radii=[0, 1, 1])],
                    [wash(tint=[1., 1.1, 0])], [wash(grain=float("nan"))],
                    [wash(strength=-.1)]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                brushes(bad, {"stone"})

    def test_centre_boundary_and_overlap(self):
        brush = wash(at=[0, 0, 0], radii=[1, 2, 3], tint=[0, .5, 1], strength=.5, grain=0)
        marks = brushes([brush, brush], {"stone"})
        points = [(0., 0., 0.), (1., 0., 0.), (0., -2., 0.), (0., 0., 3.)]
        count, data = coat(marks, "stone", [(-4, 4)]*3, points)
        self.assertEqual(count, 1)
        self.assertEqual(list(struct.iter_unpack("<3f", data)),
                         [(.25, .5625, 1.)] + [(1., 1., 1.)]*3)
        self.assertIsNone(coat(marks, "stone", [(-4, 4)]*3, points[1:]))
        self.assertIsNone(coat(marks, "copper", [(-4, 4)]*3, points))

    def test_only_the_local_corners_change(self):
        doc = drawing()
        dry, damp = self.root/"dry", self.root/"damp"
        first = build(doc, dry)
        doc["assemblies"][0]["washes"] = [wash()]
        second = build(doc, damp)
        self.assertEqual(first["probes"], second["probes"])
        self.assertEqual((dry/"scene.world").read_bytes(), (damp/"scene.world").read_bytes())
        for old in (dry/"morrow").iterdir():
            if old.name not in ("mesh_600.gltf", "mesh_600.bin"):
                self.assertEqual(old.read_bytes(), (damp/"morrow"/old.name).read_bytes())
        mesh = second["models"][0]
        self.assertGreater(mesh["painted"], 0)
        name = damp/mesh["model"]
        data = json.loads(name.read_bytes())
        raw = name.with_suffix(".bin").read_bytes()
        self.assertTrue(raw.startswith((dry/"morrow/mesh_600.bin").read_bytes()))
        attributes = data["meshes"][0]["primitives"][0]["attributes"]
        accessor = data["accessors"][attributes["COLOR_0"]]
        self.assertEqual((accessor["count"], accessor["type"], accessor["componentType"]),
                         (mesh["vertices"], "VEC3", 5126))
        offset = data["bufferViews"][accessor["bufferView"]]["byteOffset"]
        table = {}
        for i, pixel in enumerate(struct.iter_unpack("<3f", raw[offset:])):
            xyz = struct.unpack_from("<3f", raw, 32*i)
            self.assertEqual(table.setdefault(xyz, pixel), pixel)
            if xyz[0] > 0 or xyz[1] >= 1.8:
                self.assertEqual(pixel, (1., 1., 1.))
        self.assertLess(len(table), mesh["vertices"])
        for folder in (dry, damp):
            subprocess.run([ENGINE, "run", folder/"scene.world", "--ticks", "3",
                            "--hashes", folder/"trace"], check=True, capture_output=True)
        self.assertEqual((dry/"trace").read_bytes(), (damp/"trace").read_bytes())

    def test_repaint_without_rebaking_images(self):
        doc = drawing()
        del doc["probes"]
        cache = self.root/"cache"
        dry = build(doc, self.root/"dry", cache=cache)
        doc["assemblies"][0]["washes"] = [wash()]
        with patch("authoring.architecture.project.paint", side_effect=AssertionError):
            wet = build(doc, self.root/"wet", cache=cache)
            with patch("authoring.architecture.project._run_items", side_effect=AssertionError):
                self.assertEqual(wet, build(doc, self.root/"repeat", cache=cache))
        self.assertNotEqual(dry, wet)
        self.assertEqual(inventory(self.root/"wet"), inventory(self.root/"repeat"))
