"""Verify the composition check against the actual encoded player picture."""
import unittest

from .art_direction import art_direction
from .project import Project, digest, read, write_json
from .test_art_direction import ArtSet


LIGHT = """20.view 54
20.position -5 1 0
20.target 2 1 0
1.body static
1.shape box .4 1.4 1.4
1.position 2 1 0
1.colour .4 .45 .35
1.unlit on
2.body static
2.shape box .25 1.25 1.25
2.position -1 1 2
2.colour 1 1 1
2.emission 6 6 6
3.body static
3.shape box .1 18 28
3.position 4 1 0
3.colour .005 .005 .005
3.unlit on
world.skylight 0
world.sun 0 1 .02 1 1 1 0
world.ambient .15 .15 .15 2
world.complete
"""


class ArtPictures(ArtSet,unittest.TestCase):
    def test_find_the_competing_practical_then_check_the_same_shot_with_it_dimmed(self):
        self.data.update(render="pbr",step=1)
        self.limits.update(max_rival_luma=150,min_edge_luma=5,max_dark_pct=10)
        self.world.write_text(LIGHT)
        write_json(self.file,self.data)
        folder = self.root/"proof"
        whole = art_direction(Project(self.game),"smoke",out=folder)
        row = whole["views"][0]
        self.assertEqual(row["image_sha256"],digest(folder/row["image"]))
        self.assertEqual(read(folder/"report.json"),whole)
        item = row["subjects"]["crate"]
        self.assertEqual(item["bright_patch"]["surface"]["id"],"2")
        self.assertGreater(item["edge_samples"],30)
        finding, = item["findings"]
        self.assertEqual(finding["check"],"max_rival_luma")
        self.assertEqual(finding["surface"]["definition"]["key"],"2.shape")
        self.world.write_text(LIGHT.replace("2.emission 6 6 6","2.emission 0 0 0"))
        fixed = self.report()
        self.assertTrue(fixed["passed"],fixed["views"][0]["subjects"]["crate"])
        other = fixed["views"][0]
        self.assertEqual(row["state"],other["state"])
        self.assertNotEqual(row["image_sha256"],other["image_sha256"])
        self.assertEqual(item["measured"]["samples"],other["subjects"]["crate"]["measured"]["samples"])
