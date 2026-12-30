import importlib.util
import pathlib
import unittest

import numpy as np
from scipy.stats import chi2

path = pathlib.Path(__file__).resolve().parents[2] / "00-proyectos-insignia/04-usura-racionamiento-credito/wald_conjunto.py"
spec = importlib.util.spec_from_file_location("wald_conjunto", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class WaldConjuntoTest(unittest.TestCase):
    def test_correlated_coefficients(self):
        result = module.wald_conjunto([1, 1], [[1, 0.5], [0.5, 1]])
        self.assertAlmostEqual(result["chi2"], 4 / 3)
        self.assertAlmostEqual(result["p"], chi2.sf(4 / 3, 2))

    def test_singular_covariance(self):
        with self.assertRaises(ValueError):
            module.wald_conjunto([1, 1], np.ones((2, 2)))
