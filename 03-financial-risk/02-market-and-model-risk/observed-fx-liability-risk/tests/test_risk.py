import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "snapshot-2026-12-30"
sys.path.insert(0, str(ROOT / "src"))
from risk import backtest, independence, kupiec, liability_risk, losses, risk_estimates, summarize
from data_fx import build_series


class RiskTests(unittest.TestCase):
    def test_hashes_and_series(self):
        manifest = json.loads((SNAPSHOT / "manifest.json").read_text())
        for name, expected in manifest["files"].items():
            self.assertEqual(hashlib.sha256((SNAPSHOT / name).read_bytes()).hexdigest(), expected)
        dates, x = losses(SNAPSHOT / "trm.csv")
        self.assertEqual(len(dates), len(x))
        self.assertTrue(np.isfinite(x).all())
        self.assertLessEqual(dates[-1], "2025-12-31")
        with tempfile.TemporaryDirectory() as temp:
            copy = pathlib.Path(temp)
            shutil.copyfile(SNAPSHOT / "raw.json", copy / "raw.json")
            self.assertEqual(build_series(copy).read_bytes(), (SNAPSHOT / "trm.csv").read_bytes())

    def test_empirical_es_with_atoms(self):
        q, es = risk_estimates([0, 0, 1, 2], alpha=.625)
        self.assertEqual(q, 1)
        self.assertAlmostEqual(es, 1 + .25 / .375)
        self.assertGreaterEqual(es, q)
        self.assertTrue(np.isfinite(kupiec(0, 100, .975)["lr_uc"]))
        self.assertTrue(np.isfinite(kupiec(100, 100, .975)["lr_uc"]))

    def test_no_future_in_forecast(self):
        dates = ["2022-01-0" + str(i) for i in range(1, 7)]
        x = np.array([.01, -.01, .02, .03, -.02, .01])
        before = backtest(dates, x, window=3)
        x[-1] = .9
        after = backtest(dates, x, window=3)
        self.assertEqual(before[:-2], after[:-2])
        self.assertEqual([r["var"] for r in before[-2:]], [r["var"] for r in after[-2:]])
        self.assertEqual(set(summarize(before)), {"historical", "normal"})

    def test_liability_and_full_hedge(self):
        x = [.01, -.02, .03, .04]
        unhedged = liability_risk(x, 4000, 100, alpha=.75)
        q, es = risk_estimates(x, .75)
        self.assertAlmostEqual(unhedged["var_cop"], 400000 * q)
        self.assertAlmostEqual(unhedged["es_cop"], 400000 * es)
        covered = liability_risk(x, 4000, 100, 1, 4100)
        self.assertEqual(covered, {"var_cop": 10000, "es_cop": 10000})
        with self.assertRaises(ValueError):
            liability_risk(x, 4000, 100, 1.1)
        with self.assertRaises(ValueError):
            liability_risk(x, 4000, 100, .5)

    def test_independence_boundaries(self):
        self.assertEqual(independence([0, 0, 0])["lr_ind"], 0)
        result = independence([0, 1, 0, 1, 0])
        self.assertEqual(result["transitions"], [[0, 2], [2, 0]])
        self.assertGreater(result["lr_ind"], 0)
        with self.assertRaises(ValueError):
            independence([0])
