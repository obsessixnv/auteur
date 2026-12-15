"""Fit two planar hinges without touching the actor or calling a model."""
import json
import math
from pathlib import Path
import subprocess
import tempfile
import unittest

from .arm import clip
from .project import Project, ROOT, create, digest, inventory, read, write_json


class Arm(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root,self.poses,self.out = base/"small game",base/"side.json",base/"result"
        create(self.root,"empty")
        self.world = self.root/"scene.world"
        info = self.world.read_text().split("world.complete")[0]
        for joint in (2,3):
            info += (f"{joint}.joint revolute {joint+4} {joint+5}\n{joint}.axis 1 0 0\n"
                     f"{joint}.limits -2.9 1.3\n{joint}.motor 32 340 5 0 0\n")
        info += "2.anchor2 0 .16 0\n3.anchor1 0 -.16 0\n3.anchor2 0 .17 0\n"
        self.world.write_text(info+"world.complete\n")
        self.game = Project(self.root)
        def frame(ms):
            return dict(ms=ms,joints=dict(shoulder=[.3,.3,1],elbow=[.4,.5,.7],wrist=[.5,.3,.9]))
        self.data = dict(format=1,controls={},frames=[frame(ms) for ms in range(0,401,50)])
        write_json(self.poses,self.data)

    def bake(self, facing="right", joints="2,3", out=None):
        return clip(self.game,self.poses,"scene",joints,"200x100",facing,25,out)

    def test_annotate_without_controls(self):
        before = inventory(self.root)
        def run(*options):
            return subprocess.run([ROOT/"auteur","annotate",self.root,*options,"--out",self.out],
                                  capture_output=True,text=True,timeout=10)
        for opts in [[],["--arm"],["--arm","--for","12"],["--arm","--case","smoke","--for","20"],
                     [self.poses,"--arm","--for","162"],[self.poses,"--for","162","--case","smoke"]]:
            self.assertEqual(run(*opts).returncode,2)
            self.assertFalse(self.out.exists())
        proc = run("--arm","--for","162")
        self.assertEqual(proc.returncode,0,proc.stderr)
        page = (self.out/"index.html").read_text()
        info = json.loads(page.split('id="config">',1)[1].split('</script>',1)[0])
        self.assertEqual(info,dict(format=1,title="Untitled",case="Arm",arm=True,maxGapMs=100,controls={},ticks=162))
        self.assertEqual(inventory(self.root),before)

    def test_command_and_reflection(self):
        before = inventory(self.root)
        report = json.loads(subprocess.check_output([ROOT/"auteur","arm-clip",self.root,self.poses,
              "--size","200x100","--stage","scene","--facing","right","--joints","2,3","--for","25",
              "--out",self.out],timeout=10))
        result = read(self.out/"arm.json")
        self.assertEqual(len(result["targets"]),25)
        self.assertEqual(report["helper_sha256"],digest(self.out/"arm.ts"))
        a,b = result["targets"][12]
        self.assertAlmostEqual(a,-math.pi/4)
        self.assertAlmostEqual(b,-math.pi/2)
        self.assertEqual([result["weights"][i] for i in [0,3,6,12,24]],[0,.5,1,1,0])
        for frame in self.data["frames"]:
            for point in frame["joints"].values():
                point[0] = 1-point[0]
        write_json(self.poses,self.data)
        flipped = self.bake("left")
        self.assertEqual(report["ranges"],flipped["ranges"])
        self.assertEqual(inventory(self.root),before)
        with self.assertRaisesRegex(ValueError,"Already exists"):
            self.bake("left",out=self.out)

    def test_confidence_wrap_and_missing_data(self):
        # The forearm crosses the negative pi branch. Flexion stays small.
        f = self.data["frames"]
        for frame in f:
            frame["joints"].update(elbow=[.35,.1,1],wrist=[.34,.01,1])
        f[1]["joints"]["shoulder"][2]=.69
        write_json(self.poses,self.data)
        report = self.bake()
        self.assertEqual((report["skipped"],report["largest_gap_ms"]),(1,100))
        self.assertAlmostEqual(report["ranges"][1][0],-math.atan(.5)-math.atan(2/9))
        del f[2]["joints"]["wrist"]
        write_json(self.poses,self.data)
        with self.assertRaisesRegex(ValueError,"between 0 and 150 ms"):
            self.bake(out=self.out)
        self.assertFalse(self.out.exists())

    def test_start_and_end_coverage(self):
        frames = self.data["frames"]
        self.data["frames"] = frames[1:]
        write_json(self.poses,self.data)
        with self.assertRaisesRegex(ValueError,"at 0 ms"):
            self.bake()
        self.data["frames"] = frames[:-2]
        write_json(self.poses,self.data)
        self.assertEqual(self.bake()["last_ms"],300)
        frames[-3]["ms"] = 299
        write_json(self.poses,self.data)
        with self.assertRaisesRegex(ValueError,"Last complete pose at 299 ms"):
            self.bake()

    def test_detect_rest_axis_before_writing_a_motor(self):
        original = self.world.read_text()
        # The same joint IDs, axes and limits can describe an arm that
        # reaches forward at rest. A quarter turn would send it overhead.
        for first,second in [("0 0 .16","0 .17 0"),("0 -.16 0","0 0 -.17"),("0 .16 0","0 .17 0")]:
            self.world.write_text(original.replace("0 -.16 0",first).replace("0 .17 0",second))
            with self.assertRaisesRegex(ValueError,"local -Y"):
                self.bake(out=self.out)
            self.assertFalse(self.out.exists())

    def test_reject_a_wrong_rig_or_track(self):
        with self.assertRaisesRegex(ValueError,"attached"):
            self.bake(joints="3,2")
        with self.assertRaisesRegex(ValueError,"outside"):
            self.bake(facing="left")
        with self.assertRaisesRegex(ValueError,"outside"):
            self.bake(out=self.root/"rules/extra")
        source = self.world.read_text()
        for old,new in (("2.axis 1 0 0","2.axis 0 1 0"),("3.limits -2.9","3.limits -0.5"),
                        ("2.joint revolute","2.joint spherical"),("3.motor","3.damping")):
            self.world.write_text(source.replace(old,new))
            with self.assertRaises(ValueError):
                self.bake()
        self.world.write_text(source)
        self.data["frames"][1]["joints"]["elbow"] = [.3,.3,1]
        write_json(self.poses,self.data)
        with self.assertRaisesRegex(ValueError,"one pixel"):
            self.bake()
