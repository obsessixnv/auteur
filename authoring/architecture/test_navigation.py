"""Bounded navigation checks including exact rigid support in the native engine."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from . import build, read
from .support import nearest, surface
from ..project import ENGINE, Project


def gallery():
    return dict(
        version=1, name="junction", seed=321, assemblies=[],
        materials=dict(stone=dict(slot=0, span=1.55, resolution=32)),
        views=[dict(id=1, at=[-3,1.71,3.5], target=[-3.49,1.24,2.28], fov=67),
               dict(id=2, at=[0,5.51,3.5], target=[0,4.2,-4], fov=55)],
        navigation=dict(
            version=1, surfaces=[
                dict(name="court", kind="floor", body=601, material="stone", tiles=[5,9],
                     start=[-5.3,0,3.5], end=[5.3,0,3.5], width=3, depth=.39),
                dict(name="run", kind="steps", body=610, material="stone", count=24, bevel=.004,
                     start=[4,0,2], end=[4,3.84,-8], width=2.5, depth=.24),
                dict(name="upper", kind="floor", body=651, material="stone", tiles=[9,4],
                     start=[5.3,3.84,-9.5], end=[-1.3,3.84,-9.5], width=3, depth=.39),
                dict(name="bridge", kind="floor", body=652, material="stone", tiles=[20,3],
                     start=[0,3.84,-8], end=[0,3.84,4.5], width=2, depth=.39),
                dict(name="ramp", kind="ramp", body=653, material="stone", tiles=[7,4],
                     start=[-1,3.84,0], end=[-6,2.84,0], width=2.3, depth=.39)
            ],
            obstacles=[dict(name="west", body=701, material="stone", yaw=-25,
                            at=[-3.493,1.24,2.28], size=[.53,2.48,.29])],
            paths=[dict(name="walk", views=[1,2], points=[
                [-3,0,3.5], [4,0,3.5], [4,0,2], [4,3.84,-8], [4,3.84,-9.5],
                [0,3.84,-9.5], [0,3.84,3.5]]),
                dict(name="link", views=[2], points=[[0,3.84,0], [-1,3.84,0], [-5.65,2.91,0]])],
            sights=[dict(name="corner", view=1, to=[-3.493,1.24,2.28], source="west")]))


class Navigation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_native_raycast_matches_exported_adapter(self):
        out = self.root/"route"
        build(gallery(), out)
        data = read(out/"navigation.json")
        self.assertEqual(len(data["surfaces"][1]["treads"]), 24)
        self.assertEqual(data["sights"][0]["hit"]["id"], 701)
        self.assertEqual(data["surfaces"][1]["bodies"], list(range(610,634)))
        self.assertTrue(all(len(s["boundary"]) == 4 for s in data["surfaces"]))
        self.assertTrue(all(p["max_error"] <= .01 and p["samples"] > 100 for p in data["paths"]))
        rules = self.root/"rules"
        rules.mkdir()
        shutil.copyfile(out/"navigation.ts", rules/"navigation.ts")
        (rules/"check.ts").write_text("""
