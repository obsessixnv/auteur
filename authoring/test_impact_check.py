"""Sampled contact geometry and unmodified campaign controls."""
import json
import math
from pathlib import Path
import random
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .impact_check import ZERO, impact_check, segment_distance, selection, summarize, transform
from .project import ROOT, Project, create, digest, inventory


class Geometry(unittest.TestCase):
    def test_points_parallel_interior_crossing_and_skew(self):
        a,b = (0,0,0),(2,0,0)
        self.assertEqual(segment_distance(a,a,(3,4,0),(3,4,0)),5)
        self.assertEqual(segment_distance(a,b,(1,1,0),(1,1,0)),1)
        self.assertEqual(segment_distance(a,b,(.5,2,0),(3,2,0)),2)
        self.assertEqual(segment_distance(a,b,(1,-2,0),(1,2,0)),0)
        self.assertEqual(segment_distance(a,b,(1,-1,3),(1,21,3)),3)
        self.assertEqual(segment_distance(a,b,b,a),0)
        self.assertAlmostEqual(segment_distance(a,b,(1,1e-8,0),(0,-1e-8,0)),0)

    def test_symmetry_and_bounds_against_sampled_segments(self):
        gen = random.Random(745)
        for _ in range(120):
            a,b,c,d = [tuple(gen.uniform(-4,4) for _ in range(3)) for _ in range(4)]
            closest = segment_distance(a,b,c,d)
            self.assertAlmostEqual(closest,segment_distance(d,c,a,b),places=11)
            def samples(x,y):
                return [tuple(i+(j-i)*t/20 for i,j in zip(x,y)) for t in range(21)]
            grid = min(math.dist(x,y) for x in samples(a,b) for y in samples(c,d))
            self.assertLessEqual(closest,grid+1e-10)
            self.assertLessEqual(grid-closest,(math.dist(a,b)+math.dist(c,d))/40+1e-10)

    def test_quaternion_moves_a_local_point_forward(self):
        q = math.sqrt(.5)
        p = transform((0,q,0,q),(0,0,-1))
        self.assertAlmostEqual(p[0],-1)
        self.assertAlmostEqual(p[2],0)


def query(**changes):
    defaults = dict(body="1",parts=["tip="+ZERO],target="body:2",shape=ZERO,rise="hits",
                    fall=None,at=None,watch=None,radius=2,limit=1)
    defaults.update(changes)
    return defaults


def result(rows,first=0,**changes):
    args = query(**changes)
    _,bodies,tools,origin,shape = selection(**args)
    return summarize(rows,first,bodies=bodies,tools=tools,origin=origin,shape=shape,
                     **{k:args[k] for k in ("rise","fall","at","radius","limit")})


def sample(t,position,hits=0,local=None,other=True):
    poses = f"1 {position} 0 0 0 0 0 1"
    if other:
        poses += " 2 0 0 0 0 0 0 1"
    return t, "east", t if local is None else local, {"hits":hits}, poses, f"{t:016x}"


class Windows(unittest.TestCase):
    def test_separated_then_touching_and_example_limit(self):
        rows = [sample(0,3),sample(1,2,1),sample(2,0,2),sample(3,0,3,other=False)]
        r = result(rows)
        self.assertEqual((r["events"],r["separated"],r["touching"],r["unavailable"],r["omitted"]),(3,1,1,1,2))
        part = r["examples"][0]["parts"]["tip"]
        self.assertEqual(part,dict(at_m=2.,measured=3,first_touch=2,minimum_m=0.,nearest=2,offset=1))

    def test_prior_picture_and_nearest_tie(self):
        report = result([sample(0,0),sample(1,1,1),sample(2,0,1)])
        self.assertEqual(report["examples"][0]["parts"]["tip"]["offset"],-1)
        r = result([sample(0,5),sample(1,2),sample(2,1)],rise=None,at=0,radius=0)
        self.assertEqual(r["examples"][0]["parts"]["tip"]["measured"],1)

    def test_no_contact_across_same_level_restart_or_start(self):
        rows = [sample(0,3),sample(1,2,1),sample(2,0,2,local=0),sample(3,1,3,local=1)]
        report = result(rows,limit=4)
        self.assertEqual(report["events"],2)
        self.assertEqual(report["examples"][0]["parts"]["tip"]["minimum_m"],2.)
        self.assertEqual(result(rows,first=1)["events"],1)
        report = result(rows,first=3,at=3,rise=None)
        self.assertEqual(report["examples"][0]["parts"]["tip"]["measured"],1)

    def test_missing_body_is_distinct_from_clearance(self):
        r = result([sample(0,0),sample(1,0,1,other=False)])
        self.assertIsNone(r["examples"][0]["touching"])
        self.assertEqual((r["measured"],r["separated"],r["unavailable"]),(0,0,1))

    def test_refuse_bad_queries_and_broken_samples(self):
        for invalid in [dict(at=0),dict(rise=None),dict(body="2"),dict(body="02"),
                        dict(body=str(2**64)),dict(rise="1"),dict(target="x,3"),
                        dict(shape="0,0,0,0,0,0,-1"),dict(shape="0,0,0,0,0,nan,1"),
                        dict(parts=["tip="+ZERO]*2),dict(parts=[]),dict(radius=61),
                        dict(limit=True),dict(watch="x,x"),dict(watch=",".join("a"+str(x) for x in range(23)))]:
            with self.subTest(data=invalid), self.assertRaises(ValueError):
                selection(**query(**invalid))
        for raw in ["1 1", "3 0 0 0 1 0 0 0","1 0 0 inf 0 0 0 1","1 0 0 0 0 0 0 1 "*2]:
            with self.assertRaises(ValueError):
                result([(0,"east",0,{"hits":1},raw,"abc")])
        with self.assertRaisesRegex(ValueError,"outside"):
            result([sample(0,0)],at=1,rise=None)
        with self.assertRaisesRegex(ValueError,"absent"):
            result([sample(0,0)],rise="oops")


