"""Directional wear and knots across the wrap of a wood tile."""
from statistics import mean
import unittest

from . import Material, bake
from .heartwood import _slice
from ..test_architecture import pixels


class Heartwood(unittest.TestCase):
    def test_a_branch_can_cross_the_repeat(self):
        # The same displacement field, once across the join and once
        # through the centre. Also check a second overlapping branch.
        size = 128
        arcs = [(1., 9., .2), (-4., 7., .31)]
        a = _slice(arcs, size)
        b = _slice([(x+64, r, v) for x, r, v in arcs], size)
        self.assertIn(127, a)
        self.assertEqual({(x+64) % size: value for x, value in a.items()}, b)
        self.assertEqual(a, _slice(arcs[::-1], size))

    def test_bleaching_and_checks_follow_the_cut(self):
        n = 256

        def board(wear):
            return bake(Material(2, 1.55, kind="heartwood", resolution=n, wear=wear,
                                 base="563b2a", patina="aea295", relief=True), 612)

        fresh = board(0)
        aged = board(.935)
        height = pixels(aged["height"], 1)
        colour = pixels(aged["base"])[::3]
        self.assertLess(mean(height), mean(pixels(fresh["height"], 1))-5)
        self.assertGreater(mean(colour), mean(pixels(fresh["base"])[::3])+5)
        self.assertFalse(any(pixels(aged["finish"])[2::3]))
        for data in (height, colour):
            across = mean(abs(v-data[i-1 if i % n else i+n-1]) for i, v in enumerate(data))
            along = mean(abs(v-data[i-n]) for i, v in enumerate(data))
            self.assertGreater(across, 1.45*along)
            self.assertLess(mean(abs(data[i]-data[i+n-1]) for i in range(0,n*n,n)), 1.4*across)
            self.assertLess(mean(abs(data[i]-data[i-n]) for i in range(n)), 1.4*along)
