"""Sparse campaign exports, including renderer failures without a graphics adapter."""
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from .journey_reel import Stills, journey_stills
from .margins import _scanlines
from .project import Project, create, digest, read


# Exercise the real pipe, framed reads, process exit and scratch files. A caller
# can break one item after the first image to test the publication boundary.
RENDERER = r"""
from pathlib import Path
import sys

mode = sys.argv[1]
opts = dict(zip(sys.argv[2::2],sys.argv[3::2],strict=True))
assert opts["--stream"]=="rgba" and opts["--size"]=="1x4"
assert opts["--cuts"]=="0:0,2:2" and opts["--ticks"]=="4"
assert Path(opts["--inputs"]).read_bytes()==b"# played with Auteur: 4 ticks\n"
mix = Path(opts["--mix"])
mix.mkdir()
Path(opts["--hashes"]).write_text("".join(f"{i} {i:016x}\n" for i in range(5)))
rows = "picture\ttick\tlevel\tlocal\thash\tview\n"
for index,tick in enumerate((0,2)):
    state = 1 if mode=="timeline" else tick
    fov = "NaN" if mode=="view" else "48"
    rows += f"{index}\t{tick}\tscene\t{tick}\t{state:016x}\t1 0 4 8 0 0 0 {fov}\n"
    pixels = b"rgba 8 1\n\x00\r\n" + bytes([tick])*4
    if mode=="partial" and tick==2:
        pixels = pixels[:-1]
    sys.stdout.buffer.write(f"sound {tick} bell\nrgba {tick} 16\n".encode()+pixels)
if mode=="partial":
    sys.exit(0)
(mix/"timeline.tsv").write_text(rows)
if mode=="changed":
    Path(opts["--inputs"]).write_text("# replaced\n")
if mode=="source":
    Path("scene.world").write_text("# replaced\n")
print(f"ok tick 4 hash {int(mode!='status')*4:016x}")
if mode=="error":
    sys.exit("late renderer failure")
"""


class StillExport(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        create(self.root/"game","empty")
        self.game = Project(self.root/"game",engine=Path(sys.executable))
        self.take = self.root/"take.log"
        self.take.write_text("# played with a private filename: 4 ticks\n")
        self.out = self.root/"export"

    def test_bad_requests_fail_before_rendering(self):
        with patch.object(Project,"command") as command:
            for bad in ["","1:",",0","1,","+1","-1","1, 2","1.5","2,1","1,01","0,5",
                        "0\n","1:2","0000000",",".join(map(str,range(65)))]:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    journey_stills(self.game,self.take,bad,self.out)
            for flags in [dict(hashes=self.take),dict(size="0x1"),dict(size="3840x2162"),
                          dict(render="bad"),dict(case="smoke")]:
                with self.subTest(flags=flags), self.assertRaises(ValueError):
                    journey_stills(self.game,self.take,"0",self.out,**flags)
            for out in [self.root,self.game.root/"frames"]:
                with self.assertRaises(ValueError):
                    journey_stills(self.game,self.take,"0",out)
            command.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_png_round_trip_keeps_every_channel(self):
        raw = bytes(range(256))*(960*540*4//256)
        writer = Stills(self.root,[0,216000],960,540)
        writer.write(raw)
        writer.write(raw)
        image = (self.root/"tick_000000.png").read_bytes()
        self.assertEqual(image,(self.root/"tick_216000.png").read_bytes())
        self.assertEqual(b"".join(_scanlines(image,960)),raw)

    def capture(self, mode, hashes=None):
        cmd = [sys.executable,"-B","-c",RENDERER,mode]
        with patch.object(Project,"command",return_value=nullcontext(cmd)) as command, \
                patch("shutil.which",return_value=None):
            report = journey_stills(self.game,self.take,"0,2",self.out,hashes=hashes,size="1x4")
            command.assert_called_once_with("run")
        return report

    def test_single_process_without_movie_tools(self):
        report = self.capture("ok")
        self.assertEqual(read(self.out/"report.json"),report)
        self.assertEqual(report["states"],5)
        self.assertEqual(report["matched_states"],0)
        self.assertIsNone(report["recorded_states_sha256"])
        self.assertEqual({p.name for p in self.out.iterdir()},{"report.json","tick_000000.png","tick_000002.png"})
        self.assertEqual([row["tick"] for row in report["stills"]],[0,2])
        for row in report["stills"]:
            raw = b"rgba 8 1\n\x00\r\n"+bytes([row["tick"]])*4
            self.assertEqual(row["rgba_sha256"],sha256(raw).hexdigest())
            self.assertEqual(row["png_sha256"],digest(self.out/row["file"]))

    def test_reference_checks_rows_despite_different_line_endings(self):
        hashes = self.root/"hashes"
        hashes.write_bytes("".join(f"{i} {i:016x}\r\n" for i in range(5)).encode())
        report = self.capture("ok",hashes)
        self.assertEqual(report["matched_states"],5)
        self.assertEqual(report["recorded_states_sha256"],digest(hashes))
        self.assertEqual(report["recording"],digest(self.take))
        self.assertEqual(report["inputs"],sha256(b"# played with Auteur: 4 ticks\n").hexdigest())
        self.assertEqual(report["engine"],digest(self.game.engine))

    def test_late_failures_publish_nothing(self):
        hashes = self.root/"hashes"
        hashes.write_text("".join(f"{i} {i:016x}\n" for i in range(4))+"4 0000000000000005\n")
        before = set(self.root.iterdir())
        for mode,reason in [("partial","Incomplete picture"),("error","late renderer failure"),
                            ("timeline","Wrong timeline entry"),("status","disagrees with final state"),
                            ("view","Invalid level or view"),("source","game or engine changed"),
                            ("changed","Recording changed"),("ok","Recorded state differs at tick 4")]:
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError,reason):
                self.capture(mode,hashes if mode=="ok" else None)
            self.assertEqual(set(self.root.iterdir()),before)
