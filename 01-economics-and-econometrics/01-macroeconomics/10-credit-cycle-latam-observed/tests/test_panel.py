import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "snapshot-2026-12-30"
sys.path.insert(0, str(ROOT / "src"))
from data import build_panel
from model import backtest, load_examples, metrics, predict


class PanelTests(unittest.TestCase):
    def test_hashes_and_rebuild(self):
        manifest = json.loads((SNAPSHOT / "manifest.json").read_text())
        for name, info in manifest["files"].items():
            self.assertEqual(hashlib.sha256((SNAPSHOT / name).read_bytes()).hexdigest(), info["sha256"])
        with tempfile.TemporaryDirectory() as temp:
            copy = pathlib.Path(temp) / "snapshot"
            shutil.copytree(SNAPSHOT / "raw", copy / "raw")
            self.assertEqual(build_panel(copy).read_bytes(), (SNAPSHOT / "panel.csv").read_bytes())

    def test_temporal_split_and_comparators(self):
        examples = load_examples(SNAPSHOT / "panel.csv")
        results = backtest(examples)
        self.assertTrue(results)
        self.assertEqual(len({(r["country"], r["year"]) for r in results}), len(results))
        self.assertEqual(set(metrics(results)), {"ridge", "persistence", "country_mean"})
        with self.assertRaises(ValueError):
            predict(examples, examples)
