import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from calibration import calibration, poisson_binomial
import numpy as np


class CalibrationTests(unittest.TestCase):
    def test_heterogeneous_probabilities(self):
        np.testing.assert_allclose(poisson_binomial([0.2, 0.5]), [0.4, 0.5, 0.1])
        r = calibration([1, 1], [0.2, 0.5])
        self.assertAlmostEqual(r["expected"], 0.7)
        self.assertAlmostEqual(r["p_equal_tail"], 0.2)

    def test_deterministic_and_invalid(self):
        np.testing.assert_allclose(poisson_binomial([0, 1]), [0, 1, 0])
        with self.assertRaises(ValueError):
            calibration([1], [1.1])
        with self.assertRaises(ValueError):
            calibration([2], [.5])

