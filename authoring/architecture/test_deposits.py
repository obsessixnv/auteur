"""Stone crust follows the channels used by the game and stays off standing water."""

from dataclasses import replace
import unittest

from authoring.test_architecture import pixels
from .materials import Material, bake, _surface
from .deposits import settle


class Deposits(unittest.TestCase):
    def setUp(self):
        self.stone = Material(1, 1.812, resolution=128, depth=.014, wear=.81, wet=.78,
                              relief=True, deposits=dict(colour="d0c4aa", amount=.88))

    def test_validate(self):
        for invalid in [False, {}, dict(amount=.3), dict(colour="203144", amount=1, grain=1),
                        dict(colour="abcd", amount=.3), dict(colour="203144", amount=-.1),
                        dict(colour="203144", amount=True), dict(colour="203144", amount=1.1)]:
            with self.assertRaises(ValueError):
                replace(self.stone, deposits=invalid)
        for kind in ("metal", "enamel", "timber", "maps", "stained"):
            with self.assertRaisesRegex(ValueError, "deposits need stone"):
                replace(self.stone, kind=kind)

    def test_correlated_channels(self):
        for kind in ("flagstone", "stone"):
            spec = replace(self.stone, kind=kind)
            original = bake(replace(spec, deposits=None), 11)
            self.assertEqual(original, bake(replace(spec, deposits=dict(spec.deposits,amount=0)), 11))
            result = bake(spec, 11)
            self.assertEqual(result, bake(spec, 11))
            before = pixels(original["height"],1)
            after = pixels(result["height"],1)
            total = len(after)
            raised = sum(q>p+8 for p,q in zip(before, after))
            self.assertTrue(total*.05 < raised < total*.5)
            self.assertTrue(all(q>=p for p,q in zip(before,after)))
            base = pixels(original["base"])
            coat = pixels(result["base"])
            # Preserve both the dark stain and the pale grain.
            self.assertGreater(sum(q>p+14 for p,q in zip(base,coat)),total*.1)
            self.assertGreater(sum(q<p-9 for p,q in zip(base,coat)),total*.1)
            finish = bytearray(pixels(result["finish"]))
            prior = pixels(original["finish"])[1::3]
            self.assertTrue(all(q>=p for p,q in zip(prior,finish[1::3])))
            self.assertFalse(any(finish[2::3]))
            self.assertEqual(finish[::3],bytes(255-h for h in after))
            normal, ao = _surface(spec, after, finish)
            self.assertEqual(pixels(result["normal"]), normal)
            self.assertEqual(pixels(result["occlusion"]), ao)
            self.assertNotEqual(result["normal"], original["normal"])

    def test_submerged_stains_keep_level_surface(self):
        spec = replace(self.stone, kind="flagstone", resolution=64)
        n = spec.resolution**2
        height = bytearray([155])*n
        colour = bytearray([81, 76, 64])*n
        finish = bytearray([0,44,0])*n
        settle(spec, 41, height, colour, finish)
        self.assertEqual(height, bytes([155])*n)
        self.assertEqual(finish, bytes([0,44,0])*n)
        self.assertNotEqual(colour, bytes([81, 76, 64])*n)

    def test_adjacent_atlas_cell_cannot_change_settling(self):
        spec = replace(self.stone, kind="flagstone", resolution=64)
        n = spec.resolution**2
        def tile(edge):
            height = bytearray([edge])*n
            colour = bytearray([80])*3*n
            finish = bytearray([0,114,0])*n
            indices = [y*64+x for y in range(16) for x in range(16)]
            for i in indices:
                height[i] = 128
            settle(spec, 27, height, colour, finish)
            return [(height[i], colour[i*3], finish[i*3+1]) for i in indices]
        self.assertEqual(tile(0),tile(255))
