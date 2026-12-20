"""A broken edge is shared by its adjoining faces, even after glTF quantisation."""

from collections import Counter
from pathlib import Path
import tempfile
import unittest

from authoring.test_architecture import indexed
from . import build
from .space import cross, dot, sub


def drawing(seed=0, **options):
    stone = dict(op="ashlar", size=[.67,.184,.731], bevel=.034, pitch=.079, wear=1)
    stone.update(options)
    return dict(name="test", seed=seed, version=1, budget=13_000,
                materials={"stone": dict(slot=0, span=1.57, resolution=32)},
                assemblies=[dict(id=100, name="wall", material="stone", items=[stone])])


class Ashlar(unittest.TestCase):
    def make(self, seed=0, blockout=False, **options):
        with tempfile.TemporaryDirectory() as work:
            dest = Path(work)/"bake"
            build(drawing(seed, **options), dest, blockout=blockout)
            return indexed(dest/"test/mesh_100.gltf")

    def test_six_faces_are_closed_and_hold_their_planes(self):
        for size, bevel, pitch in [
                ((.677,.231,.566), .041, .092),
                ((1.701,.101,.473), .02, .087),
                ((.435,.48,.276), .001, .324),
                ((.035,.035,.035), .0077, .015)]:
            for seed in range(4):
                with self.subTest(size=size, seed=seed):
                    mesh, faces = self.make(seed, size=size, bevel=bevel, pitch=pitch)
                    self.assertLessEqual(len(faces), 12_288)
                    edges = Counter()
                    for side in faces:
                        a,b,c = (mesh[i][:3] for i in side)
                        n = cross(sub(b,a),sub(c,a))
                        self.assertGreater(dot(n,a),0.)
                        edges.update(((a,b),(b,c),(c,a)))
                    self.assertTrue(all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()))
                    for axis, span in enumerate(size):
                        for sign in (-1,1):
                            v = max(mesh,key=lambda v: sign*v[axis])
                            self.assertAlmostEqual(sign*v[axis],span*.5,places=6)
                            self.assertTrue(any(abs(p[axis]-sign*span*.5)<1e-6 and
                                                p[(axis+1)%3]==p[(axis+2)%3]==0 for p in mesh))

    def test_a_chipped_stone_survives_repeat_builds(self):
        stone = self.make(170)
        self.assertEqual(stone,self.make(170))
        self.assertNotEqual(stone,self.make(171))
        self.assertNotEqual(stone,self.make(170,wear=0))
        mesh, faces = self.make(170,blockout=True)
        self.assertEqual(len(faces),12)
        for axis in range(3):
            self.assertEqual(max(v[axis] for v in mesh),max(v[axis] for v in stone[0]))

    def test_reject_overdense_and_malformed_cuts_also_in_blockout(self):
        for item in (dict(size=[0,.3,.3]),dict(bevel=.042),dict(bevel=True),
                     dict(pitch=.014),dict(size=[2.6,.33,.32]),
                     dict(wear=float("nan")),dict(wear=1.05)):
            for mode in (True,False):
                with self.subTest(item=item,mode=mode), self.assertRaisesRegex(ValueError,"ashlar"):
                    self.make(blockout=mode, **item)
