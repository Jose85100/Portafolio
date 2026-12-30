import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from bracketing import bisect_checked


class BisectionTests(unittest.TestCase):
    def test_root_and_bracket(self):
        r = bisect_checked(lambda x: x * x - 2, 1, 2)
        self.assertTrue(r["converged"])
        self.assertAlmostEqual(r["root"] ** 2, 2, places=8)
        self.assertLessEqual(r["bracket"][0] ** 2, 2)
        self.assertGreaterEqual(r["bracket"][1] ** 2, 2)

    def test_endpoint_and_small_signs(self):
        self.assertEqual(bisect_checked(lambda x: x - 1, 1, 2)["iterations"], 0)
        self.assertTrue(bisect_checked(lambda x: 1e-300 * (x - .5), 0, 1)["converged"])

    def test_invalid_and_limit(self):
        with self.assertRaises(ValueError):
            bisect_checked(lambda x: x * x + 1, -1, 1)
        with self.assertRaises(ValueError):
            bisect_checked(lambda x: float("nan"), 0, 1)
        with self.assertRaises(ValueError):
            bisect_checked(lambda x: x, 1, 0)
        r = bisect_checked(lambda x: x * x - 2, 1, 2, max_iter=1)
        self.assertFalse(r["converged"])
        self.assertEqual(r["reason"], "iteration_limit")
