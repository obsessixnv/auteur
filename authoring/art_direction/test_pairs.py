"""Offline comparisons must preserve original pixels and camera identity."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

from .buffer import HEADER, CELL, COUNT
from .pairs import compare


def shot(root, value, *, fov=48, state=91, profile="pbr"):
    """Four sample positions, including a one-pixel partial row and column."""
    root.mkdir(exist_ok=True)
    file = root/"tick_000028"
    head = HEADER.pack(b"AUTVIS01", 4,4,3,2,2,0,0,1, 28,8,state,7, 0,1,4,0,1,0,fov)
    head += COUNT.pack(4)+b"gate"+COUNT.pack(len(profile))+profile.encode()
    pixels = [(0 if i<15 else value,)*3+(255,) for i in range(16)]
    data = b"".join(CELL.pack(0,0,0,0,0,0,0,*pixels[i]) for i in (5,7,13,15))
    file.with_suffix(".survey").write_bytes(head+data)

    def chunk(name, body):
        return struct.pack(">I",len(body))+name+body+struct.pack(">I",zlib.crc32(name+body))
    header = struct.pack(">IIBBBBB",4,4,8,6,0,0,0)
    rows = b"".join(b"\0"+b"".join(map(bytes,pixels[i:i+4])) for i in range(0,16,4))
    png = b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(rows))+chunk(b"IEND",b"")
    file.with_suffix(".png").write_bytes(png)
    return png


class Pairs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a, self.b, self.out = (self.root/key for key in ("first","second","result"))
        self.sets = [("Window </script>", self.a, self.b)]
        self.first = shot(self.a,2)

    def test_partial_cells_source_bytes_and_changed_state(self):
        second = shot(self.b,10,state=93,profile="balanced")
        with self.assertRaisesRegex(ValueError,"different states"):
            compare(self.out,self.sets,same_state=True)
        self.assertFalse(self.out.exists())
        compare(self.out,self.sets)
        row, = json.loads((self.out/"pairs.json").read_text())["pairs"]
        self.assertEqual((row["samples"],row["changed"],row["mean_absolute_luma"]),(4,1,2.))
        self.assertFalse(row["same_state"])
        self.assertNotIn("Window </script>",(self.out/"index.html").read_text())
        self.assertEqual((self.out/row["before"]["image"]).read_bytes(),self.first)
        self.assertEqual((self.out/row["after"]["image"]).read_bytes(),second)
        with self.assertRaises(ValueError):
            compare(self.out,self.sets)

    def test_different_lens_missing_evidence_and_swapped_pixels(self):
        self.b.mkdir()
        with self.assertRaisesRegex(ValueError,"No native surveys"):
            compare(self.out,self.sets)
        shot(self.b,20,fov=47)
        with self.assertRaisesRegex(ValueError,"different cameras"):
            compare(self.out,self.sets)
        shot(self.b,20)
        (self.b/"tick_000028.png").write_bytes(self.first)
        with self.assertRaisesRegex(ValueError,"pixel 3, 3"):
            compare(self.out,self.sets)
        shot(self.b,20)
        result = compare(self.out,self.sets,same_state=True)
        self.assertTrue(result["pairs"][0]["same_state"])
