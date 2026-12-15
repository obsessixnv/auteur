"""Measure effective user observations through the same gate as the pose importer."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from .gestures import calibrate, samples
from .project import ROOT, Project, create, digest, inventory, write_json
from .test_gestures import frame, poses


class CameraCheck(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)/"game"
        self.path = Path(work.name)/"poses.json"
        create(self.root,"empty")
        (self.root/"play.keys").write_text("w jump 2\na lean 2\n")
        self.game = Project(self.root)

    def report(self,data):
        write_json(self.path,data)
        return calibrate(self.game,"smoke",self.path)

    def test_distance_and_visibility(self):
        # The higher 1 ms frame gets replaced at the same tick.
        data = poses(frame(1,.01),frame(2,.21),frame(40,.29))
        data["controls"]["2:lean"] = dict(point="wrist",right_of="shoulder")
        data["frames"][1]["joints"]["wrist"][0] = .5
        data["frames"][1]["joints"]["private"] = [.12,.34,.56]
        write_json(self.path,data)
        before = inventory(self.root)
        env = dict(os.environ,AUTEUR_ENGINE=str(self.root/"missing"))
        p = subprocess.run([ROOT/"auteur","calibrate",self.root,self.path,"--case","smoke"],
                           text=True,capture_output=True,env=env,timeout=30)
        self.assertEqual(p.returncode,1,p.stderr)
        summary = json.loads(p.stdout)
        self.assertEqual(summary["pose_sha256"],digest(self.path))
        self.assertFalse(summary["passed"])
        self.assertNotIn("private",p.stdout)
        self.assertEqual(summary["coalesced"],1)
        jump,lean = (summary["controls"][k] for k in ("2:jump","2:lean"))
        self.assertEqual(jump["peak"],dict(ms=2,distance=.09,shortfall=.01))
        self.assertEqual(jump["issues"],["below_press"])
        self.assertEqual(lean["issues"],[])
        self.assertEqual(lean["peak"]["distance"],.1)
        self.assertEqual(before,inventory(self.root))

    def test_release_deadline(self):
        measured = self.report(poses(frame(1,.2),frame(116,.26)))
        self.assertTrue(measured["passed"])
        delayed = self.report(poses(frame(1,.2),frame(117,.26)))["controls"]["2:jump"]
        self.assertEqual(delayed["issues"],["timeout"])
        self.assertEqual(delayed["first_timeout"],dict(tick=7,last_reliable_ms=1,deadline_ms=116))
        end = self.report(poses(frame(983,.2)))["controls"]["2:jump"]
        self.assertEqual(end["issues"],["held_at_end"])

    def test_clip_handoff_and_timeout(self):
        write_json(self.path,poses(frame(0,.1)))
        def check(*args,status=0):
            p = subprocess.run([ROOT/"auteur","calibrate",self.root,self.path,"--case","smoke",*args],
                               env=dict(os.environ,AUTEUR_ENGINE=str(self.root/"missing")),
                               text=True,capture_output=True,timeout=30)
            self.assertEqual(p.returncode,status,p.stderr)
            return json.loads(p.stdout) if status!=2 else None

        self.assertNotIn("clip",check(status=1))
        handoff = check("--for","6")
        self.assertEqual(handoff["clip"],dict(at=0,ticks=6,resumes=True,held=["2:jump"]))
        self.assertEqual(handoff["controls"]["2:jump"]["held_ticks"],6)
        delayed = check("--at","12","--for","7",status=1)
        self.assertEqual(delayed["controls"]["2:jump"]["first_timeout"]["tick"],6)
        self.assertEqual(delayed["controls"]["2:jump"]["issues"],["timeout"])
        last = check("--at","54","--for","6",status=1)
        self.assertFalse(last["clip"]["resumes"])
        self.assertEqual(last["controls"]["2:jump"]["issues"],["held_at_end"])
        for args in [("--at","3"),("--for","0"),("--at","-1","--for","1"),("--at","59","--for","2")]:
            check(*args,status=2)
        write_json(self.path,poses(frame(0,.1),frame(100,.4)))
        check("--for","6",status=2)  # The release is exactly on the first excluded tick.

    def test_unreliable(self):
        data = poses(dict(ms=0,joints={}),dict(ms=1,joints=dict(shoulder=[0,.3,1])),
                     dict(ms=33,joints=dict(wrist=[0,.2,1])),*(frame(t,.2,.69) for t in range(50,350,25)))
        row = self.report(data)["controls"]["2:jump"]
        self.assertEqual(row["issues"],["no_confident_pair"])
        self.assertEqual((row["missing_point"],row["missing_reference"],row["neither"],row["weak"]),(1,1,1,12))
        self.assertEqual(len(row["review"]),8)
        self.assertEqual(row["review"][0],dict(ms=1,issue="missing_point"))
        self.assertNotIn("peak",row)
        with self.assertRaisesRegex(ValueError,"No confident"):
            samples(data,60,{"2:jump"})
        with self.assertRaisesRegex(ValueError,"outside"):
            self.report(poses(frame(984,.1)))
