import unittest

import numpy as np
from prepare import select, distance, ready


class ScenarioTest(unittest.TestCase):
    def test_radius_and_order(self):
        matrix = np.full((5, 5), 700.)
        matrix[0] = [0,600.001,600.,599.999,600.]
        now = np.ones((3, 5), bool)
        now[1, 2:] = False
        now[2, 3:] = False
        self.assertEqual(select(now, matrix).tolist(), [[0]*3, [0]*3, [3,2,4]])
        self.assertEqual(select(now, matrix, 600, 2)[2].tolist(), [3,2])
        self.assertEqual(distance((0,0), (0,0)), 0)
        self.assertAlmostEqual(distance((0,0), (0,1)), 111194.927, 3)