rule("check", w => {
    const p = {x: 4, y:.16*w.tick+.16, z: 2-(w.tick+.5)*10/24}
    const result = architectureGround(p), slope = architectureSlope(p)
    const native = w.raycast({...p,y:p.y+.15},{...p,y:p.y-.15})
    if (!result || !slope || !native || Math.abs(native.point.y-result.point.y)>.0001 ||
        Math.abs(p.y-result.point.y)>.0001 || Math.abs(p.y-.08-slope.point.y)>.0001 ||
        native.id!==610+w.tick || slope.normal.y<=.55)
        throw Error("Tread mismatch at " + w.tick)
    const near = {x:0,y:0,z:3}
    if (architectureGround(near)?.point.y !== 0 ||
        architectureNearby([near]).length !== 1 ||
        architectureNearby([{...near,y:3.84}]).length !== 0 ||
        architectureGround({...near,y:1.9}) ||
        architectureGround({...near,y:3.84,x:1.001}) ||
        architectureGround({...near,y:3.84,z:4.501}) ||
        architectureObstacles.length !== 1 || architecturePaths.walk.length !== 7)
        throw Error("Bad body partition")
    const r = {x:-3.5,y:3.34,z:0}
    const hit = w.raycast({...r,y:3.6},{...r,y:3.1}), plane = architectureSlope(r)
    if (!hit || !plane || hit.id!==653 || Math.abs(hit.point.y-plane.point.y)>.0001 ||
        Math.abs(hit.normal.x-plane.normal.x)>.0001) throw Error("Ramp mismatch")
})
""", encoding="utf-8")
        proc = subprocess.run([ENGINE,"run",out/"scene.world","--rules",rules,
                               "--ticks","24","--hashes",self.root/"states"],
                              capture_output=True, timeout=30, env=Project.environment())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len((self.root/"states").read_text().splitlines()), 25)

    def test_support_ends_at_edges_and_picks_the_actor_level(self):
        surfaces = [surface(row, .32) for row in gallery()["navigation"]["surfaces"]]
        for probe, name in (((0,0,3),"court"), ((0,3.8,3),"bridge"), ((-2,3.64,0),"ramp"),
                            ((4,.15,1.999),"run")):
            self.assertEqual(nearest(surfaces, probe, .32)[0].name, name)
        for probe in ((0,1.92,3), (0,3.84,4.501), (1.001,3.84,3), (5.251,.15,1.999),
                      (4,0,-8.01), (4,3.84,2), (3,0,-4), (-2,3.68,1.151)):
            self.assertIsNone(nearest(surfaces, probe, .32), probe)

    def test_gap_smaller_than_one_station_and_off_centre_footing(self):
        source = gallery()
        nav = source["navigation"]
        # The 4 mm crack is between the 12 cm stations. A centre-only
        # sampler would also miss the thin right side of the ramp.
        nav["surfaces"][3]["start"][2] += .004
        with self.assertRaisesRegex(ValueError, "gap in support"):
            build(source, self.root/"gap")
        nav["surfaces"][3]["start"][2] -= .004
        nav["surfaces"][4]["width"] = .792
        with self.assertRaisesRegex(ValueError, "gap in support"):
            build(source, self.root/"width")
        self.assertFalse((self.root/"gap").exists())

    def test_check_rendered_facets_and_oriented_native_barrier(self):
        source = gallery()
        # A thin hanging metal beam spans the swept volume. It has no
        # collision body and need not coincide with any sample point.
        source["assemblies"] = [dict(name="hanger", id=800, material="stone", items=[
            dict(name="beam", op="block", size=[.013,.42,1.8], at=[.056,2.1,3.711])])]
        with self.assertRaisesRegex(ValueError, "blocked by hanger/beam"):
            build(source, self.root/"blocked")
        source["assemblies"].clear()
        west = source["navigation"]["obstacles"][0]
        west.update(at=[-1.6,1.1,2.65], size=[2.6,2.,.12], yaw=-44)
        with self.assertRaisesRegex(ValueError, "meets obstacle west"):
            build(source, self.root/"wall")
        self.assertFalse((self.root/"blocked").exists())

    def test_occlusion_requires_a_real_target_in_frame(self):
        source = gallery()
        source["assemblies"] = [dict(name="alcove", id=800, material="stone", items=[
            dict(name="window", op="block", at=[-3.986,.77,1.06], size=[.61,.71,.12])])]
        sight = source["navigation"]["sights"][0]
        sight.update(to=[-3.986,.77,1.06], source="alcove/window", blocked="west")
        build(source, self.root/"seen")
        hit = read(self.root/"seen"/"navigation.json")["sights"][0]
        self.assertEqual(hit["hit"]["id"], 701)
        self.assertEqual(hit["behind"]["id"], 800)
        self.assertLess(hit["hit"]["distance"], hit["behind"]["distance"])
        del sight["blocked"]
        with self.assertRaisesRegex(ValueError, "hit west"):
            build(source, self.root/"wrong")
        sight["blocked"] = "west"
        sight["source"] = "alcove/missing"
        with self.assertRaisesRegex(ValueError, "missed its witness"):
            build(source, self.root/"absent")
        source["views"][0]["target"] = [0,2,6]
        with self.assertRaisesRegex(ValueError, "outside the review frame"):
            build(source, self.root/"offscreen")

    def test_existing_box_has_to_match_the_actual_walking_surface(self):
        source = gallery()
        deck = source["navigation"]["surfaces"][0]
        deck.update(start=[0,0,5], end=[0,0,2], width=10.6, existing=True)
        del deck["tiles"]
        source["assemblies"] = [dict(name="court", id=601, material="stone", at=[0,-.195,3.5],
                                     box=[10.6,.39,3], items=[
                                         dict(op="block", size=[10.6,.39,3])])]
        build(source, self.root/"matching")
        source["assemblies"][0]["box"][2] += .11
        with self.assertRaisesRegex(ValueError, "matching existing"):
            build(source, self.root/"size")
        source["assemblies"][0]["box"][2] = 3
        source["assemblies"][0]["items"][0]["at"] = [0,-.014,0]
        with self.assertRaisesRegex(ValueError, "differs by"):
            build(source, self.root/"datum")

    def test_reject_unsafe_pitch_unknown_view_and_overlapping_body_ranges(self):
        for key, update, error in (
                (1, dict(end=[4,6.,-1.63]), "pitch normal"),
                (1, dict(end=[4,9.,-8]), "expected a number"),
                (4, dict(end=[-1.1,2.84,0]), "upward normal"),
                (4, dict(body=622), "duplicate navigation body"),
                (4, dict(tilt=6), "unknown tilt")):
            source = gallery()
            source["navigation"]["surfaces"][key].update(update)
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, error):
                build(source, self.root/"bad")
        source = gallery()
        source["navigation"]["paths"][0]["views"] = [98]
        with self.assertRaisesRegex(ValueError, "valid navigation views"):
            build(source, self.root/"bad")

    def test_connections_require_a_shared_level_and_named_landmarks_resolve(self):
        source = gallery()
        nav = source["navigation"]
        nav["connected"] = True
        nav["landmarks"] = {"post": dict(to=[-3.493,1.24,2.28], source="west")}
        nav["sights"][0] = dict(name="corner", view=1, landmark="post")
        # A crossing in plan on its own does not authorize a transfer.
        walk = nav["paths"][0]["points"]
        walk.insert(1, [0,0,3.5])
        with self.assertRaisesRegex(ValueError, "disconnected paths"):
            build(source, self.root/"stacked")
        walk.insert(-1, [0,3.84,0])
        build(source, self.root/"joined")
        data = read(self.root/"joined"/"navigation.json")
        self.assertEqual(len(data["junctions"]), 1)
        join = data["junctions"][0]
        self.assertEqual(join["point"], [0,3.84,0])
        self.assertEqual(join["links"], [dict(path="walk", index=7), dict(path="link", index=0)])
        self.assertEqual(data["sights"][0]["hit"]["id"], 701)
        nav["sights"][0]["landmark"] = "pole"
        with self.assertRaisesRegex(ValueError, "unknown landmark"):
            build(source, self.root/"typo")

    def test_headroom_is_measured_above_the_tread(self):
        source = gallery()
        # At this station the smooth slope is 2 cm off the ground. The
        # actor's foot on the real first tread is a full 16 cm above it.
        source["assemblies"] = [dict(name="hanger", id=800, material="stone", items=[
            dict(name="lip", op="block", size=[1.71,.04,.019], at=[4,2.25,1.948])])]
        with self.assertRaisesRegex(ValueError, "blocked by hanger/lip"):
            build(source, self.root/"too_low")
        source["assemblies"][0]["items"][0]["at"][1] = 2.4
        build(source, self.root/"clear")
        flight = read(self.root/"clear"/"navigation.json")["paths"][0]["legs"][2]
        self.assertAlmostEqual(flight["raised_by"], .16, places=5)
        self.assertGreaterEqual(min(flight["support_intervals"]), 24)

    def test_ramp_headroom_includes_the_downhill_side_of_the_cap(self):
        source = gallery()
        # At x=-3.5 the ramp is 3.34 m high. A lip 4 mm above the
        # crown of a stationary actor still clips a head coming downhill.
        source["assemblies"] = [dict(name="hanger", id=800, material="stone", items=[
            dict(name="lip", op="block", size=[.012,.02,.8], at=[-3.5,5.504,0])])]
        with self.assertRaisesRegex(ValueError, "blocked by hanger/lip"):
            build(source, self.root/"grazing")
        source["assemblies"][0]["items"][0]["at"][1] += .02
        build(source, self.root/"clear")

    def test_top_facet_wins_over_the_hidden_support_datum(self):
        source = gallery()
        deck = source["navigation"]["surfaces"][0]
        deck.update(start=[0,0,5], end=[0,0,2], width=10.6, existing=True)
        del deck["tiles"]
        source["assemblies"] = [dict(name="court", id=601, material="stone", at=[0,-.195,3.5],
                                     box=[10.6,.39,3], items=[
                                         dict(op="block", size=[10.6,.39,3]),
                                         dict(name="raised", op="block", size=[1.11,.031,1.1],
                                              at=[0,.21,0])])]
        with self.assertRaisesRegex(ValueError, "court/raised differs by"):
            build(source, self.root/"raised")
