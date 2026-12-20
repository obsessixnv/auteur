"""Architectural authoring contracts, including the actual native model importer."""

from collections import Counter
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

from .architecture import Material, bake, build, mist_volumes, read
from .project import ENGINE, ROOT


def drawing():
    return dict(
        version=1, name="morrow", seed=104, budget=40_000,
        materials={
            "stone": dict(slot=0, span=1.5, resolution=32, relief=True, depth=.012),
            "copper": dict(slot=2, span=.72, resolution=32, kind="metal", base="ad865d"),
        },
        definitions=dict(pier=[
            dict(name="jamb", op="courses", size=[1., 2., .8], rows=4, columns=1,
                 bevel=.028, wear=.82, bed="stone"),
            dict(name="shaft", op="lathe", material="copper", at=[0, -1, .425],
                 sides=32, profile=[[.15, 0], [.12, .09], [.12, 1.89], [.16, 2]]),
        ]),
        assemblies=[
            dict(id=600, name="porch", at=[0, 0, -3], material="stone", items=[
                dict(name="sides", use="pier", at=[-1.6, 1., 0], repeat=dict(count=2, step=[3.2, 0, 0])),
                dict(name="arch", op="arch", at=[0, 2., 0], span=2.2, rise=1.5,
                     thickness=.35, depth=.8, stones=6, key=.03),
                dict(name="rib", op="arch_rail", at=[0, 2., .42], material="copper",
                     span=2.2, rise=1.5, radius=.046, offset=.16, when="finish")
            ]),
            dict(id=1200, name="path", at=[0, -.1, 0], material="stone", box=[4, .2, 9], items=[
                dict(name="slabs", op="courses", rows=8, columns=3,
                     size=[4, 9, .2], rotate=[-90, 0, 0], bed="stone")
            ]),
        ],
        views=[dict(id=1, at=[2, 1.1, 1], target=[0, 2, -3], fov=47)],
        probes=[
            {"name": "clearance", "from": [0, 1.3, 0], "to": [0, 1.3, -5],
             "expect": "clear", "grid": [1.8, 2., 3, 3]},
            {"name": "block", "from": [1.82, 1.4, 0], "to": [1.82, 1.4, -5], "expect": "hit"},
            {"name": "floor", "from": [0, 1, 0], "to": [0, -1, 0], "expect": "hit"},
        ])


def pixels(buf, channels=3):
    width, height = struct.unpack_from(">2I", buf, 16)
    n = struct.unpack_from(">I", buf, 33)[0]
    raw = zlib.decompress(buf[41:41+n])
    stride = 1+width*channels
    if len(raw) != stride*height or any(raw[::stride]):
        raise AssertionError("expected unfiltered PNG rows")
    return b"".join(raw[i+1:i+stride] for i in range(0, len(raw), stride))


def indexed(model):
    """Read the actual exported float32 positions, normals, UVs and index triples."""
    doc = read(model)
    raw = (model.parent/doc["buffers"][0]["uri"]).read_bytes()
    split = doc["bufferViews"][1]["byteOffset"]
    return list(struct.iter_unpack("<8f", raw[:split])), list(struct.iter_unpack("<3I", raw[split:]))


def coupon(*items):
    """Small world with two materials and no unrelated architecture."""
    source = drawing()
    source.update(assemblies=[dict(id=600, name="piece", material="stone", items=list(items))],
                  probes=[], definitions={})
    return source


def files(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}


