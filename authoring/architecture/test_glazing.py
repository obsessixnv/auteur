"""Stained glass shares one cartoon across the physical cut and all PBR maps."""
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from json import dumps, loads
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from authoring.test_architecture import indexed, pixels
from . import Material, bake, build, read
from .glazing import Cartoon, pieces, validate
from .glazing_atlas import draw


def lantern():
    c = Cartoon((100, 100), (.125, .125, .75, .75),
                [(0, 0), (100, 0), (100, 100), (0, 100)], "2d43d0")
    c.fill("c81747", [(-80, -80), (50, -80), (50, 180), (-80, 180)])
    c.stroke("f0da68", 5, [(5, 10), (34, 20)])
    c.stroke("090919", 4, [(1, 21), (10, 28), (23, 33)], raised=True)
    c.score((50, -12), (50, 110), 9)
    c.score((-23, 50), (100, 50), 8)
    return c.data


def window():
    return dict(
        version=1, name="school", seed=479,
        materials=dict(old=dict(slot=0, span=1.), sunrise=dict(
            slot=8, kind="stained", panes=dict(east=lantern()), emission=[1.1, 1, .9],
            resolution=64, span=2., depth=.003, roughness=.21)),
        assemblies=[dict(name="arch", id=500, material="old", at=[0, 0, -2],
                         finishes={"old": "sunrise"}, box=[1.8, 1.8, .03],
                         items=[dict(name="opening", op="glazing", pane="east",
                                     height=1.8, width=1.8, came=.007, depth=.016)])])


