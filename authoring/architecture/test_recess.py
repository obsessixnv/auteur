"""Crevices are measured on the entire local assembly, independently of paint slots."""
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
from .mesh import Batch
from .wash import Recess, brushes, coat
from .test_wash import wash


def rule(**changes):
    return {**dict(materials=["stone"], radius=.17, tint=[.13, .22, .37], samples=32), **changes}


class Recesses(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def test_validate(self):
        for bad in (None, {}, rule(radius=.001), rule(samples=0), rule(tint=[1., 1., 2.]),
                    rule(radius=float("nan")), rule(samples=32.0), rule(samples=257),
                    rule(materials=["copper"]), rule(materials="stone"), rule(sun=1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Recess.read(bad, {"stone"})

    def test_trim_in_a_different_batch_shelters_stone_and_preserves_washes(self):
        points = [(0., 0., 0.), (2., 0., 0.), (0., 0., -2.)]
        corners = [(0., 1., 0.)]*3
        uv = [(0., 0.), (1., 0.), (0., 1.)]
        ground, lid = Batch(31, "stone"), Batch(47, "copper")
        ground.append(points, corners, uv, "step")
        lid.append([(-.4,.01,.4),(.4,.01,.4),(0.,.01,-.4)], corners, uv, "lip")
        recess = Recess.read(rule(), {"stone", "copper"})
        flat = recess.measure([(ground, None)], 1)
        self.assertEqual(list(flat[31][1]), [0., 0., 0.])
        shade = recess.measure([(lid, None), (ground, None)], 2)
        self.assertEqual(list(shade), [31])
        self.assertGreater(shade[31][1][0], .8)
        self.assertEqual(list(shade[31][1][1:]), [0., 0.])
        bounds = [(-3., 3.)]*3
        painted = brushes([wash(at=[0, 0, 0], grain=0., tint=[.5, 1., 1.])], {"stone"})
        _, fresh = coat([], "stone", bounds, ground.vertices, shade[31])
        count, old = coat(painted, "stone", bounds, ground.vertices, shade[31])
        self.assertEqual(count, 1)
        self.assertEqual(fresh[4:], old[4:])
        self.assertEqual(struct.unpack_from("<f", fresh)[0], struct.unpack_from("<f", old)[0]*2)

    def test_native_assembly_keeps_geometry_rules_and_maps(self):
        doc = drawing()
        dry = self.root/"dry"
        old = build(doc, dry)
        doc["assemblies"][0]["recess"] = rule()
        damp = self.root/"damp"
        new = build(doc, damp)
        self.assertEqual(new["probes"], old["probes"])
        self.assertEqual((dry/"scene.world").read_bytes(), (damp/"scene.world").read_bytes())
        for base, model in zip(old["models"], new["models"], strict=True):
            for key in ("material", "ranges", "id", "model", "triangles", "vertices", "bounds"):
                self.assertEqual(base[key], model[key])
            if model["id"] != 600:
                self.assertEqual(model, base)
                continue
            self.assertGreater(model["recessed"], 0)
            self.assertEqual(model["painted"], model["recessed"])
            mesh = Path(model["model"])
            binary = mesh.with_suffix(".bin")
            self.assertTrue((damp/binary).read_bytes().startswith((dry/binary).read_bytes()))
            gltf = json.loads((damp/mesh).read_bytes())
            self.assertIn("COLOR_0", gltf["meshes"][0]["primitives"][0]["attributes"])
        for src in (dry/"morrow").glob("*.png"):
            self.assertEqual(src.read_bytes(), (damp/"morrow"/src.name).read_bytes())
        second = self.root/"threaded"
        self.assertEqual(new, build(doc, second, jobs=3))
        self.assertEqual(inventory(damp), inventory(second))
        for folder in (dry, damp):
            subprocess.run([ENGINE, "run", folder/"scene.world", "--ticks", "3",
                            "--hashes", folder/"trace"], check=True, capture_output=True)
        self.assertEqual((dry/"trace").read_bytes(), (damp/"trace").read_bytes())

    def test_cache_matches_the_binary_and_rebakes_after_a_rule_change(self):
        doc = drawing()
        del doc["probes"]
        cache = self.root/"cache"
        doc["assemblies"][0]["recess"] = rule()
        first = build(doc, self.root/"first", cache=cache)
        with patch.object(Recess, "measure", side_effect=AssertionError):
            self.assertEqual(first, build(doc, self.root/"repeat", cache=cache))
            with patch.object(Recess, "version", return_value="different"), self.assertRaises(AssertionError):
                build(doc, self.root/"miss", cache=cache)
        self.assertFalse((self.root/"miss").exists())
        doc["assemblies"][0]["recess"]["radius"] = .045
        with patch("authoring.architecture.project.paint", side_effect=AssertionError):
            other = build(doc, self.root/"other", cache=cache)
        self.assertNotEqual(first["models"][0]["source_key"], other["models"][0]["source_key"])

    def test_failed_or_corrupt_measurement_does_not_publish(self):
        doc = drawing()
        doc["assemblies"][0]["recess"] = rule()

        def run(args, **kw):
            if fault == "failure":
                return subprocess.CompletedProcess(args, 1, stderr=b"missing ray budget")
            data = Path(args[2]).read_bytes()
            count = struct.unpack_from("<I", data, 16)[0]
            raw = struct.pack("<8sI", b"AUTRV001", count)+struct.pack("<f", float("nan"))*count
            Path(args[-1]).write_bytes(raw if fault == "nan" else raw[:-4])
            return subprocess.CompletedProcess(args, 0)

        for fault in ("failure", "short", "nan"):
            with self.subTest(fault=fault), patch("subprocess.run", side_effect=run):
                with self.assertRaisesRegex(ValueError, "recess"):
                    build(doc, self.root/"unpublished")
                self.assertFalse((self.root/"unpublished").exists())
