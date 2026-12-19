"""Repeatable checks of the wardrobe that need no engine.

    python3 -B -m unittest authoring.wardrobe.test_wardrobe -v

Temporary files go under AUTEUR_PROOF when it is set.
"""
from base64 import b64decode
import hashlib
import json
from math import fsum
import os
from pathlib import Path
import struct
import tempfile
import unittest

from authoring import wardrobe
from authoring.wardrobe import fit, kit, mesh
from scenes.combat import make as combat


def read(file):
    doc = json.loads(file.read_text())
    data = b64decode(doc["buffers"][0]["uri"].split(",", 1)[1])
    def values(index):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        code = {5126: "f", 5123: "H", 5125: "I"}[a["componentType"]]
        flat = struct.unpack_from(f"<{a['count']*width}{code}", data, view.get("byteOffset", 0))
        return [flat[k:k+width] for k in range(0, len(flat), width)]
    prim = doc["meshes"][0]["primitives"][0]
    out = {key: values(index) for key, index in prim["attributes"].items()}
    flat = [i for (i,) in values(prim["indices"])]
    out["triangles"] = [flat[k:k+3] for k in range(0, len(flat), 3)]
    return doc, out


class Modeller(unittest.TestCase):
    def test_pole_takes_the_axis_of_its_neighbour(self):
        part = mesh.Part("cap", "test", mesh.Atlas("a", 64), [(0., 0., 0.)], bone=0)
        kit.dome(part, kit.plain((90, 90, 90)), (0., 0., 0.), (0., 0., 1.), .01)
        tip = [v for v in part.verts if abs(v[0][2]-.006) < 1e-9]
        self.assertTrue(tip and all(v[1][2] > .99 for v in tip))
        self.assertEqual(len(part.tris), 3*7*2-7)

    def test_atlas_keeps_one_density_and_no_overlap(self):
        atlas = mesh.Atlas("a", 256)
        part = mesh.Part("p", "test", atlas, [(0., 0., 0.)], bone=0)
        for k in range(1, 6):
            part.grid([[(x*.02*k, y*.03, 0.) for x in range(4)] for y in range(3)], kit.plain((9, 9, 9)))
        density = atlas.pack()
        seen = set()
        for chart in atlas.charts:
            x, y, w, h = chart.rect
            self.assertAlmostEqual(w/chart.w, density, delta=density*.5)
            cells = {(i, j) for i in range(x, x+w) for j in range(y, y+h)}
            self.assertFalse(cells & seen)
            self.assertTrue(x >= 4 and y >= 4 and x+w <= 252 and y+h <= 252)
            seen |= cells


