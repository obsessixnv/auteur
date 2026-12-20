"""Rehearse hand-authored joint samples with no sensor, renderer or model."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from . import evidence
from .gestures import annotate, gestures, samples
from .project import ROOT, Project, digest, inventory, read, write_json


def frame(ms,y,confidence=1,reference=1):
    return dict(ms=ms,joints={"wrist":[0.2,y,confidence],"shoulder":[0.4,0.3,reference]})


def poses(*frames):
    return dict(format=1,controls={"2:jump":dict(point="wrist",above="shoulder")},frames=list(frames))


def review(out):
    page = (out/"index.html").read_text(encoding="utf-8")
    return json.loads(page.split('id="data">',1)[1].split('</script>',1)[0])


class Gestures(unittest.TestCase):
    def test_confidence_and_boundaries(self):
        # At 1 ms the input cannot start until tick 1. Confidence must reach the
        # threshold on both joints. The middle of the band retains the last state.
        data = poses(frame(0,0.1,reference=0.69),frame(1,0.20,0.70,0.70),
                     frame(17,0.23),frame(34,0.26,0.1),frame(50,0.26),frame(67,0.23))
        raw,info = samples(data,9,{"2:jump"})
        self.assertEqual(raw,[{},{"2:jump":1},{"2:jump":1},{},{},{},{},{},{}])
        self.assertEqual(info["coalesced"],1)
        self.assertEqual(info["controls"]["2:jump"]["reliable"],4)
        self.assertEqual(info["controls"]["2:jump"]["presses"],1)
        self.assertEqual(info["controls"]["2:jump"]["timeouts"],0)

    def test_missing_and_independent_releases(self):
        data = poses(frame(0,0.1),frame(50,0.5,0.69),dict(ms=90,joints={}),frame(117,0.23))
        data["controls"]["1:tap"] = dict(point="other",above="shoulder")
        data["frames"][0]["joints"]["other"] = [0.8,0.1,0.75]
        data["frames"][1]["joints"]["other"] = [0.8,0.4,0.9]
        track = {}
        data["frames"][0]["joints"]["unmapped"] = [0.2,0.3,1]
        raw,info = samples(data,10,{"2:jump","1:tap"},track=track)
        self.assertNotIn("unmapped",track["frames"][0]["joints"])
        self.assertEqual(track["frames"][3]["weak"],1)
        self.assertEqual(track["held"],[3]*3+[1]*3+[0]*4)
        self.assertEqual(track["timeouts"],{6:1})
        self.assertEqual(raw,[{"1:tap":1,"2:jump":1}]*3+[{"2:jump":1}]*3+[{}]*4)
        self.assertEqual(info["controls"]["2:jump"]["timeouts"],1)
        self.assertEqual(info["controls"]["1:tap"]["timeouts"],0)

    def test_directional_pairs(self):
        controls = {"2:left":{"left_of":"hips","point":"head"},
                    "2:right":dict(point="head",right_of="hips"),
                    "1:up":dict(point="head",above="hips"),
                    "1:down":dict(point="head",below="hips")}

        def lean(ms,x,y):
            return dict(ms=ms,joints=dict(head=[x,y,.70],hips=[.5,.5,1]))

        # Positive x means screen right. Positive y means down. Exact 0.10
        # and 0.04 boundaries apply independently on each axis.
        data = dict(format=1,controls=controls,frames=[
            lean(0,.4,.5),lean(1,.43,.6),lean(17,.46,.57),lean(34,.6,.54),
            lean(51,.57,.4),lean(67,.54,.43),lean(84,.5,.46)])
        track = {}
        raw,info = samples(data,8,set(controls),track=track)
        self.assertEqual(raw,[{"2:left":1},{"2:left":1,"1:down":1},{"1:down":1},
                              {"2:right":1},{"2:right":1,"1:up":1},{"1:up":1},{},{}])
        self.assertEqual(track["held"],[1,9,8,2,6,4,0,0])
        for key,spec in controls.items():
            self.assertEqual(info["controls"][key],
                             dict(spec,reliable=7,presses=1,held_ticks=2,timeouts=0))

    def test_direction_requires_one_distinct_reference(self):
        for spec in (dict(point="wrist"),dict(point="wrist",near="shoulder"),
                     dict(point="wrist",left_of="shoulder",above="shoulder"),
                     dict(left_of="wrist",below="shoulder"),
                     dict(point="wrist",right_of="wrist"),dict(point="wrist",below=None)):
            data = poses(frame(0,.1))
            data["controls"]["2:jump"] = spec
            with self.subTest(spec=spec), self.assertRaisesRegex(ValueError,"point|joint"):
                samples(data,10,{"2:jump"})

    def test_bad_evidence(self):
        bad = [
            poses(),poses(frame(-1,0.1)),poses(frame(True,0.1)),poses(frame(0.5,0.1)),
            poses(frame(0,0.1),frame(0,0.2)),poses(frame(2,0.1),frame(1,0.2)),
            poses(frame(0,0.1),frame(151,0.5)),  # Tick 10 is outside a ten-tick input.
            poses(frame(150,0.1)),              # Last input tick still held.
            poses(frame(0,0.22)),poses(frame(0,0.1,0.69)),poses(frame(0,0.1,reference=0.69)),
            poses(frame(0,float("nan"))),poses(frame(0,True)),poses(frame(0,1.1)),
            poses(dict(ms=0,joints={"wrist":[0.5,0.5]})),poses(dict(ms=0,joints={})),
            dict(poses(frame(0,0.1)),format=True),dict(poses(frame(0,0.1)),shell="bad")]
        for data in bad:
            with self.subTest(data=data), self.assertRaises(ValueError):
                samples(data,10,{"2:jump"})
        with self.assertRaisesRegex(ValueError,"bound"):
            samples(poses(frame(0,0.1)),10,{"1:jump"})

    def test_manual_video_page(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = folder/"garden"
            subprocess.run([sys.executable,"-B",ROOT/"fixtures/moonwell/make.py",game],
                           check=True,capture_output=True,timeout=140)
            config = ROOT/"authoring/gestures/moonwell.json"
            out = folder/"annotation"
            source = Project(game)
            before = inventory(game)
            subprocess.run([ROOT/"auteur","annotate",game,config,"--case","orchid","--out",out],
                           check=True,capture_output=True,timeout=30)
            page = (out/"index.html").read_text()
            info = json.loads(page.split('id="config">',1)[1].split('</script>',1)[0])
            self.assertEqual(info,dict(format=1,controls=read(config)["controls"],case="orchid",
                                       title=source.data["title"],ticks=source.cases["orchid"]["ticks"]))
            short = folder/"only-controls.json"
            write_json(short,dict(format=1,controls=info["controls"]))
            self.assertEqual(annotate(source,"orchid",short,folder/"manual").read_text(),page)
            for path in (game/"mistake",out):
                with self.assertRaises(ValueError):
                    annotate(source,"orchid",short,path)
            write_json(short,poses())
            with self.assertRaisesRegex(ValueError,"bound"):
                annotate(source,"orchid",short,folder/"bad")
            self.assertEqual(inventory(game),before)

    def test_moonwell(self):
        file = ROOT/"authoring/gestures/moonwell.json"
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            game = folder/"garden"
            subprocess.run([sys.executable,"-B",ROOT/"fixtures/moonwell/make.py",game],
                           check=True,capture_output=True,timeout=140)
            source = Project(game)
            before = inventory(game)
            reference = evidence.check(source,"orchid")
            out = folder/"proposed"
            trial = subprocess.run([ROOT/"auteur","gestures",game,file,"--case","orchid","--out",out],
                                   capture_output=True,check=True,text=True,timeout=120)
            report = json.loads(trial.stdout)
            self.assertTrue(report["passed"])
            self.assertEqual(report["result"]["result"],"won")
            self.assertEqual(report["result"]["score"],302)
            self.assertEqual(report["result"]["hash"],reference["hash"])
            self.assertEqual(report["result"]["peaks"]["decision"],13)
            self.assertEqual(report["controls"]["1:slot0"]["presses"],5)
            self.assertEqual(report["controls"]["1:slot1"]["presses"],2)
            self.assertEqual(report["controls"]["1:slot2"]["presses"],6)
            self.assertTrue(all(stat["timeouts"]==0 for stat in report["controls"].values()))
            self.assertEqual(report["pose_sha256"],digest(file))
            self.assertEqual(report["proposed_sha256"],digest(out/"take.log"))
            self.assertNotEqual(report["proposed_sha256"],digest(game/"takes/orchid.log"))
            self.assertEqual(report,read(out/"report.json"))
            page = review(out)
            self.assertEqual(page["report"],report)
            self.assertEqual(page["frames"]["48"]["ms"],800)
            self.assertEqual(page["held"][47:57],[0]+[1]*8+[0])
            self.assertEqual(page["held"][102],2)
            self.assertEqual(page["held"][156],4)
            self.assertEqual(page["timeouts"],{})
            self.assertEqual(gestures(source,"orchid",file),report)
            repeat = folder/"repeat"
            self.assertEqual(gestures(source,"orchid",file,repeat),report)
            self.assertEqual(inventory(repeat),inventory(out))
            for path in (game/"proposed",out):
                with self.assertRaises(ValueError):
                    gestures(source,"orchid",file,path)
            # Replace just the tenth play's knee lift with a wrist lift.
            # Keep the failed attempt available for diagnosis.
            invalid = folder/"poses.json"
            proposal = read(file)
            for i in range(3):
                proposal["frames"][27+i]["joints"] = proposal["frames"][i]["joints"]
            write_json(invalid,proposal)
            lost = gestures(source,"orchid",invalid,folder/"loss")
            self.assertFalse(lost["passed"])
            self.assertEqual(lost["result"]["result"],"lost")
            self.assertEqual(lost["result"]["peaks"]["blooms"],2)
            self.assertEqual(lost,read(folder/"loss/report.json"))
            self.assertEqual(lost,review(folder/"loss")["report"])
            proposal["controls"]["1:unknown"] = proposal["controls"].pop("1:slot0")
            write_json(invalid,proposal)
            with self.assertRaisesRegex(ValueError,"bound"):
                gestures(source,"orchid",invalid,folder/"rejected")
            self.assertFalse((folder/"rejected").exists())
            self.assertEqual(before,inventory(game))