class Architecture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_native_import_rebuild_and_swapped_material(self):
        source = drawing()
        path = self.root/"porch.json"
        path.write_text(json.dumps(source))
        a, b = self.root/"first", self.root/"second"
        report = build(source, a)
        subprocess.run([sys.executable, "-B", "-m", "authoring.architecture", "build",
                        path, b, "--jobs", "2"], cwd=ROOT, timeout=30, check=True, capture_output=True)
        self.assertEqual(files(a), files(b))
        self.assertEqual([m["id"] for m in report["models"]], [600, 632, 1200])
        self.assertGreater(report["triangles"], 5000)
        self.assertEqual(len(report["probes"]), 11)
        self.assertEqual(report["probes"][-2]["hit"]["source"], "porch/sides[1]/jamb")
        self.assertAlmostEqual(report["probes"][-1]["hit"]["distance"], 1., delta=.03)
        self.assertIn("1200.shape box 4 0.2 9", (a/"scene.world").read_text())
        self.assertNotIn(".view ", (a/"morrow.fragment").read_text())
        self.assertNotIn("world.complete", (a/"morrow.fragment").read_text())
        for model in report["models"]:
            gltf = read(a/model["model"])
            index = gltf["materials"][0]["occlusionTexture"]["index"]
            self.assertEqual(index, 2 if model["material"] == "copper" else 3)
            if model["material"] == "stone":
                lo, hi = model["relative_density"]
                self.assertGreater(lo, .99)
                self.assertLess(hi, 1.01)
        # Replacing a complete finish should leave geometry and simulation alone.
        supplied = self.root/"maps"
        supplied.mkdir()
        maps = bake(Material(2, .72, resolution=32, kind="metal", base="c1a14c"), 900)
        names = {}
        for key in ("base", "normal", "finish"):
            names[key] = f"maps/{key}.png"
            (self.root/names[key]).write_bytes(maps[key])
        source["materials"]["copper"] = dict(slot=2, span=.72, resolution=32, kind="maps", maps=names)
        c = self.root/"swapped"
        self.assertEqual(report, build(source, c, root=self.root))
        self.assertNotEqual((a/"morrow/copper_base.png").read_bytes(),
                            (c/"morrow/copper_base.png").read_bytes())
        self.assertEqual((a/"morrow/mesh_632.bin").read_bytes(), (c/"morrow/mesh_632.bin").read_bytes())
        for folder in (a, c):
            result = subprocess.run([ENGINE, "run", folder/"scene.world", "--ticks", "3",
                                     "--hashes", folder/"hashes"], capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((a/"hashes").read_bytes(), (c/"hashes").read_bytes())
        self.assertEqual(len((c/"hashes").read_text().splitlines()), 4)

    def test_clarity_belongs_to_the_picture(self):
        sky = self.root/"panel"
        source = coupon(dict(name="sill", op="block", size=[2., .36, .44]))
        source["lights"] = {"clarity": [.82, .56]}
        build(source, sky)
        self.assertIn("world.clarity 0.82 0.56\n", (sky/"morrow.fragment").read_text())
        result = subprocess.run([ENGINE, "run", sky/"scene.world", "--ticks", "1",
                                 "--hashes", sky/"hashes"],
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        for setting in ([], 1, [1], [True, 1], [-.1, 0], [1, 1.01], [0, 0, 1]):
            source["lights"] = {"clarity": setting}
            with self.assertRaises(ValueError):
                build(source, self.root/"invalid")
            self.assertFalse((self.root/"invalid").exists())

    def test_light_in_a_local_volume_leaves_the_native_walk_unchanged(self):
        a,b = self.root/"lit",self.root/"clear"
        source = drawing()
        build(source,b)
        bank = dict(id=7042,at=[1,3,-2],colour=[1,.72,.44],density=.133,radiance=2,size=[5,4,8])
        source["mist_volumes"] = [bank]
        build(source,a)
        self.assertIn("7042.mist_volume 1 0.72 0.44 0.133 2 5 4 8\n7042.position 1 3 -2\n",
                      (a/"morrow.fragment").read_text())
        for folder in (a,b):
            result = subprocess.run([ENGINE,"run",folder/"scene.world","--ticks","3",
                                     "--hashes",folder/"hashes"], capture_output=True, timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual((a/"hashes").read_bytes(),(b/"hashes").read_bytes())
        for invalid in [None, "fog", [bank,bank], [dict(bank,id=600)], [dict(bank,id=1)],
                        [dict(bank,id=10000+i) for i in range(17)], [dict(bank,density=0)],
                        [dict(bank,radiance=17)], [dict(bank,size=[1,.01,1])],
                        [dict(bank,at=[0,0,float("inf")])], [dict(bank,colour=[1.1,1,1])]]:
            source["mist_volumes"] = invalid
            with self.assertRaises(ValueError):
                build(source,self.root/"bad")
            self.assertFalse((self.root/"bad").exists())

    def test_local_volumes_from_separate_groups_share_a_world_budget(self):
        def bank(i):
            return dict(id=7042+i, at=[i,3,-2], colour=[1,.72,.44],
                        density=.133, radiance=2, size=[5,4,8])

        porch = mist_volumes([bank(i) for i in range(16)])
        cloister = mist_volumes([bank(i) for i in range(16,32)])
        scene = self.root/"scene.world"
        for extra in ("", mist_volumes([bank(32)])):
            scene.write_text("1.body static\n1.shape box 6 1 4\n"
                             +porch+cloister+extra+"world.complete\n")
            log = self.root/("over" if extra else "combined")
            result = subprocess.run([ENGINE,"run",scene,"--ticks","1","--hashes",log],
                                    capture_output=True, timeout=30)
            if extra:
                self.assertNotEqual(result.returncode,0)
                self.assertIn(b"at most 32 mist volumes",result.stderr)
            else:
                self.assertEqual(result.returncode,0,result.stderr)

    def test_cavity_and_depth_are_coherent(self):
        for kind in ("stone", "metal", "timber", "heartwood", "enamel"):
            opts = dict(slot=2, span=.6, kind=kind, resolution=64)
            full = bake(Material(**opts, relief=True), 612)
            self.assertEqual(full, bake(Material(**opts, relief=True), 612))
            packed = bake(Material(**opts), 612)
            height = pixels(full["height"], 1)
            depth = pixels(full["finish"])[::3]
            self.assertEqual(depth, bytes(255-v for v in height))
            self.assertEqual(pixels(full["occlusion"])[::3], pixels(packed["finish"])[::3])
            self.assertGreater(max(height)-min(height), 55)
            self.assertGreater(max(pixels(full["occlusion"]))-min(pixels(full["occlusion"])), 20)
            normals = pixels(full["normal"])
            self.assertEqual(normals, pixels(packed["normal"]))
            self.assertGreater(min(normals[2::3]), 127)
            for x, y, z in zip(normals[::3], normals[1::3], normals[2::3]):
                self.assertAlmostEqual(sum((n/127.5-1)**2 for n in (x, y, z)), 1, delta=.014)

    def test_opening_and_witness_both_required(self):
        for x, expected in ((1.5, "obstructed"), (8., "missed")):
            source = drawing()
            row = source["probes"][0 if x == 1.5 else 1]
            row["from"][0] = row["to"][0] = x
            out = self.root/"rejected"
            with self.assertRaisesRegex(ValueError, expected):
                build(source, out)
            self.assertFalse(out.exists())

    def test_no_overwrites_or_silent_loss(self):
        out = self.root/"unchanged"
        out.mkdir()
        marker = out/"keep"
        marker.write_bytes(b"important")
        with self.assertRaises(FileExistsError):
            build(drawing(), out)
        self.assertEqual(files(out), {Path("keep"): b"important"})
        for patch, reason in [
            (dict(seed=-1), "integer"), (dict(name="../game"), "name"),
            (dict(version=2), "integer"), (dict(budget=40), "budget"),
            (dict(assemblies=[]), "no geometry"),
            (dict(definitions=dict(pier=[dict(use="pier")])), "recursive"),
            (dict(lights=dict(sun=[1, 1, 1, 1, 1, 1, float("inf")])), "number")
        ]:
            with self.subTest(patch=patch), self.assertRaisesRegex(ValueError, reason):
                build(dict(drawing(), **patch), self.root/"bad")
            self.assertFalse((self.root/"bad").exists())

    def test_blockout_retains_clearance(self):
        a = build(drawing(), self.root/"a")
        b = build(drawing(), self.root/"b", blockout=True)
        self.assertLess(b["triangles"], a["triangles"]*.3)
        self.assertEqual(len(a["probes"]), len(b["probes"]))
        self.assertNotIn(".relief ", (self.root/"b/scene.world").read_text())
        self.assertEqual((self.root/"a/scene.world").read_text().split("1.view ")[-1],
                         (self.root/"b/scene.world").read_text().split("1.view ")[-1])

    def test_hung_groups_keep_anchor_normals_and_chart(self):
        # Compare actual exported vertices, including two nested repeats and
        # a rotated lathe. The anchors stay 4 m apart in both builds.
        def carve(name, size, inset):
            part = dict(name="row", use="pin", at=[0., .3, 0.], scale=inset,
                        repeat=dict(count=2, step=[0., 0., .5]))
            doc = coupon(dict(items=[part], at=[1., 0., 0.], scale=size,
                             rotate=[0, 90, 0], repeat=dict(count=2, step=[4., 0., 0.])))
            doc["definitions"]["pin"] = [
                dict(op="lathe", profile=[[.1, 0], [.05, .2]], sides=10,
                     at=[0., .1, 0.], rotate=[37, 0, 0])]
            out = self.root/name
            report = build(doc, out)
            return indexed(out/report["models"][0]["model"])

        base, triangles = carve("plain", 1, 1)
        half, scaled = carve("half", .5, 1)
        restored, _ = carve("restored", .5, 2)
        self.assertEqual(triangles, scaled)
        self.assertGreater(len(base), 40)
        for a,b,c in zip(base, half, restored, strict=True):
            centre = 1. if a[0] < 3. else 5.
            pin = 0. if a[0] < centre+.25 else .5
            for i, origin in enumerate((centre, 0, 0)):
                self.assertAlmostEqual(b[i], (a[i]+origin)/2, delta=1e-6)
                self.assertAlmostEqual(c[i], a[i]-(pin, .3, 0.)[i]/2, delta=1e-6)
            self.assertEqual(a[3:], b[3:])
            self.assertEqual(a[3:], c[3:])
        for i, factor in enumerate((True, 0, -.5, float("inf"), 101)):
            with self.assertRaises(ValueError):
                carve(f"invalid_{i}", factor, 1)
        with self.assertRaisesRegex(ValueError, "combined group scale"):
            carve("unsafe", .02, .2)

    def test_continuous_grain_around_a_taper(self):
        path = self.root/"handle"
        stations = [[.062, 0], [.068, .035], [.047, .092], [.047, .213], [.066, .262], [.051, .31]]
        source = coupon(dict(name="handle", op="lathe", profile=stations, sides=12, turns=1))
        report = build(source, path)
        vertices, _ = indexed(path/report["models"][0]["model"])
        side = [v for v in vertices if abs(v[4]) < .99]
        # Every side station, including the seam, agrees modulo one repeat.
        charts = {}
        for v in side:
            charts.setdefault(v[:3], set()).add(v[6:])
        self.assertEqual(len(charts), len(stations)*12)
        seams = 0
        for coords in charts.values():
            if len(coords) > 1:
                (u,v), (s,t) = sorted(coords)
                self.assertAlmostEqual(s-u, 1, delta=1e-6)
                self.assertEqual(v, t)
                seams += 1
        self.assertEqual(seams, len(stations))
        self.assertAlmostEqual((max(v[7] for v in side)-min(v[7] for v in side))*1.5,
                               .319, delta=.005)
        with self.assertRaisesRegex(ValueError, "integer"):
            build(coupon(dict(op="lathe", profile=stations, turns=.5)), self.root/"bad")

    def test_chips_stay_on_the_front_of_a_solid_panel(self):
        # The long edges reach the cap of 14 samples. Four corner cuts are
        # deliberately disabled so both contours have known exact extents.
        source = coupon(dict(name="sill", op="panel", depth=.44, bevel=.036, wear=1.,
                             clip=False, points=[[-2,-2], [2,-2], [2,2], [-2,2]]))
        source["budget"] = 260
        root = self.root/"sill"
        model, = build(source, root)["models"]
        vertices, triples = indexed(root/model["model"])
        front, back, edges = set(), set(), Counter()
        for u, v, w in triples:
            a, b, c = (vertices[i][:3] for i in (u, v, w))
            edges.update(((a,b), (b,c), (c,a)))
            for p in (a, b, c):
                if p[2] > .2199:
                    front.add(p)
                if p[2] < -.2199:
                    back.add(p)
        # One centre each. Even the deepest cut must keep the original
        # straight boundary on the back of the sill and all clips up front.
        self.assertEqual(len(front), 1+4*14)
        self.assertEqual(len(back), 1+4)
        self.assertEqual(set(edges.values()), {1})
        self.assertEqual(edges, Counter({(b,a): 1 for a,b in edges}))

    def test_deep_notch_restarts_the_side_strip_without_a_fold(self):
        from .architecture.shapes import _return_strip

        # A fan from the first point alone would cross two recesses. Check
        # the signed area and the exact boundary, including the rear bevel.
        class Faces:
            def __init__(self):
                self.rows = []

            def facet(self, row):
                self.rows.append(row)

        a, b = (.1,.1,0.), (.9,.1,0.)
        points = [(x,0.,h) for x,h in ((0.,.9),(.28,.29),(.34,.8),
                                       (.76,.21),(.79,.81),(1.,.55))]
        edge = [(x,(x,0.,.1),(x,y,z),None) for x,y,z in points]
        face = Faces()
        _return_strip(face, a, b, edge)
        boundary = Counter()
        area = 0.
        for p,q,r in face.rows:
            boundary.update(((p,q),(q,r),(r,p)))
            if p[1] == q[1] == r[1] == 0:
                signed = (q[0]-p[0])*(r[2]-p[2]) - (q[2]-p[2])*(r[0]-p[0])
                self.assertGreater(signed, 0)
                area += signed/2
        perimeter = [a,b,edge[-1][1],*reversed(points),edge[0][1],a]
        opposite = Counter({(q,p): n for (p,q),n in boundary.items()})
        self.assertEqual(boundary-opposite, Counter(zip(perimeter, perimeter[1:])))
        expected = sum((q[0]-p[0])*(p[2]+q[2]-.2)/2 for p,q in zip(points,points[1:]))
        self.assertAlmostEqual(area, expected)

    def test_closed_solids_across_materials_and_seams(self):
        source = coupon(
            dict(name="crossing", op="vault", span=3, depth=2, rise=1.89, shell=.24,
                 ribs=dict(material="copper", radius=.079), at=[0,3,-4]),
            dict(name="ridge", op="outcrop", sides=19, subdivisions=3, relief=.82,
                 profile=[[2, 0], [1.32, .9], [1.16, 1.53], [.13, 2.37]],
                 lean=[.27, -.45], coat=dict(material="copper", level=.75, slope=.33)),
            dict(name="base", op="ring", inner=.46, width=.33, depth=.215, stones=8,
                 wear=.73, at=[0, 0, 4], omit=[2, 5]),
            dict(name="lens", op="orb", radius=.37, height=.54, half=True, at=[2, 0, 4]),
            dict(name="arch", op="haunch", span=1.41, rise=1., width=2.44, depth=.18,
                 at=[-3.1, 0, 4], stones=6, offset=.21),
            dict(name="branches", op="vine", leaves=6, size=.14, cubic=12,
                 path=[[0,0,0], [0,-.8,0], [.6,.4,0], [1.5,.4,.3]], at=[0,0,-4]),
            dict(name="leaves", op="scatter", pieces=6, extent=[1, 2], radius=.18,
                 kind="leaves", at=[3,0,-4]),
            dict(name="rubble", op="scatter", pieces=6, extent=[1, 2], radius=.18,
                 kind="rubble", at=[3,0,-6]),
            dict(name="chain", op="chain", span=1.7, sag=.32, gauge=.012, links=10, at=[-3,0,-4]),
            dict(name="bend", op="rail", path=[[0,0,0],[.5,.2,0],[1,.8,0],[1.3,1,.1]],
                 cubic=8, radius=.091, end_radius=.03, at=[-4,0,0]),
            dict(name="rosette", op="foil", outer=.81, lobes=5, radius=.021, at=[4,0,0]),
            dict(name="flute", op="lathe", sides=32, flutes=7, groove=.17,
                 profile=[[.21,0],[.22,.13],[.16,1.27],[.21,1.31],[0,1.6]], at=[6,0,0]),
            dict(name="fin", op="blade", profile=[[.11,0],[.15,.22],[.01,.611]],
                 keel=.08, curl=.19, at=[7,0,0]),
            dict(name="tier", op="panel", points=[[-.12,0],[.16,0],[.21,.17],[-.13,.14]],
                 bevel=.012, depth=.09, wear=.81, at=[7,0,2]),
            dict(name="moulding", op="rim", orbit=.741, radius=.11, start=30, sweep=262,
                 segments=24, at=[7,0,4], rotate=[15,23,41]))
        path = self.root/"solids"
        report = build(source, path)
        self.assertEqual({m["material"] for m in report["models"]}, {"stone", "copper"})
        edges = Counter()
        for model in report["models"]:
            vertices, indices = indexed(path/model["model"])
            self.assertEqual(len(indices), model["triangles"])
            self.assertGreater(model["square_metres"], .1)
            for tri in indices:
                a, b, c = (vertices[i][:3] for i in tri)
                edges.update(((a,b), (b,c), (c,a)))
        self.assertGreater(len(edges), 9000)
        self.assertEqual(set(edges.values()), {1})
        self.assertTrue(all(edges[(b,a)] == n for (a,b), n in edges.items()))

    def test_named_probe_rejects_an_unrelated_nearer_wall(self):
        items = [dict(name="pedestal", op="block", size=[2., 2., .21], at=[0, 0, -2])]
        source = coupon(*items)
        source["probes"] = [{"name":"seat", "from":[0,0,0], "to":[0,0,-3],
                             "expect":"hit", "source":"piece/pedestal", "distance":[1.85, 1.94]}]
        report = build(source, self.root/"pass")
        self.assertAlmostEqual(report["probes"][0]["hit"]["distance"], 1.895, delta=1e-5)
        source["assemblies"][0]["items"].append(
            dict(name="screen", op="block", size=[1, 1, .1], at=[0, 0, -1]))
        with self.assertRaisesRegex(ValueError, "hit piece/screen"):
            build(source, self.root/"wrong")
        source["probes"][0].pop("source")
        with self.assertRaisesRegex(ValueError, "at 0.9500 m"):
            build(source, self.root/"wrong")
        self.assertFalse((self.root/"wrong").exists())

    def test_supplied_relief_source_and_bounded_png_validation(self):
        source = coupon(dict(name="polished", op="block", size=[1, 2, .14]))
        maps = bake(Material(0, .6, resolution=32, relief=True), 612)
        names = {key:f"{key}.png" for key in ("base", "normal", "finish", "occlusion")}
        # An independently supplied scalar occlusion image is valid.
        maps["occlusion"] = maps["height"]
        for key, name in names.items():
            (self.root/name).write_bytes(maps[key])
        source["materials"]["stone"] = dict(slot=0, kind="maps", resolution=32, span=.6,
                                              relief=True, depth=.006, maps=names)
        report = build(source, self.root/"finished", root=self.root, resolution=16)
        self.assertEqual(report["surfaces"]["stone"]["resolution"], 32)
        world = self.root/"finished/scene.world"
        self.assertIn("600.relief 0.01", world.read_text())
        self.assertEqual((self.root/"finished/morrow/stone_occlusion.png").read_bytes(),
                         maps["occlusion"])
        hashes = self.root/"hashes"
        proc = subprocess.run([ENGINE, "run", world, "--ticks", "1", "--hashes", hashes],
                              capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(hashes.read_text().splitlines()), 2)
        encoded = maps["finish"]
        for payload, reason in ((encoded[:33], "incomplete"), (encoded[:-1]+b"!", "damaged"),
                                (maps["height"], "RGB"), (b"\x00"*80, "header")):
            (self.root/"finish.png").write_bytes(payload)
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                build(source, self.root/"broken", root=self.root)
            self.assertFalse((self.root/"broken").exists())
        names["finish"] = "../outside.png"
        with self.assertRaisesRegex(ValueError, "local PNG"):
            build(source, self.root/"broken", root=self.root)
        # A layout pass can run before a texture team supplies the real maps.
        blockout = build(source, self.root/"layout", root=self.root, blockout=True)
        self.assertFalse(blockout["surfaces"]["stone"]["relief"])
        self.assertEqual(blockout["surfaces"]["stone"]["resolution"], 16)

    def test_ids_names_and_local_variation(self):
        wall = dict(op="courses", size=[2.5, 1.5, .2], rows=2, columns=3,
                    name="stonework", wear=.86, bevel=.023)
        original = coupon(wall)
        stone = build(original, self.root/"first")["models"][0]
        self.assertEqual(stone["id"], 600)
        # Reordering unrelated operations never reseeds a named element.
        moved = coupon(dict(op="block", name="trim", material="copper",
                            size=[1, 1, 1], at=[-3,0,0]), wall)
        build(moved, self.root/"second")
        filename = "morrow/mesh_600.bin"
        first, second = ((self.root/name/filename).read_bytes() for name in ("first", "second"))
        self.assertEqual(first, second)
        moved["seed"] += 1
        build(moved, self.root/"third")
        self.assertNotEqual(first, (self.root/"third"/filename).read_bytes())
        moved["views"][0]["id"] = 632
        with self.assertRaisesRegex(ValueError, "overlapping stable ID"):
            build(moved, self.root/"fail")
        with self.assertRaisesRegex(ValueError, "repeats the item name"):
            build(coupon(wall, wall), self.root/"fail")
        path = self.root/"dupe.json"
        path.write_text('{"name":"first", "name":"lost"}')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read(path)