class Glazing(unittest.TestCase):
    def test_scoring_and_local_cuts(self):
        pane = lantern()
        self.assertEqual(len(pieces(pane)), 4)
        pane["paths"][-1]["points"][1] = (48, 50)
        self.assertEqual(len(pieces(pane)), 2)
        pane["paths"][-1]["points"][1] = (50, 50)
        self.assertEqual(len(pieces(pane)), 3)
        pane["paths"][-1]["points"] = [(50, 0), (100, 100)]
        cut = pieces(pane)
        self.assertEqual(sorted(len(face) for face in cut), [3, 3, 4])
        area = sum((p[0]+face[i-1][0])*(p[1]-face[i-1][1])*.5
                   for face in cut for i, p in enumerate(face))
        self.assertAlmostEqual(area, 10_000)

    def test_closed_glass_crown_and_solder(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            drawing = loads(dumps(window()))
            report = build(drawing, folder/"full")
            simple = build(drawing, folder/"block", blockout=True)
            self.assertEqual(simple["triangles"], 14)
            # Four rectangular solids, four strips, one soldered joint.
            self.assertEqual(report["triangles"], 4*14+4*6+7)
            self.assertEqual([(m["id"], m["material"]) for m in report["models"]],
                             [(500, "sunrise")])
            fragment = (folder/"full/school.fragment").read_text()
            self.assertEqual(fragment, (folder/"block/school.fragment").read_text())
            self.assertIn("500.shape box 1.8 1.8 0.03\n", fragment)
            self.assertIn("500.emission 1.1 1 0.9\n", fragment)
            model = folder/"full"/report["models"][0]["model"]
            self.assertEqual(read(model)["images"][0]["uri"], "sunrise_base.png")
            vertices, triangles = indexed(model)
            for v in vertices:
                self.assertTrue(.125 <= v[6] <= .875 and .125 <= v[7] <= .875)
            edges = Counter()
            for tri in triangles[:4*14]:
                a, b, c = (vertices[i][:3] for i in tri)
                edges.update([(a, b), (b, c), (c, a)])
            self.assertTrue(all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()))
            self.assertLess(min(v[2] for v in vertices), -.0079)
            peak = max(vertices, key=lambda v: v[2])
            self.assertAlmostEqual(peak[6], .5)
            self.assertAlmostEqual(peak[7], .5)
            self.assertGreater(peak[2], .016)
            for tri in triangles[4*14:]:
                self.assertTrue(all(vertices[i][5] > 0 for i in tri))

    def test_palette_clipping_and_finish(self):
        panes = dict(a=lantern())
        colour, metal = draw(panes, 128)
        self.assertEqual(len(colour), 3*128**2)
        self.assertEqual(colour[0:3*128*16], bytes(3*128*16))
        self.assertFalse(any(metal[0:128*16]))
        self.assertEqual(colour[3*(128*86+40):3*(128*86+40)+3].hex(), "c81747")
        self.assertEqual(colour[3*(128*86+80):3*(128*86+80)+3].hex(), "2d43d0")
        self.assertEqual(metal[128*86+64], 255)
        self.assertEqual(metal[128*86+40], 0)
        stock = Material(1, 1.2, kind="stained", resolution=128, panes=panes,
                         roughness=.21, depth=.006)
        images = bake(stock, 41)
        self.assertEqual(images, bake(stock, 41))
        self.assertNotEqual(images["base"], bake(stock, 42)["base"])
        finish = pixels(images["finish"])
        self.assertEqual(finish[2::3], bytes(round(222*v/255) for v in metal))
        self.assertLess(min(finish[::3]), 255)
        self.assertGreater(finish[3*(128*86+64)+1], finish[3*(128*86+40)+1])
        self.assertGreater(len(set(pixels(images["normal"])[::3])), 25)
        relief = bake(replace(stock, relief=True), 41)
        self.assertEqual(images["base"], relief["base"])
        self.assertEqual(finish[::3], pixels(relief["occlusion"])[::3])
        self.assertEqual(pixels(relief["finish"])[::3],
                         bytes(255-v for v in pixels(relief["height"], 1)))

    def test_lead_width_follows_the_chart_in_both_axes(self):
        # A square drawing packed into a 256 × 64 box. Each stroke is
        # one eighth of the pane in drawing units, like the raised lead.
        c = Cartoon((64, 64), (0, 0, 1, .25),
                    [(0, 0), (64, 0), (64, 64), (0, 64)], "ffffff")
        c.score((32, 0), (32, 64), 8)
        c.score((0, 32), (64, 32), 8)
        _, lead = draw(dict(light=c.data), 256)
        self.assertEqual(sum(m > 127 for m in lead[8*256:9*256]), 32)
        self.assertEqual(sum(m > 127 for m in lead[8::256]), 8)
        self.assertFalse(any(lead[64*256:]))
        c.data["box"] = (0, 0, 1, .01)
        with self.assertRaisesRegex(ValueError, "light has no atlas pixels"):
            draw(dict(light=c.data), 16)

    def test_local_finish_keeps_other_assemblies_and_slots(self):
        doc = window()
        doc["materials"]["old"]["resolution"] = 32
        doc["assemblies"].append(dict(name="plain", id=800, material="old",
                                      items=[dict(op="block", size=[1, 1, .05])]))
        with TemporaryDirectory() as work:
            dest = Path(work)/"district"
            report = build(doc, dest)
            self.assertEqual([(m["id"], m["material"]) for m in report["models"]],
                             [(500, "sunrise"), (800, "old")])
            self.assertEqual(read(dest/"school/mesh_800.gltf")["images"][0]["uri"],
                             "old_base.png")
            self.assertNotIn("800.emission", (dest/"school.fragment").read_text())

    def test_chapel_sight_reaches_the_bell_in_both_passes(self):
        from scenes.architecture.glaze import illuminated

        # Exercise the actual chapel, its frame and the authored sight
        # without spending the full district's bake on a single ray.
        original = read(Path(__file__).resolve().parents[2]/"scenes/architecture/district.json")
        doc = illuminated(original)
        passage = next(a for a in doc["assemblies"] if a["name"] == "passage")
        passage["items"] = [p for p in passage["items"] if p["name"] in ("chapel", "lights")]
        sight = next(s for s in doc.pop("navigation")["sights"] if s["name"] == "chapel")
        eye = next(v["at"] for v in doc["views"] if v["id"] == sight["view"])
        doc.pop("sky")
        doc.update(assemblies=[passage], lamps=[], budget=20000, probes=[{
            "name": "bell", "from": eye, "to": sight["to"], "expect": "hit",
            "source": sight["source"], "distance": [7.08, 7.11]}])
        with TemporaryDirectory() as work:
            for blockout in (True, False):
                report = build(doc, Path(work)/str(blockout), blockout=blockout, resolution=64)
                hit = report["probes"][0]["hit"]
                self.assertEqual(hit["source"], "passage/lights/toll/glass")
                self.assertEqual(hit["material"], "stained")

    def test_reject_ambiguous_cartoon(self):
        p = lantern()
        for bad in (dict(), dict(bad=None), dict(a=p, b=p), {"../rose": p}):
            with self.assertRaises(ValueError):
                validate(bad)
        for override in (dict(outline=p["outline"][::-1]),
                         dict(outline=[(0, 0), (100, 0), (27, 21), (0, 100)]),
                         dict(box=[.5, 0, 1, .7]), dict(size=[0, 100]),
                         dict(ground="yellow"), dict(outline=[(10, -1), *p["outline"]])):
            with self.assertRaises(ValueError):
                validate(dict(p=p | override))
        for override in (dict(kind="curve"), dict(width=0), dict(width=float("nan")),
                         dict(points=[(7, 9), (7, 9)]), dict(points=[(30, 42)]*3)):
            q = deepcopy(p)
            q["paths"][-1].update(override)
            with self.assertRaises(ValueError):
                validate(dict(q=q))
        with self.assertRaisesRegex(ValueError, "only stained"):
            Material(1, 1., panes=dict(a=p))
        with self.assertRaises(ValueError):
            Material(1, 1., kind="stained")

    def test_reject_unknown_finish_or_pane_without_publish(self):
        with TemporaryDirectory() as work:
            dest = Path(work)/"district"
            for bad in (None, {}, {"old": "missing"}, {"old": 0}, {"missing": "old"}):
                doc = window()
                doc["assemblies"][0]["finishes"] = bad
                with self.assertRaises(ValueError):
                    build(doc, dest)
                self.assertFalse(dest.exists())
            doc = window()
            doc["assemblies"][0]["items"][0]["pane"] = "north"
            with self.assertRaisesRegex(ValueError, "named pane"):
                build(doc, dest)
            self.assertFalse(dest.exists())
