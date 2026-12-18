"""Bounded source tests. Large bakes and offscreen inspection live in scenes/skyline."""
import json
from math import asin, atan2, dist, tau
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from .. import skyline
from ..architecture.materials import png
from ..architecture.space import unit
from . import alpine
from .distant import _layer, _port
from .layers import Sheet


class Skyline(unittest.TestCase):
    def test_merge_keeps_host(self):
        base = "# sky\nworld.horizon old.png 180 .8 0\nworld.skylight .4\n7.view 52\nworld.complete\n"
        new = "world.horizon skyline/sea.png 360 .6 0\n23000.body static\n"
        out = skyline.merge(base,new)
        self.assertEqual(out, "# sky\nworld.skylight .4\n7.view 52\n"+new+"world.complete\n")
        for text,part in ((out,new),(base,new+"world.complete\n"),
                          (base,new+"world.sun 1 1 1 1 1 1 1\n"),(base,new+new),
                          (base+"7.target 1 2 3\n",new)):
            with self.assertRaises(ValueError):
                skyline.merge(text,part)

    def test_projection_and_worker_count(self):
        n = 384
        sun = unit((.503,.817,-.29))
        def render(jobs, seed=217):
            recipe = dict(width=n,height=160,size=48,layers=8,seed=seed,sun=sun,fog=[80,85,110],
                          cover=.314,disk=4.,alpine=False,jobs=jobs)
            return subprocess.run(["node", str(Path(__file__).with_name("air.cjs"))],
                                  input=json.dumps(recipe).encode(),stdout=subprocess.PIPE,
                                  check=True,timeout=18).stdout
        image = render(1)
        self.assertEqual(len(image), n*160*3)
        self.assertEqual(image, render(2))
        self.assertNotEqual(image, render(1,229))
        seam = [abs(image[i]-image[i+3*n-3]) for i in range(0,len(image),3*n)]
        self.assertLess(sum(seam)/len(seam),6.)
        x = round(n*(.5+atan2(sun[0],-sun[2])/tau))
        y = round(n*(.25-asin(sun[1])/tau))
        start = (y*n+x)*3
        self.assertGreater(min(image[start:start+3]),225)

    def test_reject_invalid_settings_before_bake(self):
        for args in (dict(source="world.sun 1 0 0"),dict(source="world.fog .7 nan 1"),
                     dict(seed=-1),dict(jobs=10),dict(heading=361),dict(place="abyss"),
                     dict(cover=1.1),dict(disk=-.1)):
            with self.assertRaises(ValueError):
                skyline.panorama(**args)
        with self.assertRaises(ValueError):
            skyline.Reach("edge", 10., 4., 17., ())

    def test_sky_only_transaction(self):
        with TemporaryDirectory() as td:
            out = Path(td)/"test"
            image = png(12,5,bytes([120,140,170])*60)
            with patch.object(skyline, "panorama",return_value=(image,dict(width=12,height=5))):
                result = skyline.build(out, landscape=False)
                with self.assertRaises(ValueError):
                    skyline.build(out, landscape=False)
            self.assertEqual(result["triangles"],0)
            self.assertEqual((out/"skyline"/"sea.png").read_bytes(),image)
            self.assertEqual((out/"skyline.fragment").read_text(),
                             "world.horizon skyline/sea.png 360 .6 0\n")

    def test_ridge_seams_after_rotation(self):
        sheet = Sheet(dict(heading=38.362))
        layers = [_layer(sheet,i,i,"ridge",1,(7.,1.5,-18.)) for i in range(9)]
        phases = [.63,-1.34,.011,4.52]
        for j in range(9):
            for r in alpine.RADII:
                a = layers[j-1].frame.point(alpine.point(j-1,alpine.COLUMNS,r,phases))
                b = layers[j].frame.point(alpine.point(j,0,r,phases))
                self.assertLess(dist(a,b),1e-8)

    def test_host_roof_join_and_mount_translation(self):
        from .roof import neighbours
        sheet = Sheet(dict(seed=217,heading=0.,sun=unit((1.,1.,.1))))
        drawing = dict(definitions={"lean_roof":[
            dict(name="roof",at=[0,0,-1],depth=4,
                 points=[[-2.,6.],[2.,6.],[0,9.82]]),
            dict(name="smoke",at=[1.776,9.803,-2.208])]},
            assemblies=[dict(name="block",at=[7.,0.,-13.],items=[
                dict(name="gable",use="lean_roof",at=[2.,0.,2.],repeat=dict(count=2,step=[6,0,0]))])])
        layer, = neighbours(sheet,23100,"",drawing)
        self.assertEqual(len(layer.mesh.ranges),2)
        self.assertEqual(layer.origin,(7.,0.,-13.))
        report = layer.mesh.inspect(1.)
        self.assertGreater(report["triangles"],100)
        self.assertLess(report["triangles"],1000)
        models = [dict(id=23000,at=(0,0,-68),model="west.gltf",lit=False),
                  dict(id=23100,at=layer.origin,model="next.gltf",lit=True)]
        lines = list(skyline._records(models))
        self.assertIn("23100.mount 23000",lines)
        self.assertIn("23100.position 7 0 55",lines)
        self.assertIn("23000.collision off",lines)
        self.assertEqual(sum(".body " in line for line in lines),1)

    def test_one_sector(self):
        sheet = Sheet(dict(seed=11,heading=0.,sun=unit((1.,1.,.1))))
        reach = skyline.PORT[0]
        layer = _layer(sheet,23000,0,reach.name,2,(0,0,0))
        _port(layer,reach,11)
        report = layer.mesh.inspect(1.)
        self.assertGreater(report["triangles"],1200)
        self.assertLess(report["triangles"],5400)
        self.assertLess(report["bounds"][2][1]+layer.origin[2],-40.)
        self.assertTrue(any("roadstead" in r["source"] for r in layer.mesh.ranges))
        self.assertLess(len(sheet.chips),256)


if __name__ == "__main__":
    unittest.main()
