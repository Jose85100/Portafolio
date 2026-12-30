import pathlib
import sys
import unittest
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from causal_ml import aipw, crossfit, policy_value, summarize


class CausalMLTests(unittest.TestCase):
    def test_aipw_known_scores(self):
        y, d, e = [2, 4], [0, 1], [0.5, 0.5]
        result = aipw(y, d, e, [1, 1], [3, 3])
        self.assertAlmostEqual(result["estimate"], 2.0)

    def test_group_folds_do_not_split_units(self):
        x = np.arange(24).reshape(-1, 1)
        d = np.tile([0, 1], 12)
        groups = np.repeat(np.arange(6), 4)
        seen = []

        def nuisance(train, dtrain, ytrain, test):
            self.assertFalse(set(train[:, 0]) & set(test[:, 0]))
            seen.append(len(test))
            return np.full(len(test), .5), np.zeros(len(test)), np.ones(len(test))

        _, _, _, folds = crossfit(x, d, d, folds=3, groups=groups, nuisance=nuisance)
        self.assertEqual(sum(seen), len(d))
        for g in np.unique(groups):
            self.assertEqual(len(np.unique(folds[groups == g])), 1)

    def test_policy_cost_and_overlap(self):
        result = policy_value([0, 2], [0, 1], [.5, .5], [0, 0], [1, 1], [1, 1], cost=.2)
        self.assertAlmostEqual(result["estimate"], 1.8)
        with self.assertRaises(ValueError):
            aipw([1, 2], [0, 1], [0, .5], [0, 0], [1, 1])

    def test_cluster_standard_error(self):
        result = summarize([0, 0, 2, 2], groups=[1, 1, 2, 2])
        self.assertAlmostEqual(result["se"], 1.0)

