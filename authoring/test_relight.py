"""Exercise the author-facing lighting study with a small labelled control."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .project import Project, create, digest
from .relight import relight


class LightingStudy(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        create(self.root/"game","empty")
        self.game = Project(self.root/"game")
        self.plan = self.root/"lights.plan"
        self.plan.write_text("level scene\ntake lamp\n7.target 1 1 1\ntake second\n7.target -1 1 1\n")
        self.out = self.root/"export"

    def test_bad_requests_fail_before_rendering(self):
        with patch.object(Project,"command") as command:
            for ticks in ["", "0:1", "3,2", "0,0", "61", "0,1,2,3,4,5,6"]:
                with self.subTest(ticks=ticks), self.assertRaises(ValueError):
                    relight(self.game,self.plan,ticks,self.out,case="smoke")
            for plan in ["","level scene\ntake ../bad","level scene\ntake warm\ntake warm",
                         "level scene\n"+"# "*40000]:
                self.plan.write_text(plan)
                with self.assertRaises(ValueError):
                    relight(self.game,self.plan,"1",self.out,case="smoke")
            command.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_publish_only_complete_matching_camera_pairs(self):
        from .journey_reel import Stills

        def run(action,args,*,stdout,**kwargs):
            self.assertEqual(action,"run")
            options = dict(zip(args[::2],args[1::2],strict=True))
            self.assertEqual(options["--relight"].read_text(),self.plan.read_text())
            self.assertEqual(options["--pictures"],"0,3")
            options["--hashes"].write_text("".join(f"{i} {i:016x}\n" for i in range(61)))
            frames = options["--out"]
            frames.mkdir()
            writer = Stills(frames,[0,3],2,2)
            text = "tick\tlevel\tlocal\tstate\tview\ttake\tpixels\tchanged\tluma_delta\n"
            for tick in (0,3):
                writer.write(bytes([50,51,52,255])*4)
                name = f"tick_{tick:06}"
                for take in ["lamp","second"]:
                    lens = 55 if broken=="lens" and take=="second" else 60
                    key = tick+1 if broken=="state" else tick
                    row = f"{tick}\tscene\t{tick}\t{key:016x}\t1 1 2 3 2 2 2 {lens}\t{take}\t4\t0\t0\n"
                    if broken!="missing":
                        text += row
                    data = (frames/f"{name}.png").read_bytes()
                    (frames/f"{name}_{take}.png").write_bytes(data[:-2] if broken=="truncated" else data)
            (frames/"relight.tsv").write_text(text)
            stdout.write(b"level scene local 60\nok tick 60 hash 000000000000003c\n")

        with patch.object(Project,"run",side_effect=run):
            for broken in ["missing","lens","state","truncated"]:
                with self.subTest(broken=broken), self.assertRaises(ValueError):
                    relight(self.game,self.plan,"0,3",self.out,case="smoke",size="2x2")
                self.assertFalse(self.out.exists())
            broken = None
            result = relight(self.game,self.plan,"0,3",self.out,case="smoke",size="2x2")
        self.assertEqual(result["comparisons"],4)
        self.assertEqual(digest(self.out/"lights.plan"),result["plan"])
        pairs = json.loads((self.out/"pairs.json").read_text())["pairs"]
        self.assertEqual([p["camera"]["tick"] for p in pairs],[0,0,3,3])
        self.assertEqual(pairs[-1]["after"]["state"],"0000000000000003")
        self.assertIn("tick_000003_second.png",(self.out/"index.html").read_text())
