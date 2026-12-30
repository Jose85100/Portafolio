import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from selective import selective_metrics


class SelectiveTests(unittest.TestCase):
    def test_coverage_and_risk(self):
        r = selective_metrics([1, 0, 1], [.9, .8, .55], .8)
        self.assertEqual(r["accepted"], 2)
        self.assertAlmostEqual(r["coverage"], 2 / 3)
        self.assertEqual(r["selective_risk"], .5)

    def test_abstention_and_invalid(self):
        self.assertIsNone(selective_metrics([1], [.5], .9)["selective_risk"])
        with self.assertRaises(ValueError):
            selective_metrics([0], [1.1])
        with self.assertRaises(ValueError):
            selective_metrics([], [])
