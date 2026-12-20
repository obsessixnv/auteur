"""Opt-in native camera checks. Run explicitly on a renderer-equipped host."""

import json
from pathlib import Path
import tempfile
import unittest

from . import compare, read
from ..project import digest


class Pictures(unittest.TestCase):
    def test_native_visibility_and_unmet_threshold(self):
        drawing = dict(
            version=1, name="testwall", seed=30,
            materials=dict(stone=dict(slot=0, span=1.03, resolution=64)),
            assemblies=[dict(name="wall", material="stone", id=600, items=[
                dict(name="cuts", op="courses", size=[2., 1.8, .26], rows=6, columns=3,
                     wear=.8, bevel=.036, bed="stone")])],
            lights=dict(sun=[.4,.74,.29,1,.71,.46,8200], ambient=[.43,.67,1,349]),
            views=[dict(id=1, at=[0,.4,3.8], target=[0,0,0], fov=48),
                   dict(id=2, at=[0,.4,3.8], target=[0,0,7], fov=48)])
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            source = folder/"wall.json"
            source.write_text(json.dumps(drawing))
            # The unchanged sky must prevent passing a 100% sample threshold.
            out = folder/"pictures"
            result = compare(source, out, views=[1], size="640x360", minimum=1.)
            self.assertEqual(result, read(out/"comparison.json"))
            self.assertFalse(result["passed"])
            row = result["views"][0]
            self.assertGreater(row["changed"], 100)
            self.assertEqual(row["required"], row["samples"])
            for variant in ("blockout", "finished"):
                picture = out/row[variant]["image"]
                self.assertEqual(row[variant]["sha256"], digest(picture))
                self.assertGreater(row[variant]["visible_samples"]["wall"], 100)
            with self.assertRaisesRegex(ValueError, "invisible architecture"):
                compare(source, folder/"miss", views=[2], size="640x360")
            self.assertFalse((folder/"miss").exists())

            # Keep the original frame and sample map when a second
            # lens looks across the same wall in the same process.
            drawing["views"].append(dict(id=3, at=[2.5,.4,3.8], target=[0,0,0], fov=48))
            source.write_text(json.dumps(drawing))
            pair = folder/"pair"
            repeated = compare(source, pair, views=[3,1], size="640x360")
            first, second = repeated["views"]
            self.assertEqual([first["camera"]["view"], second["camera"]["view"]], ["3","1"])
            for variant in ("blockout", "finished"):
                self.assertNotEqual(first[variant]["sha256"], second[variant]["sha256"])
                self.assertEqual(first[variant]["state"], second[variant]["state"])
                self.assertEqual(row[variant]["visible_samples"], second[variant]["visible_samples"])
                self.assertEqual(row[variant]["sha256"], second[variant]["sha256"])
