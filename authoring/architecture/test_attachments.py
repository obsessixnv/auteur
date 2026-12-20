"""Spatial bonds cross material and assembly boundaries."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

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


def opposed():
    """All 256 leaf pairs have overlapping bounds and separated triangles."""
    check = Attachment("hinges", ("wall",), .00015)
    for i in range(16):
        d = i*.001
        check.parts["wall/a"].append(((d,0,0), (2,0,0), (d,2,0)))
        check.parts["wall/b"].append(((1.2,1.2,0), (3,.95,0), (1.25+d,1.8,0)))
    return check


class DeferredAttachmentTests(unittest.TestCase):
    def test_separated_faces_resume_once_and_use_the_exact_budget(self):
        check = opposed()
        # One sweep comparison and a binary tree of 256 leaves and 255 forks.
        check.tests = MAX_COMPARISONS-512
        with patch(__package__+".attachments._touch", wraps=_touch) as touch:
            with self.assertRaisesRegex(ValueError, "2 disconnected groups"):
                check.verify({"wall"})
        self.assertEqual(check.tests, MAX_COMPARISONS)
        self.assertEqual(touch.call_count, 256)
        self.assertEqual(len({frozenset(c.args[:2]) for c in touch.call_args_list}), 256)

    def test_limit_applies_to_the_last_deferred_comparison(self):
        check = opposed()
        check.tests = MAX_COMPARISONS-511
        with self.assertRaisesRegex(ValueError, "exceeds comparison budget"):
            check.verify({"wall"})

    def test_late_contact_joins_and_a_distant_third_piece_still_fails(self):
        check = opposed()
        # The only contact is in the last tree branch of b.
        check.parts["wall/b"][-1] = ((1.4,.4,0), (5,.4,0), (3.4,1.3,0))
        report = check.verify({"wall"})
        self.assertEqual(report["groups"], 1)
        self.assertGreater(report["comparisons"], 257)
        self.assertLess(report["comparisons"], 512)
        check.parts["wall/c"] = [((-5,-.2,0), (-4.4,.3,0), (-4.4,-.2,0))]
        with self.assertRaisesRegex(ValueError, "2 disconnected groups.*wall/c"):
            check.verify({"wall"})

    def test_shared_brace_skips_the_remaining_separated_faces(self):
        check = opposed()
        check.parts["wall/c"] = [((.8,.95,0), (1.5,1.3,0), (1.5,.95,0))]
        # Three sweep pairs, the first 256 nodes, two five-node contact paths.
        check.tests = MAX_COMPARISONS-269
        with patch(__package__+".attachments._touch", wraps=_touch) as touch:
            report = check.verify({"wall"})
        self.assertEqual(report["groups"], 1)
        self.assertEqual(report["comparisons"], MAX_COMPARISONS)
        self.assertEqual(touch.call_count, 130)