class NativeImpacts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        path = root/"a game"
        create(path,"empty")
        world = path/"scene.world"
        world.write_text("8.body static\n8.shape ball .2\n8.collision off\n8.position -3 0 0\n"
                         "9.body static\n9.shape ball .2\n9.position 0 0 0\n"
                         "value.hp 3\nvalue.x 0\nvalue.z 0\n"+world.read_text())
        (path/"rules/main.ts").write_text("""
        rule("measure", w => {
            if (w.tick<4) w.body(8)!.place(w.tick-2,0,0)
            if (w.tick===1 || w.tick===5) w.set("hp", w.value("hp")-1)
            if (w.tick===4) w.remove(8)
        })
        """)
        self.game = Project(path)
        self.take = root/"take.log"
        self.take.write_text("# played with Auteur: 8 ticks\n0 1 +up\n1 1 -up\n")
        self.hashes = root/"states"
        self.game.run("run",["--inputs",self.take,"--ticks","8","--hashes",self.hashes],
                      capture_output=True,timeout=60)
        self.opts = dict(body="8",target="body:9",parts=["point=1,0,0,1,0,0,.125","base="+ZERO],
                         fall="hp",recording=self.take,hashes=self.hashes)

    def test_cli_measures_pose_and_removal_without_writing_source(self):
        before = inventory(self.game.root)
        command = [ROOT/"auteur","impact-check",self.game.root,"--recording",self.take,"--hashes",self.hashes,
                   "--fall","hp","--target","x,0,z","--body","8","--part",self.opts["parts"][0],
                   "--part",self.opts["parts"][1]]
        proc = subprocess.run(command,text=True,capture_output=True,timeout=60)
        self.assertEqual(proc.returncode,0,proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["matched_states"],9)
        self.assertEqual(report["stamp"]["observed_states"],digest(self.hashes))
        self.assertEqual((report["events"],report["touching"],report["unavailable"]),(2,1,1))
        touch,absent = report["examples"]
        self.assertEqual((touch["picture"],touch["touching"],absent["touching"]),(2,["point"],None))
        self.assertEqual(touch["parts"]["point"]["at_m"],-.125)
        self.assertEqual(touch["parts"]["base"]["offset"],1)
        self.assertEqual(impact_check(self.game,**self.opts)["per_part"],report["per_part"])
        self.assertEqual(inventory(self.game.root),before)

    def test_mismatch_after_window_and_unsupported_engine(self):
        raw = self.hashes.read_text()
        self.hashes.write_text(raw[:raw.rindex(" ")+1]+"0000000000000000\n")
        with self.assertRaisesRegex(ValueError,"tick 8"):
            impact_check(self.game,**self.opts,radius=0,limit=1)
        with patch.object(self.game,"run",side_effect=subprocess.CalledProcessError(
                1,["run"],stderr="eng: --watch needs 1–24 distinct value names of up to 63 characters, or - for inputs alone\n")):
            with self.assertRaisesRegex(ValueError,"does not support"):
                impact_check(self.game,**self.opts)
