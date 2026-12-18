"""Compare the rule against an independent slab and exercise actual camera motion."""
import json
import math
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from authoring import clearance
from authoring.followcam import test_corner


def reference(a, b):
    # The 30 mm panel sits strictly inside one 100 mm wide column.
    # A conservative coverage test rounds all six faces outward.
    near, far, face = 0., 1., [0, 0, 0]
    for i, (x, y, lo, hi) in enumerate(zip(a, b, (.2, -1.5, -1.1), (.3, 1.6, 1.0))):
        if x == y:
            if x < lo or x > hi:
                return None
            continue
        t0, t1 = sorted(((lo-x)/(y-x), (hi-x)/(y-x)))
        if t0 > near:
            near = t0
            face = [0, 0, 0]
            face[i] = -1 if x < y else 1
        far = min(t1, far)
        if near > far:
            return None
    return near*math.dist(a, b), face


class Coverage(unittest.TestCase):
    def test_signed_oblique_and_parallel_segments(self):
        def vector(p):
            return dict(zip("xyz", p))
        rng = random.Random(56354)
        pairs = [
            ((-9., 0., 0.), (4., 0., 0.)), ((7., 0., 0.), (-6., 0., 0.)),
            ((.24, 0., .1), (12., 0., .1)), ((0., 0., 0.), (.199, 0., 0.)),
            ((.24, -4., 0.), (.24, 4., 0.)), ((-.7, 0., 0.), (-.7, 0., 6.)),
            ((.24, 0., 4.), (.24, 0., -5.)), ((-.6, -1., 1.03), (.6, -1., 1.03)),
        ]
        for _ in range(1200):
            pairs.append(tuple(tuple(rng.uniform(-4, 4) for _ in range(3)) for _ in range(2)))
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            world = folder / "test.world"
            world.write_text("78.body static\n78.collision off\n78.shape box .03 3 2\n"
                             "78.position .25 .02 -.05\nworld.complete\n")
            rules = folder / "rules"
            opts = dict(include="78", minimum=[-2]*3, maximum=[2]*3, cell=.1)
            self.assertIn("occupied", clearance.bake(world, rules, **opts))
            self.assertIn("current", clearance.bake(world, rules, check=True, **opts))
            payload = [[vector(a),vector(b)] for a,b in pairs]
            program = "\n".join(f.read_text() for f in sorted(rules.glob("*.ts")))
            program += "\nconst pairs=" + json.dumps(payload)
            program += """
console.log(JSON.stringify(pairs.map(([a,b])=>clearanceProbe(bakedClearance,a,b))))
"""
            result = subprocess.run(["node","--input-type=commonjs-typescript","-"],
                                    input=program, capture_output=True, check=True,
                                    text=True, timeout=15)
        rows = json.loads(result.stdout)
        self.assertEqual(len(rows), len(pairs))
        front = 0
        for (a,b), hit in zip(pairs, rows):
            expected = reference(a,b)
            self.assertEqual(bool(hit), bool(expected), (a,b,hit,expected))
            if hit:
                front += 1
                dist, normal = expected
                self.assertAlmostEqual(hit["distance"],dist,delta=1e-10)
                self.assertEqual(hit["normal"],vector(normal))
        self.assertGreater(front, 145)

    def test_camera_finishes_a_turn_past_visible_walls_with_collision_disabled(self):
        test_corner.BlindCorner().turn(art=True)
