"""Use the native depth winner to name an individual piece of a drawing."""

from pathlib import Path
import json
import subprocess
from tempfile import TemporaryDirectory
import unittest

from . import build, pick
from .pick import _source
from ..art_direction.buffer import COUNT, decode
from ..project import ENGINE
from ..test_architecture import drawing


class DrawingPick(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.dst = cls.root/"build"
        doc = drawing()
        cls.models = build(doc, cls.dst)["models"]
        cls.report = cls.dst/"report.json"
        cls.out = cls.root/"eye"
        subprocess.run([ENGINE, "survey", cls.dst/"scene.world", "--pictures", "0",
                        "--size", "160x91", "--step", "3", "--faces", "on", "--out", cls.out],
                       check=True, capture_output=True, timeout=30)
        cls.path = cls.out/"tick_000000.survey"
        cls.raw = cls.path.read_bytes()
        cls.s = decode(cls.raw)

    def test_feature_inside_a_combined_mesh(self):
        found = set()
        for model in self.models:
            owner = next(o for o in self.s.owners if o["id"] == str(model["id"]))
            slot = self.s.owners.index(owner)
            for i, index in enumerate(self.s.slots):
                if index != slot:
                    continue
                face = self.s.triangles[i]
                part = next(r for r in model["ranges"] if r["first"] <= face < r["first"] + r["count"])
                if part["first"] == 0 or model["material"] in found:
                    continue
                x, y = i%54*3, i//54*3
                hit = pick(self.report, self.path, x, y)
                self.assertEqual(hit["requested"], [x,y])
                self.assertEqual(hit["sampled"], [min(x+1,159), min(y+1,90)])
                self.assertEqual(hit["part"]["feature"], part["source"])
                self.assertEqual(hit["part"]["offset"], face - part["first"])
                self.assertEqual(hit["triangle"], face)
                self.assertEqual(hit["owner"], owner)
                found.add(model["material"])
        self.assertEqual(found, {"stone", "copper"})

    def test_background_partial_cell_and_limits(self):
        i = self.s.slots.index(0)
        empty = pick(self.report, self.path, i%54*3, i//54*3)
        self.assertIsNone(empty["triangle"])
        self.assertIsNone(empty["part"])
        self.assertEqual(empty["depth_m"], 0.)
        self.assertEqual(pick(self.report, self.path, 159, 90)["sampled"], [159,90])
        for x,y in [(160,90),(-1,1),(3,91),(1.2,0),(True,0)]:
            with self.assertRaises(ValueError):
                pick(self.report, self.path, x, y)

    def test_face_table_validation_and_legacy_buffer(self):
        end = len(self.raw) - len(self.s.slots)*4
        legacy = self.root/"old.survey"
        legacy.write_bytes(b"AUTVIS01"+self.raw[8:end])
        self.assertIsNone(decode(legacy.read_bytes()).triangles)
        with self.assertRaisesRegex(ValueError, "--faces on"):
            pick(self.report, legacy, 1, 1)
        for data in [self.raw[:-1], self.raw+b"0"]:
            with self.assertRaisesRegex(ValueError, "survey samples"):
                decode(data)
        for i in [self.s.slots.index(0), next(i for i,s in enumerate(self.s.slots) if s)]:
            damaged = bytearray(self.raw)
            COUNT.pack_into(damaged, end + i*4, self.s.owners[self.s.slots[i]].get("triangles", 1))
            with self.assertRaisesRegex(ValueError, "Invalid triangle"):
                decode(damaged)

    def test_changed_index_accessor_is_not_the_same_mesh(self):
        owner = next(o for o in self.s.owners if o["id"] == "600")
        path = self.dst/owner["source"]
        original = path.read_bytes()
        doc = json.loads(original)
        doc["accessors"][3]["byteOffset"] = 12
        try:
            path.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError, "ranges or geometry"):
                _source(self.report, owner, 0)
        finally:
            path.write_bytes(original)

    def test_stale_drawing_and_reduced_or_changed_models(self):
        owner = next(o for o in self.s.owners if o["id"] == "600")
        with self.assertRaisesRegex(ValueError, "unreduced"):
            _source(self.report, dict(owner, reduced=True), 0)
        with self.assertRaisesRegex(ValueError, "revision"):
            _source(self.report, dict(owner, revision="wrong"), 0)
        bad = self.dst/"wrong.json"
        for field, value, message in [("count", 0, "integer"), ("first", 1, "ranges"),
                                      ("source", "other/part", "ranges or geometry")]:
            doc = json.loads(self.report.read_text())
            model = next(m for m in doc["models"] if m["id"] == 600)
            model["ranges"][0][field] = value
            bad.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError, message):
                _source(bad, owner, 0)
        doc["models"].append(model)
        bad.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError, "exactly one"):
            _source(bad, owner, 0)
