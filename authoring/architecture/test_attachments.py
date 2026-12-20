"""Spatial bonds cross material and assembly boundaries."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import build
from .attachments import Attachment, MAX_COMPARISONS, _touch
from ..project import inventory


def porch():
    def block(name, x, material):
        return dict(op="block", name=name, material=material, at=[x,0,0], size=[1,1,1])

    return dict(name="porch", version=1, seed=1907,
                materials=dict(stone=dict(slot=0, span=2, resolution=16),
                               iron=dict(slot=1, span=1, resolution=16, kind="metal")),
                assemblies=[
                    dict(name="wall", material="stone", id=500, at=[3,0,-2],
                         items=[block("jamb", 0, "stone"), block("peg", 1, "iron")]),
                    dict(name="fixture", material="stone", id=1200, at=[5,0,-2],
                         items=[block("lamp", 0, "stone")]),
                    dict(name="elsewhere", material="stone", id=2000, at=[-3,0,5],
                         items=[block("statue", 0, "stone")])],
                attachments=[dict(name="hinges", assemblies=["wall","fixture"], tolerance=.00015)])


class AttachmentTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_world_offsets_material_splits_and_cached_meshes(self):
        doc = porch()
        cache = self.root/"cache"
        independent = build(doc, self.root/"direct")
        for label in ["first", "second"]:
            report = build(doc, self.root/label, cache=cache)
            self.assertEqual(independent, report)
            self.assertEqual(inventory(self.root/label), inventory(self.root/"direct"))
        self.assertEqual(len(list(cache.glob("assembly-*"))), 1)
        self.assertEqual(len(list(cache.glob("surface-*"))), 2)
        evidence, = report["attachments"]
        self.assertEqual(evidence["sources"], 3)
        self.assertEqual(evidence["groups"], 1)
        self.assertEqual(evidence["triangles"], 36)
        self.assertGreater(evidence["comparisons"], 0)

    def test_gap_smaller_than_tolerance_and_a_floating_copy(self):
        doc = porch()
        doc["assemblies"][1]["at"][0] += .00014
        build(doc, self.root/"near")
        doc["assemblies"][1]["at"][0] += .00002
        with self.assertRaisesRegex(ValueError, "2 disconnected groups.*fixture/lamp"):
            build(doc, self.root/"far")
        self.assertFalse((self.root/"far").exists())
        doc = porch()
        doc["assemblies"][1]["items"][0]["repeat"] = dict(count=2, step=[0,1.1,0])
        with self.assertRaisesRegex(ValueError, r"fixture/lamp\[1\] at"):
            build(doc, self.root/"copy")

    def test_crossings_without_common_vertices_and_separated_coplanar_faces(self):
        flat = ((0,0,0),(2,0,0),(0,2,0))
        crossing = ((.5,.5,-1),(.5,.5,1),(.5,2,1))
        corner = ((1,1,0),(2,1,0),(1,2,0))
        clear = ((1.2,1.2,0),(2,1.2,0),(1.2,2,0))
        for a,b,want in [(flat,crossing,True), (flat,corner,True), (flat,clear,False)]:
            for x,y in [(a,b),(b,a),(a,b[::-1])]:
                self.assertEqual(_touch(x, y, .00015), want)

    def test_empty_missing_or_unbounded_checks_fail_before_publication(self):
        doc = porch()
        normal, = doc["attachments"]
        for invalid in [[], ["wall","wall"], ["wall","lost"], "wall"]:
            test = deepcopy(doc)
            test["attachments"][0]["assemblies"] = invalid
            with self.assertRaises(ValueError):
                build(test, self.root/"broken")
        for rows in [[normal,normal], [normal]*17, "hinges",
                     *([dict(normal,tolerance=t)] for t in (-1, float("nan"), .011, True))]:
            with self.assertRaises(ValueError):
                build(dict(doc,attachments=rows), self.root/"broken")
        self.assertFalse((self.root/"broken").exists())

    def test_pair_limit_is_an_error(self):
        check = Attachment("hinges", ("wall",), .00015)
        triangle = ((0.,0.,0.), (1.,0.,0.), (0.,1.,0.))
        check.parts["wall/a"] = [triangle]
        check.parts["wall/b"] = [triangle]
        check.tests = MAX_COMPARISONS
        with self.assertRaisesRegex(ValueError, "exceeds comparison budget"):
            check.verify({"wall"})