class Outfits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(dir=os.environ.get("AUTEUR_PROOF"), prefix="wardrobe-test-")
        cls.root = Path(cls.temp.name)
        combat.make(cls.root/"take", fragment=True, draft=True, impact=True)
        cls.before = (cls.root/"take"/"combat.fragment").read_text()
        cls.reports = wardrobe.dress(cls.root/"take", draft=True)
        cls.art = cls.root/"take"/wardrobe.FOLDER

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_roster_and_budgets(self):
        self.assertEqual([(r["base"], r["design"]) for r in self.reports], [(100, "warden"), (200, "reeve")])
        for report in self.reports:
            self.assertLessEqual(report["triangles"], fit.TRIANGLES)
            self.assertTrue(all(m["triangles"] <= fit.MESH for m in report["meshes"]))
            weighted = [m["id"]-report["base"] for m in report["meshes"] if m["weighted"]]
            self.assertEqual(sorted(weighted), [0, 1])

    def test_only_drawings_change_and_pivots_stay(self):
        drawing = lambda line: line.split(".", 1)[1].split()[0] in ("deform", "model", "mount")
        keep = lambda text: [line for line in text.splitlines() if "." not in line or not drawing(line)]
        after = (self.root/"take"/"combat.fragment").read_text()
        self.assertEqual(keep(self.before), keep(after))
        for line in fit.manifest(self.root/"take")["added"]:
            owner = int(line.split(".")[0])
            base = owner//100*100
            self.assertTrue(base in (100, 200) and owner-base < wardrobe.SPAN)
            if ".mount " in line:
                self.assertGreaterEqual(owner-base, wardrobe.MOUNTS)
                self.assertLess(int(line.split()[1])-base, 16)

    def test_written_meshes_meet_the_import_contract(self):
        for file in sorted(self.art.glob("*.gltf")):
            doc, m = read(file)
            p, n, uv, tris = m["POSITION"], m["NORMAL"], m["TEXCOORD_0"], m["triangles"]
            self.assertEqual({i for t in tris for i in t}, set(range(len(p))), file.name)
            for a, b, c in tris:
                e1 = [y-x for x, y in zip(p[a], p[b])]
                e2 = [y-x for x, y in zip(p[a], p[c])]
                face = mesh.cross(e1, e2)
                mean = [fsum(v) for v in zip(n[a], n[b], n[c])]
                self.assertGreater(mesh.dot(face, mean), 0, file.name)
                area = (uv[b][0]-uv[a][0])*(uv[c][1]-uv[a][1])-(uv[c][0]-uv[a][0])*(uv[b][1]-uv[a][1])
                self.assertGreater(abs(area), 1e-14, file.name)
            self.assertTrue(all(0 <= c <= 1 for pair in uv for c in pair), file.name)
            recipe = dict(line.split(" ", 1) for line in file.with_suffix(".recipe").read_text().splitlines())
            self.assertEqual(int(recipe["triangles"]), len(tris))
            self.assertEqual(int(recipe["parts"]), mesh.components(p, tris))
            if "skins" in doc:
                joints = len(doc["skins"][0]["joints"])
                used = set()
                for j, w in zip(m["JOINTS_0"], m["WEIGHTS_0"]):
                    self.assertAlmostEqual(fsum(w), 1., places=5)
                    used |= {k for k, share in zip(j, w) if share > 0}
                self.assertEqual(used, set(range(joints)), file.name)
            self.assertEqual([image["uri"].rsplit("_", 1)[1] for image in doc["images"]],
                             ["colour.png", "normal.png", "orm.png"])

    def test_hand_equipment_fits_contact_and_fists(self):
        data = wardrobe.rig(self.root/"take"/"rules")
        for report, suit, guards in zip(self.reports, data["suits"], data["guards"]):
            shield = [s for s in guards if s["body"] == report["base"]+17]
            held = fit.gear(self.root/"take", report, suit, shield)
            self.assertLessEqual(abs(held["tip_error"]), .004)
            self.assertEqual("shield_cover" in held, report["design"] == "reeve")

    def test_second_build_is_identical_and_undress_restores(self):
        other = self.root/"again"
        combat.make(other, fragment=True, draft=True, impact=True)
        wardrobe.dress(other, draft=True)
        self.assertEqual(fit.manifest(other)["files"], fit.manifest(self.root/"take")["files"])
        files = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (other/wardrobe.FOLDER).iterdir()}
        self.assertEqual(files, fit.manifest(other)["files"])
        with self.assertRaises(ValueError):
            wardrobe.dress(other, draft=True)
        world = other/"combat.fragment"
        original = world.read_bytes()
        world.write_bytes(original+b"# later edit\n")
        with self.assertRaisesRegex(ValueError, "Keep local edits"):
            wardrobe.undress(other)
        self.assertEqual(world.read_bytes(), original+b"# later edit\n")
        world.write_bytes(original)
        extra = other/wardrobe.FOLDER/"mine.txt"
        extra.write_text("work")
        with self.assertRaisesRegex(ValueError, "file list"):
            wardrobe.undress(other)
        self.assertTrue(extra.exists())
        extra.unlink()
        wardrobe.undress(other)
        self.assertEqual((other/"combat.fragment").read_text(), self.before)
        self.assertFalse((other/wardrobe.FOLDER).exists() or (other/wardrobe.MANIFEST).exists())

    def test_one_actor_can_stay_as_it_was(self):
        other = self.root/"half"
        combat.make(other, fragment=True, draft=True)
        reports = wardrobe.dress(other, draft=True, outfits={200: "none"})
        self.assertEqual([r["base"] for r in reports], [100])
        text = (other/"combat.fragment").read_text()
        self.assertIn("217.model combat/jack_shield.gltf", text)
        self.assertNotIn("combat/harness", text)


    def test_a_roster_copy_wears_the_same_files(self):
        from authoring.combat import roster
        other = self.root/"third"
        combat.make(other, fragment=True, draft=True)
        file = other/"combat.fragment"
        rows = {}
        for line in file.read_text().splitlines():
            key, _, arg = line.partition(" ")
            number, _, field = key.partition(".")
            if number.isdecimal() and 100 <= int(number) < 118 and field in ("position", "rotation"):
                rows.setdefault(int(number), {})[field] = [float(x) for x in arg.split()]
        parts = [dict(id=k+200, position=dict(zip("xyz", [v["position"][0]+3., *v["position"][1:]])),
                      rotation=dict(zip("xyzw", v["rotation"]))) for k, v in sorted(rows.items())]
        file.write_text(file.read_text()+roster.instance(file.read_text(), 100, parts))
        reports = wardrobe.dress(other, draft=True, sway=True, copies={300: 100})
        self.assertEqual([(r["base"], r["design"]) for r in reports], [(100, "warden"), (300, "warden"), (200, "reeve")])
        text = file.read_text().splitlines()
        drawn = lambda base: sorted(" ".join(str(int(w)-base) if w.isdecimal() else w for w in
                                             line.replace(".", " . ", 1).split())
                                    for line in text if line.split(".")[0].isdecimal()
                                    and base <= int(line.split(".")[0]) < base+wardrobe.SPAN
                                    and line.split(".", 1)[1].split()[0] in ("deform", "model", "mount"))
        self.assertEqual(drawn(100), drawn(300))
        self.assertFalse(any("combat/" in line for line in text if line.startswith("3") and ".model " in line))
        swings = [s["id"] for r in reports for s in r["swings"]]
        self.assertEqual(sorted(swings), [170, 171, 270, 370, 371])
        self.assertIn("value.ws370_on 0", text)
        def at(i):
            return [float(v) for line in text if line.startswith(f"{i}.position ") for v in line.split()[1:]]
        for i in [170, 171]:
            self.assertAlmostEqual(at(i+200)[0]-at(i)[0], 3, places=6)
            self.assertEqual(at(i+200)[1:], at(i)[1:])
        rule = other/"rules"/wardrobe.SWAY
        before = rule.read_bytes()
        rule.write_bytes(before+b"// keep\n")
        with self.assertRaisesRegex(ValueError, "Keep local edits"):
            wardrobe.undress(other)
        rule.write_bytes(before)
        wardrobe.undress(other)
        original = file.read_bytes()
        with self.assertRaisesRegex(ValueError, "No fighter"):
            wardrobe.dress(other, draft=True, copies={400: 100})
        self.assertEqual(original, file.read_bytes())
        self.assertFalse((other/wardrobe.FOLDER).exists() or (other/wardrobe.MANIFEST).exists())
        self.assertNotIn("wardrobe/", file.read_text())

if __name__ == "__main__":
    unittest.main()
