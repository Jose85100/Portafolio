import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from waterfall import liquidity_waterfall


class WaterfallTests(unittest.TestCase):
    def test_stress_and_recovery(self):
        rows = liquidity_waterfall([0, 0, 50], [15, 20, 0], initial_cash=10,
                                   buffer=5, facility_limit=20, annual_effective_rate=.12)
        self.assertEqual(rows[0]["draw"], 10)
        self.assertEqual(rows[1]["debt"], 20)
        self.assertGreater(rows[1]["buffer_gap"], 0)
        self.assertEqual(rows[2]["debt"], 0)
        for r in rows:
            self.assertAlmostEqual(r["cash"], r["opening_cash"] + r["inflow"] - r["outflow"]
                                   - r["interest"] + r["draw"] - r["repay"])
            self.assertAlmostEqual(r["debt"], r["opening_debt"] + r["draw"] - r["repay"])
            self.assertLessEqual(r["debt"], 20)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            liquidity_waterfall([1], [], initial_cash=0, buffer=0, facility_limit=0)
        with self.assertRaises(ValueError):
            liquidity_waterfall([-1], [0], initial_cash=0, buffer=0, facility_limit=0)
