"""Offline checks. Run scenes/gauges/check.py for native pixels and state hashes."""

from pathlib import Path
from struct import unpack
from tempfile import TemporaryDirectory
import unittest

from authoring.gauges import gauges
from authoring.gauges.letters import inscription
from authoring.margins import scanlines


def decode(data):
    width, height = unpack(">II", data[16:24])
    return list(scanlines(data, width, height, width))


class Gauges(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)
        self.image = self.out/"gauges.png"

    def test_combat_layout_and_selector(self):
        names = {200: "The Salt Reeve", 300: "The Tallyman"}
        options = dict(guard="cb100_guard", life="vitality", opacity="hud", first=910)
        rows = gauges(self.out, names=names, **options)
        png = self.image.read_bytes()
        self.assertEqual(gauges(self.out, names=dict(reversed(names.items())), **options), rows)
        self.assertEqual(self.image.read_bytes(), png)
        self.assertLess(len(png), 200*1024)
        pixels = decode(png)
        fields = dict(line.split(" ", 1) for line in rows.splitlines())
        self.assertEqual(fields["world.atlas"], self.image.name)
        self.assertEqual([k for k in fields if k.endswith(".panel")], [f"{i}.panel" for i in range(910, 920)])
        for i in range(910, 920):
            self.assertEqual(fields[f"{i}.opacity"], "hud")
            x, y, w, h = map(float, fields[f"{i}.panel"].split())
            self.assertTrue(0 <= y and y+h <= 48)
            self.assertTrue(0 <= x and x+w <= 164 if i < 914 else x >= 435 and x+w <= 640)
            a, b, u, v = map(int, fields[f"{i}.crop"].split())
            self.assertEqual((u, v), (4*w, 4*h))
            self.assertTrue(2 <= a and a+u+2 <= len(pixels[0])//4)
            self.assertTrue(2 <= b and b+v+2 <= len(pixels))
            self.assertTrue(any(255 in row[4*a+3:4*(a+u):4] for row in pixels[b:b+v]))
            self.assertFalse(any(pixels[b-1]) or any(pixels[b+v]))
        self.assertEqual(fields["911.fill"], "vitality x")
        self.assertEqual(fields["912.fill"], "breath x")
        self.assertEqual(fields["913.show"], "cb100_guard")
        for first, target in ((914, 200), (917, 300)):
            for i in range(first, first+3):
                self.assertEqual(fields[f"{i}.show"], f"locked {target}")
            self.assertEqual(fields[f"{first+2}.fill"], "threat x")
        self.assertNotEqual(fields["914.crop"], fields["917.crop"])
        self.assertEqual(fields["915.crop"], fields["918.crop"])
        self.assertEqual(fields["916.crop"], fields["919.crop"])

    def test_second_pair_keeps_old_crops_and_pixels(self):
        rows = gauges(self.out, first=300)
        self.assertNotIn(".show", rows)
        self.assertNotIn(".opacity", rows)
        self.assertEqual(rows.count(".panel "), 3)
        base = self.image.read_bytes()
        old = decode(base)
        new = gauges(self.out, base=base, first=400, life="travel", breath="pan",
                     bars=(135, 80), origin=(12, 309))
        self.assertIn("401.fill travel x", new)
        self.assertIn("402.fill pan x", new)
        combined = decode(self.image.read_bytes())
        self.assertGreater(len(combined), len(old))
        self.assertEqual(old, [row[:len(old[0])] for row in combined[:len(old)]])
        for line in new.splitlines():
            if ".crop " in line:
                self.assertGreater(int(line.split()[2]), len(old))

    def test_letters(self):
        for phrase in ("A B C D E F G H I", "JKLMNOPQRST", "UVWXYZ", "West-Reef's Gate"):
            plate = inscription(phrase, 180)
            self.assertGreater(sum(row.count(255) for row in plate.pixels()), 180)
        for text in ("", "TOWER\nKEEPER", "ЛУНА", "M"*30):
            with self.subTest(text=text), self.assertRaises(ValueError):
                inscription(text, 148)

    def test_crossbars_survive_linear_sampling_at_640(self):
        tile = inscription("E", 148)
        rows = list(tile.pixels())
        # A centred plate spans both sides of the screen centre. Each
        # destination centre samples four adjoining source pixels equally.
        def lit(dx, y):
            x = tile.width//2 + dx*4
            return sum(rows[4*y+j][4*(x+i)] for i in (1, 2) for j in (1, 2)) >= 4*120

        for y in (6, 10, 14):
            self.assertTrue(all(lit(dx, y) for dx in (-1, 0)), f"missing crossbar at {y}")
        for y in (8, 12):
            self.assertFalse(lit(0, y), f"closed gap at {y}")

    def test_reject_invalid_bindings_layout_or_sheet_before_writing(self):
        self.image.write_bytes(b"saved")
        for options in (dict(life="hp x"), dict(guard="Guard"), dict(opacity=""),
                        dict(first=2**64-1), dict(first=0), dict(names={0: "Idle"}),
                        dict(names={-1: "Rain"}), dict(colours=("ae",)*4), dict(bars=(200, -5)),
                        dict(origin=(3, 322)), dict(names={1: "A"}, strip=(620, 35, 40)),
                        dict(base=b"not an atlas")):
            with self.subTest(options=options), self.assertRaises(ValueError):
                gauges(self.out, **options)
        self.assertEqual(self.image.read_bytes(), b"saved")
