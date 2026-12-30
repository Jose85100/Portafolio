import pathlib
import sys
import unittest
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from regret import minimax_regret


class RegretTests(unittest.TestCase):
    def test_choice_and_ties(self):
        result = minimax_regret([[10, 6, 7], [0, 6, 5]])
        self.assertEqual(result["actions"], [2])
        self.assertEqual(result["worst_regret"], 3)
        self.assertEqual(minimax_regret([[1, 1]])["actions"], [0, 1])

    def test_constraints(self):
        result = minimax_regret([[10, 5], [1, 4]], [[False, True], [True, True]])
        self.assertEqual(result["actions"], [1])
        self.assertTrue(np.isnan(result["regret"][0, 0]))
        with self.assertRaises(ValueError):
            minimax_regret([[1, 2], [3, 4]], [[True, False], [False, True]])

