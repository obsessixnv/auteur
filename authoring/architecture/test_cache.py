"""A warm build is indistinguishable from an independent one."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import build, project
from .materials import png
from ..project import inventory
from ..test_architecture import drawing


class ArchitecturalCache(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.cache = self.root/"assets"
        self.doc = drawing()
        self.rays = self.doc.pop("probes")

    def bake(self, name, cached=True, **options):
        dest = self.root/name
        report = build(self.doc, dest, cache=self.cache if cached else None, root=self.root, **options)
        return report, inventory(dest)

    def test_equal_and_reused(self):
        first = self.bake("plain", False)
        self.assertEqual(self.bake("write"), first)
        with patch("authoring.architecture.project._run_items", side_effect=AssertionError), \
             patch("authoring.architecture.project.paint", side_effect=AssertionError):
            self.assertEqual(self.bake("read", jobs=2), first)
        (self.root/"read/morrow/stone_height.png").write_bytes(b"edited")
        self.assertEqual(self.bake("second"), first)

    def test_paint_queue_starts_large_tiles_and_preserves_reports(self):
        from concurrent.futures import Future
        from unittest.mock import Mock

        self.doc["materials"]["stone"]["resolution"] = 64
        self.doc["materials"]["walk"] = dict(slot=3, kind="flagstone", span=2.8, resolution=64)
        self.doc["assemblies"][1]["items"][0]["material"] = "walk"
        reference = self.bake("serial", False)
        self.assertEqual(self.bake("parallel", False, jobs=2), reference)
        seen = []

        def observe(fn, *args):
            fn(*args)
            key = args[1]
            task = Mock(spec=Future)
            task.result.side_effect = lambda: seen.append(key)
            return task

        with patch.object(project, "ProcessPoolExecutor") as start:
            pool = start.return_value.__enter__.return_value
            pool.submit.side_effect = observe
            self.assertEqual(self.bake("queue", jobs=2), reference)
            self.assertEqual([call.args[2] for call in pool.submit.call_args_list],
                             ["walk", "stone", "copper"])
            self.assertEqual(seen, ["copper", "stone", "walk"])
            pool.submit.reset_mock()
            self.assertEqual(self.bake("warm", jobs=2), reference)
            pool.submit.assert_not_called()

    def test_changed_assembly_and_budgets(self):
        first = self.bake("before")
        self.doc["assemblies"][1]["items"][0]["rows"] = 4
        revised = self.bake("after")
        self.assertNotEqual(first, revised)
        self.assertEqual(revised, self.bake("clean",False))
        self.assertEqual(len(list(self.cache.glob("assembly-*"))),3)
        self.assertEqual(len(list(self.cache.glob("surface-*"))),2)
        self.doc["budget"] = revised[0]["triangles"]-1
        with self.assertRaisesRegex(ValueError, "exceeds drawing budget"):
            self.bake("tight")
        self.assertFalse((self.root/"tight").exists())
        self.doc.pop("budget")
        self.doc["views"][0]["id"] = revised[0]["models"][0]["id"]
        with self.assertRaisesRegex(ValueError, "overlapping stable ID"):
            self.bake("duplicate")

    def test_paint_and_geometry_have_separate_generator_inputs(self):
        # Simulate edits to the source files seen by the cache. Neither
        # the drawing nor the code actually producing the bytes changes.
        original = Path.read_bytes
        expected = self.bake("baseline")
        for module, meshes, surfaces in [
                ("shapes", True, False), ("project", True, False), ("wash", True, False),
                ("deposits", False, True), ("glazing_atlas", False, True),
                ("paving", True, True), ("space", True, True), ("heartwood", False, False),
                ("materials", True, True), ("compare", False, False),
                ("__init__", False, False), ("scour", True, False)]:
            def changed(path):
                data = original(path)
                return data+b"\n" if path.name == module+".py" else data
            with self.subTest(module=module), patch.object(Path, "read_bytes", changed), \
                    patch("authoring.architecture.project._run_items", wraps=project._run_items) as run, \
                    patch("authoring.architecture.project.paint", wraps=project.paint) as paint:
                self.assertEqual(self.bake(module), expected)
                self.assertEqual(run.called, meshes)
                self.assertEqual(paint.called, surfaces)

    def test_repaint_only_heartwood_after_editing_the_grain(self):
        self.doc["materials"]["stone"]["kind"] = "heartwood"
        cold = self.bake("fresh")
        original = Path.read_bytes

        def revision(path):
            return original(path) + (b"\n" if path.name == "heartwood.py" else b"")

        with patch.object(Path, "read_bytes", revision), \
                patch("authoring.architecture.project._run_items", side_effect=AssertionError), \
                patch("authoring.architecture.project.paint", wraps=project.paint) as paint:
            self.assertEqual(self.bake("revised"), cold)
            self.assertEqual([call.args[1] for call in paint.call_args_list], ["stone"])
            self.assertEqual(self.bake("again"), cold)
            self.assertEqual(paint.call_count, 1)

    def test_sources_and_probes(self):
        self.bake("first")
        self.doc["definitions"]["pier"][0]["rows"] = 5
        self.assertEqual(self.bake("definition"),self.bake("independent",False))
        self.doc["materials"]["stone"]["base"] = "726459"
        self.assertEqual(self.bake("red",resolution=16),self.bake("plain",False,resolution=16))
        self.assertEqual(self.bake("rough",blockout=True),self.bake("clay",False,blockout=True))
        self.doc["probes"] = self.rays
        self.doc["probes"][0]["expect"] = "hit"
        with self.assertRaises(ValueError):
            self.bake("occluded")

    def test_substitute_in_original_slot(self):
        self.doc["assemblies"][0]["finishes"] = {"stone":"copper"}
        expected = self.bake("plain", False)
        self.assertEqual(self.bake("first"), expected)
        self.assertEqual(self.bake("again"), expected)

    def test_only_the_assemblies_using_a_name_rebuild(self):
        # Trace through a nested definition. A finish used as a bed or
        # through a substitution counts, even when no item names it directly.
        doc = self.doc
        doc["definitions"]["frame"] = [dict(items=[dict(use="pier")])]
        doc["assemblies"][0]["items"][0]["use"] = "frame"
        self.bake("base")
        doc["materials"]["oak"] = dict(slot=3, span=2.1, resolution=32, kind="timber")
        doc["definitions"]["rosette"] = [dict(op="block", size=(1, 1, 1))]
        with patch("authoring.architecture.project._run_items", side_effect=AssertionError):
            same = self.bake("larger")
        self.assertEqual(same, self.bake("same",False))

        def compare(name, extra=1):
            before = len(list(self.cache.glob("assembly-*")))
            result = self.bake(name)
            self.assertEqual(len(list(self.cache.glob("assembly-*"))), before+extra)
            self.assertEqual(result, self.bake(name+"-cold",False))

        doc["definitions"]["pier"][0]["rows"] = 5
        compare("taller")
        doc["materials"]["copper"]["span"] = 1.15
        compare("larger-tiles")
        doc["assemblies"][1]["items"][0]["bed"] = "oak"
        compare("bed")
        doc["assemblies"][0]["finishes"] = {"copper": "oak"}
        compare("swap")
        doc["materials"]["oak"]["span"] = 1.2
        compare("new-oak",2)
        del doc["materials"]["oak"]
        with self.assertRaisesRegex(ValueError, "finish|material"):
            self.bake("missing-oak")

    def test_order_and_recursive_definitions(self):
        self.bake("before")
        table = self.doc["materials"]
        self.doc["materials"] = dict(reversed(list(table.items())))
        after = self.bake("after")
        self.assertEqual(after, self.bake("plain",False))
        self.assertEqual(len(list(self.cache.glob("assembly-*"))),3)
        self.doc["definitions"]["pier"] = [dict(use="pier")]
        with self.assertRaisesRegex(ValueError, "recursive definition"):
            self.bake("recursive")

    def test_corruption_and_supplied_maps(self):
        expected = self.bake("start")
        for record in self.cache.iterdir():
            data = record.read_bytes()
            record.write_bytes(data[:-1]+bytes([data[-1]^1]))
        self.assertEqual(self.bake("repair"),expected)
        self.assertEqual(self.bake("again"),expected)

        maps = {key:f"{key}.png" for key in ["base","normal","finish"]}
        self.doc["materials"]["copper"] = dict(slot=2,span=.7,kind="maps",resolution=32,maps=maps)
        for file in maps.values():
            (self.root/file).write_bytes(png(32,32,bytes(3*32*32)))
        initial = self.bake("external")
        (self.root/"base.png").write_bytes(png(32,32,bytes([7])*(3*32*32)))
        self.assertNotEqual(initial,self.bake("painted"))
        (self.root/"base.png").unlink()
        with self.assertRaises(OSError):
            self.bake("missing")
        with self.assertRaisesRegex(ValueError,"outside"):
            build(self.doc,self.root/"project",cache=self.root/"project/cache")
