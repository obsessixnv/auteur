"""Source checks and a native replay. Run the separate check module for pictures."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from . import attach, check
from .. import architecture
from ..project import ENGINE

HOST = """# Keep this mention of world.complete in a comment
1.position 2 -.5 4 # floor
1.body static
1.shape box 6 1 4
1.rotation 0 0 0 -1
value.open 0
world.horizon previous.png 180 .8 0
world.complete
"""
ROOT = """30.body static
30.position -1 2 -3
30.shape ball .01
30.collision off
30.model pier.gltf
30.relief .005
"""
PART = """31.model lamp.gltf
31.position .25 .5 2
31.mount 30
31.colour 1 .5 .25
31.emission 1 .5 2 mask
"""
SKY = "world.horizon skyline/sea.png 360 .6 0\n"


class Scenery(unittest.TestCase):
    def test_fragment_order_sky_and_source_files(self):
        source = SKY+PART+ROOT+"30.rotation 0 0 0 1\n"
        with TemporaryDirectory() as work:
            world = Path(work)/"scene.world"
            part = Path(work)/"art.fragment"
            world.write_text(HOST)
            part.write_text(source)
            kept = attach(world, part, parent=1)
            self.assertEqual(kept, attach(HOST, source, parent=1))
            changed = attach(world, source, parent=1, replace_horizon=True)
            self.assertEqual(world.read_text(), HOST)
            self.assertEqual(part.read_text(), source)
        self.assertTrue(kept.startswith(HOST.removesuffix("world.complete\n")))
        self.assertNotIn(SKY, kept)
        self.assertEqual(changed.count("world.horizon"), 1)
        self.assertNotIn("previous.png", changed)
        self.assertIn(SKY, changed)
        for result in (kept, changed):
            self.assertIn("31.position -2.75 3 -5\n", result)
            self.assertIn("30.position -3 2.5 -7\n", result)
            self.assertIn("31.colour 1 .5 .25\n", result)
            self.assertIn("31.emission 1 .5 2 mask\n", result)
            self.assertIn("30.relief .005\n", result)
            self.assertEqual(result.count(".mount 1\n"), 2)
            self.assertEqual(result.count(".shape "), 1)
            self.assertTrue(result.endswith("world.complete\n"))

    def test_multiple_roots_and_default_origins(self):
        host = "0.body static\n0.shape ball 1\nworld.complete"
        second = ROOT.replace("30.", "55.").replace("55.position -1 2 -3\n", "")
        out = attach(host, ROOT + second + "56.mount 55\n56.model other.gltf\n", parent=0)
        self.assertIn("30.position -1 2 -3\n", out)
        self.assertIn("55.position 0 0 0\n", out)
        self.assertIn("56.position 0 0 0\n", out)
        self.assertEqual(out.count(".mount 0\n"), 3)

    def test_duplicate_ids_include_other_kinds_and_numeric_aliases(self):
        out = attach(HOST, ROOT, parent=1)
        for host, fragment, reason in [
                (out, ROOT, "30 is already"),
                ("+031.view 51\n"+HOST, PART+ROOT, "31 is already"),
                (HOST, ROOT+"0030.model new.gltf\n", "repeats 30.model"),
                (HOST, ROOT+"30.mount 30\n", "30.mount"),
                (HOST, ROOT+PART+PART, "repeats 31.model"),
                ("001.position 1 2 3\n"+HOST, ROOT, "repeats 1.position"),
                (SKY+HOST, ROOT, "repeats world.horizon"),
                (HOST, SKY+SKY+ROOT, "repeats world.horizon")]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                attach(host, fragment, parent=1)

    def test_parent_and_world_validation(self):
        for host in (HOST.replace("static", "dynamic"), HOST.replace("0 0 0 -1", "0 1 0 0"),
                     HOST+"# unfinished\n", HOST+"world.complete\n", HOST[:-10],
                     HOST.replace("2 -.5 4", "0 0"), "1.driven .1\n"+HOST):
            with self.subTest(host=host), self.assertRaises(ValueError):
                attach(host, ROOT, parent=1)
        for parent in (8, -1, True, 1., "1", 2**64):
            with self.subTest(parent=parent), self.assertRaises(ValueError):
                attach(HOST, ROOT, parent=parent)
        with self.assertRaisesRegex(ValueError, "boolean"):
            attach(HOST, ROOT, parent=1, replace_horizon=1)
        with self.assertRaisesRegex(ValueError, "world.horizon"):
            attach(HOST, ROOT, parent=1, replace_horizon=True)
        with self.assertRaisesRegex(ValueError, "closer parent"):
            attach(HOST.replace("2 -.5 4", "1e10 0 0"), ROOT, parent=1)

    def test_never_strip_gameplay_or_unsupported_fields(self):
        for fragment in ("", SKY, PART, ROOT.replace("static", "dynamic"),
                         ROOT.replace("off", "on"), ROOT.replace("30.collision off\n", ""),
                         ROOT.replace("ball .01", "fit"),
                         ROOT.replace("ball .01", "ball .01 rot 0 1 0 0"),
                         ROOT.replace("30.model pier.gltf\n", ""), ROOT.replace("-1 2 -3", "0 nan 1"),
                         ROOT.replace("-1 2 -3", "0 1e99 1"), ROOT+PART.replace("mount 30", "mount 1"),
                         ROOT+PART+"32.mount 31\n32.model hook.gltf\n"):
            with self.subTest(fragment=fragment), self.assertRaises(ValueError):
                attach(HOST, fragment, parent=1)
        for field in ("30.rotation 0 0 1 0", "30.velocity 1 0 0", "30.roughness .3",
                      "30.load 1", "31.slide y open", "31.rotate x open", "31.show open",
                      "31.span 30 1 1 1", "31.fade open", "31.opacity open", "31.collision off",
                      "value.light 0", "sound.pier tune.wav", "world.sun 1 1 1 1 1 1 8000",
                      "world.complete", "broken"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                attach(HOST, ROOT+PART+field, parent=1)

    def test_native_architecture_replay_and_solid_rejection(self):
        with TemporaryDirectory() as work:
            folder = Path(work)/"stage"
            report = check.fixture(folder)
            self.assertEqual([model["id"] for model in report["models"]], [400, 416])
            fragment = folder/"arcade.fragment"
            mounted = attach(check.HOST, fragment, parent=2)
            self.assertEqual(mounted.count(".body "), check.HOST.count(".body "))
            self.assertEqual(mounted.count(".mount 2"), 2)
            baseline = check.replay(folder, "before", check.HOST)
            self.assertEqual(baseline, check.replay(folder, "mounted", mounted))
            added = check.replay(folder, "bodies", fragment.read_text()+check.HOST)
            self.assertNotEqual(baseline[0], added[0])

            # A horizontal ray crosses the right pier. A vertical one hits the floor inside it.
            for origin, target, result in [("2.2,1,1", "2.2,1,-4", " miss"),
                                           ("2.2,1,-2.5", "2.2,-1,-2.5", " hit 2 1 ")]:
                answers = [subprocess.check_output(
                    [ENGINE, "raycast", folder/file, "--origin", origin, "--target", target],
                    text=True, timeout=30) for file in ("before.world", "mounted.world")]
                self.assertEqual(*answers)
                self.assertIn(result, answers[0])

            solid = dict(version=1, seed=3, name="solid", materials=dict(
                stone=dict(slot=0, span=1.5, resolution=16)), assemblies=[
                dict(name="wall", material="stone", id=400, box=[1, 2, .5],
                     items=[dict(op="block", size=[1, 2, .5])])])
            architecture.build(solid, folder/"collision")
            with self.assertRaisesRegex(ValueError, "400.collision off"):
                attach(check.HOST, folder/"collision"/"solid.fragment", parent=2)
