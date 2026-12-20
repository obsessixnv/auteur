"""An uneven paving pattern should make a closed, repeatable walking surface."""
from collections import Counter
from math import hypot
from pathlib import Path
import tempfile
import unittest

from authoring.test_architecture import indexed
from . import build, read
from .test_paving import path


class Fieldstone(unittest.TestCase):
    def test_slabs_keep_the_support_and_share_no_edges(self):
        drawing = path()
        lane = drawing["assemblies"][0]["items"][0]
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            build(drawing, folder/"regular")
            lane.update(irregular=True, variation=.45, fracture=1.)
            build(drawing, folder/"fragments")
            lane["fracture"] = 0.
            build(drawing, folder/"cells")
            build(drawing, folder/"copy")
            build(drawing, folder/"block", blockout=True)
            regular = (folder/"regular/navigation.ts").read_bytes()
            for name in ("cells", "fragments", "block"):
                self.assertEqual(regular, (folder/name/"navigation.ts").read_bytes())
                report = read(folder/name/"navigation.json")
                self.assertLess(report["paths"][0]["max_error"], .01)

            def mesh(name):
                return indexed(folder/name/"yard/mesh_100.gltf")

            self.assertEqual(mesh("cells"),mesh("copy"))
            self.assertNotEqual(mesh("cells"),mesh("regular"))
            for name in ("cells","fragments"):
                vertices, triangles = mesh(name)
                edges = Counter()
                for tri in triangles:
                    a, b, c = (vertices[i][:3] for i in tri)
                    edges.update([(a,b),(b,c),(c,a)])
                self.assertTrue(all(n == 1 and edges[b,a] == 1 for (a,b),n in edges.items()))
                self.assertTrue(all(abs(x)<=2 and abs(y)<=.160001 and abs(z)<=2.5
                                    for x,y,z,*_ in vertices))
                # None of the stones can acquire a different cell's texture.
                for tri in triangles[12:]:
                    for k in (6,7):
                        self.assertEqual(len({int(vertices[j][k]*4) for j in tri}),1)

    def test_joints_keep_their_width_in_metres(self):
        from random import Random
        from .fieldstone import cells
        for w,h,m,n in ((4.,9.,5,7), (5.,.13,1,16), (.104,1.,7,1), (12.,1.,3,8)):
            joint = .2*min(w/n,h/m)
            for seed in range(5):
                stones = dict(cells(Random(seed),w,h,m,n,joint,.45))
                self.assertEqual(len(stones),m*n+m//2)
                for key, cell in stones.items():
                    self.assertGreaterEqual(len(cell),3)
                    for i,(x,y) in enumerate(cell):
                        self.assertLessEqual(abs(x), (w-joint)/2+1e-8)
                        self.assertLessEqual(abs(y), (h-joint)/2+1e-8)
                        q,r = cell[i-1]
                        self.assertGreater(hypot(q-x,r-y),1e-6)
                    for other, points in stones.items():
                        if other>=key:
                            continue
                        # All points of one convex cell lie beyond a
                        # separating axis or outside the rounded corner.
                        self.assertGreaterEqual(_gap(cell,points),joint-1.e-8)

    def test_irregular_requires_a_boolean_and_flagstone(self):
        drawing = path()
        lane = drawing["assemblies"][0]["items"][0]
        with tempfile.TemporaryDirectory() as work:
            for value in (0, 1, None, "true"):
                lane["irregular"] = value
                with self.assertRaisesRegex(ValueError,"irregular"):
                    build(drawing,Path(work)/"invalid")
            lane["irregular"] = True
            drawing["materials"]["flags"]["kind"] = "stone"
            with self.assertRaisesRegex(ValueError,"irregular needs a flagstone"):
                build(drawing,Path(work)/"other")


def _gap(a,b):
    def distance(x,y,shape):
        result = float("inf")
        for i,(u,v) in enumerate(shape):
            p,q = shape[i-1]
            dx,dy = p-u,q-v
            t = max(0.,min(1.,((x-u)*dx+(y-v)*dy)/(dx*dx+dy*dy)))
            result = min(result,hypot(x-u-dx*t,y-v-dy*t))
        return result

    # Check separation first so a crossing cannot hide between vertices.
    if not any(all((x-s[i-1][0])*(v-s[i-1][1]) >= (y-s[i-1][1])*(u-s[i-1][0])
                   for x,y in other)
               for s,other in ((a,b),(b,a)) for i,(u,v) in enumerate(s)):
        return 0.
    return min(distance(x,y,s) for s,other in ((a,b),(b,a)) for x,y in other)
