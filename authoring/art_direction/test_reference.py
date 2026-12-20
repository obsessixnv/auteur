"""Reference art carries a file digest but has no game camera or simulation samples."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from ..architecture.materials import png
from ..journey_reel import Stills
from .reference import reference


class Concept(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.plate,self.shots,self.out = root/"plate.png",root/"walk",root/"result"
        self.plate.write_bytes(png(3,5,bytes(range(45))))
        self.shots.mkdir()
        sink = Stills(self.shots,[0,30],8,4)
        self.report = dict(title="Grove </script>",engine="a"*64, source="1"*64,
                           inputs="2"*64, recording="3"*64, events_sha256="b"*64,
                           states_sha256="c"*64, width=8,height=4,ticks=30,states=31,
                           render="pbr",pictures=2,stills=[])
        for i,tick in enumerate([0,30]):
            pixels = bytes([i+1,7,9,255])*32
            sink.write(pixels)
            path = sink.paths[i]
            self.report["stills"].append(dict(
                tick=tick,local=tick,level="rise",view="9 1 2 3 4 5 6 50.5",
                hash=f"{tick:016x}",file=path.name,png_sha256=sha256(path.read_bytes()).hexdigest(),
                rgba_sha256=sha256(pixels).hexdigest()))

    def view(self, **args):
        (self.shots/"report.json").write_text(json.dumps(self.report))
        return reference(self.plate,self.shots,self.out,**args)

    def test_artwork_and_native_pixels_are_separate(self):
        page = self.view(pictures=[30,0])
        self.assertEqual(page,json.loads((self.out/"pairs.json").read_text()))
        self.assertEqual(page["kind"],"concept")
        self.assertNotIn("Grove </script>",(self.out/"index.html").read_text())
        self.assertEqual(len(list(self.out.glob("*.png"))),3)
        for t,pair in zip([30,0],page["pairs"],strict=True):
            art,shot,c = pair["before"],pair["after"],pair["camera"]
            self.assertEqual((c["tick"],c["view"],c["fov"]),(t,9,50.5))
            self.assertEqual(shot["state"],f"{t:016x}")
            self.assertNotIn("state",art)
            self.assertNotIn("samples",pair)
            self.assertNotIn("same_state",pair)
            self.assertEqual((self.out/art["image"]).read_bytes(),self.plate.read_bytes())
            self.assertEqual((self.out/shot["image"]).read_bytes(),
                             (self.shots/f"tick_{t:06}.png").read_bytes())
        with self.assertRaisesRegex(ValueError,"Already exists"):
            self.view()

    def test_pixel_and_camera_evidence(self):
        last = self.report["stills"][-1]
        for field,bad,error in (
            ("file","../plate.png","Expected tick"),("hash","01","Invalid state"),
            ("view","9 nan 2 3 4 5 6 50.5","Invalid camera"),("tick",0,"repeated"),
            ("local",31,"level"),("png_sha256","7"*64,"PNG changed"),
            ("rgba_sha256","7"*64,"Pixels changed")):
            with self.subTest(field=field):
                old = last[field]
                last[field] = bad
                with self.assertRaisesRegex(ValueError,error):
                    self.view()
                last[field] = old
                self.assertFalse(self.out.exists())

    def test_selection_and_original_art(self):
        for ticks in [[],[0,0],[1],[True]]:
            with self.assertRaisesRegex(ValueError,"different ticks"):
                self.view(pictures=ticks)
        self.plate.write_bytes(self.plate.read_bytes()[:-4])
        with self.assertRaisesRegex(ValueError,"screenshot"):
            self.view()
        self.assertFalse(self.out.exists())
        self.plate = self.shots/"tick_000000.png"
        self.assertEqual(len(self.view(pictures=[30])["pairs"]),1)
